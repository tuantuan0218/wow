-- PBRotate v12 — 缺什么补什么，都补了打心爆（插件内闭环）
--
-- 用户规格（2026-11-12）：
--   缺痛   → 暗言术：痛
--   缺瘟疫 → 噬灵瘟疫
--   缺拥抱 → 吸血鬼拥抱
--   都在   → 心灵震爆
--
-- 架构：插件读 API（AuraSlot 在位判据 + 冷却明文判据）→ 决策 →
--       CastSpellByName 直施（v10.6 实证可行：直施=OK ×201、0 错误）。
--       无识图、无按键、无外部通道。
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
--   [PixelBridge] AuraSlot 是战斗中唯一可读的目标 DoT 在位判据
--   [行为矩阵]   冷却五字段明文：duration/startTime=number, isActive/isEnabled=boolean

local TICK = 0.25
local GCD  = 1.4

local ENABLED = true
local lastDecision, lastErr = "-", ""
local hist, histN = {}, 0
local stats = { cast = 0, dot = 0, mb = 0, ok = 0, blocked = 0,
                err = 0, nocom = 0, notgt = 0, dead = 0 }
local gcdUntil = 0
local lastBeat = 0
local tainted = false
local started = false
local slotOk = nil            -- AuraSlot 容器是否初始化成功
local lastDirect = "-"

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
local DOTS = {
  { label = "痛",       name = "暗言术：痛", ids = { 589, 594, 970, 992 },
    dur = 18.0, next = 0 },
  { label = "噬灵瘟疫", name = "噬灵瘟疫",   ids = { 2944, 19276, 19277 },
    dur = 30.0, next = 0 },
  { label = "吸血鬼拥抱", name = "吸血鬼拥抱", ids = { 15286, 15290 },
    dur = 30.0, next = 0 },
}
local MB = { label = "心爆", name = "心灵震爆", ids = { 8092, 8102, 8103 } }

-- ═ 冷却读取：返回 "ready" | "cooling" | "unknown" �════════════════════
local function cooldownState(ids)
  local info = Ask(function()
    if type(C_Spell) == "table" and type(C_Spell.GetSpellCooldown) == "function" then
      return C_Spell.GetSpellCooldown(ids[1])
    end
  end)
  if type(info) ~= "table" then
    if type(_G.GetSpellCooldown) == "function" then
      local ok, s, d = pcall(_G.GetSpellCooldown, ids[1])
      if ok and type(s) == "number" and type(d) == "number"
          and not isSecret(s) and not isSecret(d) then
        if d <= 0 or (s + d) <= GetTime() + 0.05 then return "ready" end
        return "cooling"
      end
    end
    return "unknown"
  end
  local act = Ask(function() return info.isActive end)
  if act == true then return "cooling" end
  if act == false then return "ready" end
  local st = Ask(function() return info.startTime end)
  local du = Ask(function() return info.duration end)
  if type(st) == "number" and type(du) == "number"
      and not isSecret(st) and not isSecret(du) then
    if du <= 0 then return "ready" end
    if (st + du) <= GetTime() * 1000 + 50 then return "ready" end
    return "cooling"
  end
  if type(_G.GetSpellCooldown) == "function" then
    local ok, s, d = pcall(_G.GetSpellCooldown, ids[1])
    if ok and type(s) == "number" and type(d) == "number"
        and not isSecret(s) and not isSecret(d) then
      if d <= 0 or (s + d) <= GetTime() + 0.05 then return "ready" end
      return "cooling"
    end
  end
  return "unknown"
end

-- ═ AuraSlot 目标 DoT 在位检测（PixelBridge 实证：战斗中唯一可读判据）══
-- 返回 true（在）/ false（不在）/ nil（读不出）
local slotContainer, slotFrames = nil, {}

local function slotsInit()
  if slotContainer ~= nil then return slotContainer end
  local ok, cont = pcall(CreateFrame, "AuraContainer", nil,
                         UIParent, "CustomAuraContainerTemplate")
  if not ok or cont == nil then return nil end
  pcall(function()
    cont:SetSize(1, 1)
    cont:SetPoint("TOPLEFT", UIParent, "TOPLEFT", -200, -200)  -- 屏幕外
    cont:SetAlpha(0)                                           -- 完全透明
    cont:SetUnit("target")
  end)
  for i, grp in ipairs(DOTS) do
    local okS, frame = pcall(cont.AddAuraSlot, cont, "dot" .. i,
                             "HARMFUL|PLAYER", {
      maxFrameCount = 1,
      sortMethod = Enum.AuraContainerSortMethod and
                   Enum.AuraContainerSortMethod.ExpirationOnly or nil,
      initializeFrame = function(button)
        pcall(function() button:SetSize(4, 4) end)
        local t = button:CreateTexture(nil, "OVERLAY")
        pcall(function() t:SetAllPoints(button) end)
        pcall(function() button:SetIcon(t) end)
      end,
    })
    if okS then slotFrames[grp.label] = frame end
    pcall(function()
      cont:SetAuraSlotCandidateFilters("dot" .. i,
        { includeSpellIDs = grp.ids })
    end)
  end
  slotContainer = cont
  return cont
end

local function dotShown(label)
  local fr = slotFrames[label]
  if fr == nil then return nil end
  local ok, shown = pcall(function() return fr:IsShown() end)
  if not ok then return nil end
  local okT, tv = pcall(type, shown)
  if not okT or tv ~= "boolean" then return nil end
  return shown
end

-- ═ 决策：缺什么补什么，都补了打心爆 �══════════════════════════════════
-- 返回 { label, name } 或 nil
local function decide(now)
  for _, sp in ipairs(DOTS) do
    local present = dotShown(sp.label)
    if present == nil then
      -- AuraSlot 读不出 → 本地计时兜底（施放后 dur 内视为在位）
      present = now < sp.next
    end
    if not present and cooldownState(sp.ids) ~= "cooling" then
      sp.next = now + sp.dur          -- 只影响兜底计时；slot 可读时以 slot 为准
      return sp
    end
  end
  if cooldownState(MB.ids) == "ready" then
    return MB
  end
  return nil
end

-- ═ HUD（人看）════════════════════════════════════════════════════════
local hudFS = nil
local function updateHUD(inCombat)
  if not hudFS then return end
  hudFS:SetText(string.format(
    "PBR v12 %s|%s|痛=%s 瘟=%s 抱=%s 爆CD=%s|直=%s|施=%d/%d hist=%d",
    inCombat and "战斗" or "脱战", lastDecision,
    tostring(dotShown("痛")), tostring(dotShown("噬灵瘟疫")),
    tostring(dotShown("吸血鬼拥抱")),
    cooldownState(MB.ids), lastDirect,
    stats.ok, stats.cast, histN))
  if lastErr ~= "" then
    hudFS:SetText(hudFS:GetText() .. " |cffff0000E:" .. lastErr .. "|r")
  end
end

-- ═ 主循环 ═════════════════════════════════════════════════════════════
local function tickFunc()
  if not ENABLED then return end
  local now = GetTime()

  if now - lastBeat >= 4 then
    lastBeat = now
    histN = histN + 1
    hist[histN] = histN .. ":心跳:" .. lastDecision .. ":" .. now
  end

  local inCombat = Ask(function() return UnitAffectingCombat("player") end) == true
  local hasTarget = Ask(function() return UnitExists("target") end) == true
  local targetDead = Ask(function() return UnitIsDead("target") end) == true

  if not inCombat then
    stats.nocom = stats.nocom + 1
    lastDecision = "脱战"
  elseif not hasTarget then
    stats.notgt = stats.notgt + 1
    lastDecision = "无目标"
  elseif targetDead then
    stats.dead = stats.dead + 1
    lastDecision = "目标已死"
  elseif now >= gcdUntil then
    local sp = decide(now)
    if sp then
      stats.cast = stats.cast + 1
      if sp == MB then stats.mb = stats.mb + 1 else stats.dot = stats.dot + 1 end
      lastDecision = sp.label
      gcdUntil = now + GCD
      -- 直施（v10.6 实证：私服允许非保护环境 CastSpellByName）
      local okC, errC = pcall(CastSpellByName, sp.name)
      if okC then
        stats.ok = stats.ok + 1
        lastDirect = "OK:" .. sp.label
      else
        stats.blocked = stats.blocked + 1
        lastDirect = "拦:" .. tostring(errC):sub(1, 30)
      end
      histN = histN + 1
      hist[histN] = histN .. ":" .. sp.label .. ":" .. lastDirect .. ":" .. now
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

-- ═ 自诊断 ═════════════════════════════════════════════════════════════
local function diagnostics()
  print("=== PBRotate v12 自诊断 ===")
  print("  ENABLED = " .. tostring(ENABLED) .. "  tainted = " .. tostring(tainted))
  print("  slotOk = " .. tostring(slotOk))
  for _, sp in ipairs(DOTS) do
    print("  " .. sp.label .. " 在位 = " .. tostring(dotShown(sp.label))
          .. "  CD = " .. cooldownState(sp.ids))
  end
  print("  心爆 CD = " .. cooldownState(MB.ids))
  print("  lastDecision = " .. lastDecision .. "  lastDirect = " .. lastDirect)
  print("  施放 " .. stats.cast .. " 成功 " .. stats.ok
        .. " 被拦 " .. stats.blocked .. "  hist = " .. histN)
end

-- ═ 启动 ═══════════════════════════════════════════════════════════════
local boot = CreateFrame("Frame")
boot:RegisterEvent("PLAYER_LOGIN")
boot:SetScript("OnEvent", function()
  print("|cff00ff00[PBRotate v12]|r 已加载（缺什么补什么：痛→瘟疫→拥抱→心爆，直施）")
  slotOk = slotsInit()
  print("[PBRotate] AuraSlot 容器 = " .. tostring(slotOk ~= nil))
  local hu = CreateFrame("Frame", "PBRotateHUDF", UIParent)
  hu:SetFrameStrata("FULLSCREEN_DIALOG")
  hu:SetWidth(1); hu:SetHeight(1)
  hu:SetPoint("TOP", UIParent, "TOP", 0, -85)
  hudFS = hu:CreateFontString(nil, "OVERLAY", "GameFontNormal")
  hudFS:SetPoint("TOP", hu, "TOP", 0, 0)
  hudFS:SetTextColor(0, 1, 0.4, 1)
  hudFS:SetText("PBR v12 ...")
  hu:Show()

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
    enabled = ENABLED, started = started, tainted = tainted,
    slot_ok = slotOk ~= nil, last_direct = lastDirect,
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
  elseif msg == "data" then
    PBFinalDB2 = { _t = time(), stats = stats, hist = hist,
                   decision = lastDecision, tainted = tainted }
    print("[PBRotate] 数据已写入 PBFinalDB2")
  else
    diagnostics()
  end
end

print("|cff00ff00[PBRotate v12]|r 脚本已载入，等 PLAYER_LOGIN。")
