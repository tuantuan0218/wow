-- =========================================================================
-- DoTimer Forever - Priest Edition: spell data and class rules (Shadow)
-- Separate addon (depends on DoTimerForever). Everything specific to the Priest
-- lives here; the core engine only reads the definition registered below.
-- Source: Wowhead Forever (spell list + tooltips, 2026-10-18). NOT yet measured
-- in game: durations, ticks and damage must be checked with the combat log.
-- =========================================================================

if not DoTimerForever_RegisterClass then return end   -- core missing or too old

-- Base IDs (rank 1 or the only rank). Every rank is matched by spell name.
local TRACKED_SPELL_IDS = {
    [589]    = true, -- Shadow Word: Pain (lvl 4)
    [2944]   = true, -- Devouring Plague (lvl 20, all priests on Forever)
    [402668] = true, -- Vampiric Touch (rune)
    [425204] = true, -- Void Plague (rune)
    [15407]  = true, -- Mind Flay (talent, channel)
    [413259] = true, -- Mind Sear (rune, channel)
    [9035]   = true, -- Hex of Weakness (lvl 10, all priests on Forever)
    [15286]  = true, -- Vampiric Embrace (talent)
}

local DAMAGE_SPELL_BASE_IDS = {
    [589]    = true,
    [2944]   = true,
    [402668] = true,
    [425204] = true,
    [15407]  = true,
    [413259] = true,
}

-- Channeled spells (option "Track Channels")
local CHANNEL_SPELL_IDS = {
    [15407]  = true, -- Mind Flay
    [413259] = true, -- Mind Sear
}

-- Utility debuffs without ticks (option "Track Hexes")
local UTILITY_SPELL_IDS = {
    [9035]  = true, -- Hex of Weakness
    [15286] = true, -- Vampiric Embrace
}

local BASE_SPELL_DURATIONS = {
    [589]    = 18,
    [2944]   = 24,
    [402668] = 15,
    [425204] = 18,
    [15407]  = 3,
    [413259] = 6,
    [9035]   = 120,
    [15286]  = 30,
}

local SPELL_NUM_TICKS = {
    [589]    = 6,  -- every 3 s
    [2944]   = 8,  -- every 3 s
    [402668] = 5,  -- every 3 s
    [425204] = 6,  -- every 3 s
    [15407]  = 3,  -- every 1 s
    [413259] = 6,  -- every 1 s
}

-- Fallback totals (Wowhead Forever tooltips), used only when the in-game tooltip
-- cannot be parsed. Rune spells scale with level: tooltip only.
local BASE_RANK_DAMAGE = {
    -- Shadow Word: Pain r1-r8
    [589]   = 30,  [594]   = 60,  [970]   = 108, [992]   = 180,
    [2767]  = 288, [10892] = 426, [10893] = 582, [10894] = 762,
    -- Devouring Plague r1-r6
    [2944]  = 128, [19276] = 232, [19277] = 344, [19278] = 488, [19279] = 656, [19280] = 848,
    -- Mind Flay r1-r6
    [15407] = 63,  [17311] = 102, [17312] = 153, [17313] = 225, [17314] = 294, [18807] = 390,
}

-- Option labels, in every language of the addon
local STRINGS = {
    enUS = { OPT_PRIEST_CHANNELS = "Track Channels", OPT_PRIEST_UTILITY = "Track Hexes", OPT_PRIEST_UTILITY_TIP = "Tracks utility debuffs: %s." },
    frFR = { OPT_PRIEST_CHANNELS = "Suivre les canalisations", OPT_PRIEST_UTILITY = "Suivre les maléfices", OPT_PRIEST_UTILITY_TIP = "Suit les affaiblissements utilitaires : %s." },
    deDE = { OPT_PRIEST_CHANNELS = "Kanalisierungen verfolgen", OPT_PRIEST_UTILITY = "Verhexungen verfolgen", OPT_PRIEST_UTILITY_TIP = "Verfolgt Schwächungszauber: %s." },
    esES = { OPT_PRIEST_CHANNELS = "Seguir canalizaciones", OPT_PRIEST_UTILITY = "Seguir maleficios", OPT_PRIEST_UTILITY_TIP = "Sigue los perjuicios de utilidad: %s." },
    itIT = { OPT_PRIEST_CHANNELS = "Traccia canalizzazioni", OPT_PRIEST_UTILITY = "Traccia malefici", OPT_PRIEST_UTILITY_TIP = "Traccia le penalità di utilità: %s." },
    ruRU = { OPT_PRIEST_CHANNELS = "Отслеживать поддерживаемые", OPT_PRIEST_UTILITY = "Отслеживать сглазы", OPT_PRIEST_UTILITY_TIP = "Отслеживает ослабляющие эффекты: %s." },
    koKR = { OPT_PRIEST_CHANNELS = "정신 집중 주문 추적", OPT_PRIEST_UTILITY = "사술 추적", OPT_PRIEST_UTILITY_TIP = "약화 효과를 추적합니다: %s." },
}

DoTimerForever_RegisterClass("PRIEST", {
    tracked        = TRACKED_SPELL_IDS,
    damage         = DAMAGE_SPELL_BASE_IDS,
    channels       = CHANNEL_SPELL_IDS,
    utility        = UTILITY_SPELL_IDS,
    exclusive      = {},                      -- no known exclusivity rule
    durations      = BASE_SPELL_DURATIONS,
    ticks          = SPELL_NUM_TICKS,
    fallbackDamage = BASE_RANK_DAMAGE,
    hasPet         = false,                   -- no permanent pet: focus icon only
    labels = {
        channels = "OPT_PRIEST_CHANNELS", channelsTip = "OPT_DRAINS_TIP",   -- "Tracks channeled spells: %s."
        utility  = "OPT_PRIEST_UTILITY",  utilityTip  = "OPT_PRIEST_UTILITY_TIP",
    },
    strings        = STRINGS,
})
