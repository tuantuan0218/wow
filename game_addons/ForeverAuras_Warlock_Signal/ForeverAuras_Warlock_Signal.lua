local ADDON_NAME = ...

-- ============================================================================
-- ForeverAuras Warlock Signal (FAWS) v0.4.5  --  Forever build 16001
--   v0.4.5 [2026-12-27] Lua5.1 实装拒载级语法修复：OnEvent 事件体经 SafeRun 包裹后，
--     8 处 `...` 落在非 vararg 内层函数（Lua5.1 loadstring 硬错，客户端直接拒载整件）。
--     修复=事件变参在 handler 顶层绑定 a1/a2/a3，内层全部改位置读取，语义等价；
--     lupa Lua5.1 loadstring 全文编译通过（工具链实证）。
--   v0.4.4 [2026-12-24] PR#11 复审 36 条整改：
--     C3 夜幕 id==17941 直比独立于名字可读性（机密名+可读 id 也能亮）；
--     C1 补 OnDragStart/OnDragStop（/wsr unlock 后真可拖）；
--     C2 /wsr coords 输出 y 轴翻转为 AHK 顶左原点系；
--     C9 CHANNEL_START/UnitChannelInfo 只认折磨，任何其他引导不再误亮青块；
--     吸收 v0.4.1 增量②：全局 pcall 错误包裹 + 内存 errlog(≤20去重) + /wsr errlog；
--     登录界面 UnitClass nil 放行（否则 /wsr 永不注册）；pet 血量判定机密加固；
--     status 的 targets 计数改真实遍历；PLAYER_ENTERING_WORLD 落地为重同步。
--   v0.4.3 [2026-12-22] REMOVED 侧按敌对标记递减防名牌计数漂移（owner review #6）；
--   同步部署版 v0.4.2 全量修复：ScanNightfall id==17941 直比+zhCN 双名、mana/hp 机密除法 pcall 隔离、channel 事件记账（owner review #4）
--
-- Pure-read color-block signal strip for the AutoHotkey rotation engine.
-- Renders 11 solid color blocks at fixed screen positions. No spell casts,
-- no macro edits, no SavedVariables writes other than its own position DB.
--
-- Blocks (left to right):
--   1 TARGET   green=hostile living target / black=none
--   2 CURSE    green=Elements on target (>5s) / yellow=(<=5s) / black=missing
--   3 CORR     green=Corruption (>3s) / yellow=(<=3s) / black=missing
--   4 BANE     green=Bane of Agony (>3s) / yellow=(<=3s) / black=missing
--   5 SIPHON   green=Siphon Life (>3s) / yellow=(<=3s) / black=missing
--   6 NFALL    blue=Nightfall proc active / black=none
--   7 TORMENT  cyan=channeling Torment / black=idle
--   8 MANA     blue=mp<30% / cyan=mp<50% / black=ok
--   9 HP       red=hp<35% / orange=hp<45% / black=ok
--  10 MULTI    magenta=2+ hostile nameplates / black=single
--  11 PET      red=pet dead or hp<30% / black=ok
--
-- DoT tracking mirrors ForeverAuras_Warlock_Dots: out of combat a real aura
-- scan (C_UnitAuras) resyncs; in combat your own successful casts are booked
-- with known rank durations. Forever may secret-protect combat auras; every
-- aura read is pcall+issecretvalue guarded and degrades to last known state.
--
-- Commands: /wsr unlock | lock | test | coords | status | clear
-- ============================================================================

local _, PLAYER_CLASS = UnitClass("player")
-- 登录界面 UnitClass("player") 为 nil，必须放行初始化（否则 /wsr 永不注册）
if PLAYER_CLASS ~= nil and PLAYER_CLASS ~= "WARLOCK" then
    return
end

local FAWS = CreateFrame("Frame")

-- ---------------------------------------------------------------- knobs ----
local BLOCK_SIZE   = 40
local BLOCK_GAP    = 6
local UPDATE_RATE  = 0.10
local DOT_WARNING  = 3.0    -- corruption / bane / siphon
local CURSE_WARNING = 5.0   -- elements
local TARGET_TTL   = 15 * 60

local COLOR = {
    GREEN   = {0.00, 1.00, 0.00},
    YELLOW  = {1.00, 1.00, 0.00},
    BLACK   = {0.02, 0.02, 0.02},
    BLUE    = {0.15, 0.35, 1.00},
    CYAN    = {0.00, 0.90, 0.90},
    RED     = {1.00, 0.05, 0.05},
    ORANGE  = {1.00, 0.50, 0.00},
    MAGENTA = {1.00, 0.00, 1.00},
}

-- -------------------------------------------------------------- spells -----
local SPELLS = {
    CORRUPTION = {
        name = "Corruption",
        ranks = { [172]=18, [6222]=18, [6223]=18, [7648]=18, [11671]=18, [11672]=18 },
    },
    BANE_AGONY = {
        name = "Bane of Agony",
        ranks = { [980]=24, [1014]=24, [6217]=24, [11711]=24, [11712]=24, [11713]=24 },
    },
    SIPHON = {
        name = "Siphon Life",
        ranks = { [18265]=30, [18879]=30, [18880]=30, [18881]=30 },
    },
    ELEMENTS = {
        name = "Curse of the Elements",
        ranks = { [440892]=300, [1490]=300, [11721]=300, [11722]=300, [1311680]=300, [1311676]=300, [1311677]=300 },
        memory = 330,
    },
    TORMENT = {
        name = "Torment",
        ranks = { [1316697]=6 },
    },
    NIGHTFALL = {
        name = "Shadow Trance",
        ranks = { [17941]=10 },
    },
}

local SPELL_BY_ID = {}
for key, info in pairs(SPELLS) do
    for spellID, duration in pairs(info.ranks) do
        SPELL_BY_ID[spellID] = { key = key, duration = duration, info = info }
    end
end

local SLOT_ORDER = { "target","curse","corr","bane","siphon","nfall","torment","mana","hp","multi","pet" }

local state = {
    channelTorment = false,
    hostilePlates  = 0,
    hostileUnits   = {},       -- unit token -> was hostile at ADDED
    targets        = {},       -- key -> per-target dot book
    plateByUnit    = {},
    pendingKey     = nil,
    nightfall      = false,
    nfReadLimited  = false,
}

local function NewTargetState()
    return {
        touched   = GetTime(),
        curse     = { expiration = nil, armedUntil = nil },
        corr      = { expiration = nil },
        bane      = { expiration = nil },
        siphon    = { expiration = nil },
    }
end

local function IsSecret(v)
    return issecretvalue and issecretvalue(v)
end

-- ------------------------------------------------- error containment ----
-- 吸收 v0.4.1 增量②（owner 方向认可）：任何事件/刷新/命令体错误不再弹 Blizzard
-- 报错框，内部去重记录（≤20 条），/wsr errlog 一条命令取回。
local errlog = {}
local errSeen = {}
local function RecordError(where, err)
    err = tostring(err)
    if errSeen[err] then return end
    errSeen[err] = true
    errlog[#errlog + 1] = where .. ": " .. err
    if #errlog > 20 then
        table.remove(errlog, 1)
    end
    if DEFAULT_CHAT_FRAME then
        DEFAULT_CHAT_FRAME:AddMessage("|cffff5555FAWS error (" .. #errlog .. ", /wsr errlog):|r " .. where .. ": " .. err)
    end
end

local function SafeRun(where, fn)
    local ok, err = pcall(fn)
    if not ok then
        RecordError(where, err)
    end
end

local function GetUnitKey(unit, fallback)
    local guid = UnitGUID(unit)
    if not IsSecret(guid) and guid then
        return guid
    end
    if C_NamePlate and C_NamePlate.GetNamePlateForUnit then
        local ok, plate = pcall(C_NamePlate.GetNamePlateForUnit, unit)
        if ok and plate then
            return plate
        end
    end
    return fallback
end

local function HostileTarget()
    return UnitExists("target")
        and UnitCanAttack("player", "target")
        and not UnitIsDeadOrGhost("target")
end

local function StateFor(key, create)
    if not key then return nil end
    if IsSecret(key) then return nil end
    local s = state.targets[key]
    if not s and create then
        s = NewTargetState()
        state.targets[key] = s
    end
    if s then s.touched = GetTime() end
    return s
end

local function BookAura(state, aura)
    if not aura or IsSecret(aura.name) then return end
    local name = aura.name
    local expiration = aura.expirationTime
    if IsSecret(expiration) or type(expiration) ~= "number" then return end

    if name == SPELLS.CORRUPTION.name or name == "腐蚀术" then
        state.corr.expiration = expiration
    elseif name == SPELLS.BANE_AGONY.name or name == "痛苦灾祸" then
        state.bane.expiration = expiration
    elseif name == SPELLS.SIPHON.name or name == "生命虹吸" then
        state.siphon.expiration = expiration
    elseif name == SPELLS.ELEMENTS.name or name == "Curse of Elements" or name == "元素诅咒" then
        state.curse.expiration = expiration
        state.curse.armedUntil = expiration + 30
    end
end

local function BookCast(spellID, targetKey)
    if not targetKey or IsSecret(spellID) then return end
    local rec = SPELL_BY_ID[spellID]
    if not rec then return end

    local s = StateFor(targetKey, true)
    if not s then return end

    local expires = GetTime() + rec.duration
    if rec.key == "CORRUPTION" then
        s.corr.expiration = expires
    elseif rec.key == "BANE_AGONY" then
        s.bane.expiration = expires
    elseif rec.key == "SIPHON" then
        s.siphon.expiration = expires
    elseif rec.key == "ELEMENTS" then
        s.curse.expiration = expires
        s.curse.armedUntil = expires + 30
    end
end

local function ResyncAuras(unit, targetKey)
    if not targetKey then return end
    if InCombatLockdown and InCombatLockdown() then return end
    if not (C_UnitAuras and C_UnitAuras.GetUnitAuras) then return end

    local s = StateFor(targetKey, true)
    if not s then return end

    local ok, auras = pcall(C_UnitAuras.GetUnitAuras, unit, "HARMFUL|PLAYER")
    if not ok or not auras then return end

    s.curse.expiration = nil
    s.corr.expiration  = nil
    s.bane.expiration  = nil
    s.siphon.expiration = nil
    for _, aura in ipairs(auras) do
        BookAura(s, aura)
    end
end

local function ScanNightfall()
    state.nightfall = false
    if not (C_UnitAuras and C_UnitAuras.GetUnitAuras) then
        state.nfReadLimited = true
        return
    end
    local ok, auras = pcall(C_UnitAuras.GetUnitAuras, "player", "HELPFUL")
    if not ok or not auras then
        state.nfReadLimited = true
        return
    end
    state.nfReadLimited = false
    for _, aura in ipairs(auras) do
        -- C3 整改：id 快速通道独立于名字可读性——Forever 战斗中常把名字机密化，
        -- 而 spellId 通常可读；id 判定不得被 IsSecret(name) 关死。
        local id = aura.spellId
        local idHit = (not IsSecret(id) and id == 17941)
        local nameOk = not IsSecret(aura.name)
        if idHit or (nameOk and (aura.name == "暗影冥思"
            or aura.name == SPELLS.NIGHTFALL.name
            or aura.name == "Shadow Trance")) then
            state.nightfall = true
            return
        end
    end
end

-- ------------------------------------------------------------------- UI ----
local holder = CreateFrame("Frame", "FAWSSignalFrame", UIParent)
holder:SetSize((BLOCK_SIZE + BLOCK_GAP) * #SLOT_ORDER, BLOCK_SIZE)
holder:SetFrameStrata("HIGH")
holder:SetMovable(true)
holder:SetClampedToScreen(true)
holder:RegisterForDrag("LeftButton")
-- C1 整改：v0.4.3 只 RegisterForDrag 没挂 OnDragStart——/wsr unlock 后拖不动，校准管道前半段死路
holder:SetScript("OnDragStart", function() holder:StartMoving() end)
holder:SetScript("OnDragStop", function() holder:StopMovingOrSizing() end)

local moveBG = holder:CreateTexture(nil, "BACKGROUND")
moveBG:SetPoint("TOPLEFT", -4, 4)
moveBG:SetPoint("BOTTOMRIGHT", 4, -4)
moveBG:SetColorTexture(0, 0, 0, 0.5)
moveBG:Hide()

local moveLabel = holder:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
moveLabel:SetPoint("BOTTOM", holder, "TOP", 0, 6)
moveLabel:SetText("DRAG: FA WARLOCK SIGNAL")
moveLabel:SetTextColor(1, 0.82, 0)
moveLabel:Hide()

local blocks = {}
local blockKeys = {}

local function MakeBlocks()
    for i, key in ipairs(SLOT_ORDER) do
        local b = CreateFrame("Frame", nil, holder)
        b:SetSize(BLOCK_SIZE, BLOCK_SIZE)
        if i == 1 then
            b:SetPoint("LEFT", holder, "LEFT", 0, 0)
        else
            b:SetPoint("LEFT", blocks[SLOT_ORDER[i-1]], "RIGHT", BLOCK_GAP, 0)
        end
        b.tex = b:CreateTexture(nil, "OVERLAY")
        b.tex:SetAllPoints()
        b.tex:SetColorTexture(unpack(COLOR.BLACK))
        b.label = b:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
        b.label:SetPoint("BOTTOM", b, "TOP", 0, 1)
        b.label:SetText(key)
        b.label:SetTextColor(0.7, 0.7, 0.7)
        blocks[key] = b
        blockKeys[i] = key
    end
end
MakeBlocks()

local function Paint(key, colorName)
    local b = blocks[key]
    local c = COLOR[colorName] or COLOR.BLACK
    b.tex:SetColorTexture(unpack(c))
end

local function SlotColor(expiration, warnAt, armed)
    -- green = comfortably running, yellow = inside warning, black = missing
    local now = GetTime()
    if expiration and expiration > now then
        if (expiration - now) <= warnAt then
            return "YELLOW"
        end
        return "GREEN"
    end
    return "BLACK"
end

-- Only public, player-owned names. Never infer absence from a failed scan.
local dotNames = {
    ["元素诅咒"]="curse", ["Curse of the Elements"]="curse", ["Curse of Elements"]="curse",
    ["腐蚀术"]="corr", ["Corruption"]="corr", ["痛苦灾祸"]="bane",
    ["Bane of Agony"]="bane", ["生命虹吸"]="siphon", ["Siphon Life"]="siphon"
}
local function visibleDots()
    local seen = {}
    if not C_UnitAuras then return seen end
    local scan = C_UnitAuras.GetAuraDataByIndex
    local list = not scan and C_UnitAuras.GetUnitAuras and C_UnitAuras.GetUnitAuras("target", "HARMFUL|PLAYER")
    for i=1,40 do
        local a
        if scan then a=scan("target",i,"HARMFUL|PLAYER") elseif list then a=list[i] end
        if not a then break end
        if not IsSecret(a.name) and dotNames[a.name] then seen[dotNames[a.name]]=true end
    end
    return seen
end
local function UpdateBlocks()
    -- 1 target gate
    Paint("target", "BLACK")

    local key = nil
    if HostileTarget() then
        key = GetUnitKey("target", "__FAWS_T__")
    end
    local s = StateFor(key, false)

    local ok, seen = false, nil
    if key then ok, seen = pcall(visibleDots) end
    for i=2,5 do
        local slot = SLOT_ORDER[i]
        local exp = s and s[slot].expiration
        local color = SlotColor(exp, slot=="curse" and CURSE_WARNING or DOT_WARNING)
        -- Presence without a usable timer prevents reapplication; no duration invented.
        if color=="BLACK" and ok and seen[slot] then color="GREEN" end
        Paint(slot,color)
    end

    -- 6 nightfall
    ScanNightfall()
    Paint("nfall", state.nightfall and "BLUE" or "BLACK")

    -- 7 torment channel
    -- C9 整改：只认折磨本尊，任何其他引导（吸取生命等）不再误亮青块
    if UnitChannelInfo then
        local valid, name = pcall(UnitChannelInfo, "player")
        if valid and not IsSecret(name) then
            state.channelTorment = (name == "Torment" or name == "折磨")
        end
    end
    Paint("torment", state.channelTorment and "CYAN" or "BLACK")

    -- 8 mana
    -- [2026-12-21 修复] UnitPower 本服返回机密数值，直接除法触发受限运算
    -- （General.log 12/21 20:04 实证 605 次/分钟）。改为 pcall 隔离：
    -- 机密/缺失 → m=1 → BLACK 档（安全降级，不绕过保护）。
    local mp = UnitPowerMax("player", 0)
    local m = 1
    local okM, mv = pcall(function()
        local v = UnitPower("player", 0)
        if IsSecret(v) or IsSecret(mp) or type(v) ~= "number" or type(mp) ~= "number" or mp <= 0 then return nil end
        return v / mp
    end)
    if okM and type(mv) == "number" then m = mv end
    if m < 0.30 then
        Paint("mana", "BLUE")
    elseif m < 0.50 then
        Paint("mana", "CYAN")
    else
        Paint("mana", "BLACK")
    end

    -- 9 hp
    -- [2026-12-21 修复] 与 mana 同款机密算术（UnitHealth 除法），同款 pcall 隔离。
    local hp = UnitHealthMax("player")
    local h = 1
    local okH, hv = pcall(function()
        local v = UnitHealth("player")
        if IsSecret(v) or IsSecret(hp) or type(v) ~= "number" or type(hp) ~= "number" or hp <= 0 then return nil end
        return v / hp
    end)
    if okH and type(hv) == "number" then h = hv end
    if h < 0.35 then
        Paint("hp", "RED")
    elseif h < 0.45 then
        Paint("hp", "ORANGE")
    else
        Paint("hp", "BLACK")
    end

    -- 10 multi
    Paint("multi", state.hostilePlates >= 2 and "MAGENTA" or "BLACK")

    -- 11 pet
    local petBad = false
    if UnitExists("pet") then
        if UnitIsDead and UnitIsDead("pet") then
            petBad = true
        else
            local php = UnitHealthMax("pet")
            -- C4 加固：php/UnitHealth 任一为机密时安全降级为"不亮红"，不做受限算术
            local readable, low = pcall(function()
                if IsSecret(php) or type(php) ~= "number" or php <= 0 then return false end
                local v = UnitHealth("pet")
                if IsSecret(v) or type(v) ~= "number" then return false end
                return (v / php) < 0.30
            end)
            if readable and low then
                petBad = true
            end
        end
    end
    Paint("pet", petBad and "RED" or "BLACK")
    local editing = GetCurrentKeyBoardFocus and GetCurrentKeyBoardFocus()
    local menu = GameMenuFrame and GameMenuFrame:IsShown()
    Paint("target", (key and GetTime() >= (state.pauseUntil or 0) and not editing and not menu) and "GREEN" or "BLACK")
end

-- --------------------------------------------------------------- events ----
FAWS:RegisterEvent("ADDON_LOADED")
FAWS:RegisterEvent("PLAYER_ENTERING_WORLD")
FAWS:RegisterEvent("PLAYER_TARGET_CHANGED")
FAWS:RegisterEvent("PLAYER_REGEN_ENABLED")
FAWS:RegisterEvent("NAME_PLATE_UNIT_ADDED")
FAWS:RegisterEvent("NAME_PLATE_UNIT_REMOVED")
FAWS:RegisterUnitEvent("UNIT_SPELLCAST_START", "player")
FAWS:RegisterUnitEvent("UNIT_SPELLCAST_CHANNEL_START", "player")
FAWS:RegisterUnitEvent("UNIT_SPELLCAST_CHANNEL_STOP", "player")
FAWS:RegisterUnitEvent("UNIT_SPELLCAST_STOP", "player")
FAWS:RegisterUnitEvent("UNIT_SPELLCAST_FAILED", "player")
FAWS:RegisterUnitEvent("UNIT_SPELLCAST_INTERRUPTED", "player")
FAWS:RegisterUnitEvent("UNIT_SPELLCAST_SUCCEEDED", "player")
FAWS:RegisterUnitEvent("UNIT_SPELLCAST_SENT", "player")

local function NameMatchesUnit(name, unit)
    if IsSecret(name) or not name or not UnitExists(unit) then return false end
    local shortName = UnitName(unit)
    if not IsSecret(shortName) and shortName and name == shortName then return true end
    if GetUnitName then
        local full = GetUnitName(unit, true)
        if not IsSecret(full) and full and name == full then return true end
    end
    return false
end

FAWS:SetScript("OnEvent", function(self, event, ...)
    -- v0.4.5：事件变参在 vararg 的 handler 顶层绑定一次；SafeRun 内层闭包非 vararg，
    -- Lua5.1 里 `...` 不能穿透闭包（loadstring 硬错），内层一律读 a1/a2/a3。
    local a1, a2, a3 = ...
    SafeRun("evt:" .. event, function()
    if event == "ADDON_LOADED" then
        local name = a1
        if name ~= ADDON_NAME then return end
        ForeverAurasWarlockSignalDB = ForeverAurasWarlockSignalDB or {}
        local db = ForeverAurasWarlockSignalDB
        if db.enabled == nil then db.enabled = true end
        if db.locked == nil then db.locked = true end
        holder:ClearAllPoints()
        if db.position then
            holder:SetPoint(db.position.point or "TOP",
                UIParent, db.position.relativePoint or "TOP",
                db.position.x or 0, db.position.y or -120)
        else
            holder:SetPoint("TOP", UIParent, "TOP", 0, -120)
        end
        local unlocked = not db.locked
        holder:EnableMouse(unlocked)
        moveBG:SetShown(unlocked)
        moveLabel:SetShown(unlocked)
        DEFAULT_CHAT_FRAME:AddMessage("|cff55ffaaFAWS:|r loaded. /wsr test|coords|unlock|lock|status")
        return
    end

    if event == "PLAYER_ENTERING_WORLD" then
        -- C11 整改：注册了却无处理分支的死事件落地为加载屏后重同步
        ResyncAuras("target", GetUnitKey("target", "__FAWS_T__"))

    elseif event == "PLAYER_TARGET_CHANGED" then
        state.pauseUntil = GetTime() + 0.40
        Paint("target", "BLACK")
        state.targets["__FAWS_T__"] = nil
        ResyncAuras("target", GetUnitKey("target", "__FAWS_T__"))

    elseif event == "PLAYER_REGEN_ENABLED" then
        ResyncAuras("target", GetUnitKey("target", "__FAWS_T__"))
        local now = GetTime()
        for k, s in pairs(state.targets) do
            if now - (s.touched or now) > TARGET_TTL then
                state.targets[k] = nil
            end
        end

    elseif event == "NAME_PLATE_UNIT_ADDED" then
        local unit = a1
        if UnitExists(unit) and UnitCanAttack("player", unit)
            and not UnitIsDeadOrGhost(unit) then
            state.hostilePlates = state.hostilePlates + 1
            state.hostileUnits[unit] = true
        end
        if C_NamePlate and C_NamePlate.GetNamePlateForUnit then
            local ok, plate = pcall(C_NamePlate.GetNamePlateForUnit, unit)
            if ok and plate then
                state.plateByUnit[unit] = plate
            end
        end

    elseif event == "NAME_PLATE_UNIT_REMOVED" then
        local unit = a1
        if state.plateByUnit[unit] then
            local plate = state.plateByUnit[unit]
            state.plateByUnit[unit] = nil
            -- drop stale plate-keyed book after a short grace handled by TTL
            state.targets[plate] = nil
        end
        if state.hostileUnits[unit] then
            state.hostileUnits[unit] = nil
            if state.hostilePlates > 0 then
                state.hostilePlates = state.hostilePlates - 1
            end
        end

    elseif event == "UNIT_SPELLCAST_SENT" then
        local unit, sentTarget = a1, a2
        if unit == "player" and not IsSecret(sentTarget) and sentTarget then
            if NameMatchesUnit(sentTarget, "target") then
                state.pendingKey = GetUnitKey("target", "__FAWS_T__")
            else
                state.pendingKey = nil
            end
        end

    elseif event == "UNIT_SPELLCAST_CHANNEL_START" then
        local unit, _, spellID = a1, a2, a3
        -- C9 整改：只认折磨(1316697)，任何其他引导不再误亮青块
        if unit == "player" and not IsSecret(spellID) and spellID == 1316697 then
            state.channelTorment = true
        end
    elseif event == "UNIT_SPELLCAST_CHANNEL_STOP" then
        state.channelTorment = false
    elseif event == "UNIT_SPELLCAST_START" then
        local unit, castGUID, spellID = a1, a2, a3
        if unit == "player" then
            if not IsSecret(spellID) and spellID == 1316697 then
                state.channelTorment = true
            end
            if not state.pendingKey then
                state.pendingKey = GetUnitKey("target", "__FAWS_T__")
            end
        end

    elseif event == "UNIT_SPELLCAST_STOP"
        or event == "UNIT_SPELLCAST_FAILED"
        or event == "UNIT_SPELLCAST_INTERRUPTED" then
        local unit = a1
        if unit == "player" then
            state.channelTorment = false
            state.pendingKey = nil
        end

    elseif event == "UNIT_SPELLCAST_SUCCEEDED" then
        local unit, castGUID, spellID = a1, a2, a3
        if unit ~= "player" then return end
        local key = state.pendingKey or GetUnitKey("target", "__FAWS_T__")
        state.pendingKey = nil
        BookCast(spellID, key)
    end
    end)
end)

local elapsed = 0
local testMode = false
local testUntil = 0
FAWS:SetScript("OnUpdate", function(self, dt)
    if testMode then
        if GetTime() > testUntil then
            testMode = false
            SafeRun("update:post-test", UpdateBlocks)
        end
        return
    end
    elapsed = elapsed + dt
    if elapsed < UPDATE_RATE then return end
    elapsed = 0
    SafeRun("update", UpdateBlocks)
end)

-- -------------------------------------------------------------- commands ---
SLASH_FAWSSIGNAL1 = "/wsr"
SlashCmdList.FAWSSIGNAL = function(msg)
    SafeRun("cmd", function()
    local db = ForeverAurasWarlockSignalDB
    msg = (msg or ""):lower():match("^%s*(.-)%s*$")

    if msg == "unlock" then
        db.locked = false
        holder:EnableMouse(true)
        moveBG:Show(); moveLabel:Show()
        DEFAULT_CHAT_FRAME:AddMessage("|cff55ffaaFAWS:|r unlocked, drag then /wsr lock")

    elseif msg == "lock" then
        local point, _, rel, x, y = holder:GetPoint(1)
        db.position = { point=point, relativePoint=rel, x=x, y=y }
        db.locked = true
        holder:EnableMouse(false)
        moveBG:Hide(); moveLabel:Hide()
        DEFAULT_CHAT_FRAME:AddMessage("|cff55ffaaFAWS:|r locked")

    elseif msg == "test" then
        Paint("target","GREEN"); Paint("curse","YELLOW"); Paint("corr","BLACK")
        Paint("bane","GREEN"); Paint("siphon","YELLOW"); Paint("nfall","BLUE")
        Paint("torment","CYAN"); Paint("mana","BLUE"); Paint("hp","ORANGE")
        Paint("multi","MAGENTA"); Paint("pet","RED")
        testMode = true
        testUntil = GetTime() + 10
        -- C8 加固提示：test 会铺真色块，循环引擎若在跑会照块发真键
        DEFAULT_CHAT_FRAME:AddMessage("|cff55ffaaFAWS:|r test pattern shown for 10s（注意：循环引擎运行中会真发键，先停引擎再 test）")

    elseif msg == "coords" then
        -- C2 整改：Lua 屏幕坐标 y=0 在底，AHK PixelGetColor y=0 在顶——输出前翻转，
        -- 并注明窗口化模式仍可能有窗口偏移，需 AHK 侧 F10 取色复核。
        local scale = UIParent:GetEffectiveScale()
        local sh
        if GetPhysicalScreenSize then
            local _, h = GetPhysicalScreenSize()
            sh = h
        end
        if not sh then sh = (UIParent:GetTop() or 768) * scale end
        for i, key in ipairs(blockKeys) do
            local b = blocks[key]
            local cx, cy = b:GetCenter()
            DEFAULT_CHAT_FRAME:AddMessage(string.format(
                "|cff55ffaaFAWS:|r %d %s %.0f %.0f  (AHK top-left, y-flipped)", i, key, cx*scale, sh - cy*scale))
        end

    elseif msg == "status" then
        -- C11 整改：# 对字典恒为 0，改真实遍历计数
        local n = 0
        for _ in pairs(state.targets) do n = n + 1 end
        DEFAULT_CHAT_FRAME:AddMessage(string.format(
            "|cff55ffaaFAWS:|r enabled=%s nightfallRead=%s hostilePlates=%d targets=%d errors=%d",
            tostring(db.enabled), state.nfReadLimited and "LIMITED" or "ok",
            state.hostilePlates, n, #errlog))

    elseif msg == "errlog" then
        if #errlog == 0 then
            DEFAULT_CHAT_FRAME:AddMessage("|cff55ffaaFAWS:|r errlog empty (no captured errors)")
        else
            for i, e in ipairs(errlog) do
                DEFAULT_CHAT_FRAME:AddMessage("|cffff5555FAWS err" .. i .. ":|r " .. e)
            end
        end

    elseif msg == "clear" then
        state.targets = {}
        DEFAULT_CHAT_FRAME:AddMessage("|cff55ffaaFAWS:|r target book cleared")

    else
        DEFAULT_CHAT_FRAME:AddMessage("|cff55ffaaFAWS:|r /wsr test|coords|errlog|unlock|lock|status|clear")
    end
    end)
end
