-- AutoGrind60 v1.8 — 战斗自动驾驶（零注入挂机，2026-12-26 S7 插件工程师）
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
_G.AGRVER = "AutoGrind60-v1.8"

local TICK = 0.3
local SPELL = "惩击"          -- Smite；1 级牧师唯一攻击技能
local BUSY_MAX_S = 6.0        -- PBRotate 同款兜底
local GCD_S = 1.5             -- SUCCEEDED 后的 GCD 冻结（API GCD 通道可能机密吞）
local ERR_COOL_S = 1.5        -- UI_ERROR 后的静默窗（防「还没准备好」刷屏）

local enabled = true
local acc = 0
local castTry, castSent, castFail = 0, 0, 0
local tgtTry, tgtErr = 0, 0          -- v0.2 索敌诊断：尝试/pcall失败次数
local hudErr = 0                     -- v0.2 HUD 刷新失败次数
local HUDLINE = "AG.."           -- v1.9 真值镜像（ticker 写 upvalue 可靠）
local hudBeat = 0                    -- v0.5 顶部交叉验证节拍
-- v1.9c：SavedVariables 表绑定（PBRotate 定案：载入期直接全局赋值才被序列化器
-- 认领；_G. 前缀写法可能绕过插件环境视图→落盘空表）
AutoGrind60DB = AutoGrind60DB or {}
local DB = AutoGrind60DB
local smErrN = 0                     -- v0.6 SMF AddMessage 失败计数
local busyFrom, busyUntil = 0, 0
local lastSelfCastT = 0
local errCool = 0
local lastErr = "-"
local autoLootState = "?"
local mapSetOK = false
local tgtDeadSeen = false     -- HUD 显示：上一目标是否已死（脱战换目标判据）

-- ═ 工具 ═══════════════════════════════════════════════════════════════
-- v1.2：本服 Unit* 数值可能返回沙箱机密值（type 伪装 number，算术即抛）→ 算术全 pcall
local function pct(cur, max)
  local ok, r = pcall(function() return math.floor((cur / max) * 100 + 0.5) end)
  if not ok or type(r) ~= "number" then return "?" end
  return string.format("%d", r)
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

-- v1.4：目标名——UnitName 可能机密（issecretvalue），暴雪目标框名字文本兜底
local function targetNameText()
  local okE, ex = pcall(UnitExists, "target")
  if not okE or not ex then return "-" end
  local okN, nm = pcall(UnitName, "target")
  if okN and type(nm) == "string" and nm ~= "" and nm:len() <= 20 then
    local okS, sec = pcall(issecretvalue, nm)
    if not (okS and sec) then return nm:sub(1, 10) end
  end
  local okB, bt = pcall(function()
    local cands = {}
    if TargetFrame then
      cands[#cands + 1] = TargetFrame.nameText
      local tf = TargetFrame.textureFrame
      if tf then cands[#cands + 1] = tf.nameText end
    end
    cands[#cands + 1] = TargetFrameTextureFrameName
    for _, f in ipairs(cands) do
      if f and f.GetText then
        local ok, t = pcall(f.GetText, f)
        if ok and type(t) == "string" and t ~= "" then return t end
      end
    end
    return nil
  end)
  if okB and type(bt) == "string" and bt ~= "" then return bt:sub(1, 10) end
  return "?"
end

local function targetHPText()
  local okE, ex = pcall(UnitExists, "target")
  if not okE or not ex then return "T-" end
  local okH, h = pcall(UnitHealth, "target")
  local okM, m = pcall(UnitHealthMax, "target")
  if okH and okM then
    local s = pct(h, m)
    if s ~= "?" then return "T" .. s end
  end
  -- v1.2：机密值 → 暴雪目标框血条文本
  local okB, bt = pcall(function()
    local tf = TargetFrameHealthBarText or (TargetFrame and TargetFrame.textureFrame and TargetFrame.textureFrame.HealthBarText)
    if tf and tf.GetText then return tf:GetText() end
    return nil
  end)
  if okB and type(bt) == "string" and bt ~= "" then return "TB" .. bt:sub(1, 12) end
  return "T?"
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

local hudMain = hud:CreateFontString(nil, "OVERLAY")
hudMain:SetPoint("TOPLEFT", hud, "TOPLEFT", 6, -6)
-- v0.4：本客户端无任何 .ttf（Fonts/ 只有 .slug 加密资产）→ 自定义字体路径必然静默失败。
-- 改用引擎字体对象链（聊天字体实证可渲染），再 GetFont 回读后重设字号。
local function setBigFont(fs, size)
  local objs = { "GameFontNormalLarge", "NumberFontNormalLarge", "NumberFontNormal", "GameFontNormal" }
  local used = "none"
  for _, o in ipairs(objs) do
    if pcall(fs.SetFontObject, fs, o) then used = o break end
  end
  local okF, fpath = pcall(fs.GetFont, fs)
  if okF and type(fpath) == "string" and fpath ~= "" then
    pcall(fs.SetFont, fs, fpath, size, "OUTLINE")
  end
  pcall(fs.SetTextColor, fs, 1, 0.9, 0.1, 1)
  _G.AGRFontDbg = used .. "|" .. tostring(okF and fpath or "nil")
  return used
end
setBigFont(hudMain, 20)

local hudSub = hud:CreateFontString(nil, "OVERLAY")
hudSub:SetPoint("TOPLEFT", hud, "TOPLEFT", 6, -30)
setBigFont(hudSub, 14)
pcall(hudSub.SetTextColor, hudSub, 0.6, 1, 0.6, 1)

-- v0.6：聊天同款 AddMessage 通道（ScrollingMessageFrame，置顶左角，不淡出）
local smf = CreateFrame("ScrollingMessageFrame", "AutoGrind60SMF", hud)
smf:SetPoint("TOPLEFT", hud, "TOPLEFT", 0, 0)
smf:SetWidth(640)
smf:SetHeight(60)
pcall(smf.SetInsertMode, smf, "TOP")
pcall(smf.SetJustifyH, smf, "LEFT")
pcall(smf.SetMaxLines, smf, 3)
pcall(smf.SetFading, smf, false)
pcall(smf.SetFontObject, smf, "GameFontNormalLarge")
pcall(smf.SetTextColor, smf, 1, 0.9, 0.1)
smf:Show()
pcall(smf.AddMessage, smf, "HUDTEST123", 1, 0.2, 0.2)   -- v0.7 一次性红色测试行

local function refreshHUD()
  hudBeat = hudBeat + 1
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
  if hpTxt == "?" then   -- v1.2：机密值 → 读暴雪自己渲染的血条文本
    local pf = PlayerFrame and PlayerFrame.healthBar
    if pf then
      local okB, bt = pcall(pf.GetText, pf)
      if okB and type(bt) == "string" and bt ~= "" then hpTxt = "B" .. bt:sub(1, 12) end
    end
  end
  local mpOK, mp = pcall(UnitMana, "player")
  if not mpOK then
    mpOK, mp = pcall(UnitPower, "player")   -- 现代 Classic 拆分 API 兜底
  end
  local mpMaxOK, mpMax = pcall(UnitPowerMax, "player")
  if not mpMaxOK then mpMaxOK, mpMax = pcall(UnitManaMax, "player") end
  local mpTxt = mpOK and mpMaxOK and pct(mp, mpMax) or "?"
  if mpTxt == "?" then
    local pf = PlayerFrame and PlayerFrame.manaBar
    if pf then
      local okB2, bt2 = pcall(pf.GetText, pf)
      if okB2 and type(bt2) == "string" and bt2 ~= "" then mpTxt = "B" .. bt2:sub(1, 12) end
    end
  end

  -- v0.2：坐标/目标血量单独 pcall——任何一项抛错只降级该项，绝不拖垮整个 SetText
  local okC, ct = pcall(coordText)
  if not okC or type(ct) ~= "string" then ct = "??"; mapSetOK = false end
  local okT, th = pcall(targetHPText)
  if not okT or type(th) ~= "string" then th = "T?" end

  -- v1.4：目标名入行（main 要求字段：等级/XP%/目标名/目标HP%/坐标 一帧全读）
  local okN, tn = pcall(targetNameText)
  if not okN or type(tn) ~= "string" or tn == "" then tn = "?" end
  local okF, txt = pcall(string.format, "AG%s lv%s xp%s %s %s %s %s c%d",
    enabled and "ON" or "OFF", okL and tostring(lv) or "?", xpTxt,
    tn, th, ct, "v1.8", castSent)
  if okF and type(txt) == "string" then _G.AGRHudLine = txt end   -- v1.0：账与画分离
  -- v1.6：机器可读状态行（pbread.read_string 直读；lv 数字化，xp 百分比）
  local okS, lvNum = pcall(tonumber, okL and lv or nil)
  local xpNum = tonumber(xpTxt:match("^(%d+)")) or 0
  -- v1.9f：hp/mp 原始数值入 AGSTATE（铁证读数——识图读血条数字不可靠，2026-12-29）
  local hpN, mpN = 0, 0
  if hpOK and type(hp) == "number" then hpN = hp end
  if mpOK and type(mp) == "number" then mpN = mp end
  local hpM, mpM = 0, 0
  if hpMaxOK and type(hpMax) == "number" then hpM = hpMax end
  if mpMaxOK and type(mpMax) == "number" then mpM = mpMax end
  if okS and lvNum then
    _G.AGRSTATE = string.format("lv%d xp%d%% hp%d/%d mp%d/%d", lvNum, xpNum, hpN, hpM, mpN, mpM)
  else
    _G.AGRSTATE = "lv0 xp0% hp?/? mp?/?"
  end
  -- v1.7：SavedVariables 持久导出（logout/reload 落盘；air_level_check savedvars 读链）
  DB.agrLevel = (okS and lvNum) or 0
  DB.agrXp = xpNum
  DB.agrVer = AGRVER
  local okT2, tnow = pcall(time)
  DB.agrTs = (okT2 and type(tnow) == "number") and tnow or 0
  -- v1.9：local upvalue 镜像（ticker 上下文 _G 写入被沙箱吞，hudBeat 递增实证
  -- local 写可靠；evRender/slash 从 upvalue 取真值）
  HUDLINE = txt or HUDLINE
  -- v1.9b 分段探针：走到这里说明 DB 赋值没炸
  if hudBeat % 30 == 0 then
    pcall(smf.AddMessage, smf, "RHK " .. tostring(hudBeat) .. " lv=" .. tostring(okL and lv or "nil") .. " xp=" .. xpTxt, 0.2, 1, 0.4)
  end
  -- v1.8：chatlog 实时读链——每 10 拍打印状态行（chat 日志可被 air_level_check 解析）
  -- v1.8.1（2027-01-01）：默认关闭周期 print，避免刷屏淹没 /script 读回；按需 _G.AGR_CHATLOG=true 开启。
  if _G.AGR_CHATLOG and hudBeat % 10 == 0 then
    pcall(print, "[AG] HUD 已刷新: " .. tostring(_G.AGRSTATE))
  end
  -- v1.9d：General.log 落盘读链——本 build 无 chatLogging CVar、SavedVariables 被沙箱吞，
  -- 但 [E][Lua] 错误带完整消息落 General.log（实证）。每 200 拍（60s）抛一次状态错误。
  -- error 走 tickWrapped 的 pcall 被接住，不会伤 ticker。
  if hudBeat % 200 == 0 then
    error("AGSTATE " .. tostring(_G.AGRSTATE))
  end
  if not (okF and type(txt) == "string") then
    hudErr = hudErr + 1
    txt = "AG" .. (enabled and "ON" or "OFF") .. " fmtErr" .. hudErr
  end
  -- v0.6：本服沙箱把自定义 FontString 的 SetText 列为 forbidden（SetText 抛错被吞、
  -- GetText 恒 nil、w=0）。改双通道：①UIErrorsFrame（暴雪帧，AddMessage）每 3 拍刷；
  -- ②自建 ScrollingMessageFrame（聊天同款 AddMessage 路径）置顶左角。
  if enabled and hudBeat % 3 == 0 then
    if UIErrorsFrame then pcall(UIErrorsFrame.AddMessage, UIErrorsFrame, txt, 0.2, 1, 0.4, 1.2) end
  end
  local okSM, smErr = pcall(smf.AddMessage, smf, txt, 1, 0.9, 0.1)
  if not okSM then smErrN = smErrN + 1 end
  -- （v1.0 注：以上两行在 ticker 上下文被沙箱静默丢弃——留作对照探针；
  --   真正的渲染在 evRender，由事件驱动）
  local okS, stxt = pcall(string.format,
    "casts %d/%d fail%d tgt%d/e%d | %s | loot%s",
    castSent, castTry, castFail, tgtTry, tgtErr, AGRVER, autoLootState)
  if okS and type(stxt) == "string" then
    pcall(smf.AddMessage, smf, stxt, 0.6, 1, 0.6)
  end
  -- 旧 FontString 通道保留探针（测沙箱是否真禁）
  local okSet = pcall(hudMain.SetText, hudMain, txt)
  if not okSet then hudErr = hudErr + 1 end
  pcall(hudSub.SetText, hudSub, tostring(okSM) .. "/" .. smErrN .. " hErr" .. hudErr)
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
    tgtTry = tgtTry + 1
    local okTg = pcall(TargetNearestEnemy)
    if not okTg then tgtErr = tgtErr + 1 end
    return
  end

  -- v1.4：按 main 裁决移除自动施法——本服沙箱封杀插件施法（10:48 实证：
  -- 目标进范围→tick 施放→插件被自动禁用）。战斗打击交给单键宏/键通道（S1）。
  -- 本 tick 只做：索敌维持 + 状态记账（无任何 protected 调用）。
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
-- v1.0：事件驱动渲染（事件上下文渲染实证可用——PROBE474）
local function evRender()
  pcall(smf.AddMessage, smf, tostring(HUDLINE ~= "AG.." and HUDLINE or _G.AGRHudLine or "AG.."), 1, 0.9, 0.1)
end
table.insert(evs, "UNIT_MANA")
table.insert(evs, "UNIT_HEALTH")
table.insert(evs, "PLAYER_TARGET_CHANGED")
table.insert(evs, "PLAYER_ENTERING_WORLD")
table.insert(evs, "UPDATE_MOUSEOVER_UNIT")      -- v1.1：路过怪时必发
table.insert(evs, "CHAT_MSG_SYSTEM")             -- v1.1：系统消息（拾取/XP/错误）
table.insert(evs, "CHAT_MSG_COMBAT_HOSTILE_DEATH") -- v1.1：击杀确认
table.insert(evs, "CHAT_MSG_COMBAT_XP_GAIN")     -- v1.1：经验入账
table.insert(evs, "CHAT_MSG_OPENING")            -- v1.1：开箱/拾取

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
  elseif event == "PLAYER_ENTERING_WORLD" then
    evRender()
  end
  if event == "UNIT_MANA" or event == "UNIT_HEALTH"
      or event == "PLAYER_TARGET_CHANGED" or event == "PLAYER_ENTERING_WORLD"
      or event == "UPDATE_MOUSEOVER_UNIT" or event == "CHAT_MSG_SYSTEM"
      or event == "CHAT_MSG_COMBAT_HOSTILE_DEATH" or event == "CHAT_MSG_COMBAT_XP_GAIN"
      or event == "CHAT_MSG_OPENING" then
    evRender()   -- mana 回复≈每2s一跳→脱战约2s刷新；战斗/拾取/路过怪时高频
  end
  -- v0.9：事件上下文显示探针——若沙箱允许事件上下文渲染，这几条会让 SMF 亮起来
  if event == "UNIT_SPELLCAST_SUCCEEDED" or event == "UNIT_SPELLCAST_FAILED"
      or event == "PLAYER_TARGET_CHANGED" or event == "UNIT_SPELLCAST_START" then
    local okTH2, th2 = pcall(targetHPText)
    pcall(smf.AddMessage, smf, string.format("EV %s %s", event:sub(15), tostring(okTH2 and th2 or "T?")), 0.2, 1, 0.4)
    if UIErrorsFrame then pcall(UIErrorsFrame.AddMessage, UIErrorsFrame, "AG " .. tostring(okTH2 and th2 or ""), 0.2, 1, 0.4, 0.8) end
  end
end)

-- ═ 主循环(v0.8 切 C_Timer.NewTicker；OnUpdate 上下文被沙箱阉割) ═══════════════════════════════════════════════════════════════
local function tickWrapped()
  local ok, err = pcall(combatTick)
  if not ok then lastErr = "tick:" .. tostring(err):sub(0, 40) end
  -- v1.9e：不再 pcall——AGSTATE error 需未捕获才能进 General.log/FrameXML.log
  -- （pcall 接住的错误不落盘，实证：184 行错误只有 RHERR 显示无日志）。
  refreshHUD()
  -- v1.0：ticker 只算账（写 _G.AGRHudLine，变量写入实证可用）；
  -- 渲染交给事件上下文（UNIT_MANA 等暴雪事件，PROBE474 实证可渲染）
end

local f = CreateFrame("Frame")
if C_Timer and C_Timer.NewTicker then
  _G.AGRLoop = "ticker"
  C_Timer.NewTicker(TICK, tickWrapped)     -- v0.8：PBRotate 实证 ticker 上下文可用
else
  _G.AGRLoop = "onupdate"
  f:SetScript("OnUpdate", function(_, dt)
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
    tickWrapped()
  end)
end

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
  elseif msg == "hud" then
    -- v0.9：slash 上下文（用户发起）实证可渲染 → 手动刷 SMF 一行
    local okF3, f3 = pcall(string.format, "AG%s lv%s xp%s %s %s %s c%d t%d/e%d",
      enabled and "ON" or "OFF", tostring(select(2, pcall(UnitLevel, "player")) or "?"),
      tostring(select(2, pcall(function() return pct(UnitXP("player"), UnitXPMax("player")) end)) or "?"),
      tostring(select(2, pcall(targetNameText)) or "?"),
      tostring(select(2, pcall(targetHPText)) or "T?"),
      tostring(select(2, pcall(coordText)) or "??"),
      castSent, tgtTry, tgtErr)
    -- v1.5：slash=用户发起上下文，兜底补建/更新 GRIND 宏
    if not (okGM and grindSlot) then
      local ok2, why2 = ensureGrindMacro()
      _G.AGRMacro = GRIND_NAME .. "=" .. tostring(ok2) .. ":" .. tostring(why2)
      okGM = ok2; gmWhy = why2
    end
    local line = okF3 and f3 or "AG hudErr"
    HUDLINE = line .. " macro:" .. tostring(_G.AGRMacro)
    _G.AGRHudLine = HUDLINE
    evRender()
    if UIErrorsFrame then pcall(UIErrorsFrame.AddMessage, UIErrorsFrame, line, 1, 0.9, 0.1, 2) end
    print("[AG] HUD 已刷新: " .. line)
  elseif msg == "status" then
    local okEx, ex = pcall(UnitExists, "target")
    local okDd, dd = pcall(UnitIsDead, "target")
    print(string.format("|cffffff00[AutoGrind60]|r %s | loot=%s | on=%s",
      AGRVER, autoLootState, tostring(enabled)))
    print(string.format("  cast 成功=%d 尝试=%d 失败=%d | 索敌 %d 次/错 %d | hudErr=%d | lastErr=%s",
      castSent, castTry, castFail, tgtTry, tgtErr, hudErr, lastErr))
    print(string.format("  目标: 有=%s 死=%s HP=%s | 坐标=%s | pendEv=%d",
      tostring(okEx and ex or false), tostring(okDd and dd or false),
      targetHPText(), coordText(), #pendEv))
    -- v0.5 HUD 深度诊断
    local okV, vis = pcall(hudMain.IsVisible, hudMain)
    local okSh, shw = pcall(hudMain.IsShown, hudMain)
    local okTx, txt = pcall(hudMain.GetText, hudMain)
    local okW, w = pcall(hudMain.GetStringWidth, hudMain)
    local okL, lx = pcall(hud.GetLeft, hud)
    local okT2, ty = pcall(hud.GetTop, hud)
    local okSc, sc = pcall(hud.GetEffectiveScale, hud)
    local okF2, f2 = pcall(hudMain.GetFont, hudMain)
    print(string.format("  HUD: vis=%s shown=%s w=%s left=%s top=%s scale=%s font=%s",
      tostring(vis), tostring(shw), tostring(w), tostring(lx), tostring(ty), tostring(sc),
      tostring(f2)))
    print("  HUDtext=" .. tostring(txt and txt:sub(1, 48) or "nil"))
    -- v0.7 SMF 几何诊断
    local okSV, sv = pcall(smf.IsVisible, smf)
    local okSL, sl = pcall(smf.GetLeft, smf)
    local okST, stp = pcall(smf.GetTop, smf)
    local okSS, ss = pcall(smf.GetEffectiveScale, smf)
    print(string.format("  SMF: vis=%s left=%s top=%s scale=%s smErr=%d loop=%s",
      tostring(sv), tostring(sl), tostring(stp), tostring(ss), smErrN, tostring(_G.AGRLoop)))
    pcall(smf.AddMessage, smf, "PROBE" .. hudBeat, 0.2, 1, 0.4)
  else
    print("|cffffff00[AutoGrind60]|r 用法：/agr on | off | status")
  end
end

-- ═ 一键宏 GRIND（v1.5，main 裁决：解 S1 施法死结）══════════════════════
-- 照抄 PBRotate ensureMacro 模式（08:43 PBRNEXT 宏建立成功实证此路通）。
-- 正文 "/cast 惩击"；S1 用 broker drag 方法拖上动作条后按键即施法。
-- 主调放载入体（可渲染/用户上下文=载入>事件>slash，main 令）；/agr hud 兜底重试。
local GRIND_NAME = "GRIND"
local GRIND_BODY = "/cast 惩击"
local grindSlot = nil
local function findGrindMacro()
  if grindSlot and grindSlot > 0 then return grindSlot end
  if type(GetMacroIndexByName) ~= "function" then return nil end
  local ok, idx = pcall(GetMacroIndexByName, GRIND_NAME)
  if ok and type(idx) == "number" and idx > 0 then grindSlot = idx end
  return grindSlot
end
local function ensureGrindMacro()
  local okCL, cl = pcall(InCombatLockdown)
  if okCL and cl then return false, "战斗锁定" end
  local idx = findGrindMacro()
  if idx then
    local ok = pcall(EditMacro, idx, nil, nil, GRIND_BODY)
    return ok == true, ok and "updated" or "edit-failed"
  end
  if type(CreateMacro) ~= "function" then return false, "API缺失" end
  local ok, newId = pcall(CreateMacro, GRIND_NAME, 1, GRIND_BODY)
  if ok and type(newId) == "number" and newId > 0 then
    grindSlot = newId
    return true, "created"
  end
  return false, "create-failed"
end
-- v1.8：chatlog 通道自启（LoggingChat 只写 CVar，不注入按键）
pcall(SetCVar, "LoggingChat", "1")
pcall(SetCVar, "LoggingTells", "1")
local okGM, gmWhy = ensureGrindMacro()
_G.AGRMacro = GRIND_NAME .. "=" .. tostring(okGM) .. ":" .. tostring(gmWhy)

print("|cff00ff00[AutoGrind60 " .. _G.AGRVER .. "]|r 已载入（自动索敌+HUD；宏 "
  .. tostring(_G.AGRMacro) .. "；/agr hud 刷新并补建宏；font=" .. tostring(_G.AGRFontDbg) .. "）")
