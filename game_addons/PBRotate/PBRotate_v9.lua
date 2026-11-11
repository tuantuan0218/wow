-- PBRotate v9 — 官方辅助战斗驱动（A24 通过后的成品方案）
--
-- 架构（全部经四层研究验证的通道）：
--   ① C_AssistedCombat.GetNextCastSpell() → spellID
--      暴雪官方"下一步该按什么"查询（A24 验证其可用性后启用）
--   ② C_Spell.GetSpellName(spellID) → 名字（实测可读）
--   ③ EditMacro("/cast [combat,harm,nodead] 名字")（实测 39 次全 ok）
--   ④ 外部 Python 按 1.4s 单键触发宏（press_macro.py）
--
-- 兜底：GetNextCastSpell 不可用/返回 nil 时，回落到
--       DoT 缺失判定（isActive 布尔，v8 已验证）。

local MACRO_NAME = "PBRNEXT"
local TICK, GCD = 0.2, 1.4

local ENABLED = true
local acc, syncAcc, gcdUntil = 0, 0, 0
local macroSlot, macroBody, lastWriteOk = nil, "", nil
local lastDecision, lastErr = "-", ""
local hist, histN = {}, 0
local stats = { cast = 0, assist = 0, fallback = 0, nocom = 0, notgt = 0 }
local lastErrDetail = ""

-- DoT 兜底表（isActive 判定，全部实测可读）
local DOTS = {
  { label = "痛",  name = "暗言术：痛", ids = { 589, 594, 970, 992 },
    dur = 18.0, hasCD = false, next = 0 },
  { label = "噬灵瘟疫", name = "噬灵瘟疫", ids = { 2944, 19276, 19277 },
    dur = 30.0, hasCD = true, next = 0 },
  { label = "吸血鬼拥抱", name = "吸血鬼拥抱", ids = { 15286, 15290 },
    dur = 30.0, hasCD = true, next = 0 },
}
local MB = { name = "心灵震爆", ids = { 8092, 8102, 8103 }, next = 0 }
local FILL = { name = "精神鞭笞", ids = { 15407 } }

local function readBool(fn)
  local ok, v = pcall(fn)
  if not ok then return nil end
  local okT, t = pcall(type, v)
  if not okT or t ~= "boolean" then return nil end
  return v
end

local function onCooldown(ids)
  if type(C_Spell) ~= "table"
      or type(C_Spell.GetSpellCooldown) ~= "function" then
    return nil
  end
  local saw = false
  for _, sid in ipairs(ids) do
    local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
    if ok and type(info) == "table" then
      local act = readBool(function() return info.isActive end)
      if act ~= nil then
        saw = true
        if act == true then return true end
      end
    end
  end
  if saw then return false end
  return nil
end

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
    if type(CreateMacro) ~= "function" then return false, "无CreateMacro" end
    local ok, newId = pcall(CreateMacro, MACRO_NAME, 1, body)
    if not ok or not newId or newId == 0 then return false, "建立失败" end
    macroSlot = newId
    return true, "已建立#" .. newId
  end
  local ok = pcall(EditMacro, id, nil, nil, body)
  if ok then return true, "已写入#" .. id end
  return false, "写入失败"
end

-- 官方辅助战斗：spellID → 名字 → 宏
local function assistDecision()
  if type(C_AssistedCombat) ~= "table"
      or type(C_AssistedCombat.GetNextCastSpell) ~= "function" then
    return nil, "noapi"
  end
  local ok, sid = pcall(C_AssistedCombat.GetNextCastSpell, false)
  if not ok then return nil, "THROW" end
  local okT, t = pcall(type, sid)
  if not okT or t ~= "number" then return nil, "secret:" .. t end
  if sid <= 0 then return nil, "none" end
  -- spellID → 名字（实测可读）
  local nm
  if type(C_Spell) == "table"
      and type(C_Spell.GetSpellName) == "function" then
    local okN, n2 = pcall(C_Spell.GetSpellName, sid)
    if okN and type(n2) == "string" then nm = n2 end
  end
  if not nm then return nil, "noname:" .. sid end
  return "/cast [combat,harm,nodead] " .. nm, "assist:" .. sid .. ":" .. nm
end

-- DoT 兜底决策
local function fallbackDecision(now)
  for _, sp in ipairs(DOTS) do
    local missing
    if sp.hasCD then
      missing = (onCooldown(sp.ids) == false)
    else
      missing = (now >= sp.next)
    end
    if missing then
      return "/cast [combat,harm,nodead] " .. sp.name, sp.label
    end
  end
  if onCooldown(MB.ids) == false then
    return "/cast [combat,harm,nodead] " .. MB.name, MB.label
  end
  return "/cast [combat,harm,nodead] " .. FILL.name, FILL.label
end

local f = CreateFrame("Frame")
f:SetScript("OnUpdate", function(_, dt)
  if not ENABLED then return end
  acc = acc + dt
  syncAcc = syncAcc + dt
  if syncAcc >= 2.0 then
    syncAcc = 0
    pcall(function()
      PBFinalDB2 = { _t = time(), enabled = ENABLED,
                     last_decision = tostring(lastDecision),
                     stats = stats, last_err = lastErr }
    end)
  end
  if acc < TICK then return end
  acc = 0

  local okRun, err = pcall(function()
    local now = GetTime()
    if readBool(function()
        return UnitAffectingCombat("player") end) ~= true then
      stats.nocom = stats.nocom + 1
      return
    end
    if readBool(function() return UnitExists("target") end) ~= true then
      stats.notgt = stats.notgt + 1
      return
    end
    if readBool(function() return UnitIsDead("target") end) == true then
      return
    end
    if now < gcdUntil then return end

    -- 优先：官方辅助战斗
    local body, why = assistDecision()
    if body then
      stats.assist = stats.assist + 1
    else
      -- 兜底：DoT 判定
      body, why = fallbackDecision(now)
      stats.fallback = stats.fallback + 1
      for _, sp in ipairs(DOTS) do
        if sp.label == why then sp.next = now + sp.dur end
      end
    end
    lastDecision = why

    local okw = writeMacro(body)
    lastWriteOk = okw
    histN = histN + 1
    if #hist >= 40 then table.remove(hist, 1) end
    hist[#hist + 1] = histN .. ":" .. why .. ":" .. tostring(okw)
    if okw then
      stats.cast = stats.cast + 1
      gcdUntil = now + GCD
    else
      lastErr = "写宏失败"
      gcdUntil = now + 1.0
    end
  end)
  if not okRun then
    lastErrDetail = tostring(err):sub(1, 80)
    gcdUntil = GetTime() + 1.0
  end
end)

SLASH_PBR1 = "/pbr9"
SlashCmdList["PBR9"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "off" then
    ENABLED = false
    print("[PBR9] 已停止 | assist=" .. stats.assist
      .. " fallback=" .. stats.fallback .. " 写宏=" .. stats.cast)
  elseif msg == "on" then
    ENABLED = true
    print("[PBR9] 已开启（GetNextCastSpell 优先 + DoT 兜底）")
  else
    print("[PBR9] 状态=" .. (ENABLED and "ON" or "OFF")
      .. " assist=" .. stats.assist .. " fallback=" .. stats.fallback
      .. " 决策=" .. tostring(lastDecision))
    print("  宏: " .. tostring(macroBody))
    if lastErrDetail ~= "" then print("  错误: " .. lastErrDetail) end
  end
end

local boot = CreateFrame("Frame")
boot:RegisterEvent("PLAYER_LOGIN")
boot:SetScript("OnEvent", function()
  ENABLED = true
  print("|cff00ff00[PBR9]|r v9 已加载（官方辅助战斗驱动，自动开启）")
  pcall(function()
    writeMacro("/cast [combat,harm,nodead] 心灵震爆")
    print("[PBR9] 宏 PBRNEXT 就绪——拖到动作条绑定按键，"
      .. "配合 press_macro.py")
  end)
end)
