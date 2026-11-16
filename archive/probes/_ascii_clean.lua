
--





--



--






--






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





local painCont = nil    -- AuraContainer 实例（nil = 不可用）
local painBtn = nil     -- initializeFrame 捕获的痛按钮
local painSeen = nil    -- true=在位 false=缺 nil=未知（未知→退回 v5 窗口）
local painContErr = "-" -- 最近一次容器初始化/读取错误（诊断用）
local painProbe = nil   -- v8 像素旗标帧（父=痛按钮，显隐跟随，见 painContInit）
local painProbeErr = "-" -- 探针帧建没建出来（诊断用）





local function onSpellcastSucceeded(unit, _, spellID)
  if unit ~= "player" then return end
  stats.castAll = (stats.castAll or 0) + 1
  if not spellID then return end
  for _, sp in ipairs(DOTS) do
    for _, knownID in ipairs(sp.ids) do

      local ok, same = pcall(function() return spellID == knownID end)
      if ok and same then
        stats.cast = stats.cast + 1
        stats.dot = stats.dot + 1
        if sp.cd and sp.cd > 0 then sp.cdUntil = GetTime() + sp.cd end
        if sp == DOTS[1] then
          painT = GetTime() + PAIN_WINDOW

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

MB = { label = "心爆", name = "心灵震爆", ids = { 8092, 8102, 8103, 8104,
  8105, 8106, 10945, 10946, 10947, 10948 }, cd = 0, cdUntil = 0 }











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

    cont:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 20, -230)
    cont:SetFrameStrata("LOW")
    cont:SetClipsChildren(false)
    cont:SetAuraProcessingPolicy(CustomAuraContainerAuraProcessingPolicy.None)
    local okAS, painSlotRet = cont:AddAuraSlot("PAIN", "HARMFUL", {
      candidateFilters = { includeSpellIDs = PAIN_IDSET },
      initializeFrame = function(button)
        painBtn = button
        pcall(function()
          button:EnableMouse(false)

          button:SetAllPoints(cont)
        end)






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
    local okP, vP = pcall(function() return cont:GetNumAuras and cont:GetNumAuras() end)
    painContErr = "slot:" .. tostring(painSlotRet) .. "/aura:" .. tostring(okP and vP or "n/a")
  end)
  if not okS then
    painContErr = "config"
    return false
  end
  painCont = cont
  painContErr = "-"
  return true
end



local function painContPoll()
  if not painCont then return end


  pcall(function()
    painCont:UpdateAllAuras()
  end)




  if not painBtn then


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


local function painActive(now)
  if painCont and painSeen ~= nil then return painSeen end
  return now < painT
end







local function cdLeftTxt(sp)
  local left = (sp.cdUntil or 0) - GetTime()
  if left <= 0 then return "无" end
  return string.format("%.1fs", left)
end




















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








local function onCLEU()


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


  painContInit()
  painContRebind()
end)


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


local function diagnostics()
  print("=== PBRotate v10.4 自诊断 ===")
  print("  ENABLED = " .. tostring(ENABLED) .. "  tainted = " .. tostring(tainted))
  print("  宏体 = " .. MACRO_BODY)
  print("  痛在位(窗口) = " .. tostring(GetTime() < painT)
        .. "  探针帧 = " .. tostring(painProbe)
        .. "  探针错误 = " .. tostring(painProbeErr)
        .. "  容器 = " .. tostring(painCont)
        .. "  按钮 = " .. tostring(painBtn)
        .. "  旗标 = " .. tostring(painSeen)
        .. "  错误 = " .. tostring(painContErr))

  if painProbe ~= nil then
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


  print("  名字可读 = " .. tostring(pcall(function() return UnitName("target") ~= nil end)))
  print("  GUID可读 = " .. tostring(pcall(function() return UnitGUID("target") ~= nil end)))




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

  local okS, vS = pcall(function() return painBtn:IsShown() end)
  if not okS then
    print("  抛错原文: " .. tostring(vS))
    if debugstack then print("  栈: " .. tostring(debugstack(2, 4))) end
  end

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
    diagnostics()
  end
end

  print("|cff00ff00[PBRotate v10.4]|r 脚本已载入，等 PLAYER_LOGIN。")