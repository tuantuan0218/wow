-- =========================================================================
-- DoTimer Forever - Locale: enUS (reference / fallback)
-- Must be the FIRST file listed in the .toc.
-- Every key used in the addon MUST exist here; other locales only override.
-- =========================================================================

local _, ns = ...

-- -------------------------------------------------------------------------
-- Locale registry
-- Every locale file fills its own table via ns.NewLocale(code). All locales
-- stay in memory (a few KB) so the language can be switched live with
-- /dt lang <code>, without changing the game client language.
-- -------------------------------------------------------------------------
local locales = {}
ns.Locales = locales

function ns.NewLocale(code, ...)
    local t = {}
    locales[code] = t
    for i = 1, select("#", ...) do      -- aliases (e.g. esMX shares esES)
        locales[(select(i, ...))] = t
    end
    return t
end

local base = ns.NewLocale("enUS")
local active   -- resolved on first use, once every locale file is loaded

-- Client locales whose fonts contain CJK glyphs. Other clients cannot display
-- Korean/Chinese text, so locales flagged REQUIRES_CJK_FONT are hidden there.
local CJK_CLIENTS = { koKR = true, zhCN = true, zhTW = true }

-- Can this locale be chosen (dropdown, /dt lang, saved choice) on this client?
function ns.IsLocaleSelectable(code)
    local t = code and locales[code]
    if not t then return false end
    if t.REQUIRES_CJK_FONT and not CJK_CLIENTS[GetLocale()] then return false end
    return true
end

-- Activates a locale (unknown code -> enUS). Returns the code actually used.
function ns.SetLocale(code)
    local t = locales[code]
    if not t then code, t = "enUS", base end
    active = t
    ns.activeLocale = code
    -- Parser order: active language, then real client language, then English
    ns.PARSE_LOCAL = t.PARSE
    local client = locales[GetLocale()]
    ns.PARSE_CLIENT = (client and client ~= t) and client.PARSE or nil
    return code
end

-- Proxy used by the addon: active locale -> enUS -> key itself
-- (a missing key shows its name in-game instead of raising
-- "attempt to concatenate a nil value").
ns.L = setmetatable({}, {
    __index = function(_, key)
        if not active then ns.SetLocale(GetLocale()) end
        local v = active[key]
        if v == nil then v = base[key] end
        if v == nil then v = tostring(key) end
        return v
    end,
})

local L = base

-- -------------------------------------------------------------------------
-- Chat / Slash commands
-- -------------------------------------------------------------------------
L.MSG_LOCKED         = "Anchor locked and hidden."
L.MSG_UNLOCKED       = "Anchor unlocked and visible."
L.MSG_RESET          = "Position reset to screen center (unlocked)."
L.HELP_TITLE         = "Help & Commands"
L.HELP_OPTIONS       = "Open options menu"
L.HELP_LOCK          = "Lock/unlock the anchor (toggle frame visibility)"
L.HELP_RESET         = "Reset anchor position to center"
L.HELP_LANG          = "Force the addon language (auto = game client language)"
L.MSG_LANG_SET       = "Addon language: %s"
L.MSG_LANG_UNKNOWN   = "Unknown language \"%s\". Available: %s"
L.MSG_LANG_CURRENT   = "Current addon language: %s (client: %s). Available: %s"

-- -------------------------------------------------------------------------
-- Options: checkboxes
-- -------------------------------------------------------------------------
L.OPT_LOCK           = "Lock Frame"
L.OPT_LOCK_TIP       = "Locks the anchor frame in place and hides its background."
L.OPT_NAMES          = "Show Names"
L.OPT_NAMES_TIP      = "Displays target name and level headers above active timer bars."
L.OPT_HEALTH         = "Show Health Bar"
L.OPT_HEALTH_TIP     = "Displays a real-time native health bar under the target name."
L.OPT_DAMAGE         = "Show Damage Bar"
L.OPT_DAMAGE_TIP     = "Forecasts remaining periodic damage from active DoTs. When this bar exceeds the health bar, DoTs will finish the target."
L.OPT_TIMER          = "Show Time Left"
L.OPT_TIMER_TIP      = "Displays remaining duration in seconds on the right side of the timer bars."
L.OPT_TICKS          = "Show Spell Ticks"
L.OPT_TICKS_TIP      = "Draws periodic tick divider marks across active timer bars."
L.OPT_ICONS          = "Show Spell Icons"
L.OPT_ICONS_TIP      = "Displays spell texture icons beside active timer bars."
L.OPT_DRAINS         = "Track Drains"
L.OPT_DRAINS_TIP     = "Tracks channeled spells: %s."   -- %s = spell names from the client
L.OPT_CURSES         = "Track Curses"
L.OPT_CURSES_TIP     = "Tracks curses: %s."     -- %s = spell names from the client
L.OPT_MARKERS        = "Pet & Focus Icons"
L.OPT_MARKERS_TIP    = "Shows your pet's portrait next to the enemy your pet is attacking, and a focus icon next to your focus target. Requires \"Show Names\"."
L.OPT_MARKERS_FOCUS  = "Show Focus Icon"
L.OPT_MARKERS_FOCUS_TIP = "Shows a focus icon next to your focus target. Requires \"Show Names\"."
L.OPT_RAID_MARKS     = "Raid Target Icons"
L.OPT_RAID_MARKS_TIP = "Shows the raid target icon (skull, cross...) next to the enemy's name, to tell apart enemies with the same name. Requires \"Show Names\"."
L.OPT_DORMANT       = "No DoTimer edition is enabled for this class."
L.OPT_DORMANT_DISABLED = "%s is installed but disabled for this character: enable it in the AddOns list, then reload (/reload)."
L.MSG_HIDDEN_TARGETS = "inside instances enemies are hidden from addons: DoTimer follows them through their nameplates. Show enemy nameplates (V key) to track your DoTs here."
L.MSG_HIDDEN_OFF   = "inside instances enemies are hidden from addons, so DoT tracking is paused here. You can try the experimental Dungeon mode in the options."
L.OPT_INSTANCE_MODE = "Dungeon mode\n|cffff4040(experimental)|r"
L.OPT_INSTANCE_MODE_TIP = "Inside dungeons and raids the server hides enemies from addons, so DoTimer cannot tell them apart. This mode follows them through their nameplates instead.\n\nKeep enemy nameplates shown (V key). If an enemy's nameplate disappears (for example when you target a mob far away), its block is removed and a new DoT on it starts a new block.\n\nExperimental: feedback welcome!"
L.OPT_PREVIEW       = "Preview with sample targets"
L.OPT_PREVIEW_TIP   = "Shows sample targets with your class spells while this window is open, to try sizes, colors and textures. Turned off in combat."
L.PREVIEW_NAME_1    = "Corrupted Sentinel of the Forgotten Depths"
L.PREVIEW_NAME_2    = "Starving Wolf"
L.PREVIEW_NAME_3    = "Training Dummy"

-- Options tabs / Appearance & Layout (0.7.0)
L.TAB_GENERAL        = "General"
L.TAB_LAYOUT         = "Layout"
L.TAB_BARS           = "Bars"
L.TAB_ICONS          = "Icons"
L.TAB_PROFILES       = "Profiles"
L.PROF_CURRENT       = "Profile of this character"
L.PROF_HELP          = "Each character has its own profile, named after it. Pick another character's profile to share its settings (changes then apply to both), or copy its settings below to start from them."
L.PROF_NEW           = "New profile (from the current settings)"
L.PROF_CREATE        = "Create"
L.PROF_OTHER         = "Another profile"
L.PROF_COPY          = "Copy its settings here"
L.PROF_DELETE        = "Delete"
L.PROF_RESET         = "Reset this profile"
L.PROF_CONFIRM       = "Confirm?"
L.PROF_PICK          = "choose a profile"
L.PROF_USING         = "now using the profile “%s”."
L.PROF_EXISTS        = "a profile named “%s” already exists."
L.PROF_COPIED        = "settings copied from “%s”."
L.PROF_DELETED       = "profile “%s” deleted."
L.PROF_RESET_DONE    = "profile reset to the default settings."
L.MODE_INACTIVE_BARS = "Bars style not in use: choose the style in the Layout tab."
L.MODE_INACTIVE_ICONS = "Icons style not in use: choose the style in the Layout tab."
L.OPT_BAR_HEIGHT     = "Bar Height"
L.OPT_BAR_HEIGHT_TIP = "Height of the timer bars, in pixels."
L.OPT_EXACT_TIP      = "Type an exact value and press Enter."
L.OPT_TEXTURE        = "Bar Texture"
L.OPT_TEXTURE_TIP    = "Texture of the timer bars. Textures from LibSharedMedia are listed too when another addon provides it."
L.OPT_GROWTH         = "Stack Direction"
L.OPT_GROWTH_DOWN    = "Downwards"
L.OPT_GROWTH_UP      = "Upwards"
L.OPT_GROWTH_TIP     = "Where new enemies are added: below the anchor (downwards) or above it (upwards)."
L.OPT_DISPLAY        = "Display Style"
L.OPT_DISPLAY_BARS   = "Bars"
L.OPT_DISPLAY_ICONS  = "Icons"
L.OPT_DISPLAY_TIP    = "Bars: a timer bar per spell. Icons: only the spell icon with its time left underneath, the next spell to drop off first."
L.OPT_ICON_GROWTH    = "Icon Growth"
L.OPT_ICON_GROWTH_H  = "Horizontal"
L.OPT_ICON_GROWTH_V  = "Vertical"
L.OPT_ICON_GROWTH_TIP = "Horizontal: one row of icons per enemy, enemies stacked with Stack Direction. Vertical: one column of icons per enemy."
L.OPT_COLUMN_GROWTH  = "Column Direction"
L.OPT_COLUMN_RIGHT   = "Right"
L.OPT_COLUMN_LEFT    = "Left"
L.OPT_COLUMN_GROWTH_TIP = "Vertical icons: whether new enemies add a column to the right or to the left of the anchor."
L.OPT_COLUMN_WIDTH     = "Column Width"
L.OPT_COLUMN_WIDTH_TIP = "Vertical icons: width of each enemy column. Wider columns show more of the enemy's name."
L.OPT_ICON_SIZE      = "Icon Size"
L.OPT_ICON_SIZE_TIP  = "Size of the spell icons in Icons mode, in pixels."
L.OPT_ICON_SPACING   = "Icon Spacing"
L.OPT_ICON_SPACING_TIP = "Gap between icons in Icons mode, in pixels."
L.OPT_ICON_BLINK     = "Blink Interval (s)"
L.OPT_ICON_BLINK_TIP = "Icons mode, Expiry Warning: seconds for each blink, from opaque to faded. Higher is slower."
L.OPT_ICON_SWIPE     = "Cooldown Swipe"
L.OPT_ICON_SWIPE_TIP = "Darkens each icon clockwise as its time runs out."
L.TEX_SMOOTH         = "Smooth"
L.TEX_GLOSS          = "Gloss"
L.TEX_ROUND          = "Round"
L.TEX_BEVEL          = "Bevel"
L.TEX_FLAT           = "Flat"
L.TEX_MINIMAL        = "Minimal"

-- -------------------------------------------------------------------------
-- Options: sliders
-- -------------------------------------------------------------------------
L.OPT_BAR_LENGTH     = "Block Width"
L.OPT_BAR_LENGTH_TIP = "Width of each enemy block: timer bars, and the name, health and damage lines above them (icons in a row too)."
L.OPT_SCALE          = "Scale"
L.OPT_SCALE_TIP      = "Scales the entire tracker frame proportionally."
L.OPT_TENTHS         = "Tenths of a Second"
L.OPT_TENTHS_ALWAYS  = "Always"
L.OPT_TENTHS_BELOW   = "Below the threshold"
L.OPT_TENTHS_NEVER   = "Never"
L.OPT_TENTHS_TIP     = "Time left under one minute: \"42.3s\" with tenths, \"43s\" without. \"Below the threshold\" shows whole seconds, then tenths for the last seconds."
L.OPT_TENTHS_TIME    = "Tenths Threshold (s)"
L.OPT_TENTHS_TIME_TIP = "With \"Below the threshold\": tenths of a second are shown from this time left."

-- -------------------------------------------------------------------------
-- Options: colors
-- -------------------------------------------------------------------------
L.COLOR_PICKER       = "Color Picker"
L.OPT_DOT_COLOR      = "DoT Timer Bars"
L.COLOR_NAME_TIP     = "Click to change the target name text color."
L.COLOR_HEALTH_TIP   = "Click to change the target health bar color."
L.COLOR_DAMAGE_TIP   = "Click to change the pending damage forecast bar color."
L.COLOR_TIMER_TIP    = "Click to change the time remaining text color."
L.COLOR_TICKS_TIP    = "Click to change the tick mark divider color."
L.COLOR_DOT_TIP      = "Click to change the main DoT timer bar color."

-- Expiry warning
L.OPT_WARN           = "Expiry Warning"
L.OPT_WARN_TIP       = "Changes the bar color and makes it pulse when a DoT enters its last tick, or during the last seconds of a Curse, so you know when to recast. In Icons mode the icon blinks and fades away instead, starting at the threshold below for every spell. Channeled drains are not affected."
L.OPT_WARN_TIME      = "No-Tick Threshold (s)"
L.OPT_WARN_TIME_TIP  = "For Curses (no ticks): number of seconds before expiry when the warning starts. DoTs always warn on their last tick (in Icons mode, every spell uses this threshold)."
L.COLOR_WARN_TIP     = "Click to change the expiry warning color."

-- -------------------------------------------------------------------------
-- Options: buttons
-- -------------------------------------------------------------------------
L.BTN_RESET_POS      = "Reset Position"
L.BTN_RESET_COLORS   = "Reset Colors"
L.BTN_CLOSE          = "Close"

-- Game settings page (Esc > Options > AddOns)
L.SETTINGS_DESC      = "Multi-target DoT, debuff and channel tracker for WoW Forever, with class editions (Warlock, Shadow Priest). All settings are in the DoTimer window: colors, displayed elements, bar size, expiry warning and language."
L.BTN_OPEN_OPTIONS   = "Open DoTimer options"
L.SETTINGS_COMMANDS  = "Slash commands"

-- -------------------------------------------------------------------------
-- Language selector (LANGUAGE_NAME is shown in its own language in the list)
-- -------------------------------------------------------------------------
L.LANGUAGE_NAME      = "English"
L.OPT_LANGUAGE       = "Language"
L.OPT_LANGUAGE_TIP   = "Language of the addon interface. Auto follows the game client language."
L.OPT_LANG_AUTO      = "Auto (%s)"   -- %s = client language name

-- -------------------------------------------------------------------------
-- Tooltip damage parser (used by GetPeriodicDamage)
-- Stored as L.PARSE in each locale table (never displayed).
--   periodic : { pattern, amountIdx, intervalIdx }  -> amount * floor(duration / interval)
--   duration : patterns capturing the total duration in seconds (used with periodic)
--   total    : { pattern, amountIdx, durationIdx }  -> amount as-is
-- Idx = which capture (1 or 2) holds the value, since word order varies by language.
-- Order tried: active (possibly forced) language, client language, then English
-- (custom server spells such as Wrack often keep an English description).
-- Non-breaking spaces are normalized to regular spaces before matching.
--   Corruption : "causing 40 Shadow damage over 12 sec."
--   Siphon Life: "Transfers 15 health from the target to the caster every 3 sec. Lasts 30 sec."
--   Wrack      : "inflicting 36 Shadow damage every 1 sec and ... by 10% for 6 sec."
-- Units are matched as " s" so "sec", "second" and the Beta hybrid "Lasts 30 s." all work.
-- -------------------------------------------------------------------------
L.PARSE = {
    periodic = {
        { "(%d+)[^%d]-every (%d+) s", 1, 2 },
    },
    duration = { "[Ll]asts (%d+) s", "for (%d+) s" },
    total = {
        { "(%d+)[^%d]-over (%d+) s", 1, 2 },
    },
}
ns.PARSE_EN = L.PARSE
