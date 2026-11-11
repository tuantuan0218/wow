-- PBRotate v10 — 按 RXPGuides 兼容层揭示的"未污染路径"重写
--
-- 本轮发现（addon_intel）：
--   RestedXP 在此私服正常运行，其兼容层证明：
--   1) 全局 issecretvalue(value) 存在 —— 官方机密检测函数
--   2) C_Spell.GetSpellCooldown 的 startTime/duration 可在**未污染**
--      执行路径下读取并做算术（RestedXP 直接 start+duration）
--   3) 秘密是"污染状态"的函数，不是"战斗状态"的函数
--      （SecretArguments="AllowedWhenUntainted" 422 处的真正含义）
--
-- v5 崩溃的真正根因（修正认知）：
--   OnUpdate 里先做了 C_Secrets.* 探测（pcall 吞掉 THROW），
--   这些失败的调用把执行路径标记为 tainted → 之后的数值运算全部抛错。
--   RestedXP 从不做会 THROW 的调用，所以从未被污染。
--
-- v10 策略：
--   1) 全程只用"不会 THROW"的调用（先 issecretvalue 检测再运算）
--   2) 冷却数值直读（不再退化为纯计时）—— 未污染下可用
--   3) 决策写宏（EditMacro，非受保护）+ 外部按键触发
--   4) 任何函数先检测再使用，绝不 pcall 吞 THROW（那会污染）

local MACRO_NAME = "PBRNEXT"
local TICK, GCD = 0.2, 1.4

local ENABLED = true
local acc, syncAcc, gcdUntil = 0, 0, 0
local macroSlot, macroBody = nil, ""
local lastDecision, lastWriteMsg = "-", "-"
local hist, histN = {}, 0
local stats = { cast = 0, nocom = 0, notgt = 0, secret = 0 }
local tainted = false

-- DoT 表
local DOTS = {
  { label = "痛",  name = "暗言术：痛", ids = { 589, 594, 970, 992 },
    dur = 18.0, hasCD = false, next = 0 },
  { label = "噬灵瘟疫", name = "噬灵瘟疫", ids = { 2944, 19276, 19277 },
    dur = 30.0, hasCD = true, next = 0 },
  { label = "吸血鬼拥抱", name = "吸血鬼拥抱", ids = { 15286, 15290 },
    dur = 30.0, hasCD = true, next = 0 },
}
local MB = { name = "心灵震爆", ids = { 8092, 8102, 8103 } }
local FILL = { name = "精神鞭笞", ids = { 15407 } }

-- ══ 污染安全工具（RestedXP 模式）═════════════════════════════════════
-- 全局机密检测（本客户端存在 _G.issecretvalue）
local function isSecret(value)
  if _G.issecretvalue then
    local ok, r = pcall(_G.issecretvalue, value)
    if ok then return r == true end
  end
  -- 回退：类型探测
  local okT, t = pcall(type, value)
  if not okT then return true end
  return false
end

-- 安全读数值：机密→nil；绝不 pcall 吞掉后续运算的错误
local function readNumber(v)
  if v == nil then return nil end
  if isSecret(v) then return nil end
  return tonumber(v)
end

local function readBoolVal(fn)
  local ok, v = pcall(fn)
  if not ok then return nil end
  local okT, t = pcall(type, v)
  if not okT or t ~= "boolean" then return nil end
  return v
end

-- ══ 冷却读取（未污染路径：先检后用）═══════════════════════════════════
-- 返回：isActive(bool), remaining(秒 or nil)
local function getCooldownState(ids)
  if type(C_Spell) ~= "table"
      or type(C_Spell.GetSpellCooldown) ~= "function" then
    return nil, nil
  end
  for _, sid in ipairs(ids) do
    local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
    if ok and type(info) == "table" then
      local act = readBoolVal(function() return info.isActive end)
      if act ~= nil then
        if act == false then
          return false, 0            -- 明确不在冷却
        end
        -- 在冷却：读数值（未污染下可读；污染下 issecretvalue 拦住）
        local st = readNumber(info.startTime)
        local du = readNumber(info.duration)
        if st and du and st > 0 and du > 0 then
          local left = st + du - GetTime()
          return true, (left > 0 and left or 0)
        end
        return true, nil             -- 在冷却但数值机密
      end
    end
  end
  return nil, nil                    -- 全部无法判定
end

-- ══ 宏 ═══════════════════════════════════════════════════════════════
local function findMacro()
  if macroSlot then return macroSlot end
  if type(GetMacroIndexByName) ~= "function" then return nil end
  local ok, idx = pcall(GetMacroIndexByName, MACRO_NAME)
  if ok and idx and idx > 0 then macroSlot = idx end
  return macroSlot
end

local function writeMacro(body)
  macroBody = body
  local id = findMacro()
  if id == nil then
    local ok, newId = pcall(CreateMacro, MACRO_NAME, 1, body)
    if ok and newId and newId > 0 then
      macroSlot = newId
      return true
    end
    return false
  end
  return pcall(EditMacro, id, nil, nil, body)
end

-- ══ 官方辅助战斗优先 ═════════════════════════════════════════════════
local function assistSpellID()
  if type(C_AssistedCombat) ~= "table"
      or type(C_AssistedCombat.GetNextCastSpell) ~= "function" then
    return nil
  end
  local ok, sid = pcall(C_AssistedCombat.GetNextCastSpell, false)
  if not ok then return nil end
  if isSecret(sid) then return nil end
  if type(sid) ~= "number" or sid <= 0 then return nil end
  return sid
end

local function spellNameByID(sid)
  if type(C_Spell) == "table"
      and type(C_Spell.GetSpellName) == "function" then
    local ok, nm = pcall(C_Spell.GetSpellName, sid)
    if ok and type(nm) == "string" then return nm end
  end
  return nil
end

-- ══ 主循环 ═══════════════════════════════════════════════════════════
local f = CreateFrame("Frame")
f:SetScript("OnUpdate", function(_, dt)
  if not ENABLED or tainted then return end
  acc = acc + dt
  syncAcc = syncAcc + dt
  if acc < TICK then return end
  acc = 0

  -- 整轮包 pcall，但注意：pcall 恢复后本帧不再继续运算（防污染扩散）
  local okRun, err = pcall(function()
    local now = GetTime()
    if readBoolVal(function()
        return UnitAffectingCombat("player") end) ~= true then
      stats.nocom = stats.nocom + 1
      return
    end
    if readBoolVal(function() return UnitExists("target") end) ~= true then
      stats.notgt = stats.notgt + 1
      return
    end
    if readBoolVal(function() return UnitIsDead("target") end) == true then
      return
    end
    if now < gcdUntil then return end

    -- ① 官方辅助战斗
    local sid = assistSpellID()
    if sid then
      local nm = spellNameByID(sid)
      if nm then
        local okw = writeMacro("/cast [combat,harm,nodead] " .. nm)
        stats.cast = stats.cast + 1
        histN = histN + 1
        if #hist >= 40 then table.remove(hist, 1) end
        hist[#hist + 1] = histN .. ":assist:" .. nm .. ":" .. tostring(okw)
        lastDecision = "assist:" .. nm
        gcdUntil = now + GCD
        return
      end
    end

    -- ② DoT 冷却直读（未污染路径）
    for _, sp in ipairs(DOTS) do
      local act, left = getCooldownState(sp.ids)
      if act == false and now >= sp.next then
        local okw = writeMacro("/cast [combat,harm,nodead] " .. sp.name)
        stats.cast = stats.cast + 1
        histN = histN + 1
        if #hist >= 40 then table.remove(hist, 1) end
        hist[#hist + 1] = histN .. ":" .. sp.label .. ":" .. tostring(okw)
        lastDecision = sp.label
        sp.next = now + sp.dur
        gcdUntil = now + GCD
        return
      elseif act == true and left == nil then
        stats.secret = stats.secret + 1
      end
    end

    -- ③ 震爆
    local mbAct, mbLeft = getCooldownState(MB.ids)
    if mbAct == false then
      local okw = writeMacro("/cast [combat,harm,nodead] " .. MB.name)
      stats.cast = stats.cast + 1
      lastDecision = MB.label
      gcdUntil = now + GCD
      return
    end

    -- ④ 填充
    local okw = writeMacro("/cast [combat,harm,nodead] " .. FILL.name)
    stats.cast = stats.cast + 1
    lastDecision = FILL.label
    gcdUntil = now + GCD
  end)

  if not okRun then
    -- 运行时异常 → 执行路径已可能被污染 → 本会话停用数值运算
    tainted = true
    lastErr = tostring(err):sub(1, 80)
    print("|cffff0000[PBR10]|r 执行路径被污染，已停用数值读取: "
      .. lastErr)
  end
end)

SLASH_PBR10_1 = "/pbr10"
SlashCmdList["PBR10"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "off" then
    ENABLED = false
    print("[PBR10] 已停止 | cast=" .. stats.cast .. " secret="
      .. stats.secret .. " 脱战=" .. stats.nocom .. " 无目标="
      .. stats.notgt .. " 污染=" .. tostring(tainted))
  elseif msg == "on" then
    ENABLED = true tainted = false
    print("[PBR10] 已开启（未污染路径 + issecretvalue 检测）")
  else
    print("[PBR10] 状态=" .. (ENABLED and "ON" or "OFF")
      .. " cast=" .. stats.cast .. " 决策=" .. tostring(lastDecision)
      .. " 污染=" .. tostring(tainted))
    print("  宏: " .. tostring(macroBody))
  end
  pcall(function()
    PBFinalDB2 = { _t = time(), enabled = ENABLED,
                   stats = stats, tainted = tainted,
                   macro = macroBody, decision = lastDecision }
  end)
end

local boot = CreateFrame("Frame")
boot:RegisterEvent("PLAYER_LOGIN")
boot:SetScript("OnEvent", function()
  ENABLED = true
  print("|cff00ff00[PBR10]|r v10 已加载（issecretvalue + 未污染路径）")
  pcall(writeMacro, "/cast [combat,harm,nodead] 心灵震爆")
end)
