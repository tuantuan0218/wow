-- PBRotate v10.1 — 集成 ForeverHub Ask 模式 + RXP Ticker 模式
--
-- 本轮从第三方活代码挖出的最终形态：
--   1) ForeverHub 官方 Ask() 封装：pcall + issecretvalue 双重防护，
--      "错误或机密"统一视为"未知"（与实例语义一致）
--   2) RXP 主循环用 C_Timer.NewTicker（安全上下文，优于 OnUpdate）
--   3) hooksecurefunc("CastSpellByName") 可合法监听施法（自校验闭环）
--
-- 决策链：
--   ① GetNextCastSpell → spellID → GetSpellName → 写宏
--   ② DoT 冷却直读（Ask 封装，未污染路径）
--   ③ 填充
-- 执行：EditMacro（非受保护）+ 外部按键

local MACRO_NAME = "PBRNEXT"
local TICK = 0.25

local ENABLED = true
local macroSlot, macroBody = nil, ""
local lastDecision, lastErr = "-", ""
local hist, histN = {}, 0
local stats = { cast = 0, secret = 0, err = 0, nocom = 0, notgt = 0,
                dead = 0, assist = 0, dot = 0, fill = 0 }
local gcdUntil = 0
local tainted = false

-- ══ Ask 模式（ForeverHub 官方封装）════════════════════════════════════
local function isSecret(value)
  if _G.issecretvalue then
    local ok, r = pcall(_G.issecretvalue, value)
    if ok then return r == true end
  end
  return false
end

-- "错误或机密"统一返回 nil（未知）
local function Ask(func, ...)
  if not func then return nil end
  local ok, value = pcall(func, ...)
  if ok and not isSecret(value) then
    return value
  end
  return nil
end

-- ══ 冷却读取（Ask 封装）═══════════════════════════════════════════════
-- 返回 "ready" | "cooling" | "unknown"
local function cooldownState(ids)
  local info = Ask(function()
    return type(C_Spell) == "table"
      and C_Spell.GetSpellCooldown(ids[1])
  end)
  if type(info) ~= "table" then return "unknown" end
  local act = Ask(function() return info.isActive end)
  if act == false then return "ready" end
  if act == true then return "cooling" end
  return "unknown"
end

-- ══ 宏 ═══════════════════════════════════════════════════════════════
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

-- ══ DoT 表 ═══════════════════════════════════════════════════════════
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

-- ══ 施法自校验（hooksecurefunc 合法监听）══════════════════════════════
local lastCastByPlayer, lastCastTime = nil, 0
if hooksecurefunc then
  pcall(hooksecurefunc, "CastSpellByName", function(name)
    lastCastByPlayer = name
    lastCastTime = GetTime()
  end)
  pcall(hooksecurefunc, "CastSpellByID", function(sid)
    lastCastByPlayer = tostring(sid)
    lastCastTime = GetTime()
  end)
end

-- ══ 决策 ═════════════════════════════════════════════════════════════
local function decide(now)
  -- ① 官方辅助战斗
  local sid = Ask(function()
    return type(C_AssistedCombat) == "table"
      and C_AssistedCombat.GetNextCastSpell(false)
  end)
  if type(sid) == "number" and sid > 0 then
    local nm = Ask(function()
      return type(C_Spell) == "table" and C_Spell.GetSpellName(sid)
    end)
    if nm then
      stats.assist = stats.assist + 1
      return "/cast [combat,harm,nodead] " .. nm, "assist:" .. nm
    end
  end

  -- ② DoT 冷却（Ask 封装）
  for _, sp in ipairs(DOTS) do
    local st = cooldownState(sp.ids)
    if st == "ready" then
      if sp.hasCD or now >= sp.next then
        stats.dot = stats.dot + 1
        return "/cast [combat,harm,nodead] " .. sp.name, "补" .. sp.label
      end
    elseif st == "cooling" and not sp.hasCD then
      sp.next = now + sp.dur      -- 痛在冷却？不该发生，但防御
    end
  end

  -- ③ 震爆
  if cooldownState(MB.ids) == "ready" then
    return "/cast [combat,harm,nodead] " .. MB.name, "震爆"
  end

  -- ④ 填充
  stats.fill = stats.fill + 1
  return "/cast [combat,harm,nodead] " .. FILL.name, "鞭笞"
end

-- ══ 主循环（C_Timer.NewTicker —— RXP 模式）═══════════════════════════
local started = false
local boot = CreateFrame("Frame")
boot:RegisterEvent("PLAYER_LOGIN")
boot:SetScript("OnEvent", function()
  ENABLED = true
  print("|cff00ff00[PBR10.1]|r 已加载（Ask 模式 + NewTicker）")
  C_Timer.After(2, function()
    pcall(writeMacro, "/cast [combat,harm,nodead] 心灵震爆")
    if C_Timer.NewTicker then
      C_Timer.NewTicker(TICK, function()
        if not ENABLED or tainted then return end
        local now = GetTime()
        if now < gcdUntil then return end
        if Ask(function() return UnitAffectingCombat("player") end) ~= true then
          stats.nocom = stats.nocom + 1
          return
        end
        if Ask(function() return UnitExists("target") end) ~= true then
          stats.notgt = stats.notgt + 1
          return
        end
        if Ask(function() return UnitIsDead("target") end) == true then
          stats.dead = stats.dead + 1
          return
        end
        local okRun, err = pcall(function()
          local body, why = decide(now)
          lastDecision = why
          local okw = writeMacro(body)
          histN = histN + 1
          if #hist >= 40 then table.remove(hist, 1) end
          hist[#hist + 1] = histN .. ":" .. why .. ":" .. tostring(okw)
          if okw then
            stats.cast = stats.cast + 1
            gcdUntil = now + GCD
          end
        end)
        if not okRun then
          stats.err = stats.err + 1
          lastErr = tostring(err):sub(1, 70)
          tainted = true
          print("|cffff0000[PBR10.1]|r 污染，停用: " .. lastErr)
        end
        pcall(function()
          PBFinalDB2 = { _t = time(), stats = stats,
                         decision = lastDecision, tainted = tainted,
                         macro = macroBody }
        end)
      end)
      started = true
    end
  end)
end)

SLASH_PBRV101_1 = "/pbr101"
SlashCmdList["PBRV101"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "off" then
    ENABLED = false
  elseif msg == "on" then
    ENABLED = true tainted = false
  end
  print("[PBR10.1] " .. (ENABLED and "ON" or "OFF")
    .. " | cast=" .. stats.cast .. " assist=" .. stats.assist
    .. " dot=" .. stats.dot .. " fill=" .. stats.fill
    .. " secret=" .. stats.secret .. " err=" .. stats.err)
  print("  决策=" .. tostring(lastDecision)
    .. " 污染=" .. tostring(tainted))
  print("  宏: " .. tostring(macroBody))
end
