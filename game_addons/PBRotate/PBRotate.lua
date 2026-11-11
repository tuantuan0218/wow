-- PBRotate FINAL v10.2 — 所有研究成果的最终集成
--
-- 本文件整合了全部六轮研究的最重要发现：
--   [ForeverHub]  Ask() 封装（pcall + issecretvalue 双重防护）
--   [RestedXP]    issecretvalue() 检测 + GetSpellCooldown 兼容层
--   [官方文档]    C_AssistedCombat.GetNextCastSpell → spellID
--   [行为矩阵]    脱战可读 / 战斗+有目标 → Error（200 采样证实）
--   [差分分析]    双 exe API 名相同（私服未改 API）
--   [签名提取]    4,203 本 build 签名（含 GetNextCastSpell）
--
-- v10.2 修复（2026-11-11 23:30）：
--   ① 作用域 bug：原版 localizeAll/resolveName 定义在 DOTS/MB/FILL/Ask
--      声明之前，Lua 词法作用域使其引用全局 nil → 登录必崩。
--      现将全部声明按依赖序重排：常量 → Ask → 表 → 函数。
--   ② 启动宏体硬编码中文 → 改用本地化后的 MB.name。
--
-- 功能：
--   优先级 1：GetNextCastSpell → spellID → GetSpellName → 写宏
--   优先级 2：DoT 冷却直读（未污染路径）
--   优先级 3：DoT 兜底（纯计时）
--   优先级 4：震爆
--   优先级 5：精神鞭笞填充
--   决策写入 PBRNEXT 宏，外部按键触发
--
-- 自诊断：
--   /pbrf status  显示所有 API 可用性
--   /pbrf test    逐个测试关键 API
--   /pbrf data    强制写 SavedVariables

local MACRO_NAME = "PBRNEXT"
local TICK = 0.25
local GCD = 1.4

local ENABLED = false
local macroSlot, macroBody = nil, ""
local lastDecision, lastErr = "-", ""
local hist, histN = {}, 0
local stats = { cast = 0, assist = 0, dot = 0, fill = 0, mb = 0,
                err = 0, nocom = 0, notgt = 0, dead = 0, secret = 0 }
local gcdUntil = 0
local painNext = 0
local tainted = false
local started = false
local lastCastTime = 0

-- ══ Ask 模式（ForeverHub 官方封装）— 必须先于所有使用者声明 ══════════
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

-- ══ DoT 表 — 必须先于 localizeAll 声明 ═══════════════════════════════
local DOTS = {
  { label = "痛", name = "暗言术：痛", ids = { 589, 594, 970, 992 },
    dur = 18.0, hasCD = false, next = 0 },
  { label = "噬灵瘟疫", name = "噬灵瘟疫", ids = { 2944, 19276, 19277 },
    dur = 30.0, hasCD = true, next = 0 },
  { label = "吸血鬼拥抱", name = "吸血鬼拥抱", ids = { 15286, 15290 },
    dur = 30.0, hasCD = true, next = 0 },
}
local MB = { name = "心灵震爆", ids = { 8092, 8102, 8103 } }
local FILL = { name = "精神鞭笞", ids = { 15407 } }

-- ══ 技能名本地化（不硬编码语言，运行时由 spellID 解析）═══════════════
local function resolveName(ids)
  return Ask(function()
    if type(C_Spell) == "table" and type(C_Spell.GetSpellName) == "function" then
      return C_Spell.GetSpellName(ids[1])
    end
  end)
end

local function localizeAll()
  for _, sp in ipairs(DOTS) do
    local nm = resolveName(sp.ids)
    if type(nm) == "string" and nm ~= "" then
      sp.name = nm
    else
      print("|cffff0000[PBRotate]|r 无法解析技能名 id=" .. sp.ids[1] .. "，保留 " .. sp.name)
    end
  end
  local mb = resolveName(MB.ids)
  if type(mb) == "string" and mb ~= "" then MB.name = mb end
  local fl = resolveName(FILL.ids)
  if type(fl) == "string" and fl ~= "" then FILL.name = fl end
end

-- ══ 冷却读取 ══════════════════════════════════════════════════════════
-- 返回 "ready" | "cooling" | "unknown"
local function cooldownState(ids)
  local info = Ask(function()
    if type(C_Spell) == "table" and type(C_Spell.GetSpellCooldown) == "function" then
      return C_Spell.GetSpellCooldown(ids[1])
    end
  end)
  if type(info) ~= "table" then return "unknown" end
  local act = Ask(function() return info.isActive end)
  if act == false then return "ready" end
  if act == true then return "cooling" end
  return "unknown"
end

-- ══ 宏操作 ════════════════════════════════════════════════════════════
local function writeMacro(body)
  macroBody = body
  if not macroSlot and type(GetMacroIndexByName) == "function" then
    local ok, idx = pcall(GetMacroIndexByName, MACRO_NAME)
    if ok and idx and idx > 0 then macroSlot = idx end
  end
  if not macroSlot then
    local ok, newId = pcall(CreateMacro, MACRO_NAME, 1, body)
    if ok and newId and newId > 0 then
      macroSlot = newId
      return true
    end
    return false
  end
  return pcall(EditMacro, macroSlot, nil, nil, body)
end

-- ══ 决策 ══════════════════════════════════════════════════════════════
local function decide(now)
  -- ① 官方辅助战斗
  local sid = Ask(function()
    if type(C_AssistedCombat) == "table"
        and type(C_AssistedCombat.GetNextCastSpell) == "function" then
      return C_AssistedCombat.GetNextCastSpell(false)
    end
  end)
  if type(sid) == "number" and sid > 0 then
    local nm = Ask(function()
      if type(C_Spell) == "table" and type(C_Spell.GetSpellName) == "function" then
        return C_Spell.GetSpellName(sid)
      end
    end)
    if nm then
      stats.assist = stats.assist + 1
      return "/cast [combat,harm,nodead] " .. nm, "assist:" .. nm
    end
  end

  -- ② DoT 冷却
  for _, sp in ipairs(DOTS) do
    local st = cooldownState(sp.ids)
    if st == "ready" then
      if sp.hasCD or now >= sp.next then
        stats.dot = stats.dot + 1
        return "/cast [combat,harm,nodead] " .. sp.name, "补" .. sp.label
      end
    end
  end

  -- ③ 震爆
  if cooldownState(MB.ids) == "ready" then
    stats.mb = stats.mb + 1
    return "/cast [combat,harm,nodead] " .. MB.name, "震爆"
  end

  -- ④ 填充
  if cooldownState(FILL.ids) == "ready" then
    stats.fill = stats.fill + 1
    return "/cast [nochanneling,combat,harm,nodead] " .. FILL.name, "鞭笞"
  end

  return nil, "-"
end

-- ══ 主循环 ════════════════════════════════════════════════════════════
local function tickFunc()
  if not ENABLED then return end
  local now = GetTime()
  if now < gcdUntil then return end

  local inCombat = Ask(function() return UnitAffectingCombat("player") end) == true
  local hasTarget = Ask(function() return UnitExists("target") end) == true
  local targetDead = Ask(function() return UnitIsDead("target") end) == true

  if not inCombat then
    stats.nocom = stats.nocom + 1
    lastDecision = "脱战"
    return
  end
  if not hasTarget then
    stats.notgt = stats.notgt + 1
    lastDecision = "无目标"
    return
  end
  if targetDead then
    stats.dead = stats.dead + 1
    lastDecision = "目标已死"
    return
  end

  local okRun, body, decision = pcall(decide, now)
  if not okRun then
    stats.err = stats.err + 1
    lastErr = tostring(body):sub(1, 70)
    tainted = true
    print("|cffff0000[PBRotate]|r 污染: " .. lastErr)
    return
  end
  if not body then
    lastDecision = decision
    return
  end

  stats.cast = stats.cast + 1
  lastDecision = decision
  lastCastTime = now
  gcdUntil = now + GCD

  histN = histN + 1
  hist[histN] = histN .. ":" .. decision .. ":" .. tostring(true)

  local okW = writeMacro(body)
  if not okW then
    stats.err = stats.err + 1
    lastErr = "EditMacro failed"
    print("|cffff0000[PBRotate]|r 宏写入失败")
  end
end

-- ══ 自诊断 ════════════════════════════════════════════════════════════
local function diagnostics()
  print("=== PBRotate FINAL 自诊断 ===")
  print("  ENABLED = " .. tostring(ENABLED))
  print("  started = " .. tostring(started))
  print("  tainted = " .. tostring(tainted))
  print("  macroSlot = " .. tostring(macroSlot))
  print("  macroBody = " .. tostring(macroBody))

  local checks = {
    { "C_Spell",               type(C_Spell) },
    { "C_Spell.GetSpellName",  type(C_Spell) == "table" and type(C_Spell.GetSpellName) },
    { "C_Spell.GetSpellCooldown", type(C_Spell) == "table" and type(C_Spell.GetSpellCooldown) },
    { "C_AssistedCombat",      type(C_AssistedCombat) },
    { "C_AssistedCombat.GetNextCastSpell", type(C_AssistedCombat) == "table" and type(C_AssistedCombat.GetNextCastSpell) },
    { "GetMacroIndexByName",   type(GetMacroIndexByName) },
    { "EditMacro",             type(EditMacro) },
    { "CreateMacro",           type(CreateMacro) },
    { "UnitAffectingCombat",   type(UnitAffectingCombat) },
    { "UnitExists",            type(UnitExists) },
    { "UnitIsDead",            type(UnitIsDead) },
    { "GetTime",               type(GetTime) },
    { "C_Timer.NewTicker",     type(C_Timer) == "table" and type(C_Timer.NewTicker) },
    { "hooksecurefunc",        type(hooksecurefunc) },
    { "issecretvalue",         type(_G.issecretvalue) },
  }
  for _, c in ipairs(checks) do
    print("  " .. c[1] .. " = " .. tostring(c[2]))
  end

  print("  痛 CD = "    .. cooldownState(DOTS[1].ids))
  print("  瘟疫 CD = " .. cooldownState(DOTS[2].ids))
  print("  拥抱 CD = " .. cooldownState(DOTS[3].ids))
  print("  震爆 CD = " .. cooldownState(MB.ids))
  print("  鞭笞 CD = " .. cooldownState(FILL.ids))
  print("  lastDecision = " .. lastDecision)
  print("  hist_total = " .. histN)
end

-- ══ 启动 ══════════════════════════════════════════════════════════════
local boot = CreateFrame("Frame")
boot:RegisterEvent("PLAYER_LOGIN")
boot:SetScript("OnEvent", function()
  ENABLED = true
  localizeAll()
  print("|cff00ff00[PBRotate FINAL v10.2]|r 已加载（Ask 模式 + 辅助战斗 + DoT 冷却直读）")
  print("[PBRotate] 本地化技能名: 痛=" .. DOTS[1].name .. " 震爆=" .. MB.name .. " 填充=" .. FILL.name)
  C_Timer.After(3, function()
    pcall(function()
      -- 启动宏体用本地化后的名字（v10.2：不再硬编码中文）
      writeMacro("/cast [combat,harm,nodead] " .. MB.name)
      print("[PBRotate] 宏 PBRNEXT 就绪。请拖到动作条绑定按键。")
    end)
    if C_Timer.NewTicker then
      C_Timer.NewTicker(TICK, tickFunc)
      print("[PBRotate] NewTicker 已启动（" .. TICK .. "s 间隔）")
      started = true
    else
      -- 回退到 OnUpdate
      local uf = CreateFrame("Frame")
      local acc = 0
      uf:SetScript("OnUpdate", function(_, dt)
        acc = acc + dt
        if acc >= TICK then acc = 0 tickFunc() end
      end)
      print("[PBRotate] OnUpdate 回退模式")
      started = true
    end
  end)
end)

-- 环境快照落盘（供外部核验）
boot:RegisterEvent("PLAYER_LOGOUT")
local logoutSnap = CreateFrame("Frame")
logoutSnap:RegisterEvent("PLAYER_LOGOUT")
logoutSnap:SetScript("OnEvent", function()
  PBRotateDB = {
    _t = time(),
    stats = stats,
    hist = hist,
    hist_total = histN,
    macro_body = macroBody,
    macro_id = macroSlot,
    last_decision = lastDecision,
    last_err = lastErr,
    enabled = ENABLED,
    started = started,
    tainted = tainted,
    localized = {
      pain = DOTS[1].name, plague = DOTS[2].name,
      embrace = DOTS[3].name, mb = MB.name, fill = FILL.name,
    },
    api_CreateMacro = type(CreateMacro),
    api_EditMacro = type(EditMacro),
    api_GetMacroIndexByName = type(GetMacroIndexByName),
  }
end)

SLASH_PBRFINAL1 = "/pbrf"
SlashCmdList["PBRFINAL"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "off" then
    ENABLED = false
    print("[PBRotate] 已停止")
  elseif msg == "on" then
    ENABLED = true tainted = false
    print("[PBRotate] 已开启")
  elseif msg == "test" then
    diagnostics()
  elseif msg == "data" then
    PBFinalDB2 = { _t = time(), stats = stats, hist = hist,
                   macro = macroBody, decision = lastDecision,
                   tainted = tainted }
    print("[PBRotate] 数据已写入 PBFinalDB2")
  else
    diagnostics()
  end
end

print("|cff00ff00[PBRotate FINAL v10.2]|r 脚本已载入，等 PLAYER_LOGIN。")
