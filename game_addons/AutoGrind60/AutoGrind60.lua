-- AutoGrind60 v0.1 — 战斗自动驾驶（零注入挂机，2026-12-26 S7 插件工程师）
--
-- 目标：无按键注入下自动索敌 + 惩击 + 自动拾取；左上角大字号 HUD 一行
--   （LV/XP%/HP%/MP%/坐标/targetHP）供外部 OCR 读数验收。
-- 命令：/agr on | /agr off | /agr status
--
-- 实测教训（承 PBRotate/PixelBridge 头注释，全部遵守）：
--   · 外部 API 一律 pcall（机密值/保护错误只吞不崩，本服 issecretvalue 沙箱）
--   · SendChatMessage 会被 taint 拦 → 状态输出只走 print（安全渲染路径）
--   · 战斗中 RegisterEvent 被锁 → 注册全 pcall + OnUpdate 补挂（PixelBridge 同款）
--   · busy 冻结 6s 上限兜底（漏 STOP 事件绝不永久冻死）
--   · 决策/施法不进 CLEU 关键路径；OnUpdate 定时器独立跑
-- 事件名实证（PBRotate 同服同客户端 v11-gcd）：UNIT_SPELLCAST_SENT/START/
--   STOP/FAILED/INTERRUPTED/SUCCEEDED/CHANNEL_START/CHANNEL_STOP、UI_ERROR_MESSAGE
-- 参数位实证：SENT=(unit,名,castGUID)；START/STOP=(unit,castGUID)；
--   SUCCEEDED=(unit,castGUID,spellID)；FAILED=(unit,castGUID,spellID,type)
_G.AGRVER = "AutoGrind60-v0.1"

local TICK = 0.3
local SPELL = "惩击"          -- Smite；1 级牧师唯一攻击技能
local BUSY_MAX_S = 6.0        -- PBRotate 同款兜底
local GCD_S = 1.5             -- SUCCEEDED 后的 GCD 冻结（API GCD 通道可能机密吞）
local ERR_COOL_S = 1.5        -- UI_ERROR 后的静默窗（防「还没准备好」刷屏）

local enabled = true
local acc = 0
local castTry, castSent, castFail = 0, 0, 0
local busyFrom, busyUntil = 0, 0
local lastSelfCastT = 0
local errCool = 0
local lastErr = "-"
local autoLootState = "?"
local mapSetOK = false
local tgtDeadSeen = false     -- HUD 显示：上一目标是否已死（脱战换目标判据）

-- ═ 工具 ═══════════════════════════════════════════════════════════════
local function pct(cur, max)
  if type(cur) ~= "number" or type(max) ~= "number" or max <= 0 then return "?" end
  return string.format("%d", math.floor((cur / max) * 100 + 0.5))
end

local function coordText()
  if not mapSetOK then
    local ok, _ = pcall(SetMapToCurrentZone)
    mapSetOK = ok
  end
  local ok, x, y = pcall(GetPlayerMapPosition, "player")
  if (not ok or type(x) ~= "number") then
    ok, x, y = pcall(GetPlayerMapPosition)   -- 老签名兜底（无参=当前地图玩家位）
  end
  if not ok or type(x) ~= "number" or type(y) ~= "number" then return "??" end
  return string.format("%.1f,%.1f", x * 100, y * 100)
end

local function targetHPText()
  local okE, ex = pcall(UnitExists, "target")
  if not okE or not ex then return "T-" end
  local okH, h = pcall(UnitHealth, "target")
  local okM, m = pcall(UnitHealthMax, "target")
  if not okH or not okM then return "T?" end
  return "T" .. pct(h, m)
end

-- ═ HUD（大字号，OCR 一行读数）═══════════════════════════════════════════
local hud = CreateFrame("Frame", "AutoGrind60HUD", UIParent)
hud:SetFrameStrata("HIGH")
hud:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 12, -14)
hud:SetWidth(560)
hud:SetHeight(58)
local hudBG = hud:CreateTexture(nil, "BACKGROUND")
hudBG:SetAllPoints(hud)
hudBG:SetColorTexture(0, 0, 0, 0.55)

local hudMain = hud:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
hudMain:SetPoint("TOPLEFT", hud, "TOPLEFT", 6, -6)
hudMain:SetTextColor(1, 0.9, 0.1, 1)
pcall(function() hudMain:SetFontSize(20) end)   -- 1.12 若无 SetFontSize 则用字体对象

local hudSub = hud:CreateFontString(nil, "OVERLAY", "GameFontNormal")
hudSub:SetPoint("TOPLEFT", hud, "TOPLEFT", 6, -30)
hudSub:SetTextColor(0.6, 1, 0.6, 1)

local function refreshHUD()
  local okL, lv = pcall(UnitLevel, "player")
  if not okL then lv = nil end
  local xpOK, xp, xpMax = pcall(UnitXP, "player")
  local xpTxt = "?"
  if xpOK and type(xp) == "number" then
    local okM, m = pcall(UnitXPMax, "player")
    if okM and type(m) == "number" and m > 0 then
      xpTxt = pct(xp, m) .. "%"
    else
      xpTxt = "0%"
    end
  end
  local hpOK, hp = pcall(UnitHealth, "player")
  local hpMaxOK, hpMax = pcall(UnitHealthMax, "player")
  local hpTxt = hpOK and hpMaxOK and pct(hp, hpMax) or "?"
  local mpOK, mp = pcall(UnitMana, "player")
  if not mpOK then
    mpOK, mp = pcall(UnitPower, "player")   -- 现代 Classic 拆分 API 兜底
  end
  local mpMaxOK, mpMax = pcall(UnitPowerMax, "player")
  if not mpMaxOK then mpMaxOK, mpMax = pcall(UnitManaMax, "player") end
  local mpTxt = mpOK and mpMaxOK and pct(mp, mpMax) or "?"

  hudMain:SetText(string.format("AG%s lv%s xp%s hp%s mp%s %s %s",
    enabled and "ON" or "OFF", tostring(lv or "?"), xpTxt, hpTxt, mpTxt,
    coordText(), targetHPText()))
  hudSub:SetText(string.format("casts %d/%d fail%d | %s | loot%s | tgtDead=%s",
    castSent, castTry, castFail, AGRVER, autoLootState,
    tostring(tgtDeadSeen)))
end

-- ═ 战斗逻辑 ═════════════════════════════════════════════════════════════
local function combatTick()
  -- 玩家死亡/鬼魂：停手（HUD 照常刷）；UnitIsDeadOrGhost 无则退化 UnitIsDead
  local aliveOK, alive = pcall(UnitIsDeadOrGhost, "player")
  if not aliveOK then
    aliveOK, alive = pcall(UnitIsDead, "player")
  end
  if aliveOK and alive then
    busyUntil = 0
    return
  end

  local okE, ex = pcall(UnitExists, "target")
  local tgtAlive = false
  if okE and ex then
    local okD, d = pcall(UnitIsDead, "target")
    tgtAlive = okD and not d
    tgtDeadSeen = okE and ex and not tgtAlive
  end
  if not (okE and ex) then tgtDeadSeen = false end

  if not (okE and ex) or not tgtAlive then
    -- 无目标 / 目标已死 → 自动索敌（下一只怪）
    pcall(TargetNearestEnemy)
    return
  end

  -- 有活目标 → 忙判定三重门：busy 窗 / 自施 GCD 窗 / UI 错误静默窗
  local now = GetTime()
  if now < busyUntil or now - lastSelfCastT < GCD_S or now < errCool then
    return
  end
  local okC, s, d = pcall(GetSpellCooldown, SPELL)
  if okC and type(s) == "number" and type(d) == "number" and s + d > now then
    return   -- GCD/冷却通道活着，直接信
  end
  castTry = castTry + 1
  local ok, err = pcall(CastSpellByName, SPELL)
  if not ok then
    castFail = castFail + 1
    lastErr = tostring(err):sub(0, 48)
  end
end

-- ═ 事件（注册全 pcall + OnUpdate 补挂；参数位实证见头注释）═══════════════
local evF = CreateFrame("Frame")
local evs = {
  "UNIT_SPELLCAST_START", "UNIT_SPELLCAST_STOP",
  "UNIT_SPELLCAST_FAILED", "UNIT_SPELLCAST_INTERRUPTED",
  "UNIT_SPELLCAST_SUCCEEDED",
  "UNIT_SPELLCAST_CHANNEL_START", "UNIT_SPELLCAST_CHANNEL_STOP",
  "UI_ERROR_MESSAGE",
}
local pendEv = {}
for _, e in ipairs(evs) do
  if not pcall(evF.RegisterEvent, evF, e) then
    pendEv[#pendEv + 1] = e
  end
end
evF:SetScript("OnEvent", function(_, event, unit, a, b)
  if event == "UNIT_SPELLCAST_START" or event == "UNIT_SPELLCAST_CHANNEL_START" then
    if unit == "player" then
      busyFrom, busyUntil = GetTime(), GetTime() + BUSY_MAX_S
    end
  elseif event == "UNIT_SPELLCAST_STOP"
      or event == "UNIT_SPELLCAST_CHANNEL_STOP"
      or event == "UNIT_SPELLCAST_FAILED"
      or event == "UNIT_SPELLCAST_INTERRUPTED" then
    if unit == "player" then
      busyUntil = 0
      if event == "UNIT_SPELLCAST_FAILED" or event == "UNIT_SPELLCAST_INTERRUPTED" then
        castFail = castFail + 1
      end
    end
  elseif event == "UNIT_SPELLCAST_SUCCEEDED" then
    if unit == "player" then
      castSent = castSent + 1
      lastSelfCastT = GetTime()
      busyUntil = 0
    end
  elseif event == "UI_ERROR_MESSAGE" then
    errCool = GetTime() + ERR_COOL_S   -- 参数位本服未验，只取时间戳防刷屏
  end
end)

-- ═ 主循环 ═══════════════════════════════════════════════════════════════
local f = CreateFrame("Frame")
f:SetScript("OnUpdate", function(_, dt)
  -- 补挂战斗中漏注册的事件（PixelBridge 同款）
  if #pendEv > 0 then
    for i = #pendEv, 1, -1 do
      if pcall(evF.RegisterEvent, evF, pendEv[i]) then
        table.remove(pendEv, i)
      end
    end
  end
  acc = acc + (dt or TICK)
  if acc < TICK then return end
  acc = 0
  if enabled then
    local ok, err = pcall(combatTick)
    if not ok then lastErr = "tick:" .. tostring(err):sub(0, 40) end
  end
  pcall(refreshHUD)
end)

-- ═ 自动拾取 ═════════════════════════════════════════════════════════════
local ok1 = pcall(SetCVar, "autoLootDefault", 1)
if ok1 then
  local okG, v = pcall(GetCVar, "autoLootDefault")
  autoLootState = (okG and tostring(v)) or "set"
else
  local ok2 = pcall(SetCVar, "autoLoot", 1)
  autoLootState = ok2 and "autoLoot=1" or "n/a"
end

-- ═ 命令 ═══════════════════════════════════════════════════════════════
SLASH_AGRIND601 = "/agr"
SlashCmdList["AGRIND60"] = function(msg)
  msg = (msg or ""):lower():gsub("%s+", "")
  if msg == "on" then
    enabled = true
    print("|cff00ff00[AutoGrind60]|r 已开启：自动索敌+惩击+HUD")
  elseif msg == "off" then
    enabled = false
    print("|cffff8000[AutoGrind60]|r 已关闭（HUD 仍刷新）")
  elseif msg == "status" then
    print(string.format("|cffffff00[AutoGrind60]|r %s | %s | on=%s",
      AGRVER, autoLootState, tostring(enabled)))
    print(string.format("  cast 成功=%d 尝试=%d 失败=%d | 忙窗=%.1fs 错误窗=%.1fs | lastErr=%s",
      castSent, castTry, castFail, math.max(0, busyUntil - GetTime()),
      math.max(0, errCool - GetTime()), lastErr))
    print(string.format("  目标: exists=%s 死=%s HP=%s | 坐标=%s | loot=%s | pendEv=%d",
      tostring(pcall(UnitExists, "target")), tostring(pcall(UnitIsDead, "target")),
      targetHPText(), coordText(), autoLootState, #pendEv))
  else
    print("|cffffff00[AutoGrind60]|r 用法：/agr on | off | status")
  end
end

print("|cff00ff00[AutoGrind60 " .. _G.AGRVER .. "]|r 已载入（0.3s tick 自动索敌+惩击；/agr status 看状态）")
