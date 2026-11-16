-- =========================================================================
-- DoTimer Forever (v0.9.1)
-- Author: Xunga (Myriana@EU-DALARAN)
-- Engine-compliant multi-target DoT tracker
-- =========================================================================

local _, ns = ...
local L = ns.L

-- Cached globals (hot paths: OnUpdate loop, health scan, events)
local GetTime, UnitGUID, UnitExists, UnitIsDead = GetTime, UnitGUID, UnitExists, UnitIsDead
local UnitHealth, UnitHealthMax = UnitHealth, UnitHealthMax
local pairs, ipairs, next, pcall = pairs, ipairs, next, pcall
local tremove, tsort = table.remove, table.sort
local msin, mabs, mmax, mmin, mfloor, mceil = math.sin, math.abs, math.max, math.min, math.floor, math.ceil
local wipe = wipe or table.wipe or function(t)
    for k in pairs(t) do t[k] = nil end
end

-- Class data (spells, durations, ticks, exclusivity rules) comes from the class
-- edition addons (DoTimerForever_Warlock, ...), which register themselves with
-- DoTimerForever_RegisterClass(). They load after the core, so the tables below
-- are filled in place at PLAYER_LOGIN by ActivateClass(). The engine is class-agnostic.
local TRACKED_SPELL_IDS       = {}
local DAMAGE_SPELL_BASE_IDS   = {}
local DRAIN_SPELL_IDS         = {}
local CURSE_BASE_IDS          = {}
local EXCLUSIVE_GROUPS        = {}
local SPECIFIC_RANK_DURATIONS = {}
local SPECIFIC_RANK_TICKS     = {}
local BASE_SPELL_DURATIONS    = {}
local SPELL_NUM_TICKS         = {}
local BASE_RANK_DAMAGE        = {}
local RAMP_TICK_WEIGHTS       = {}
local NAME_SOURCE_IDS         = {}
local RANK_BASE_IDS           = {}   -- rank spellID -> base ID (matched before the name)

-- Shared with the options tooltips (localized spell names)
ns.DRAIN_SPELL_IDS = DRAIN_SPELL_IDS
ns.CURSE_BASE_IDS = CURSE_BASE_IDS

-- RAMP_REMAINING[baseID][n] = share of the total damage still to come when
-- n ticks are left (the last n ticks carry the heaviest weights).
local RAMP_REMAINING = {}

local function GetBaseSpellName(baseID)
    if not (C_Spell and C_Spell.GetSpellInfo) then return nil end
    for _, id in ipairs(NAME_SOURCE_IDS[baseID] or { baseID }) do
        local info = C_Spell.GetSpellInfo(id)
        if info and info.name then return info.name end
    end
end
ns.GetBaseSpellName = GetBaseSpellName   -- also used by the options tooltips

local TrackedSpellNames = {}   -- normalized spell name -> base ID
local BaseSpellNames = {}      -- base ID -> client name of the base spell (key of the dots)

-- Forever spell names are not consistent between ranks: on frFR, Bane of Agony
-- rank 1 is "Plaie d'agonie" (U+0027) and ranks 2+ "Plaie d\226\128\153agonie" (U+2019),
-- checked in game 2026-11-08. Names are compared with every apostrophe made straight.
local function NormalizeName(name)
    if type(name) ~= "string" then return name end
    return (name:gsub("\226\128\153", "'"):gsub("\226\128\152", "'"):gsub("\202\188", "'"))
end

-- Base ID of a cast spell: its ID first (any listed rank), then its name
local function ResolveBaseID(spellID, spellName)
    if spellID then
        local base = RANK_BASE_IDS[spellID] or (TRACKED_SPELL_IDS[spellID] and spellID)
        if base then return base end
    end
    return spellName and TrackedSpellNames[NormalizeName(spellName)]
end
local activeTargets = {}

local function Fill(dst, src)
    wipe(dst)
    if src then
        for k, v in pairs(src) do dst[k] = v end
    end
end

-- Loads a class definition into the engine tables (called once, at PLAYER_LOGIN)
local function ActivateClass(def)
    Fill(TRACKED_SPELL_IDS, def.tracked)
    Fill(DAMAGE_SPELL_BASE_IDS, def.damage)
    Fill(DRAIN_SPELL_IDS, def.channels)
    Fill(CURSE_BASE_IDS, def.utility)
    Fill(EXCLUSIVE_GROUPS, def.exclusive)
    Fill(SPECIFIC_RANK_DURATIONS, def.rankDurations)
    Fill(SPECIFIC_RANK_TICKS, def.rankTicks)
    Fill(BASE_SPELL_DURATIONS, def.durations)
    Fill(SPELL_NUM_TICKS, def.ticks)
    Fill(BASE_RANK_DAMAGE, def.fallbackDamage)
    Fill(RAMP_TICK_WEIGHTS, def.ramps)
    Fill(NAME_SOURCE_IDS, def.nameSources)
    Fill(RANK_BASE_IDS, def.ranks)

    wipe(RAMP_REMAINING)
    for baseID, weights in pairs(RAMP_TICK_WEIGHTS) do
        local total, shares, acc = 0, { [0] = 0 }, 0
        for i = 1, #weights do total = total + weights[i] end
        for n = 1, #weights do
            acc = acc + weights[#weights - n + 1]
            shares[n] = acc / total
        end
        RAMP_REMAINING[baseID] = shares
    end

    wipe(TrackedSpellNames)
    wipe(BaseSpellNames)
    for spellID in pairs(TRACKED_SPELL_IDS) do
        local name = GetBaseSpellName(spellID)
        if name then
            TrackedSpellNames[NormalizeName(name)] = spellID
            BaseSpellNames[spellID] = name
        end
    end
    ns.activeClass = def
end

-- Number of periodic ticks of a spell (rank-specific first), nil if it does not tick
local function GetNumTicks(spellID, baseID)
    return (spellID and SPECIFIC_RANK_TICKS[spellID]) or SPELL_NUM_TICKS[baseID]
end

local function GetSpellDuration(spellID, baseSpellID)
    if SPECIFIC_RANK_DURATIONS[spellID] then
        return SPECIFIC_RANK_DURATIONS[spellID]
    end
    return BASE_SPELL_DURATIONS[baseSpellID] or 15
end

-- -------------------------------------------------------------------------
-- Sorting Engine (Curses -> DoTs -> Drains)
-- -------------------------------------------------------------------------
local function GetSpellCategoryPriority(baseID)
    if baseID and CURSE_BASE_IDS[baseID] then
        return 1
    elseif baseID and DRAIN_SPELL_IDS[baseID] then
        return 3
    else
        return 2
    end
end

local function CompareDots(a, b)
    local prioA = GetSpellCategoryPriority(a.baseID)
    local prioB = GetSpellCategoryPriority(b.baseID)
    if prioA ~= prioB then
        return prioA < prioB
    end
    return (a.spellName or "") < (b.spellName or "")
end

-- Icons mode: the next spell to drop off comes first. Every timer runs down at
-- the same rate, so this order only changes on cast / refresh / expiry, which
-- all trigger a layout: no per-frame re-sort.
local function CompareByExpiration(a, b)
    if a.expiration ~= b.expiration then
        return a.expiration < b.expiration
    end
    return (a.spellName or "") < (b.spellName or "")
end

-- -------------------------------------------------------------------------
-- Robust Tooltip Damage Parser
-- -------------------------------------------------------------------------
local strmatch, mfloor = string.match, math.floor

local function PickCapture(idx, c1, c2)
    if idx == 1 then return c1 end
    return c2
end

-- set = { periodic = {...}, duration = {...}, total = {...} } (see Locales/enUS.lua)
-- Returns the total damage and, when the text gives it, the duration in seconds.
local function ParseDamageWithSet(desc, set)
    if not set then return nil end

    if set.periodic and set.duration then
        for _, p in ipairs(set.periodic) do
            local c1, c2 = strmatch(desc, p[1])
            if c1 and c2 then
                local tick = tonumber(PickCapture(p[2], c1, c2))
                local every = tonumber(PickCapture(p[3], c1, c2))
                if tick and every and every > 0 then
                    for _, durPattern in ipairs(set.duration) do
                        local dur = tonumber(strmatch(desc, durPattern))
                        if dur and dur > 0 then
                            local total = tick * mfloor(dur / every)
                            if total > 0 then return total, dur end
                        end
                    end
                end
            end
        end
    end

    if set.total then
        for _, p in ipairs(set.total) do
            local c1, c2 = strmatch(desc, p[1])
            if c1 and c2 then
                local amount = tonumber(PickCapture(p[2], c1, c2))
                if amount and amount > 0 then return amount, tonumber(PickCapture(p[3], c1, c2)) end
            end
        end
    end

    return nil
end

local function GetPeriodicDamage(spellID, baseID)
    if not spellID or not baseID or not DAMAGE_SPELL_BASE_IDS[baseID] then
        return 0
    end

    local desc
    if C_Spell and C_Spell.GetSpellDescription then
        desc = C_Spell.GetSpellDescription(spellID)
    elseif GetSpellDescription then
        desc = GetSpellDescription(spellID)
    end

    if desc and type(desc) == "string" and desc ~= "" then
        -- Normalize non-breaking / narrow non-breaking spaces (frFR uses them),
        -- then collapse whitespace runs ("every 3 sec.  Lasts 30 s." on Beta tooltips)
        desc = desc:gsub("\194\160", " "):gsub("\226\128\175", " "):gsub("%s+", " ")
        local total, dur = ParseDamageWithSet(desc, ns.PARSE_LOCAL)
        if not total then total, dur = ParseDamageWithSet(desc, ns.PARSE_CLIENT) end
        if not total then total, dur = ParseDamageWithSet(desc, ns.PARSE_EN) end
        if total then return total, dur end
    end

    return BASE_RANK_DAMAGE[spellID] or 0
end

-- Real duration of a cast: the in-game tooltip includes talents (e.g. Improved
-- Shadow Word: Pain, checked on Forever 2026-10-18: "41 ... en 24 sec" with 2
-- points), the tables give the base value. The tooltip value is kept only if it
-- is plausible (half to 2.5 times the base), to survive a parsing mistake.
-- The number of ticks follows the duration (same interval between ticks).
local function ResolveDurationAndTicks(spellID, baseID, tooltipDuration)
    local base = GetSpellDuration(spellID, baseID)
    local baseTicks = GetNumTicks(spellID, baseID)
    local duration = base
    if tooltipDuration and tooltipDuration >= base * 0.5 and tooltipDuration <= base * 2.5 then
        duration = tooltipDuration
    end
    local ticks = baseTicks
    if baseTicks and baseTicks > 0 and duration ~= base and base > 0 then
        ticks = mfloor(duration / (base / baseTicks) + 0.5)
    end
    return duration, ticks
end

-- -------------------------------------------------------------------------
-- Main Anchor Frame
-- -------------------------------------------------------------------------
local MainFrame = CreateFrame("Frame", "DoTimerForeverAnchor", UIParent)
MainFrame:SetSize(180, 24)
MainFrame:SetMovable(true)
MainFrame:EnableMouse(true)
MainFrame:RegisterForDrag("LeftButton")

MainFrame.bg = MainFrame:CreateTexture(nil, "BACKGROUND")
MainFrame.bg:SetAllPoints(MainFrame)
MainFrame.bg:SetColorTexture(0, 0, 0, 0.4)

MainFrame.title = MainFrame:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
MainFrame.title:SetPoint("CENTER", MainFrame, "CENTER", 0, 0)
MainFrame.title:SetText("|cff9482c9DoTimer|r |cff00aaff∞|r")

MainFrame:SetScript("OnDragStart", function(self)
    if not (DoTimerForeverDB and DoTimerForeverDB.locked) then
        self:StartMoving()
    end
end)

MainFrame:SetScript("OnDragStop", function(self)
    self:StopMovingOrSizing()
    local point, _, relPoint, x, y = self:GetPoint()
    if not DoTimerForeverDB then DoTimerForeverDB = {} end
    DoTimerForeverDB.point = point
    DoTimerForeverDB.relPoint = relPoint
    DoTimerForeverDB.x = x
    DoTimerForeverDB.y = y
end)

local function UpdateAnchorVisual()
    if DoTimerForeverDB and DoTimerForeverDB.locked then
        MainFrame.bg:Hide()
        MainFrame.title:Hide()
        MainFrame:EnableMouse(false)
    else
        MainFrame.bg:Show()
        MainFrame.title:Show()
        MainFrame:EnableMouse(true)
    end
end

-- -------------------------------------------------------------------------
-- Settings Cache
-- The OnUpdate loop never reads DoTimerForeverDB: everything it needs is
-- copied here by UpdateConfig() (on ADDON_LOADED and every options change).
-- -------------------------------------------------------------------------
local DEFAULTS = ns.DEFAULTS
local cfg = { tenthsBelow = 60 }   -- filled by UpdateConfig
local layoutDirty = false
local targetOrder = {}

local function UpdateConfig()
    local db = DoTimerForeverDB or DEFAULTS

    cfg.barWidth      = db.barLength or DEFAULTS.barLength
    cfg.barHeight     = db.barHeight or DEFAULTS.barHeight
    cfg.rowHeight     = cfg.barHeight + 2
    cfg.barTexture    = db.barTexture or DEFAULTS.barTexture
    cfg.growUp        = db.growUp == true
    cfg.showIcons     = db.showIcons ~= false
    cfg.showNames     = db.showNames ~= false
    cfg.showHealth    = db.showHealth ~= false
    cfg.showDamageBar = cfg.showHealth and db.showDamageBar ~= false
    cfg.showTimerText = db.showTimerText ~= false
    -- Tenths of a second (time left under one minute): always, below a threshold or never
    local tenths = db.timerTenths
    if tenths == "never" then
        cfg.tenthsBelow = -1
    elseif tenths == "below" then
        cfg.tenthsBelow = mmin(mmax(db.tenthsBelow or DEFAULTS.tenthsBelow, 1), 59)
    else
        cfg.tenthsBelow = 60
    end
    cfg.showTicks     = db.showTicks ~= false
    cfg.showMarkers   = db.showUnitMarkers ~= false
    cfg.showRaidMarks = db.showRaidMarks ~= false
    cfg.instanceMode  = db.instanceMode == true
    -- Class options "Track Drains / Curses" (labels vary by edition): unticked
    -- spells are still tracked in the background, only their bars are hidden,
    -- so ticking the option again brings them back with the right time left.
    cfg.hideChannels  = db[ns.ClassOptionKey("trackDrains")] == false
    cfg.hideUtility   = db[ns.ClassOptionKey("trackCurses")] == false
    cfg.warnEnabled   = db.expiryWarning ~= false
    cfg.warnTime      = db.expiryThreshold or DEFAULTS.expiryThreshold
    cfg.startX        = cfg.showIcons and (cfg.barHeight + 4) or 0

    -- Icons mode: no bars, one icon + countdown per spell
    cfg.iconMode       = db.displayMode == "icons"
    cfg.iconVertical   = db.iconGrowth == "vertical"
    cfg.columnWidth    = mmin(mmax(db.columnWidth or DEFAULTS.columnWidth, 40), 300)
    cfg.columnLeft     = db.columnGrowth == "left"
    cfg.iconSize       = db.iconSize or DEFAULTS.iconSize
    cfg.iconSpacing    = db.iconSpacing or DEFAULTS.iconSpacing
    cfg.showSwipe      = db.showSwipe ~= false
    cfg.blinkPeriod    = mmin(mmax(db.blinkPeriod or DEFAULTS.blinkPeriod, 0.4), 3)
    cfg.iconFontSize   = mmax(9, mfloor(cfg.iconSize * 0.38))
    cfg.iconCellHeight = cfg.iconSize + (cfg.showTimerText and (cfg.iconFontSize + 3) or 0)

    -- Header layout, single source: title (optional), health line, damage line,
    -- then the DoT bars right below. Health/damage do not depend on the names.
    local titleHeight = cfg.showNames and 15 or 0
    cfg.healthY = -titleHeight
    cfg.damageY = -titleHeight - 4
    if cfg.showHealth and cfg.showDamageBar then
        cfg.headerOffset = titleHeight + 10
    elseif cfg.showHealth then
        cfg.headerOffset = titleHeight + 6
    elseif cfg.showNames then
        cfg.headerOffset = 16
    else
        cfg.headerOffset = 0
    end

    for _, key in ipairs(ns.COLOR_KEYS) do
        cfg[key] = db[key] or DEFAULTS[key]
    end

    local nc = cfg.nameColor
    cfg.nameHex = string.format("%02x%02x%02x", mfloor(nc.r * 255), mfloor(nc.g * 255), mfloor(nc.b * 255))
end

-- Layout is deferred: any change only flags it, and the next OnUpdate frame
-- rebuilds it once (several events in the same frame = a single layout).
local function RepositionFrames()
    layoutDirty = true
end

-- -------------------------------------------------------------------------
-- UI Frame Factory (pooled: WoW frames can never be garbage collected)
-- -------------------------------------------------------------------------
local framePool = {}

-- Pet / focus markers next to the enemy's name. The pet marker is the live
-- portrait of the summoned pet; it is redrawn only when the pet changes.
local FOCUS_ICON = "Interface\\Icons\\Ability_Hunter_SniperShot"
local MARKER_SIZE = 16
local RAID_ICON_TEXT = "\124TInterface\\TargetingFrame\\UI-RaidTargetingIcon_%d:" .. MARKER_SIZE .. ":" .. MARKER_SIZE .. "\124t"
local sformat = string.format
local petPortraitSerial = 1
local issecretvalue = issecretvalue

-- GUID of a unit, or nil when missing or hidden by the engine (secret)
local function ReadableGUID(unit)
    local ok, guid = pcall(UnitGUID, unit)
    if not ok or not guid then return nil end
    if issecretvalue and issecretvalue(guid) then return nil end
    return guid
end

-- Inside instances the Forever engine hides enemy identity (GUID, name) even
-- out of combat: secret values must never be used as table keys or tested.
local function IsSecret(v) return issecretvalue and issecretvalue(v) or false end

local function ReadableName(unit)
    local ok, name = pcall(UnitName, unit)
    if not ok or not name or IsSecret(name) then return nil end
    return name
end

local function ReadableLevel(unit)
    local ok, lvl = pcall(UnitEffectiveLevel or UnitLevel, unit)
    if not ok or IsSecret(lvl) then return nil end
    return lvl
end

local function IsDeadUnit(unit)
    local ok, dead = pcall(UnitIsDead, unit)
    if not ok or IsSecret(dead) then return false end
    return dead
end

-- Name for display only: may be a secret string inside instances. Secret
-- strings can be shown (SetText, format) but never tested or compared.
local function DisplayName(unit)
    local ok, name = pcall(UnitName, unit)
    if ok and type(name) == "string" then return name end
    return "?"
end

-- -------------------------------------------------------------------------
-- Instance mode: when the engine hides an enemy's GUID, the enemy is keyed by
-- its nameplate ("nameplate3"). UnitIsUnit("target", plate) stays readable.
-- A plate token is reused by another mob once its plate is removed, so each
-- appearance gets its own key ("NP:nameplate3:7"); a removed plate unlinks
-- its key for good (the bars run out, never moved to another mob).
-- -------------------------------------------------------------------------
local PLATE_UNITS, IS_PLATE = {}, {}
for i = 1, 40 do
    PLATE_UNITS[i] = "nameplate" .. i
    IS_PLATE[PLATE_UNITS[i]] = true
end
local plateSerial, plateKey = {}, {}
local targetKeyCache, targetKeyValid = nil, false

local function PlateKey(token)
    local key = plateKey[token]
    if not key then
        plateSerial[token] = (plateSerial[token] or 0) + 1
        key = "NP:" .. token .. ":" .. plateSerial[token]
        plateKey[token] = key
    end
    return key
end

local function ForgetPlate(token)
    local key = plateKey[token]
    plateKey[token] = nil
    targetKeyValid = false
    return key
end

local function FindPlate(unit)
    for i = 1, 40 do
        local plate = PLATE_UNITS[i]
        if UnitExists(plate) then
            local ok, same = pcall(UnitIsUnit, unit, plate)
            if ok and not IsSecret(same) and same then return plate end
        end
    end
end

-- Key of a unit in activeTargets: its GUID when readable, else its plate key.
-- search = true also looks up the plate of focus / pettarget (layout only);
-- the target's plate is cached until the target or the plates change.
local function UnitKey(unit, search)
    local guid = ReadableGUID(unit)
    if guid then return guid end
    if not cfg.instanceMode or not unit or not UnitExists(unit) then return nil end
    if IS_PLATE[unit] then return PlateKey(unit) end
    if unit == "target" then
        if not targetKeyValid then
            local plate = FindPlate("target")
            targetKeyCache = plate and PlateKey(plate) or nil
            targetKeyValid = true
        end
        return targetKeyCache
    end
    if search then
        local plate = FindPlate(unit)
        return plate and PlateKey(plate) or nil
    end
    return nil
end

-- true / false, or nil when the answer is hidden (secret) or unavailable
local function CanAttack(unit)
    local ok, hostile = pcall(UnitCanAttack, "player", unit)
    if not ok or IsSecret(hostile) then return nil end
    return hostile and true or false
end

-- Units a cast can go to, in the order a name match is tried: the target
-- first, so two mobs sharing a name resolve to the usual case
local CAST_UNITS = { "target", "mouseover", "focus", "targettarget" }

-- Unit a harmful cast lands on. sentName is the destination named by
-- UNIT_SPELLCAST_SENT: @mouseover / @focus macros send the spell to a unit
-- other than the target, matched here by name (enemy names are hidden inside
-- instances, so there the target rules below apply). Otherwise: the target;
-- with a friendly targeted (your pet, a party member) the game sends the
-- spell to that friendly's target. nil when nothing hostile can be found.
-- A hidden answer keeps the target, as before.
local function CastUnit(sentName)
    if not UnitCanAttack then return "target" end
    if sentName then
        for _, unit in ipairs(CAST_UNITS) do
            if ReadableName(unit) == sentName and CanAttack(unit) then return unit end
        end
    end
    if CanAttack("target") ~= false then return "target" end
    if CanAttack("targettarget") then return "targettarget" end
end

-- Told once per session: tracking cannot work on a hidden enemy
local hiddenNotified = {}
local function NotifyHiddenTarget()
    local key = cfg.instanceMode and "MSG_HIDDEN_TARGETS" or "MSG_HIDDEN_OFF"
    if hiddenNotified[key] then return end
    hiddenNotified[key] = true
    print("|cff9482c9DoTimer|r: " .. ns.L[key])
end

-- The name always starts at the same x; the ">>" of the current target is a
-- separate text drawn to its left, so names stay aligned (fonts are not monospaced)
local TITLE_X = 18

local function FormatTitle(name, level)
    local lvlText = (level and level > 0) and tostring(level) or "??"
    return string.format("|cff%s[%s] %s|r", cfg.nameHex, lvlText, name)
end

local function NewStatusLine(parent, initialValue)
    local bar = CreateFrame("StatusBar", nil, parent)
    bar:SetHeight(3)
    bar:SetStatusBarTexture("Interface\\Buttons\\WHITE8X8")
    bar:SetMinMaxValues(0, 1)
    bar:SetValue(initialValue)

    local bg = bar:CreateTexture(nil, "BACKGROUND")
    bg:SetAllPoints(bar)
    bg:SetColorTexture(0.12, 0.12, 0.12, 0.8)
    return bar
end

local function NewTargetFrame()
    local f = CreateFrame("Frame", nil, MainFrame)
    f:SetSize(180, 44)

    f.title = f:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    f.title:SetPoint("TOPLEFT", f, "TOPLEFT", TITLE_X, 0)
    f.arrow = f:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    f.arrow:SetPoint("RIGHT", f.title, "LEFT", -3, 0)
    f.arrow:SetText("|cffff2020>>|r")
    f.arrow:Hide()
    f.title:SetWordWrap(false)   -- a long name is cut ("...") to fit the bars
    f.tail = f:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    f.tail:SetPoint("LEFT", f.title, "RIGHT", 3, 0)
    f.tail:SetText("|cffff2020<<|r")
    f.tail:Hide()

    f.petIcon = f:CreateTexture(nil, "OVERLAY")
    f.petIcon:SetSize(MARKER_SIZE, MARKER_SIZE)
    f.petIcon:Hide()
    f.focusIcon = f:CreateTexture(nil, "OVERLAY")
    f.focusIcon:SetSize(MARKER_SIZE, MARKER_SIZE)
    f.focusIcon:SetTexture(FOCUS_ICON)
    f.focusIcon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    -- Round mask so the square spell icon matches the round pet portrait
    if f.CreateMaskTexture and f.focusIcon.AddMaskTexture then
        local mask = f:CreateMaskTexture()
        mask:SetTexture("Interface\\CharacterFrame\\TempPortraitAlphaMask", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
        mask:SetAllPoints(f.focusIcon)
        f.focusIcon:AddMaskTexture(mask)
    end
    f.focusIcon:Hide()
    -- Raid target icon: a text with an inline texture, because the mark index
    -- is a secret value (shown through format + SetText, never read)
    -- No fixed width: the inline texture gets some padding and a 16 px wide
    -- text would be cut to "..." (seen in game). Its width is never read.
    f.raidIcon = f:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    f.raidIcon:SetHeight(MARKER_SIZE)
    f.raidIcon:Hide()

    f.healthBar = NewStatusLine(f, 1)
    f.damageBar = NewStatusLine(f, 0)
    f.bars = {}
    f.icons = {}    -- icons mode cells (pooled like the bars)
    f.sorted = {}   -- dots in display order, rebuilt on layout only
    return f
end

-- Name kept for the event handlers; arguments are ignored (title set on layout)
local function CreateTargetFrame()
    local f = tremove(framePool) or NewTargetFrame()
    f:SetAlpha(1)
    f.healthBar:SetMinMaxValues(0, 1)
    f.healthBar:SetValue(1)
    f.damageBar:SetMinMaxValues(0, 1)
    f.damageBar:SetValue(0)
    return f
end

local function ReleaseTargetFrame(f)
    f:Hide()
    f:ClearAllPoints()
    for i = 1, #f.bars do
        f.bars[i]:Hide()
    end
    for i = 1, #f.icons do
        f.icons[i]:Hide()
    end
    wipe(f.sorted)
    framePool[#framePool + 1] = f
end

local function CreateDotBar(parent)
    local bar = CreateFrame("StatusBar", nil, parent)
    bar:SetSize(cfg.barWidth, cfg.barHeight)
    bar:SetStatusBarTexture(cfg.barTexture)
    bar.textureApplied = cfg.barTexture

    local bg = bar:CreateTexture(nil, "BACKGROUND")
    bg:SetAllPoints(bar)
    bg:SetColorTexture(0.08, 0.08, 0.08, 0.7)

    bar.icon = bar:CreateTexture(nil, "ARTWORK")
    bar.icon:SetSize(cfg.barHeight, cfg.barHeight)
    bar.icon:SetPoint("RIGHT", bar, "LEFT", -3, 0)

    bar.text = bar:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    bar.text:SetPoint("RIGHT", bar, "RIGHT", -3, 0)

    bar.ticks = {}
    return bar
end

-- Icons mode cell: trimmed spell icon on a 1 px black border, optional
-- cooldown swipe, countdown text right under the icon.
local function CreateDotIcon(parent)
    local cell = CreateFrame("Frame", nil, parent)

    cell.border = cell:CreateTexture(nil, "BACKGROUND")
    cell.border:SetAllPoints(cell)
    cell.border:SetColorTexture(0, 0, 0, 1)

    cell.icon = cell:CreateTexture(nil, "ARTWORK")
    cell.icon:SetPoint("TOPLEFT", cell, "TOPLEFT", 1, -1)
    cell.icon:SetPoint("BOTTOMRIGHT", cell, "BOTTOMRIGHT", -1, 1)
    cell.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)

    -- Numbers off (DoTimer draws its own text); noCooldownCount keeps OmniCC
    -- and similar addons from adding a second timer on top
    local ok, cd = pcall(CreateFrame, "Cooldown", nil, cell, "CooldownFrameTemplate")
    if ok and cd then
        cd:SetAllPoints(cell.icon)
        if cd.SetReverse then cd:SetReverse(true) end
        if cd.SetDrawEdge then cd:SetDrawEdge(false) end
        if cd.SetHideCountdownNumbers then cd:SetHideCountdownNumbers(true) end
        cd.noCooldownCount = true
        cell.cooldown = cd
    end

    cell.text = cell:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    cell.text:SetPoint("TOP", cell, "BOTTOM", 0, -2)
    return cell
end

-- -------------------------------------------------------------------------
-- Tick Lines Rendering (layout only, never per frame)
-- -------------------------------------------------------------------------
local function UpdateBarTicks(bar, numTicks)
    local ticks = bar.ticks
    numTicks = cfg.showTicks and numTicks
    if not numTicks or numTicks < 2 then
        for i = 1, #ticks do ticks[i]:Hide() end
        return
    end

    local tc, barWidth = cfg.tickColor, cfg.barWidth
    for i = 1, numTicks - 1 do
        local t = ticks[i]
        if not t then
            t = bar:CreateTexture(nil, "OVERLAY")
            t:SetWidth(1)
            ticks[i] = t
        end
        t:SetColorTexture(tc.r, tc.g, tc.b, 0.45)

        local posX = mfloor((i / numTicks) * barWidth + 0.5)
        t:ClearAllPoints()
        t:SetPoint("TOPLEFT", bar, "TOPLEFT", posX, 0)
        t:SetPoint("BOTTOMLEFT", bar, "TOPLEFT", posX, -cfg.barHeight)
        t:Show()
    end
    for i = numTicks, #ticks do
        ticks[i]:Hide()
    end
end

-- -------------------------------------------------------------------------
-- Layout Engine (runs only when layoutDirty is set)
-- -------------------------------------------------------------------------
-- Time left: "1:47" from one minute up (long curses), "42.3s" below.
-- Without tenths (option, 0.9.2): whole seconds rounded up like Blizzard's
-- cooldowns ("43s" until 42.0), so the text never shows 0 while the spell runs
-- and "11s" is followed by "10.0s" when tenths start below 10 s.
-- SetFormattedText avoids building intermediate strings at 10 Hz.
local function SetTimeText(fontString, remaining)
    if remaining >= 60 then
        fontString:SetFormattedText("%d:%02d", mfloor(remaining / 60), mfloor(remaining % 60))
    elseif remaining <= cfg.tenthsBelow then
        fontString:SetFormattedText("%.1fs", remaining)
    else
        local secs = mceil(remaining)
        if secs >= 60 then
            fontString:SetText("1:00")
        else
            fontString:SetFormattedText("%ds", secs)
        end
    end
end
ns.SetTimeTextForTests = SetTimeText   -- offline tests (dev/tests)

-- Per-spell state read by OnUpdate (warning window, ramp forecast), shared by
-- the bar and icon layouts. cell = the bar or icon cell showing the spell.
local function PrepareDot(d, cell, numTicks)
    d.bar = cell
    d.warned = false                         -- cell color was just reset
    d.isDrain = DRAIN_SPELL_IDS[d.baseID] and true or false

    -- Expiry warning window: the last tick for DoTs, the user threshold for
    -- spells without ticks (utility curses). Icons have no tick marks, so the
    -- user threshold applies to every spell there.
    if not cfg.iconMode and numTicks and numTicks > 0 and d.duration > 0 then
        d.warnWindow = d.duration / numTicks
    else
        d.warnWindow = cfg.warnTime
    end

    -- Damage forecast for ramping spells (Agony): count the remaining ticks
    local shares = RAMP_REMAINING[d.baseID]
    if shares and numTicks == #shares and d.duration > 0 then
        d.rampShares, d.tickInterval, d.numTicks = shares, d.duration / numTicks, numTicks
    else
        d.rampShares = nil
    end
end

-- Icons mode: one cell per spell, a row (horizontal) or a column (vertical,
-- cells centered in the column), front = next spell to drop off.
local function LayoutIcons(f, sorted, contentW, now)
    local size, gap, cellHeight = cfg.iconSize, cfg.iconSpacing, cfg.iconCellHeight
    local ttc = cfg.timerTextColor
    for i = 1, #sorted do
        local d = sorted[i]
        local cell = f.icons[i]
        if not cell then
            cell = CreateDotIcon(f)
            f.icons[i] = cell
        end

        cell:ClearAllPoints()
        if cfg.iconVertical then
            cell:SetPoint("TOPLEFT", f, "TOPLEFT", mfloor((contentW - size) / 2), -cfg.headerOffset - (i - 1) * (cellHeight + gap))
        else
            cell:SetPoint("TOPLEFT", f, "TOPLEFT", (i - 1) * (size + gap), -cfg.headerOffset)
        end
        cell:SetSize(size, size)
        cell:SetAlpha(1)
        cell.border:SetColorTexture(0, 0, 0, 1)
        if d.texture then cell.icon:SetTexture(d.texture) end

        if cell.cooldown then
            if cfg.showSwipe and d.duration > 0 then
                cell.cooldown:SetCooldown(d.expiration - d.duration, d.duration)
                cell.cooldown:Show()
            else
                cell.cooldown:Hide()
            end
        end

        if cfg.showTimerText then
            if cell.fontSize ~= cfg.iconFontSize then   -- options change only
                local font = GameFontHighlightSmall:GetFont()
                cell.text:SetFont(font, cfg.iconFontSize, "OUTLINE")
                cell.fontSize = cfg.iconFontSize
            end
            cell.text:SetTextColor(ttc.r, ttc.g, ttc.b)
            SetTimeText(cell.text, mmax(d.expiration - now, 0))
            cell.text:Show()
        else
            cell.text:Hide()
        end
        cell:Show()

        PrepareDot(d, cell, d.ticks or GetNumTicks(d.spellID, d.baseID))
    end

    for i = #sorted + 1, #f.icons do
        f.icons[i]:Hide()
    end
end

-- Returns the number of shown spells and the block's height and width
local function LayoutTarget(data, isCurrentTarget, isPetTarget, isFocus, now)
    local f = data.frame
    local hb, dmg = f.healthBar, f.damageBar

    -- Sort once per layout, not every frame: bars Curses -> DoTs -> Drains,
    -- icons next-to-expire first. Spells of an unticked class option stay in
    -- data.dots but are not shown.
    local sorted = f.sorted
    wipe(sorted)
    local hidden = 0
    for _, dotInfo in pairs(data.dots) do
        local baseID = dotInfo.baseID
        if (cfg.hideChannels and DRAIN_SPELL_IDS[baseID]) or (cfg.hideUtility and CURSE_BASE_IDS[baseID]) then
            hidden = hidden + 1
        else
            sorted[#sorted + 1] = dotInfo
        end
    end
    data.hiddenCount = hidden
    tsort(sorted, cfg.iconMode and CompareByExpiration or CompareDots)

    -- Header width: the bars (right of their icons), the icon row (never
    -- narrower than Bar Length, so names stay readable) or one column
    local contentX, contentW = cfg.startX, cfg.barWidth
    if cfg.iconMode then
        contentX = 0
        if cfg.iconVertical then
            contentW = mmax(cfg.iconSize, cfg.columnWidth)   -- Column Width option (Icons tab)
        else
            contentW = mmax(cfg.barWidth, #sorted * (cfg.iconSize + cfg.iconSpacing) - cfg.iconSpacing)
        end
    end
    -- A column has no room for the pet / focus markers (the raid icon fits)
    local showMarkers = cfg.showMarkers and not (cfg.iconMode and cfg.iconVertical)
    local showRaid = cfg.showNames and cfg.showRaidMarks and data.hasRaidMark

    if cfg.showNames then
        -- The line (name, "<<", markers) never goes past the right end of the content
        local room = contentX + contentW - TITLE_X
        if isCurrentTarget then
            -- A region anchored to a secret text gets a secret width: fall back to a fixed size
            local tw = f.tail:GetStringWidth()
            if IsSecret(tw) or not tw then tw = 16 end
            room = room - tw - 3
        end
        if showRaid then room = room - MARKER_SIZE - 4 end
        if showMarkers and isPetTarget then room = room - MARKER_SIZE - 4 end
        if showMarkers and isFocus then room = room - MARKER_SIZE - 4 end
        f.title:SetWidth(0)
        f.title:SetText(FormatTitle(data.name, data.level))
        local natural = f.title:GetStringWidth()   -- secret for a hidden enemy's name
        if IsSecret(natural) or (natural or 0) > room then f.title:SetWidth(mmax(room, 20)) end
        f.title:Show()
        if isCurrentTarget then f.arrow:Show(); f.tail:Show() else f.arrow:Hide(); f.tail:Hide() end
    else
        f.title:Hide()
        f.arrow:Hide()
        f.tail:Hide()
    end

    -- Markers follow the name: [<<] [raid icon] [pet portrait] [focus icon]
    local anchor = isCurrentTarget and f.tail or f.title
    if showRaid then
        f.raidIcon:SetText(sformat(RAID_ICON_TEXT, data.raidMark))
        f.raidIcon:ClearAllPoints()
        f.raidIcon:SetPoint("LEFT", anchor, "RIGHT", 4, 0)
        f.raidIcon:Show()
        anchor = f.raidIcon
    else
        f.raidIcon:Hide()
    end
    local showPet = cfg.showNames and showMarkers and isPetTarget
    if showPet then
        if f.petSerial ~= petPortraitSerial and SetPortraitTexture then
            SetPortraitTexture(f.petIcon, "pet")
            f.petSerial = petPortraitSerial
        end
        f.petIcon:ClearAllPoints()
        f.petIcon:SetPoint("LEFT", anchor, "RIGHT", 4, 0)
        f.petIcon:Show()
        anchor = f.petIcon
    else
        f.petIcon:Hide()
    end
    if cfg.showNames and showMarkers and isFocus then
        f.focusIcon:ClearAllPoints()
        f.focusIcon:SetPoint("LEFT", anchor, "RIGHT", 4, 0)
        f.focusIcon:Show()
    else
        f.focusIcon:Hide()
    end

    if cfg.showHealth then
        local c = cfg.healthColor
        hb:ClearAllPoints()
        hb:SetPoint("TOPLEFT", f, "TOPLEFT", contentX, cfg.healthY)
        hb:SetWidth(contentW)
        hb:SetStatusBarColor(c.r, c.g, c.b)
        hb:Show()
    else
        hb:Hide()
    end

    if cfg.showDamageBar then
        local c = cfg.damageColor
        dmg:ClearAllPoints()
        dmg:SetPoint("TOPLEFT", f, "TOPLEFT", contentX, cfg.damageY)
        dmg:SetWidth(contentW)
        dmg:SetStatusBarColor(c.r, c.g, c.b)
        dmg:Show()
    else
        dmg:Hide()
    end

    local count = #sorted
    if cfg.iconMode then
        for i = 1, #f.bars do f.bars[i]:Hide() end
        LayoutIcons(f, sorted, contentW, now)
        local height
        if count == 0 then
            height = cfg.headerOffset
        elseif cfg.iconVertical then
            height = cfg.headerOffset + count * (cfg.iconCellHeight + cfg.iconSpacing) - cfg.iconSpacing
        else
            height = cfg.headerOffset + cfg.iconCellHeight
        end
        return count, height, contentX + contentW
    end

    for i = 1, #f.icons do f.icons[i]:Hide() end
    local dc, ttc = cfg.dotColor, cfg.timerTextColor
    for i = 1, #sorted do
        local d = sorted[i]
        local bar = f.bars[i]
        if not bar then
            bar = CreateDotBar(f)
            f.bars[i] = bar
        end

        local remaining = mmax(d.expiration - now, 0)
        bar:ClearAllPoints()
        bar:SetPoint("TOPLEFT", f, "TOPLEFT", cfg.startX, -cfg.headerOffset - (i - 1) * cfg.rowHeight)
        bar:SetSize(cfg.barWidth, cfg.barHeight)
        bar.icon:SetSize(cfg.barHeight, cfg.barHeight)
        if bar.textureApplied ~= cfg.barTexture then   -- options change only
            bar:SetStatusBarTexture(cfg.barTexture)
            bar.textureApplied = cfg.barTexture
        end
        bar:SetStatusBarColor(dc.r, dc.g, dc.b)
        bar:SetAlpha(1)
        bar:SetMinMaxValues(0, d.duration)
        bar:SetValue(remaining)

        if cfg.showIcons then
            if d.texture then bar.icon:SetTexture(d.texture) end
            bar.icon:Show()
        else
            bar.icon:Hide()
        end

        if cfg.showTimerText then
            bar.text:SetTextColor(ttc.r, ttc.g, ttc.b)
            SetTimeText(bar.text, remaining)
            bar.text:Show()
        else
            bar.text:Hide()
        end

        local numTicks = d.ticks or GetNumTicks(d.spellID, d.baseID)
        UpdateBarTicks(bar, numTicks)
        bar:Show()

        PrepareDot(d, bar, numTicks)
    end

    for i = #sorted + 1, #f.bars do
        f.bars[i]:Hide()
    end
    return count, cfg.headerOffset + count * cfg.rowHeight, contentX + contentW
end

local function ReleaseTarget(guid)
    for i = #targetOrder, 1, -1 do
        if targetOrder[i] == guid then
            tremove(targetOrder, i)
            break
        end
    end
    local data = activeTargets[guid]
    if data then
        activeTargets[guid] = nil
        ReleaseTargetFrame(data.frame)
        return true
    end
    return false
end

-- Removal is animated: the target block fades out in place (keeping its slot,
-- so the blocks below do not jump over it), then is released by OnUpdate.
local FADE_DURATION = 0.8

local function StartFade(data)
    if data and not data.fadeStart then
        data.fadeStart = GetTime()
    end
end

-- A new cast on a fading target brings it back immediately
local function ReviveTarget(data)
    if data and data.fadeStart then
        data.fadeStart = nil
        data.frame:SetAlpha(1)
        layoutDirty = true
    end
end

local function RemoveTarget(guid)
    if guid then StartFade(activeTargets[guid]) end
end

local function DoLayout()
    layoutDirty = false

    -- Targets with no aura left fade out (released by OnUpdate when faded)
    for i = #targetOrder, 1, -1 do
        local guid = targetOrder[i]
        local data = activeTargets[guid]
        if not data then
            ReleaseTarget(guid)
        elseif next(data.dots) == nil then
            StartFade(data)
        end
    end

    local now = GetTime()
    local currentGUID = UnitKey("target")
    local petTargetGUID, focusGUID
    if cfg.showMarkers then
        petTargetGUID = UnitExists("pet") and UnitKey("pettarget", true) or nil
        focusGUID = UnitKey("focus", true)
    end
    -- Downwards: first target right under the anchor. Upwards: first target
    -- right above it, next ones stacked on top (the block content itself
    -- always reads top-down: name, health, bars).
    local offsetY = cfg.growUp and 4 or 28
    -- Vertical icons: one column per target, side by side from the anchor's
    -- left edge (growing right) or right edge (growing left)
    local columns = cfg.iconMode and cfg.iconVertical
    local offsetX = 0
    local side = cfg.columnLeft and "RIGHT" or "LEFT"
    local dirX = cfg.columnLeft and -1 or 1

    for _, guid in ipairs(targetOrder) do
        local data = activeTargets[guid]
        local count, blockHeight, blockWidth = LayoutTarget(data, guid == currentGUID or data.previewCurrent,
            guid == petTargetGUID or data.previewPet, guid == focusGUID or data.previewFocus, now)
        local f = data.frame
        f:ClearAllPoints()
        if count == 0 and not data.fadeStart then
            f:Hide()     -- only hidden spells left (unticked option): kept, not shown
        else
            f:SetHeight(mmax(blockHeight, 1))
            if cfg.iconMode then f:SetWidth(blockWidth) end
            if columns then
                if cfg.growUp then
                    f:SetPoint("BOTTOM" .. side, MainFrame, "TOP" .. side, dirX * offsetX, offsetY)
                else
                    f:SetPoint("TOP" .. side, MainFrame, "TOP" .. side, dirX * offsetX, -offsetY)
                end
                offsetX = offsetX + blockWidth + 6
            else
                if cfg.growUp then
                    f:SetPoint("BOTTOMLEFT", MainFrame, "TOPLEFT", 0, offsetY)
                else
                    f:SetPoint("TOPLEFT", MainFrame, "TOPLEFT", 0, -offsetY)
                end
                offsetY = offsetY + blockHeight + 4
            end
            f:Show()
        end
    end
end

-- -------------------------------------------------------------------------
-- Health & Damage Engine
-- Health values are secret: they are only handed to native StatusBar
-- methods, never compared or computed in Lua.
-- -------------------------------------------------------------------------
local NAMEPLATE_UNITS = {}
for i = 1, 40 do
    NAMEPLATE_UNITS[i] = "nameplate" .. i
end

-- Named function passed to pcall: no closure allocated per call
local function ApplyUnitHealth(frame, unit)
    local maxHealth = UnitHealthMax(unit)
    frame.healthBar:SetMinMaxValues(0, maxHealth)
    frame.healthBar:SetValue(UnitHealth(unit))
    frame.damageBar:SetMinMaxValues(0, maxHealth)
end

local function UpdateUnitHealth(unit)
    if not unit or not UnitExists(unit) then return end
    local guid = UnitKey(unit)
    if not guid then return end

    local data = activeTargets[guid]
    if data then
        pcall(ApplyUnitHealth, data.frame, unit)
    end
end

-- Raid target marks (skull, cross...). GetRaidTargetIndex returns a SECRET
-- number on Forever (even outdoors), or a plain nil without a mark: only that
-- nil is tested; the number is kept as a table value and shown via format.
-- The mark of an enemy is read whenever a unit token points at it; an enemy
-- out of reach keeps its last known mark.
local function UpdateRaidMark(unit)
    if not unit or not UnitExists(unit) then return end
    local key = UnitKey(unit)
    local data = key and activeTargets[key]
    if not data or data.preview then return end
    local ok, mark = pcall(GetRaidTargetIndex, unit)
    if not ok then return end
    data.raidMark = mark
    data.hasRaidMark = IsSecret(mark) or mark ~= nil
    layoutDirty = true
end

local function ScanRaidMarks()
    if next(activeTargets) == nil then return end
    UpdateRaidMark("target")
    UpdateRaidMark("mouseover")
    UpdateRaidMark("focus")
    for i = 1, 40 do
        UpdateRaidMark(NAMEPLATE_UNITS[i])
    end
end

-- End of combat (0.9.4): enemy debuffs are hidden from addons in combat, but
-- readable again once the player is out of combat (checked in game 2026-11-11).
-- A mob that resets (evade) loses every debuff while DoTimer kept the timers
-- (CurseForge report: Curse of the Elements / Weakness): out of combat, the
-- spells missing from the enemy are dropped. Any doubt (read error, secret
-- value) keeps the timers; channels end on their own events.
local AURA_FILTER = "HARMFUL|PLAYER"
local RECENT_CAST = 2   -- s: a spell cast just now may not be applied yet

-- Base IDs of the player's debuffs on a unit; raises on anything unreadable
local function ReadPlayerDebuffs(unit)
    local present = {}
    for i = 1, 40 do
        local aura = C_UnitAuras.GetAuraDataByIndex(unit, i, AURA_FILTER)
        if aura == nil then break end
        local id, name = aura.spellId, aura.name
        if IsSecret(id) or IsSecret(name) then error("secret aura") end
        local base = ResolveBaseID(id, name)
        if base then present[base] = true end
    end
    return present
end

local function VerifyUnitDots(unit, seen)
    if not unit or not UnitExists(unit) or IsDeadUnit(unit) then return end
    local key = UnitKey(unit)
    local data = key and activeTargets[key]
    if not data or data.preview or (seen and seen[key]) then return end
    if seen then seen[key] = true end
    local ok, present = pcall(ReadPlayerDebuffs, unit)
    if not ok or type(present) ~= "table" then return end
    local now = GetTime()
    for spellName, dot in pairs(data.dots) do
        if not DRAIN_SPELL_IDS[dot.baseID] and not present[dot.baseID]
            and now - (dot.expiration - dot.duration) > RECENT_CAST then
            data.dots[spellName] = nil
            layoutDirty = true
        end
    end
end

local function CanVerifyDots()
    return C_UnitAuras and C_UnitAuras.GetAuraDataByIndex and next(activeTargets) ~= nil
        and not (InCombatLockdown and InCombatLockdown())
end

local function VerifyAllDots()
    if not CanVerifyDots() then return end
    local seen = {}
    VerifyUnitDots("target", seen)
    VerifyUnitDots("focus", seen)
    VerifyUnitDots("mouseover", seen)
    for i = 1, 40 do
        VerifyUnitDots(NAMEPLATE_UNITS[i], seen)
    end
end
ns.VerifyAllDotsForTests = VerifyAllDots

local function ScanAllUnitsHealth()
    if not cfg.showHealth or next(activeTargets) == nil then return end
    UpdateUnitHealth("target")
    UpdateUnitHealth("mouseover")
    UpdateUnitHealth("focus")
    for i = 1, 40 do
        UpdateUnitHealth(NAMEPLATE_UNITS[i])
    end
end

-- -------------------------------------------------------------------------
-- UI Global Refresh (called by the options after every change)
-- -------------------------------------------------------------------------
function DoTimerForever_RefreshUI()
    UpdateConfig()
    if not cfg.instanceMode then
        -- Dungeon mode turned off: blocks keyed by nameplate can no longer follow their mob
        for i = #targetOrder, 1, -1 do
            local key = targetOrder[i]
            if type(key) == "string" and key:find("^NP:") then RemoveTarget(key) end
        end
        targetKeyValid = false
    end

    layoutDirty = true
    ScanAllUnitsHealth()
end

-- -------------------------------------------------------------------------
-- Animation & Timer Loop (OnUpdate)
-- Per frame : bar values + expiry warning pulse (cheap, needed for smoothness)
-- 10 Hz     : timer text, damage forecast, death checks
-- 5 Hz      : health polling (UNIT_HEALTH already covers real-time changes)
-- -------------------------------------------------------------------------
local SLOW_INTERVAL   = 0.1
local ICON_FADE_FLOOR   = 0.3   -- blink peak alpha at expiry (1 when the warning starts)
local HEALTH_INTERVAL = 0.2
local slowElapsed, healthElapsed = 0, 0

local function OnUpdate(self, elapsed)
    if layoutDirty then DoLayout() end
    if next(activeTargets) == nil then return end   -- idle: near-zero cost

    local now = GetTime()
    slowElapsed = slowElapsed + elapsed
    healthElapsed = healthElapsed + elapsed

    local slowTick = slowElapsed >= SLOW_INTERVAL
    if slowTick then
        slowElapsed = 0
        local guid = UnitKey("target")
        if guid and activeTargets[guid] and IsDeadUnit("target") then RemoveTarget(guid) end
        guid = ReadableGUID("mouseover")
        if guid and activeTargets[guid] and IsDeadUnit("mouseover") then RemoveTarget(guid) end
    end

    if healthElapsed >= HEALTH_INTERVAL then
        healthElapsed = 0
        ScanAllUnitsHealth()
    end

    local warnEnabled, wc = cfg.warnEnabled, cfg.warningColor
    local showText, showDamage = cfg.showTimerText, cfg.showDamageBar
    local iconMode = cfg.iconMode   -- icon cells: no bar value, the cooldown swipe animates itself
    local blinkPeriod = cfg.blinkPeriod
    local pulse

    for guid, data in pairs(activeTargets) do
      local frame = data.frame
      if data.fadeStart then
        -- Fading out: frozen bars, decreasing alpha, then release.
        -- Ease-in curve (1 - t^2): slow at first, faster at the end.
        local t = (now - data.fadeStart) / FADE_DURATION
        if t >= 1 then
            ReleaseTarget(guid)   -- removing the current key during pairs is allowed
            layoutDirty = true
        else
            frame:SetAlpha(1 - t * t)
        end
      else
        local sorted = frame.sorted
        local pending = 0
        local hasExpired = false

        for i = 1, #sorted do
            local d = sorted[i]
            local bar = d.bar
            local remaining = d.expiration - now

            if remaining <= 0 and data.preview then
                d.expiration = now + d.duration      -- preview: loops forever
                layoutDirty = true
            elseif remaining <= 0 then
                hasExpired = true
                if not iconMode then bar:SetValue(0) end
            else
                if not iconMode then bar:SetValue(remaining) end

                -- Expiry warning (drains excluded: a channel is not refreshed).
                -- Bars pulse softly. Icons fade away: every blink snaps opaque
                -- then fades, and each blink starts dimmer as expiry nears.
                if warnEnabled and remaining <= d.warnWindow and not d.isDrain then
                    if not d.warned then
                        d.warned = true
                        if iconMode then
                            bar.border:SetColorTexture(wc.r, wc.g, wc.b, 1)
                            bar.text:SetTextColor(wc.r, wc.g, wc.b)
                        else
                            bar:SetStatusBarColor(wc.r, wc.g, wc.b)
                        end
                    end
                    if iconMode then
                        local peak = ICON_FADE_FLOOR + (1 - ICON_FADE_FLOOR) * (remaining / mmax(d.warnWindow, 0.01))
                        local phase = (now % blinkPeriod) / blinkPeriod
                        bar:SetAlpha(peak * (1 - 0.7 * phase))
                    else
                        if not pulse then pulse = 0.55 + 0.45 * mabs(msin(now * 5)) end
                        bar:SetAlpha(pulse)
                    end
                end

                if slowTick then
                    if showText then
                        SetTimeText(bar.text, remaining)
                    end
                    local total = d.totalDamage
                    if total and total > 0 then
                        local shares = d.rampShares
                        if shares then
                            local left = mceil(remaining / d.tickInterval - 0.001)
                            if left > d.numTicks then left = d.numTicks elseif left < 0 then left = 0 end
                            pending = pending + total * shares[left]
                        else
                            pending = pending + total * (remaining / d.duration)
                        end
                    end
                end
            end
        end

        if slowTick and showDamage then
            frame.damageBar:SetValue(pending)
        end

        -- Hidden spells (unticked option) are not in sorted: expire them here
        if slowTick and data.hiddenCount and data.hiddenCount > 0 then
            for _, d in pairs(data.dots) do
                if d.expiration <= now then hasExpired = true end
            end
        end

        if hasExpired then
            for spellName, d in pairs(data.dots) do
                if d.expiration <= now then
                    data.dots[spellName] = nil
                end
            end
            layoutDirty = true   -- empty targets fade out (DoLayout)
        end
      end
    end
end

-- -------------------------------------------------------------------------
-- Preview (options window): fake targets with the class spells, so sizes,
-- colors and texture can be judged without fighting. Never shown in combat.
-- -------------------------------------------------------------------------
local PREVIEW_GUIDS = { "DTPreview-1", "DTPreview-2", "DTPreview-3" }
local previewActive = false

local function SortedKeys(set)
    local list = {}
    for id in pairs(set) do list[#list + 1] = id end
    table.sort(list)
    return list
end

local function AddPreviewDot(data, baseID, fraction, now)
    local info = C_Spell and C_Spell.GetSpellInfo and C_Spell.GetSpellInfo(baseID)
    local name = (info and info.name) or GetBaseSpellName(baseID)
    if not name or data.dots[name] then return end
    local duration = BASE_SPELL_DURATIONS[baseID] or 15
    data.dots[name] = {
        spellName = name, baseID = baseID, spellID = baseID,
        texture = info and (info.iconID or info.originalIconID),
        duration = duration, expiration = now + duration * fraction,
        ticks = GetNumTicks(baseID, baseID),
        totalDamage = DAMAGE_SPELL_BASE_IDS[baseID] and 400 or nil,
    }
end

function ns.StopPreview()
    if not previewActive then return end
    previewActive = false
    for _, guid in ipairs(PREVIEW_GUIDS) do ReleaseTarget(guid) end
    layoutDirty = true
    if ns.OnPreviewStopped then ns.OnPreviewStopped() end
end

function ns.StartPreview()
    if previewActive or not ns.activeClass or (InCombatLockdown and InCombatLockdown()) then return false end
    previewActive = true
    local now = GetTime()
    local damage, utility, channels = {}, {}, {}
    for _, id in ipairs(SortedKeys(DAMAGE_SPELL_BASE_IDS)) do
        if not DRAIN_SPELL_IDS[id] then damage[#damage + 1] = id end
    end
    for _, id in ipairs(SortedKeys(CURSE_BASE_IDS)) do utility[#utility + 1] = id end
    for _, id in ipairs(SortedKeys(DRAIN_SPELL_IDS)) do channels[#channels + 1] = id end
    local level = UnitLevel("player") or 1
    local plans = {
        { damage[1], damage[2], damage[3], utility[1], health = 0.8,  dmg = 0.35 },
        { damage[1], damage[2], health = 0.45, dmg = 0.6 },
        { damage[1], channels[1], health = 0.2, dmg = 0.15 },
    }
    for i, guid in ipairs(PREVIEW_GUIDS) do
        local data = {
            name = ns.L["PREVIEW_NAME_" .. i], level = level + i - 1,
            frame = CreateTargetFrame(), dots = {}, preview = true,
            previewCurrent = (i == 1),
            previewPet = (i == 2) and UnitExists("pet") or nil,
            previewFocus = (i == 3),
            raidMark = (i == 2) and 8 or (i == 3) and 7 or nil,   -- skull, cross
            hasRaidMark = (i ~= 1),
        }
        local fractions = { 0.85, 0.55, 0.3, 0.95 }
        for n = 1, 4 do
            if plans[i][n] then AddPreviewDot(data, plans[i][n], fractions[n], now) end
        end
        data.frame.healthBar:SetValue(plans[i].health)
        data.frame.damageBar:SetMinMaxValues(0, 1200)
        data.frame.damageBar:SetValue(1200 * plans[i].dmg)
        activeTargets[guid] = data
        table.insert(targetOrder, guid)
    end
    layoutDirty = true
    return true
end

function ns.IsPreviewActive() return previewActive end

-- Developer hook (/dt debug keys): instance-mode keys, read only
function ns.DebugKeys()
    local out = {}
    local plate = FindPlate("target")
    out[#out + 1] = "target plate: " .. tostring(plate) .. " | cached key: " .. tostring(targetKeyValid and targetKeyCache) .. " | key now: " .. tostring(UnitKey("target"))
    for i = 1, 40 do
        local p = PLATE_UNITS[i]
        if UnitExists(p) or plateKey[p] then
            out[#out + 1] = "  " .. p .. " exists=" .. tostring(UnitExists(p)) .. " key=" .. tostring(plateKey[p])
        end
    end
    for _, key in ipairs(targetOrder) do
        local data = activeTargets[key]
        local n = 0
        for _ in pairs(data and data.dots or {}) do n = n + 1 end
        out[#out + 1] = "  block " .. tostring(key) .. " dots=" .. n
    end
    return out
end

-- Read-only snapshot for /dt debug (DoTimerForever_Debug.lua)
function ns.GetDebugState()
    return #targetOrder, #framePool, layoutDirty
end

-- Developer hook (/dt debug icon): try another focus icon live
function ns.SetFocusIconTexture(path)
    FOCUS_ICON = path
    for _, data in pairs(activeTargets) do data.frame.focusIcon:SetTexture(path) end
    for i = 1, #framePool do framePool[i].focusIcon:SetTexture(path) end
end

UpdateConfig()   -- defaults until ADDON_LOADED provides the saved settings
MainFrame:SetScript("OnUpdate", OnUpdate)

-- -------------------------------------------------------------------------
-- Events & Cast Listener
-- -------------------------------------------------------------------------
local EventFrame = CreateFrame("Frame")
EventFrame:RegisterEvent("ADDON_LOADED")
EventFrame:RegisterEvent("PLAYER_LOGIN")
EventFrame:RegisterEvent("UNIT_SPELLCAST_SENT")
EventFrame:RegisterEvent("UNIT_SPELLCAST_START")
EventFrame:RegisterEvent("UNIT_SPELLCAST_STOP")
EventFrame:RegisterEvent("UNIT_SPELLCAST_FAILED")
EventFrame:RegisterEvent("UNIT_SPELLCAST_INTERRUPTED")
EventFrame:RegisterEvent("UNIT_SPELLCAST_SUCCEEDED")
EventFrame:RegisterEvent("UNIT_SPELLCAST_CHANNEL_START")
EventFrame:RegisterEvent("UNIT_SPELLCAST_CHANNEL_STOP")
EventFrame:RegisterEvent("PLAYER_TARGET_CHANGED")
EventFrame:RegisterEvent("UNIT_HEALTH")
EventFrame:RegisterEvent("NAME_PLATE_UNIT_REMOVED")
EventFrame:RegisterEvent("NAME_PLATE_UNIT_ADDED")
EventFrame:RegisterEvent("PLAYER_REGEN_ENABLED")
EventFrame:RegisterEvent("PLAYER_REGEN_DISABLED")
EventFrame:RegisterEvent("PLAYER_FOCUS_CHANGED")
EventFrame:RegisterEvent("RAID_TARGET_UPDATE")
-- Pet events: unit-filtered when possible (UNIT_TARGET fires for every unit)
if EventFrame.RegisterUnitEvent then
    EventFrame:RegisterUnitEvent("UNIT_TARGET", "pet")
    EventFrame:RegisterUnitEvent("UNIT_PET", "player")
    EventFrame:RegisterUnitEvent("UNIT_PORTRAIT_UPDATE", "pet")
else
    EventFrame:RegisterEvent("UNIT_TARGET")
    EventFrame:RegisterEvent("UNIT_PET")
    EventFrame:RegisterEvent("UNIT_PORTRAIT_UPDATE")
end

local pendingCasts = {}

-- Applies the active profile (login, or profile switched / copied / reset)
local function ApplyProfile(atLogin)
    if not DoTimerForeverDB then DoTimerForeverDB = {} end
    -- 0.7.0 dev builds offered game textures: only DoTimer's own are kept
    local tex = DoTimerForeverDB.barTexture
    if tex and not tex:find("^Interface\\AddOns\\DoTimerForever\\media\\") then
        DoTimerForeverDB.barTexture = nil
    end
    ns.ApplyDefaults(DoTimerForeverDB)
    UpdateConfig()

    MainFrame:ClearAllPoints()
    MainFrame:SetPoint(
        DoTimerForeverDB.point or "CENTER",
        UIParent,
        DoTimerForeverDB.relPoint or "CENTER",
        DoTimerForeverDB.x or 0,
        DoTimerForeverDB.y or 0
    )
    MainFrame:SetScale(DoTimerForeverDB.scale or 1)

    -- Forced addon language (/dt lang), applied live to the options texts
    -- (ignored if this client cannot display it, e.g. Korean on a French client)
    local loc = DoTimerForeverDB.locale
    if loc and ns.IsLocaleSelectable(loc) then
        ns.SetLocale(loc)
        if ns.RefreshLocalizedTexts then ns.RefreshLocalizedTexts() end
    elseif not atLogin then
        ns.SetLocale(GetLocale())
        if ns.RefreshLocalizedTexts then ns.RefreshLocalizedTexts() end
    end

    UpdateAnchorVisual()
end

function ns.OnProfileChanged()
    ApplyProfile(false)
    DoTimerForever_RefreshUI()
    if ns.RefreshOptions then ns.RefreshOptions() end
end
local sentTargets = {}   -- castGUID -> destination name (UNIT_SPELLCAST_SENT)

EventFrame:SetScript("OnEvent", function(self, event, unit, castGUID, spellID)
    if event == "ADDON_LOADED" then
        if unit == "DoTimerForever" then
            ns.InitProfiles()   -- DoTimerForeverDB = this character's profile
            ApplyProfile(true)
        end
        return

    elseif event == "PLAYER_LOGIN" then
        -- Every edition addon is loaded now: pick the one of the player's class.
        -- No edition for this class: DoTimer stays dormant (hidden, no OnUpdate).
        local def, token = ns.GetActiveClass()
        if def then
            ActivateClass(def)
            UpdateConfig()          -- class option keys depend on the active class
            layoutDirty = true
        else
            ns.dormantClass = token
            ns.disabledEdition = ns.DisabledEditionTitle(token)
            MainFrame:Hide()
            if ns.disabledEdition then
                print("|cff9482c9DoTimer|r: " .. string.format(ns.L.OPT_DORMANT_DISABLED, ns.disabledEdition))
            end
        end
        if ns.ApplyClassToOptions then ns.ApplyClassToOptions(def) end
        return

    elseif event == "UNIT_SPELLCAST_SENT" then
        -- Arguments differ here: unit, destination name, castGUID, spellID
        local destName, sentGUID = castGUID, spellID
        if unit == "player" and sentGUID and not IsSecret(destName) and type(destName) == "string" and destName ~= "" then
            sentTargets[sentGUID] = destName
        end

    elseif event == "UNIT_SPELLCAST_START" then
        if unit == "player" and castGUID then
            local castUnit = CastUnit(sentTargets[castGUID])
            pendingCasts[castGUID] = castUnit and {
                guid = UnitKey(castUnit, castUnit ~= "target"),
                name = DisplayName(castUnit),
                level = ReadableLevel(castUnit),
                unit = castUnit,
            } or nil
        end

    elseif event == "UNIT_SPELLCAST_STOP" or event == "UNIT_SPELLCAST_FAILED" or event == "UNIT_SPELLCAST_INTERRUPTED" then
        if unit == "player" and castGUID then
            pendingCasts[castGUID] = nil
            sentTargets[castGUID] = nil
        end

    elseif event == "UNIT_SPELLCAST_SUCCEEDED" then
        if unit == "player" then
            local spellInfo = C_Spell and C_Spell.GetSpellInfo and C_Spell.GetSpellInfo(spellID)
            local spellName = spellInfo and spellInfo.name
            local texture = spellInfo and (spellInfo.iconID or spellInfo.originalIconID)

            local baseID = ResolveBaseID(spellID, spellName)
            if baseID then spellName = BaseSpellNames[baseID] or spellName end   -- one key for every rank

            if baseID and DRAIN_SPELL_IDS[baseID] then
                return   -- channels: tracked (and their destination read) on CHANNEL_START
            end

            local sentName = castGUID and sentTargets[castGUID]
            if castGUID then sentTargets[castGUID] = nil end

            if baseID and spellName then
                local pending = castGUID and pendingCasts[castGUID]
                local targetGUID, targetName, targetLevel, castUnit
                if pending and pending.guid then
                    targetGUID, targetName, targetLevel, castUnit = pending.guid, pending.name, pending.level, pending.unit
                else
                    castUnit = CastUnit(sentName)
                    if castUnit then
                        targetGUID, targetName, targetLevel = UnitKey(castUnit, castUnit ~= "target"), DisplayName(castUnit), ReadableLevel(castUnit)
                    end
                end

                if castGUID then
                    pendingCasts[castGUID] = nil
                end

                if not targetGUID and castUnit and UnitExists(castUnit) then NotifyHiddenTarget() end
                if targetGUID then
                    local periodicDmg, tooltipDuration = GetPeriodicDamage(spellID, baseID)
                    local duration, numTicks = ResolveDurationAndTicks(spellID, baseID, tooltipDuration)

                    if not activeTargets[targetGUID] then
                        table.insert(targetOrder, targetGUID)
                        activeTargets[targetGUID] = {
                            name = targetName,
                            level = targetLevel,
                            frame = CreateTargetFrame(targetName, targetLevel),
                            dots = {}
                        }
                    else
                        if targetLevel and targetLevel > 0 and (not activeTargets[targetGUID].level or activeTargets[targetGUID].level <= 0) then
                            activeTargets[targetGUID].level = targetLevel
                        end
                    end

                    ReviveTarget(activeTargets[targetGUID])
                    UpdateUnitHealth(castUnit)
                    UpdateRaidMark(castUnit)

                    -- Class exclusivity (Warlock: one Curse and one Bane per target)
                    for g = 1, #EXCLUSIVE_GROUPS do
                        local group = EXCLUSIVE_GROUPS[g]
                        if group[baseID] then
                            for activeName in pairs(activeTargets[targetGUID].dots) do
                                local activeBaseID = TrackedSpellNames[NormalizeName(activeName)]
                                if activeBaseID and group[activeBaseID] and activeName ~= spellName then
                                    activeTargets[targetGUID].dots[activeName] = nil
                                end
                            end
                        end
                    end

                    activeTargets[targetGUID].dots[spellName] = {
                        spellName = spellName,
                        duration = duration,
                        expiration = GetTime() + duration,
                        texture = texture,
                        baseID = baseID,
                        spellID = spellID,
                        ticks = numTicks,
                        totalDamage = periodicDmg,
                    }
                    RepositionFrames()
                end
            end
        end

    elseif event == "PLAYER_TARGET_CHANGED" then
        targetKeyValid = false
        local currentGUID = UnitKey("target")
        if currentGUID and activeTargets[currentGUID] then
            local lvl = ReadableLevel("target")
            if lvl and lvl > 0 and (not activeTargets[currentGUID].level or activeTargets[currentGUID].level <= 0) then
                activeTargets[currentGUID].level = lvl
            end
            UpdateUnitHealth("target")
            UpdateRaidMark("target")
            if CanVerifyDots() then VerifyUnitDots("target") end
        end
        RepositionFrames()

    elseif event == "UNIT_HEALTH" then
        if next(activeTargets) == nil then return end   -- fires constantly in groups
        if unit and IsDeadUnit(unit) then
            RemoveTarget(UnitKey(unit))
        elseif unit then
            UpdateUnitHealth(unit)
        end

    elseif event == "NAME_PLATE_UNIT_REMOVED" then
        if unit and IsDeadUnit(unit) then
            RemoveTarget(UnitKey(unit))
        elseif unit and plateKey[unit] then
            -- Instance mode: the plate is gone with the mob still alive. Its
            -- block can never be matched again (no readable identity), so it
            -- fades out now instead of lingering next to a duplicate.
            RemoveTarget(plateKey[unit])
        end
        if unit then ForgetPlate(unit) end   -- the token may go to another mob

    elseif event == "NAME_PLATE_UNIT_ADDED" then
        if unit then ForgetPlate(unit) end   -- new mob on this plate: new key
        UpdateRaidMark(unit)
        if CanVerifyDots() then VerifyUnitDots(unit) end

    elseif event == "RAID_TARGET_UPDATE" then
        ScanRaidMarks()

    elseif event == "UNIT_TARGET" then
        if unit == "pet" and next(activeTargets) ~= nil then layoutDirty = true end

    elseif event == "PLAYER_FOCUS_CHANGED" then
        if next(activeTargets) ~= nil then layoutDirty = true end
        UpdateRaidMark("focus")

    elseif event == "UNIT_PET" or event == "UNIT_PORTRAIT_UPDATE" then
        -- New or changed pet: portraits are redrawn on the next layout
        if (event == "UNIT_PET" and unit == "player") or (event == "UNIT_PORTRAIT_UPDATE" and unit == "pet") then
            petPortraitSerial = petPortraitSerial + 1
            if next(activeTargets) ~= nil then layoutDirty = true end
        end

    elseif event == "PLAYER_REGEN_DISABLED" then
        ns.StopPreview()   -- combat: real targets only

    elseif event == "PLAYER_REGEN_ENABLED" then
        local currentGUID = UnitKey("target")
        if not currentGUID or IsDeadUnit("target") then
            for i = #targetOrder, 1, -1 do
                local data = activeTargets[targetOrder[i]]
                if not (data and data.preview) then RemoveTarget(targetOrder[i]) end
            end
        end
        -- Debuffs readable again: drop the spells a reset enemy lost. Checked
        -- again shortly after, in case the game clears them a bit later.
        VerifyAllDots()
        if C_Timer and C_Timer.After then
            C_Timer.After(1, VerifyAllDots)
            C_Timer.After(3, VerifyAllDots)
        end

    elseif event == "UNIT_SPELLCAST_CHANNEL_START" then
        if unit == "player" then

            local spellInfo = C_Spell and C_Spell.GetSpellInfo and C_Spell.GetSpellInfo(spellID)
            local spellName = spellInfo and spellInfo.name
            local texture = spellInfo and (spellInfo.iconID or spellInfo.originalIconID)
            local baseID = ResolveBaseID(spellID, spellName)
            if baseID then spellName = BaseSpellNames[baseID] or spellName end   -- one key for every rank

            local sentName = castGUID and sentTargets[castGUID]
            if castGUID then sentTargets[castGUID] = nil end

            if baseID and DRAIN_SPELL_IDS[baseID] and spellName then
                local castUnit = CastUnit(sentName)
                local targetGUID = castUnit and UnitKey(castUnit, castUnit ~= "target")
                local targetName = castUnit and DisplayName(castUnit)
                local targetLevel = castUnit and ReadableLevel(castUnit)

                if not targetGUID and castUnit and UnitExists(castUnit) then NotifyHiddenTarget() end
                if targetGUID then
                    local duration = BASE_SPELL_DURATIONS[baseID] or 5
                    local _, _, _, startTimeMS, endTimeMS = UnitChannelInfo("player")
                    if startTimeMS and endTimeMS and endTimeMS > startTimeMS then
                        duration = (endTimeMS - startTimeMS) / 1000
                    end
                    local periodicDmg = GetPeriodicDamage(spellID, baseID)

                    if not activeTargets[targetGUID] then
                        table.insert(targetOrder, targetGUID)
                        activeTargets[targetGUID] = {
                            name = targetName,
                            level = targetLevel,
                            frame = CreateTargetFrame(targetName, targetLevel),
                            dots = {}
                        }
                    end

                    ReviveTarget(activeTargets[targetGUID])
                    UpdateUnitHealth(castUnit)
                    UpdateRaidMark(castUnit)

                    activeTargets[targetGUID].dots[spellName] = {
                        spellName = spellName,
                        duration = duration,
                        expiration = GetTime() + duration,
                        texture = texture,
                        baseID = baseID,
                        spellID = spellID,
                        totalDamage = periodicDmg,
                    }
                    RepositionFrames()
                end
            end
        end

    elseif event == "UNIT_SPELLCAST_CHANNEL_STOP" then
        if unit == "player" then
            local spellInfo = C_Spell and C_Spell.GetSpellInfo and C_Spell.GetSpellInfo(spellID)
            local spellName = spellInfo and spellInfo.name
            local stopBase = ResolveBaseID(spellID, spellName)
            if stopBase then spellName = BaseSpellNames[stopBase] or spellName end

            for guid, data in pairs(activeTargets) do
                for activeName, dotInfo in pairs(data.dots) do
                    if (spellName and activeName == spellName) or (dotInfo.baseID and DRAIN_SPELL_IDS[dotInfo.baseID]) then
                        data.dots[activeName] = nil
                        RepositionFrames()
                    end
                end
            end
        end
    end
end)

-- -------------------------------------------------------------------------
-- Slash Commands
-- -------------------------------------------------------------------------
SLASH_DOTIMERFOREVER1 = "/dt"
SLASH_DOTIMERFOREVER2 = "/dotimer"

SlashCmdList["DOTIMERFOREVER"] = function(msg)
    local cmd = msg and msg:lower():trim()
    local prefix = "|cff9482c9DoTimer|r |cff00aaff[Forever]|r: "

    if cmd == "lock" then
        if not DoTimerForeverDB then DoTimerForeverDB = {} end
        DoTimerForeverDB.locked = not DoTimerForeverDB.locked
        UpdateAnchorVisual()
        if DoTimerForeverDB.locked then
            DEFAULT_CHAT_FRAME:AddMessage(prefix .. "|cff00ff00" .. L.MSG_LOCKED .. "|r")
        else
            DEFAULT_CHAT_FRAME:AddMessage(prefix .. "|cffffff00" .. L.MSG_UNLOCKED .. "|r")
        end
    elseif cmd == "reset" then
        if not DoTimerForeverDB then DoTimerForeverDB = {} end
        DoTimerForeverDB.point = "CENTER"
        DoTimerForeverDB.relPoint = "CENTER"
        DoTimerForeverDB.x = 0
        DoTimerForeverDB.y = 0
        DoTimerForeverDB.locked = false

        MainFrame:ClearAllPoints()
        MainFrame:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
        UpdateAnchorVisual()

        DEFAULT_CHAT_FRAME:AddMessage(prefix .. "|cff00aaff" .. L.MSG_RESET .. "|r")
    elseif cmd == "lang" or cmd:find("^lang%s") then
        local arg = cmd:match("^lang%s+(%S+)")
        local codes = {}
        for code in pairs(ns.Locales) do
            if ns.IsLocaleSelectable(code) then codes[#codes + 1] = code end
        end
        table.sort(codes)
        local available = table.concat(codes, ", ") .. ", auto"

        if not arg then
            DEFAULT_CHAT_FRAME:AddMessage(prefix .. string.format(L.MSG_LANG_CURRENT, ns.activeLocale or GetLocale(), GetLocale(), available))
            return
        end

        local chosen
        if arg ~= "auto" then
            for _, code in ipairs(codes) do
                if code:lower() == arg then chosen = code break end
            end
            if not chosen then
                DEFAULT_CHAT_FRAME:AddMessage(prefix .. string.format(L.MSG_LANG_UNKNOWN, arg, available))
                return
            end
        end

        local used = ns.ChooseLocale(chosen)   -- nil = follow the game client
        DEFAULT_CHAT_FRAME:AddMessage(prefix .. string.format(L.MSG_LANG_SET, used))
    elseif (cmd == "debug" or cmd:find("^debug ")) and ns.RunDiagnostics then
        -- Developer tool, only present in the development folder
        -- (DoTimerForever_Debug.lua is not shipped): otherwise falls back to the help
        ns.RunDiagnostics(cmd:match("^debug%s+(.+)$"))
    elseif cmd == "opt" or cmd == "options" or cmd == "" then
        if DoTimerForever_ToggleOptions then
            DoTimerForever_ToggleOptions()
        end
    else
        DEFAULT_CHAT_FRAME:AddMessage(prefix .. L.HELP_TITLE)
        DEFAULT_CHAT_FRAME:AddMessage("  |cff9482c9/dt|r : " .. L.HELP_OPTIONS)
        DEFAULT_CHAT_FRAME:AddMessage("  |cff9482c9/dt lock|r : " .. L.HELP_LOCK)
        DEFAULT_CHAT_FRAME:AddMessage("  |cff9482c9/dt reset|r : " .. L.HELP_RESET)
        DEFAULT_CHAT_FRAME:AddMessage("  |cff9482c9/dt lang <code>|r : " .. L.HELP_LANG)
    end
end