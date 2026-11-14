-- PBRotate v10.4 — 决策导出 + 单键分发（禁战斗宏编辑）
--
-- 用户规格（2026-11-12）：
--   缺痛   → 暗言术：痛
--   缺瘟疫 → 噬灵瘟疫
--   缺拥抱 → 吸血鬼拥抱
--   都在   → 心灵震爆
--
-- 架构：插件读 API（施法回执状态机：痛 16s 窗口 + CD 自记）→ 决策 →
--       单键分发：PBRNEXT 静态宏固定为 /run CastSpellByID(PBRNextSpellID)。
--       插件只导出下一个 spellID，不直施；战斗中绝不 EditMacro。
--
-- 为什么不要外部通道（2026-11-12 实测）：
--   · C_Log.LogMessage 存在但不落盘（Logs/*.log 全查无输出）
--   · LoggingChat(true) 开了，WoWChatLog.txt 恒 0 字节
--   · SendChatMessage 被 taint 拦截
--   · SavedVariables 只在退出/重载时落盘
--   → 插件无法实时把状态送出来，闭环留在插件内是唯一路径。
--
-- 沿用研究成果：
--   [ForeverHub] Ask() 封装（pcall + issecretvalue 双重防护）
--   [PixelBridge] CLEU 光环回执（destGUID/spellId 明文）是战斗中唯一实证
--                可靠的在位判据；AuraSlot 框战斗中读不出（2026-11-13 实测）
--   [行为矩阵]   冷却五字段明文：duration/startTime=number, isActive/isEnabled=boolean

local TICK = 0.25

local ENABLED = true
local MACRO_NAME = "PBRNEXT"
local MACRO_BODY = "/run CastSpellByID(PBRNextSpellID)"
local MACRO_MODE = false     -- 兼容旧开关；v10.3 实际只走单键分发
local macroSlot = nil
local lastDecision, lastErr = "-", ""
local hist, histN = {}, 0
local stats = { cast = 0, dot = 0, mb = 0, ok = 0, blocked = 0, castAll = 0,
                err = 0, nocom = 0, notgt = 0, dead = 0 }
local lastBeat = 0
local tainted = false
local started = false
local lastDirect = "-"
local DOTS, MB      -- 前向声明：onSpellcastSucceeded 先引用后定义
local painT = 0         -- 前向声明：痛在位窗口截止（v5），注释见 decide 上方
local PAIN_WINDOW = 16.0 -- 同上
local painMem = {}      -- 痛窗口按目标记忆：名字 → painT（v5.1，切回不重补；
                        -- 名字战斗中若也机密则退化为单槽 v5。同名怪共用槽）
-- v7 痛真值：暴雪原生 AuraContainer（Musca Auras 同款配方，GPL-2.0 实证
-- 在本服战斗中可用）。容器绑 "target"，candidateFilters.includeSpellIDs
-- 只放痛 12 阶；匹配到光环 → 按钮分配 → 按钮出现 = 痛在位。旗标是普通
-- 布尔（IsShown），零机密运算。切目标容器自动重评 → 同名怪问题根除。
local painCont = nil    -- AuraContainer 实例（nil = 不可用）
local painBtn = nil     -- initializeFrame 捕获的痛按钮
local painSeen = nil    -- true=在位 false=缺 nil=未知（未知→退回 v5 窗口）
local painContErr = "-" -- 最近一次容器初始化/读取错误（诊断用）
local painProbe = nil   -- v8 像素旗标帧（父=痛按钮，显隐跟随，见 painContInit）
local painProbeErr = "-" -- 探针帧建没建出来（诊断用）

-- ═ 宏施法回执（计时主通道）════════════════════════════════════════════
-- UNIT_SPELLCAST_SUCCEEDED 实证能跑（早期日志 5→6→7→8 推进就靠它），
-- 但它在 miss 时也照发 → 计时可能早启动。纠错交给 CLEU：
-- SPELL_MISSED/ABSORBED 时清零（CLEU 在这服上若不可用则退化为旧行为）。
local function onSpellcastSucceeded(unit, _, spellID)
  if unit ~= "player" then return end
  stats.castAll = (stats.castAll or 0) + 1
  if not spellID then return end
  for _, sp in ipairs(DOTS) do
    for _, knownID in ipairs(sp.ids) do
      -- spellID 撞机密值时 == 会抛错 → pcall 包住
      local ok, same = pcall(function() return spellID == knownID end)
      if ok and same then
        stats.cast = stats.cast + 1
        stats.dot = stats.dot + 1
        if sp.cd and sp.cd > 0 then sp.cdUntil = GetTime() + sp.cd end
        if sp == DOTS[1] then
          painT = GetTime() + PAIN_WINDOW
          -- 记到当前目标名下（切回时恢复）；名字机密则 pcall 失败跳过
          pcall(function()
            local n = UnitName("target")
            if n ~= nil then painMem[n] = painT end
          end)
        end
        return
      end
    end
  end
  for _, knownID in ipairs(MB.ids) do
    if spellID == knownID then
      stats.cast = stats.cast + 1
      stats.mb = stats.mb + 1
      return
    end
  end
end

-- ═ 一键宏导入 ═════════════════════════════════════════════════════════
local function findMacro()
  if macroSlot and macroSlot > 0 then return macroSlot end
  if type(GetMacroIndexByName) ~= "function" then return nil end
  local ok, idx = pcall(GetMacroIndexByName, MACRO_NAME)
  if ok and type(idx) == "number" and idx > 0 then
    macroSlot = idx
  end
  return macroSlot
end

local function ensureMacro()
  if InCombatLockdown() then return false, "战斗锁定" end
  local idx = findMacro()
  local body = MACRO_BODY
  if idx then
    local ok = pcall(EditMacro, idx, nil, nil, body)
    return ok == true, ok and "updated" or "edit-failed"
  end
  if type(CreateMacro) ~= "function" then return false, "API缺失" end
  local ok, newId = pcall(CreateMacro, MACRO_NAME, 1, body)
  if ok and type(newId) == "number" and newId > 0 then
    macroSlot = newId
    return true, "created"
  end
  return false, "create-failed"
end

-- ═ Ask 模式（ForeverHub 官方封装）════════════════════════════════════
local function isSecret(value)
  if _G.issecretvalue then
    local ok, r = pcall(_G.issecretvalue, value)
    if ok then return r == true end
  end
  return false
end

local function Ask(func, ...)
  if not func then return nil end
  local ok, value = pcall(func, ...)
  if ok and not isSecret(value) then
    return value
  end
  return nil
end

-- ═ 技能表 ═════════════════════════════════════════════════════════════
DOTS = {
  { label = "痛",       name = "暗言术：痛", ids = { 589, 594, 970, 992,
      10953, 10954, 10955, 10956, 10957, 48125, 48126, 48127 },
    cd = 0, cdUntil = 0 },
  { label = "噬灵瘟疫", name = "噬灵瘟疫",   ids = { 2944, 19276, 19277,
      19278, 19279, 19280 },
    cd = 24.0, cdUntil = 0 },
  { label = "吸血鬼拥抱", name = "吸血鬼拥抱", ids = { 15286, 15290,
      15291, 15292 },
    cd = 30.0, cdUntil = 0 },
}
-- 心爆：本服无真 CD（实测回执间隔仅 GCD），cd=0 = 恒 ready
MB = { label = "心爆", name = "心灵震爆", ids = { 8092, 8102, 8103, 8104,
  8105, 8106, 10945, 10946, 10947, 10948 }, cd = 0, cdUntil = 0 }


-- ═ v7 痛原生容器（Musca Auras 配方，2026-11-13 挖源定案）═══════════════
-- 与 PixelBridge v2.5 失败版的差异（每条都是 Musca 源码实证的差异点）：
--   ① 容器保持**可见**（v2.5 SetAlpha(0)+屏幕外 —— 容器不可见可能整组
--      不分配光环）；② AddAuraSlot 后补 SetAuraSlotEnabled(true)
--      （v2.5 从未调用）；③ SetUnit 后调 UpdateAllAuras()（v2.5 从未调）；
--   ④ includeSpellIDs 传 [id]=true 集合（v2.5 传数组）；⑤ 补
--      SetAuraProcessingPolicy(None) + SetAuraSlotSortMethod。
-- 瘟疫/拥抱不进容器（用户定案：都有 CD 兜着，驱散 gap 不值得扩；
-- 痛无 CD 才是驱散真正咬人的地方，只有它需要真值旗标）。
local PAIN_IDSET = {}
for _, v in ipairs(DOTS[1].ids) do PAIN_IDSET[v] = true end

local painContInit  -- 前向声明（tgtEvents/regenEvents/boot 都要引用）

local function painContRebind()
  if not painCont then return end
  painSeen = nil   -- 换目标后旧旗标作废，等下一拍轮询刷新
  local okU = pcall(function()
    painCont:SetUnit("target")
    painCont:SetShown(true)
    painCont:SetEnabled(true)
    painCont:UpdateAllAuras()
  end)
  if not okU then painContErr = "rebind" end
end

painContInit = function()
  if painCont then return true end
  local okC, cont = pcall(CreateFrame, "AuraContainer", nil, UIParent,
    "CustomAuraContainerTemplate, DisableUntrustedLayoutScriptsTemplate")
  local okT, tv = pcall(type, cont)
  if not okC or not okT or tv ~= "table" then
    painContErr = "create:" .. tostring(okC) .. "/" .. tostring(tv)
    return false
  end
  local okS = pcall(function()
    cont:SetSize(64, 22)
    -- 可见但避开解码网格（网格在 (16,16) 起 6 行）：放网格下方空白处
    cont:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 20, -230)
    cont:SetFrameStrata("LOW")
    cont:SetClipsChildren(false)
    cont:SetAuraProcessingPolicy(CustomAuraContainerAuraProcessingPolicy.None)
    cont:AddAuraSlot("PAIN", "HARMFUL", {
      candidateFilters = { includeSpellIDs = PAIN_IDSET },
      initializeFrame = function(button)
        painBtn = button
        pcall(function()
          button:EnableMouse(false)
          -- Musca 配方：按钮必须撞满容器，否则 0x0 不可见
          button:SetAllPoints(cont)
        end)
        -- v8 像素旗标（2026-11-15 /pbrpain 实证：按钮是 forbidden object，
        -- tainted 代码 14 条读通道全灭；但 initializeFrame 回调运行在
        -- 安全上下文里可建子帧——Musca 配方 CreateFrame("Frame", nil, button)。
        -- 子帧父=按钮 → 显隐由安全渲染路径自动跟随痛按钮；锚=PixelBridge
        -- 网格第 29 槽位（row5 col3 空槽），画纯青色块（0,230,230，网格 28 色
        -- 无此色、容差 12 撞不上）。Python find_cell 找青块 = 痛在位。
        local host = _G["PixelBridgeHost"]
        if painProbe == nil then
          pcall(function()
            if host == nil then painProbeErr = "probe:nohost" return end
            local f = CreateFrame("Frame", nil, button)
            f:SetPoint("TOPLEFT", host, "TOPLEFT",
                       4 + 3 * (64 + 4), -(4 + 5 * (22 + 4)))
            f:SetSize(64, 22)
            local t = f:CreateTexture(nil, "OVERLAY")
            t:SetAllPoints(f)
            t:SetColorTexture(0, 230 / 255, 230 / 255, 1)
            painProbe = f
            painProbeErr = "-"
          end)
          if painProbe == nil and painProbeErr == "-" then
            painProbeErr = "probe:create"
          end
        end
      end,
    })
    cont:SetAuraSlotFilterString("PAIN", "HARMFUL")
    cont:SetAuraSlotCandidateFilters("PAIN", { includeSpellIDs = PAIN_IDSET })
    cont:SetAuraSlotSortMethod("PAIN", AuraContainerSortMethod.Default,
                               AuraContainerSortDirection.Normal)
    cont:SetAuraSlotEnabled("PAIN", true)
    cont:SetUnit("target")
    cont:SetShown(true)      -- Musca 配方（Instances.Refresh）：可见+启用+刷新
    cont:SetEnabled(true)
    cont:UpdateAllAuras()
  end)
  if not okS then
    painContErr = "config"
    return false
  end
  painCont = cont
  painContErr = "-"
  return true
end

-- 每拍轮询按钮可见性（0.25s 决策粒度足够；HookScript 对原生模板按钮
-- 可能被 DisableUntrustedLayoutScriptsTemplate 拒掉，轮询不依赖它）。
local function painContPoll()
  if not painCont then return end
  -- v8.1：光环变化（痛挂上/驱散）不触发 PLAYER_TARGET_CHANGED，
  -- 只在换目标时 UpdateAllAuras 不够 → 每拍都刷新，让引擎重评按钮显隐。
  pcall(function()
    painCont:UpdateAllAuras()
  end)
  -- v8：不读痛按钮（forbidden，读必抛）。读我们自己在安全上下文里
  -- 建的子帧 painProbe——它是普通帧，IsVisible() 会沿祖先链（含痛按钮）
  -- 做引擎级可见性合成：痛按钮隐藏（光环没/消失）→ 子帧不可见。
  -- 这样痛真值就变成了普通布尔，零机密运算。
  if not painBtn then
    -- 尚无按钮：不能预设"缺"——若容器建出但从不 populate（v2.5 死因
    -- 假说），恒"缺"会让决策锁死按 5。报 nil 未知 → 退回 v5 回执窗口。
    painSeen = nil
    return
  end
  if painProbe == nil then
    painSeen = nil
    return
  end
  local ok, shown = pcall(painProbe.IsVisible, painProbe)
  if ok then
    local okT, tv = pcall(type, shown)
    if okT and tv == "boolean" then
      painSeen = shown
      painContErr = "-"
      return
    end
    painSeen = nil
    painContErr = "probe:type:" .. tostring(tv)
    return
  end
  painSeen = nil
  painContErr = "probe:" .. tostring(shown)
end

-- 痛在位判定 v7：原生容器旗标优先，未知/不可用退回 v5 回执窗口
local function painActive(now)
  if painCont and painSeen ~= nil then return painSeen end
  return now < painT
end



-- ═ CD 计时（2026-11-13 用户定案：GCD 完全不看）═══════════════════════
-- 不再用 GetSpellCooldown —— 它和 GCD/机密值搅在一起，是"还在判 GCD"的
-- 根源。CD 只由 CLEU SPELL_CAST_SUCCESS（命中确认）启动：sp.cdUntil =
-- now + sp.cd。提前按键被服务器施法容限排队，零风险。
local function cdLeftTxt(sp)
  local left = (sp.cdUntil or 0) - GetTime()
  if left <= 0 then return "无" end
  return string.format("%.1fs", left)
end

-- ═ 痛在位判定 v5（2026-11-13 现场采样后的定案）══════════════════════
-- build 70888（11月10日服务器更新）现场实证：本 build 上「在位」三路全灭
--   ① AuraSlot IsShown：容器/帧整体失效（本次采样 PixelBridge TGTDOT
--      恒 "--"，known==0；2026-11-11 的实证已随服务器更新过期）
--   ② CLEU spellId：战斗机密态 secret（PixelBridge 行397 注释自证）
--   ③ C_UnitAuras 直读：机密（/pbdiag tgtdot=3 实证）
-- 战斗中唯一可读通道 = UNIT_SPELLCAST_SUCCEEDED（spellID 明文，
-- stats.cast=45 佐证）。痛无真 CD → 施法回执记 16s 在位窗口
-- （痛实际持续 18s，16s 提前续挂不掉档）。
-- 换目标（PLAYER_TARGET_CHANGED，PixelBridge 同款实证事件）按目标恢复/
-- 记忆窗口（v5.1）：切回没掉档的目标不重补，新目标窗口为 0 立即补——
-- v2"切目标不补痛"（残留误判）与 v5"切回重补"（浪费一发）同时根治。
-- 代价（明确列出）：痛被驱散/抵抗时窗口虚挂最长 16s（回执不知道 miss）。

-- ═ 决策：缺什么补什么，都补了打心爆 ═══════════════════════════════════
--   痛   → 施法回执 16s 在位窗口（GetTime() < painT）
--   瘟疫/拥抱 → 回执自记 CD（cdUntil，UNIT_SPELLCAST_SUCCEEDED 启动）
--   心爆 → 本服无真 CD（cd=0）= 恒 ready，DoT 期间 filler
--   GCD  → 物理上不进决策：提前按键由服务器施法容限排队
local function decide(now)
  if not painActive(now) then
    return DOTS[1]
  end
  for _, sp in ipairs({ DOTS[2], DOTS[3], MB }) do
    if now >= sp.cdUntil then
      return sp
    end
  end
  return nil
end

-- ═ HUD（人看）════════════════════════════════════════════════════════
local hudFS = nil
local function updateHUD(inCombat)
  if not hudFS then return end
  hudFS:SetText(string.format(
    "PBR v12 %s|%s|痛=%s 瘟CD=%s 抱CD=%s 爆CD=%s|直=%s|施=%d/%d hist=%d",
    inCombat and "战斗" or "脱战", lastDecision,
    (GetTime() < painT) and "在" or "缺",
    cdLeftTxt(DOTS[2]), cdLeftTxt(DOTS[3]),
    cdLeftTxt(MB), lastDirect,
    stats.ok, stats.cast, histN))
  if lastErr ~= "" then
    hudFS:SetText(hudFS:GetText() .. " |cffff0000E:" .. lastErr .. "|r")
  end
end

-- 痛判定 v5.1：施法回执 16s 在位窗口（painT）+ 按目标记忆（painMem，
-- 切回不重补）；瘟疫/拥抱 CD 是玩家全局（cdUntil）。

-- ═ 主循环 ═════════════════════════════════════════════════════════════
local function tickFunc()
  if not ENABLED then return end
  local now = GetTime()

  painContPoll()              -- v7：刷新原生容器痛旗标（painSeen）
  _G.PBRPainSeen = painSeen   -- 外显通道：PixelBridge 第 28 格读它

  if now - lastBeat >= 4 then
    lastBeat = now
    histN = histN + 1
    hist[histN] = histN .. ":心跳:" .. lastDecision .. ":" .. now
  end

  local inCombat = Ask(function() return UnitAffectingCombat("player") end) == true
  local hasTarget = Ask(function() return UnitExists("target") end) == true
  local targetDead = Ask(function() return UnitIsDead("target") end) == true

  -- ═ 一键宏导出（2026-11-12 单键半自动）：PBRNEXT 宏读 _G.PBRNextSpellID ═
  -- 无有效目标/未启用 → 0，宏按下不动作；有活目标 → 下一步技能的 id[1]。
  -- 2026-11-13：CD 全走回执自记（cdUntil），GetSpellCooldown 已删出决策
  -- 链；每拍照常决策导出，提前按键由服务器施法容限排队。
  if not ENABLED or not inCombat or not hasTarget or targetDead then
    _G.PBRNextSpellID = 0
  end

  if not inCombat then
    stats.nocom = stats.nocom + 1
    lastDecision = "脱战"
  elseif not hasTarget then
    stats.notgt = stats.notgt + 1
    lastDecision = "无目标"
  elseif targetDead then
    stats.dead = stats.dead + 1
    lastDecision = "目标已死"
  else
    local sp = decide(now)
    _G.PBRNextSpellID = sp and sp.ids[1] or 0  -- 一键宏导出
    if sp then
      lastDecision = sp.label .. "→宏"
      histN = histN + 1
      hist[histN] = histN .. ":" .. sp.label .. ":决策:" .. now
    else
      lastDecision = "-"
    end
  end

  pcall(updateHUD, inCombat)
end

local function tickWrapped()
  local okT, errT = pcall(tickFunc)
  if not okT then
    tainted = true
    lastErr = tostring(errT):sub(1, 70)
    stats.err = stats.err + 1
  end
end

local castEvents = CreateFrame("Frame")
castEvents:RegisterEvent("UNIT_SPELLCAST_SUCCEEDED")
castEvents:SetScript("OnEvent", function(_, event, unit, _, spellID)
  if event ~= "UNIT_SPELLCAST_SUCCEEDED" then return end
  local ok, err = pcall(onSpellcastSucceeded, unit, _, spellID)
  if not ok then
    lastErr = tostring(err):sub(1, 70)
    stats.err = stats.err + 1
  end
end)

-- ═ CLEU 命中确认回执（纠错旁路）══════════════════════════════════════
-- UNIT_SPELLCAST_SUCCEEDED 在 miss 时也照发 → CD 可能早启动。
-- CLEU SPELL_MISSED/ABSORBED 时清零纠错。
-- ⚠ 战斗机密态 CLEU spellId 是 secret（PixelBridge 行397 实证注释：
-- 「位永远累积不起来」；旧会话 stats.ok=0/err=0 佐证）→ 本旁路在
-- 战斗中恒不匹配（无害），CD 主通道是 UNIT_SPELLCAST_SUCCEEDED
-- （战斗中实证可读，stats.cast=45 佐证）。脱战时 CLEU 可读，仍有效。
local function onCLEU()
  -- sourceGUID 可能是机密值（比较即抛），destGUID == 目标GUID pcall 比对。
  -- 参数位：2子事件 8destGUID 12spellId → pcall 后 3/9/13。
  local okE, _, sub, _, _, _, _, _, dg, _, _, _, spellId =
    pcall(CombatLogGetCurrentEventInfo)
  if not okE then return end
  if sub ~= "SPELL_CAST_SUCCESS" and sub ~= "SPELL_MISSED"
      and sub ~= "SPELL_ABSORBED" then
    return
  end
  local okT, tg = pcall(UnitGUID, "target")
  if not okT or tg == nil then return end
  local okC2, onTarget = pcall(function() return dg == tg end)
  if not okC2 or not onTarget then return end
  for _, sp in ipairs(DOTS) do
    for _, knownID in ipairs(sp.ids) do
      local okC, same = pcall(function() return spellId == knownID end)
      if okC and same then
        if sub == "SPELL_CAST_SUCCESS" then
          if sp.cd and sp.cd > 0 then sp.cdUntil = GetTime() + sp.cd end
          stats.ok = stats.ok + 1
        else
          sp.cdUntil = 0
          stats.miss = (stats.miss or 0) + 1
        end
        return
      end
    end
  end
end

local cleuEvents = CreateFrame("Frame")
cleuEvents:RegisterEvent("COMBAT_LOG_EVENT_UNFILTERED")
cleuEvents:SetScript("OnEvent", function()
  local ok, err = pcall(onCLEU)
  if not ok then
    lastErr = tostring(err):sub(1, 70)
    stats.err = stats.err + 1
  end
end)

-- 换目标 → 恢复该目标的痛窗口（v5.1 按目标记忆）：
--   记忆命中且未掉档 → 不重补；新目标/窗口已过 → 0（下一拍立即补）。
-- 键 = UnitName（GUID 实测战斗中机密）。名字也机密（读/比较/索引抛错）
-- → 保守清零退化为 v5 单槽。同名怪共用槽：最多 16s 晚补（非漏补）。
-- PLAYER_TARGET_CHANGED 是 PixelBridge 实证事件（tgtSeq++/tgtDot=0）。
local tgtEvents = CreateFrame("Frame")
tgtEvents:RegisterEvent("PLAYER_TARGET_CHANGED")
tgtEvents:SetScript("OnEvent", function()
  local ok, err = pcall(function()
    local n = UnitName("target")
    if n ~= nil then
      painT = painMem[n] or 0
    else
      painT = 0
    end
  end)
  if not ok then
    painT = 0
    lastErr = "tgtmem:secrecy"
    stats.err = stats.err + 1
  end
  -- v7：换目标 → 容器重绑 + 旗标作废（原生容器跟踪真实光环实例，
  -- 不认名字，同名怪各自独立判定）。容器没建出来就这里补建。
  painContInit()
  painContRebind()
end)
-- 补注册器：战斗中 /reload 时 RegisterEvent 会被 ADDON_ACTION_FORBIDDEN
-- 静默拦掉（监听死亡、加载照常）——登录后和每次脱战都校验补挂。
local ensureEventRegs  -- 前向声明（regenEvents 的 OnEvent 要先引用）
local regenEvents = CreateFrame("Frame")
pcall(function() regenEvents:RegisterEvent("PLAYER_REGEN_ENABLED") end)
regenEvents:SetScript("OnEvent", function()
  pcall(function() painMem = {} end)   -- 脱战清记忆，防膨胀
  if ensureEventRegs then ensureEventRegs() end
  painContInit()   -- 脱战后补建容器（若此前创建失败）
end)
function ensureEventRegs()
  pcall(function()
    for _, fe in ipairs({
      { tgtEvents,   "PLAYER_TARGET_CHANGED" },
      { cleuEvents,  "COMBAT_LOG_EVENT_UNFILTERED" },
      { regenEvents, "PLAYER_REGEN_ENABLED" },
    }) do
      if not fe[1]:IsEventRegistered(fe[2]) then
        fe[1]:RegisterEvent(fe[2])
      end
    end
  end)
end

-- ═ 自诊断 ═════════════════════════════════════════════════════════════
local function diagnostics()
  local okD, _ = pcall(function()
  print("=== PBRotate v10.4 自诊断 ===")
  print("  ENABLED = " .. tostring(ENABLED) .. "  tainted = " .. tostring(tainted))
  print("  宏体 = " .. MACRO_BODY)
  print("  痛在位(窗口) = " .. tostring(pcall(function() return GetTime() < painT end))
        .. "  探针帧 = " .. tostring(pcall(function() return painProbe ~= nil end))
        .. "  探针错误 = " .. tostring(painProbeErr)
        .. "  容器 = " .. tostring(pcall(function() return painCont ~= nil end))
        .. "  按钮 = " .. tostring(pcall(function() return painBtn ~= nil end))
        .. "  旗标 = " .. tostring(pcall(function() return tostring(painSeen) end))
        .. "  错误 = " .. tostring(pcall(function() return tostring(painContErr) end)))
  end)
  if not okD then print("  [diagnostics 抛错]") end
  -- v8.2：按钮显隐直接看探针帧（普通帧，可读），不碰 forbidden 按钮
  if pcall(function() return painProbe ~= nil end) then
    local okV, vis = pcall(function() return painProbe:IsVisible() end)
    local okS, shw = pcall(function() return painProbe:IsShown() end)
    local okA, alp = pcall(function() return painProbe:GetAlpha() end)
    local okL, lv = pcall(function() return painProbe:GetLeft() end)
    local okT, tp = pcall(function() return painProbe:GetTop() end)
    if okV then print("  探针 IsVisible = " .. tostring(vis)) end
    if okS then print("  探针 IsShown = " .. tostring(shw)) end
    if okA then print("  探针 Alpha = " .. tostring(alp)) end
    if okL and okT then print("  探针 left/top = " .. tostring(lv) .. "/" .. tostring(tp)) end
  end
  for _, sp in ipairs(DOTS) do
    print("  " .. sp.label .. " CD剩 = " .. cdLeftTxt(sp))
  end
  print("  心爆 CD剩 = " .. cdLeftTxt(MB))
  print("  PBRNextSpellID = " .. tostring(_G.PBRNextSpellID))
  print("  lastDecision = " .. lastDecision .. "  lastDirect = " .. lastDirect)
  -- 身份通道探针（战斗中选个怪按 /pbrf）：~= nil 撞机密会抛 → ok=false
  -- = 该通道被服务器加密，按目标记忆不可用（退化单槽）。
  print("  名字可读 = " .. tostring(pcall(function() return UnitName("target") ~= nil end)))
  print("  GUID可读 = " .. tostring(pcall(function() return UnitGUID("target") ~= nil end)))
  -- 逐法术光环保密级 + 按ID直查目标光环（正式服 Secret Values 官方通道）
  -- 保密级 0=NeverSecret 1=AlwaysSecret 2=ContextuallySecret：
  --   级别 0 且 目标身上=在/无 → 直接读 dot 成立（真正解法）
  --   级别 1/2 → 该法术光环被加密，GetUnitAuraBySpellID 静默返回空
  local SU = (C_Secrets and C_Secrets.GetSpellAuraSecrecy)
    or (C_SecretUtil and C_SecretUtil.GetSpellAuraSecrecy)
  if SU then
    local _, sw = pcall(C_Secrets.ShouldAurasBeSecret or function() return "?" end)
    print("  光环整体加密 = " .. tostring(sw))
    for _, id in ipairs(DOTS[1].ids) do
      local _, lv = pcall(SU, id)
      local okA, aura = pcall(C_UnitAuras.GetUnitAuraBySpellID, "target", id)
      local okT, t = pcall(type, aura)
      local present = (okA and okT) and (t == "table" and "在" or "无") or "?"
      print("  痛ID" .. id .. " 保密级=" .. tostring(lv)
            .. " 目标身上=" .. present .. (okA and "" or "(查询抛错)"))
    end
  else
    print("  C_Secrets.GetSpellAuraSecrecy 不可用")
  end
  local okN, ids = pcall(C_UnitAuras.GetUnitAuraInstanceIDs, "target", "HARMFUL")
  -- 记忆状态：条目数 + 当前目标是否命中（名字战斗中可读，应能命中）
  local mN = 0
  pcall(function() for _ in pairs(painMem) do mN = mN + 1 end end)
  local hit = "无目标"
  pcall(function()
    local n = UnitName("target")
    if n ~= nil then hit = tostring(painMem[n] ~= nil) end
  end)
  print("  痛记忆条数 = " .. mN .. "  当前目标命中 = " .. hit)
  local desc = "查询抛错"
  if okN and type(ids) == "table" then desc = tostring(#ids) end
  print("  目标debuff槽数 = " .. desc)
  print("  issecretvalue = " .. type(_G.issecretvalue))
  -- 目标框 debuff 按钮（暴雪自渲染路径，11/10 更新后是否存活未知）
  for i = 1, 8 do
    local b = _G["TargetFrameDebuff" .. i]
    if b then
      local okS, sh = pcall(function() return b:IsShown() end)
      local okT, tx = pcall(function()
        return (b.icon and b.icon:GetTexture()) or b:GetTexture()
      end)
      print("  TargetFrameDebuff" .. i .. " shown="
            .. (okS and tostring(sh) or "err")
            .. " tex=" .. (okT and tostring(tx) or "机密"))
    end
  end
  local cur, mx = 0, 0
  pcall(function() cur, mx = UnitHealth("target") or 0, UnitHealthMax("target") or 0 end)
  print("  当前目标血量 = " .. tostring(cur) .. "/" .. tostring(mx)
        .. "  lastErr = " .. tostring(lastErr))
  print("  施放 " .. stats.cast .. " 成功 " .. stats.ok
        .. " 被拦 " .. stats.blocked .. "  hist = " .. histN)
end

-- ═ 启动 ═══════════════════════════════════════════════════════════════
local boot = CreateFrame("Frame")
boot:RegisterEvent("PLAYER_LOGIN")
boot:SetScript("OnEvent", function()
  if type(PBRotateDB) == "table" and PBRotateDB.macro_mode ~= nil then
    MACRO_MODE = PBRotateDB.macro_mode and true or false
  end
  print("|cff00ff00[PBRotate v10.4]|r 已加载（缺什么补什么：痛→瘟疫→拥抱→心爆，"
        .. "单键分发；痛真值=原生AuraContainer v7）")
  local okM, why = ensureMacro()
  print("[PBRotate] PBRNEXT 宏 = " .. tostring(okM) .. ":" .. tostring(why))
  local hu = CreateFrame("Frame", "PBRotateHUDF", UIParent)
  hu:SetFrameStrata("FULLSCREEN_DIALOG")
  hu:SetWidth(1); hu:SetHeight(1)
  hu:SetPoint("TOP", UIParent, "TOP", 0, -85)
  hudFS = hu:CreateFontString(nil, "OVERLAY", "GameFontNormal")
  hudFS:SetPoint("TOP", hu, "TOP", 0, 0)
  hudFS:SetTextColor(0, 1, 0.4, 1)
  hudFS:SetText("PBR v10.4 ...")
  hu:Show()

  ensureEventRegs()   -- 战斗中 reload 被拦的监听在此补挂
  painContInit()      -- v7：登录即建原生痛容器（详见 painContInit 注释）

  if C_Timer.NewTicker then
    C_Timer.NewTicker(TICK, tickWrapped)
  else
    local uf = CreateFrame("Frame")
    local acc = 0
    uf:SetScript("OnUpdate", function(_, dt)
      acc = acc + dt
      if acc >= TICK then acc = 0 tickWrapped() end
    end)
  end
  started = true
end)

-- 落盘
local sv = CreateFrame("Frame")
sv:RegisterEvent("PLAYER_LOGOUT")
sv:SetScript("OnEvent", function()
  PBRotateDB = {
    _t = time(),
    stats = stats, hist = hist, hist_total = histN,
    last_decision = lastDecision, last_err = lastErr,
    enabled = ENABLED, macro_mode = MACRO_MODE,
    started = started, tainted = tainted, last_direct = lastDirect,
  }
end)

-- ═ painBtn 读通道摸底（/pbrpain）════════════════════════════
-- 背景：/pbrf 实证 painContPoll 里 pcall(painBtn.IsShown, painBtn)
-- 抛错（错误=poll:false/string，原文被丢弃）。本探针逐通道 pcall，
-- 抛错原文全保留，定位哪条读法活着（IsVisible/GetAlpha/位置…）。
SLASH_PBRPAIN1 = "/pbrpain"
SlashCmdList["PBRPAIN"] = function()
  print("=== painBtn 通道摸底 ===")
  if not painBtn then
    print("  按钮 = nil（容器=" .. tostring(painCont)
          .. " err=" .. tostring(painContErr) .. "）")
    return
  end
  local probes = {
    { "IsShown",       function() return painBtn:IsShown() end },
    { "IsVisible",     function() return painBtn:IsVisible() end },
    { "GetAlpha",      function() return painBtn:GetAlpha() end },
    { "GetLeft",       function() return painBtn:GetLeft() end },
    { "GetTop",        function() return painBtn:GetTop() end },
    { "GetWidth",      function() return painBtn:GetWidth() end },
    { "GetHeight",     function() return painBtn:GetHeight() end },
    { "GetRect",       function() return painBtn:GetRect() end },
    { "GetName",       function() return painBtn:GetName() end },
    { "GetObjectType", function() return painBtn:GetObjectType() end },
    { "IsProtected",   function() return painBtn:IsProtected() end },
    { "IsForbidden",   function() return painBtn:IsForbidden() end },
    { "GetParent",     function() return painBtn:GetParent() end },
    { "GetFrameLevel", function() return painBtn:GetFrameLevel() end },
  }
  for _, p in ipairs(probes) do
    local label, fn = p[1], p[2]
    local ok, v = pcall(fn)
    if ok then
      print("  " .. label .. " = " .. tostring(v))
    else
      print("  " .. label .. " 抛错: " .. tostring(v))
    end
  end
  -- 抛错调用栈（定性：安全环境拦 vs 机密值污染 vs 方法缺失）
  local okS, vS = pcall(function() return painBtn:IsShown() end)
  if not okS then
    print("  抛错原文: " .. tostring(vS))
    if debugstack then print("  栈: " .. tostring(debugstack(2, 4))) end
  end
  -- 容器自身可见性（按钮不可读时容器层也许可读）
  if painCont then
    local okC, cs = pcall(function() return painCont:IsShown() end)
    print("  容器 IsShown = " .. (okC and tostring(cs)
          or ("抛错: " .. tostring(cs))))
  end
end

SLASH_PBRFINAL1 = "/pbrf"
SlashCmdList["PBRFINAL"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "off" then
    ENABLED = false
    print("[PBRotate] 已停止")
  elseif msg == "on" then
    ENABLED = true tainted = false
    print("[PBRotate] 已开启")
  elseif msg == "mode macro" then
    MACRO_MODE = true
    print("[PBRotate] 宏模式：插件只导出 PBRNextSpellID，按宏键施法（/pbrf mode auto 还原）")
  elseif msg == "mode auto" then
    MACRO_MODE = false
    print("[PBRotate] 直施模式：插件自动施法（一键宏钩子仍在，可并行按键）")
  elseif msg == "data" then
    PBFinalDB2 = { _t = time(), stats = stats, hist = hist,
                   decision = lastDecision, tainted = tainted }
    print("[PBRotate] 数据已写入 PBFinalDB2")
  else
    local okDg, errDg = pcall(diagnostics)
    if not okDg then print("[PBRotate] 诊断抛错: " .. tostring(errDg)) end
  end
end

  print("|cff00ff00[PBRotate v10.4]|r 脚本已载入，等 PLAYER_LOGIN。")
