-- =========================================================================
-- DoTimer Forever - Default settings (single source of truth)
-- Used by DoTimerForever.lua (ADDON_LOADED + settings cache) and by the
-- options menu (reset buttons). Loaded right after the locales.
-- =========================================================================

local _, ns = ...

ns.DEFAULTS = {
    point           = "CENTER",
    relPoint        = "CENTER",
    x               = 0,
    y               = 0,
    locked          = false,
    barLength       = 140,
    barHeight       = 14,      -- timer bar height (px); rows are barHeight + 2
    barTexture      = "Interface\\AddOns\\DoTimerForever\\media\\bar-smooth",
    growUp          = false,   -- true: new targets stack upwards from the anchor
    scale           = 1.0,

    displayMode     = "bars",       -- "bars" | "icons" (icons only, no progress bar)
    iconGrowth      = "horizontal", -- icons mode: "horizontal" (one row per target) | "vertical" (one column per target)
    columnGrowth    = "right",      -- vertical icons: new targets add columns to the "right" | "left"
    iconSize        = 28,           -- icons mode: icon size (px)
    iconSpacing     = 2,            -- icons mode: gap between icons (px)
    showSwipe       = true,         -- icons mode: cooldown swipe over the icon
    columnWidth     = 110,          -- vertical icons: width of each enemy column (name line), 40-300
    blinkPeriod     = 1.2,          -- icons mode: seconds per fade-out blink of the expiry warning (0.4-3)

    showIcons       = true,
    showNames       = true,
    showTimerText   = true,
    timerTenths     = "always", -- tenths of a second under 1 min: "always" | "below" (under tenthsBelow) | "never"
    tenthsBelow     = 5,        -- seconds (1-59), used by timerTenths = "below"
    showTicks       = true,
    showHealth      = true,
    showDamageBar   = true,
    trackDrains     = true,
    trackCurses     = true,
    instanceMode    = false,  -- experimental: follow hidden enemies (instances) by nameplate
    showUnitMarkers = true,   -- pet portrait / focus icon next to the enemy's name
    showRaidMarks   = true,   -- raid target icon (skull, cross...) next to the enemy's name

    expiryWarning   = true,
    expiryThreshold = 3,      -- seconds, spells without ticks only (DoTs warn on their last tick)

    nameColor       = { r = 1.00, g = 1.00, b = 1.00 },
    healthColor     = { r = 0.25, g = 0.85, b = 0.25 },
    damageColor     = { r = 0.85, g = 0.35, b = 1.00 },
    timerTextColor  = { r = 1.00, g = 1.00, b = 1.00 },
    dotColor        = { r = 0.58, g = 0.51, b = 0.79 },
    tickColor       = { r = 1.00, g = 0.96, b = 0.65 },
    warningColor    = { r = 1.00, g = 0.35, b = 0.20 },
    -- "locale" is intentionally absent: nil = Auto (follow the game client)
}

-- Every color setting (used by the settings cache and "Reset Colors")
ns.COLOR_KEYS = {
    "nameColor", "healthColor", "damageColor", "timerTextColor",
    "dotColor", "tickColor", "warningColor",
}

local function CopyValue(value)
    if type(value) == "table" then
        return { r = value.r, g = value.g, b = value.b }
    end
    return value
end

-- Returns a fresh copy of a default (colors are never shared by reference)
function ns.CopyDefault(key)
    return CopyValue(ns.DEFAULTS[key])
end

-- =========================================================================
-- Profiles (0.9.1): settings are saved per character.
-- DoTimerForeverProfiles = { profiles = { [name] = settings }, chars = { [player GUID] = name } }
-- The engine and the options keep using the global DoTimerForeverDB, which
-- points at the active profile's table. Every character starts with its own
-- profile ("Name (Class)"), copied from the settings shared by all
-- characters before 0.9.1, so nobody loses their setup.
-- =========================================================================
local function DeepCopy(value)
    if type(value) ~= "table" then return value end
    local copy = {}
    for k, v in pairs(value) do copy[k] = DeepCopy(v) end
    return copy
end
ns.DeepCopy = DeepCopy

local function Store()
    if type(DoTimerForeverProfiles) ~= "table" then DoTimerForeverProfiles = {} end
    local store = DoTimerForeverProfiles
    store.profiles = store.profiles or {}
    store.chars = store.chars or {}
    return store
end

-- Characters are told apart by their GUID: on Forever several characters can
-- share a name, and realm names are long. Profile names stay short.
function ns.CharKey()
    local guid = UnitGUID and UnitGUID("player")
    if type(guid) == "string" and guid ~= "" then return guid end
    local name = UnitName and UnitName("player") or "?"
    return name .. " - " .. ((GetRealmName and GetRealmName()) or "?")
end

local function DefaultProfileName(store)
    -- Forever characters have a first and a second name: UnitName("player")
    -- returns both ("Xunga", "Dotmaster")
    local first, second
    if UnitName then first, second = UnitName("player") end
    local name = first or "?"
    if type(second) == "string" and second ~= "" then name = name .. " " .. second end
    local className = UnitClass and UnitClass("player")
    local base = className and (name .. " (" .. className .. ")") or name
    local candidate, n = base, 2
    while store.profiles[candidate] do
        candidate = base .. " " .. n
        n = n + 1
    end
    return candidate
end

-- Called once at ADDON_LOADED; returns the active profile name
function ns.InitProfiles()
    local store = Store()
    if not store.migrated then
        -- Settings shared by every character up to 0.9.0 become the starting point
        if type(DoTimerForeverDB) == "table" then
            store.template = DeepCopy(DoTimerForeverDB)
            store.template.debugReport = nil
        end
        store.migrated = true
    end
    local key = ns.CharKey()
    local name = store.chars[key] or DefaultProfileName(store)
    if type(store.profiles[name]) ~= "table" then
        store.profiles[name] = store.template and DeepCopy(store.template) or {}
    end
    store.chars[key] = name
    ns.charKey = key
    DoTimerForeverDB = store.profiles[name]
    return name
end

function ns.CurrentProfile()
    return Store().chars[ns.charKey or ns.CharKey()]
end

function ns.ProfileNames()
    local list = {}
    for name in pairs(Store().profiles) do list[#list + 1] = name end
    table.sort(list)
    return list
end

local function Changed()
    if ns.OnProfileChanged then ns.OnProfileChanged() end
end

-- This character uses an existing profile (shared with others) or a new empty one
function ns.UseProfile(name)
    local store = Store()
    if type(store.profiles[name]) ~= "table" then store.profiles[name] = {} end
    store.chars[ns.charKey or ns.CharKey()] = name
    DoTimerForeverDB = store.profiles[name]
    Changed()
end

-- New profile starting from the current settings; false if the name is taken
function ns.NewProfile(name)
    local store = Store()
    if not name or name == "" or store.profiles[name] then return false end
    store.profiles[name] = DeepCopy(DoTimerForeverDB or {})
    store.profiles[name].debugReport = nil
    ns.UseProfile(name)
    return true
end

-- Replaces the current profile's settings with a copy of another profile
function ns.CopyProfile(source)
    local src = Store().profiles[source]
    if type(src) ~= "table" or src == DoTimerForeverDB then return false end
    wipe(DoTimerForeverDB)
    for k, v in pairs(DeepCopy(src)) do DoTimerForeverDB[k] = v end
    DoTimerForeverDB.debugReport = nil
    Changed()
    return true
end

-- Deletes a profile other than the current one; characters using it get
-- their own default profile at their next login
function ns.DeleteProfile(name)
    local store = Store()
    if not store.profiles[name] or name == ns.CurrentProfile() then return false end
    store.profiles[name] = nil
    for char, used in pairs(store.chars) do
        if used == name then store.chars[char] = nil end
    end
    return true
end

-- Back to the default settings for the current profile
function ns.ResetProfile()
    wipe(DoTimerForeverDB)
    Changed()
end

-- Fills every missing setting with its default; never overwrites user values
function ns.ApplyDefaults(db)
    for key, value in pairs(ns.DEFAULTS) do
        if db[key] == nil then
            db[key] = CopyValue(value)
        end
    end
end

-- =========================================================================
-- Class editions registry
-- Each edition addon (DoTimerForever_Warlock, DoTimerForever_Priest, ...) calls
-- the public function DoTimerForever_RegisterClass(classToken, definition) when
-- it loads; at PLAYER_LOGIN the engine uses the definition of the player's class.
-- Definition fields: see DoTimerForever_Warlock\Warlock.lua.
-- =========================================================================
ns.ClassDefs = {}

function ns.RegisterClass(token, def)
    if type(token) ~= "string" or type(def) ~= "table" then return end
    def.token = token
    ns.ClassDefs[token] = def
    -- Texts provided by the edition (option labels...), added to the locales
    -- without overriding the core's own keys
    if type(def.strings) == "table" and ns.Locales then
        for code, texts in pairs(def.strings) do
            local dst = ns.Locales[code]
            if dst and type(texts) == "table" then
                for key, text in pairs(texts) do
                    if dst[key] == nil then dst[key] = text end
                end
            end
        end
    end
end

-- Saved key of a class-specific option. The Warlock keeps the historical keys
-- (trackDrains, trackCurses) so existing settings survive; other classes get
-- their own (trackDrains_PRIEST...), so unticking an option on one class does
-- not change it on another.
function ns.ClassOptionKey(base)
    local def = ns.activeClass
    local token = def and def.token
    if not token or token == "WARLOCK" then return base end
    return base .. "_" .. token
end

-- Public entry point for the edition addons (the private ns is not shared between addons)
DoTimerForever_RegisterClass = ns.RegisterClass

-- Definition of the player's class, or nil if no edition is installed/enabled for it
-- Edition addon of a class installed but not loaded (disabled for this
-- character): returns its short title ("Warlock Edition"), else nil.
function ns.DisabledEditionTitle(token)
    if not token or not C_AddOns or not C_AddOns.GetAddOnInfo then return nil end
    local addon = "DoTimerForever_" .. token:sub(1, 1) .. token:sub(2):lower()
    if C_AddOns.DoesAddOnExist and not C_AddOns.DoesAddOnExist(addon) then return nil end
    local ok, name, title, _, _, reason = pcall(C_AddOns.GetAddOnInfo, addon)
    if not ok or not name or reason == "MISSING" then return nil end
    if C_AddOns.IsAddOnLoaded and C_AddOns.IsAddOnLoaded(addon) then return nil end
    title = (title or addon):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
    return title:match("%- (.+)$") or title
end

function ns.GetActiveClass()
    local token
    if UnitClass then
        local _, classToken = UnitClass("player")
        token = classToken
    end
    return token and ns.ClassDefs[token], token
end
