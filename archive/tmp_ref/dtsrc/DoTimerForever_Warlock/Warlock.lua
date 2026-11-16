-- =========================================================================
-- DoTimer Forever - Warlock Edition: spell data and class rules
-- Separate addon (depends on DoTimerForever). Everything specific to the Warlock
-- lives here; the core engine only reads the definition registered below. Values measured on Forever are
-- commented with their source (combat log / Wowhead Forever / in-game check).
-- =========================================================================

if not DoTimerForever_RegisterClass then return end   -- core missing or too old

local TRACKED_SPELL_IDS = {
    [172]     = true, -- Corruption
    [980]     = true, -- Curse of Agony / Bane of Agony
    [348]     = true, -- Immolate
    [18265]   = true, -- Siphon Life
    [1490]    = true, -- Curse of the Elements
    [702]     = true, -- Curse of Weakness
    [704]     = true, -- Curse of Recklessness
    [1714]    = true, -- Curse of Tongues
    [18223]   = true, -- Curse of Exhaustion
    [689]     = true, -- Drain Life
    [5138]    = true, -- Drain Mana
    [1120]    = true, -- Drain Soul
    [1316697] = true, -- Wrack (WoW Forever)
}

local DAMAGE_SPELL_BASE_IDS = {
    [172]     = true, -- Corruption
    [980]     = true, -- Agony
    [348]     = true, -- Immolate
    [18265]   = true, -- Siphon Life
    [689]     = true, -- Drain Life
    [1120]    = true, -- Drain Soul
    [1316697] = true, -- Wrack
}

local DRAIN_SPELL_IDS = {
    [689]     = true, -- Drain Life
    [5138]    = true, -- Drain Mana
    [1120]    = true, -- Drain Soul
    [1316697] = true, -- Wrack
}
 
local CURSE_BASE_IDS = {
    [1490]  = true, -- Curse of the Elements
    [702]   = true, -- Curse of Weakness
    [704]   = true, -- Curse of Recklessness
    [1714]  = true, -- Curse of Tongues
    [18223] = true, -- Curse of Exhaustion
}


local BANE_BASE_IDS = {
    [980]   = true,
    [80240] = true,
}

local SPECIFIC_RANK_DURATIONS = {
    [172]  = 12, -- Corruption (Rank 1)
    [6222] = 15, -- Corruption (Rank 2)
}

local SPECIFIC_RANK_TICKS = {
    [172]  = 4,  -- Corruption Rank 1 (12s / 3s)
    [6222] = 5,  -- Corruption Rank 2 (15s / 3s)
}

local BASE_SPELL_DURATIONS = {
    [172]     = 18,
    [980]     = 24,
    [348]     = 15,
    [18265]   = 30,
    [1490]    = 300,
    [702]     = 120,
    [704]     = 120,
    [1714]    = 30,
    [18223]   = 12,   -- Curse of Exhaustion: 12 s on Forever (Wowhead, checked in game 2026-10-18)
    [689]     = 5,
    [5138]    = 5,
    [1120]    = 15,
    [1316697] = 6,
}

local SPELL_NUM_TICKS = {
    [172]     = 6,  -- Corruption (Rank 3+)
    [980]     = 12, -- Agony
    [348]     = 5,  -- Immolate
    [18265]   = 10, -- Siphon Life
    [689]     = 5,  -- Drain Life
    [5138]    = 5,  -- Drain Mana
    [1120]    = 5,  -- Drain Soul
    [1316697] = 6,  -- Wrack
}

-- Fallback totals, used only when the tooltip cannot be parsed.
-- Measured on Forever (combat log, 2026-10-10): Corruption r2 75 (5 x 15),
-- Immolate r2 periodic 30 (5 x 6); 2026-10-11: Agony r1 72 (4x3 + 4x6 + 4x9),
-- Drain Soul r1 85 (5 x 17, one tick every 3 s). Other ranks: Classic values.
local BASE_RANK_DAMAGE = {
    [172]     = 40,   [6222]    = 75,   [6223]    = 222,  [7648]    = 324,
    [11671]   = 486,  [11672]   = 666,  [25311]   = 822,
    [980]     = 72,   [1014]    = 180,  [6217]    = 324,  [11711]   = 504,
    [11712]   = 780,  [11713]   = 1044,
    [348]     = 20,   [707]     = 30,   [1094]    = 90,   [2941]    = 165,
    [11665]   = 255,  [11667]   = 365,  [11668]   = 510,  [25309]   = 275,  -- Immolate r8 (Forever tooltip: 275 over 15 s)
    [18265]   = 150,  [18879]   = 220,  [18880]   = 330,  [18881]   = 450,
    [1120]    = 85,
    [1316697] = 216,  -- Wrack: 36 every 1 sec for 6 sec (fallback if tooltip parsing fails)
}

-- Spells whose damage grows over their duration: relative weight of each tick.
-- Curse/Bane of Agony on Forever (combat log, 2026-10-11): 12 ticks every 2 s,
-- base 3/3/3/3, 6/6/6/6, 9/9/9/9 -> weights 1:2:3. A recast restarts the ramp.
local RAMP_TICK_WEIGHTS = {
    [980] = { 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3 },
}

-- Spells whose Classic ID does not exist on Forever: the localized name is read
-- from a Forever ID instead (the Classic ID stays the internal key everywhere).
-- Curse of the Elements: 1490 is unknown to the Forever client (checked in game
-- 2026-10-18), ranks are 440892 / 1311676 / 1311677 / 1311680.
local NAME_SOURCE_IDS = {
    [1490] = { 1490, 440892, 1311676, 1311677, 1311680 },
}


-- Every rank of every tracked spell -> its base ID. The engine matches the cast
-- spell ID here first, the name second: Forever names are not consistent between
-- ranks (frFR: Bane of Agony r1 "Plaie d'agonie", r2+ with a typographic apostrophe,
-- checked in game 2026-11-08), so name matching alone missed every rank >= 2.
-- Rank IDs from Wowhead Forever (claude/forever-warlock-spells.md).
local RANK_BASE_IDS = {}
local RANKS = {
    [172]     = { 172, 6222, 6223, 7648, 11671, 11672, 25311 },             -- Corruption
    [980]     = { 980, 1014, 6217, 11711, 11712, 11713 },                   -- Bane of Agony
    [348]     = { 348, 707, 1094, 2941, 11665, 11667, 11668, 25309 },       -- Immolate
    [18265]   = { 18265, 18879, 18880, 18881 },                             -- Siphon Life
    [1490]    = { 1490, 440892, 1311676, 1311677, 1311680 },                -- Curse of the Elements (Forever IDs)
    [702]     = { 702, 1108, 6205, 7646, 11707, 11708 },                    -- Curse of Weakness
    [704]     = { 704, 7658, 7659, 11717 },                                 -- Curse of Recklessness
    [1714]    = { 1714, 11719 },                                            -- Curse of Tongues
    [18223]   = { 18223 },                                                  -- Curse of Exhaustion
    [689]     = { 689, 699, 709, 7651, 11699, 11700 },                      -- Drain Life
    [5138]    = { 5138, 6226, 11703, 11704 },                               -- Drain Mana
    [1120]    = { 1120, 8288, 8289, 11675 },                                -- Drain Soul
    [1316697] = { 1316697 },                                                -- Wrack
}
for base, ids in pairs(RANKS) do
    for i = 1, #ids do RANK_BASE_IDS[ids[i]] = base end
end

DoTimerForever_RegisterClass("WARLOCK", {
    tracked        = TRACKED_SPELL_IDS,       -- base IDs tracked (any rank, matched by name)
    damage         = DAMAGE_SPELL_BASE_IDS,   -- spells feeding the damage forecast
    channels       = DRAIN_SPELL_IDS,         -- channeled spells (option "Track Drains")
    utility        = CURSE_BASE_IDS,          -- utility debuffs, no ticks (option "Track Curses")
    exclusive      = { CURSE_BASE_IDS, BANE_BASE_IDS }, -- one spell of each group per target
    rankDurations  = SPECIFIC_RANK_DURATIONS,
    rankTicks      = SPECIFIC_RANK_TICKS,
    durations      = BASE_SPELL_DURATIONS,
    ticks          = SPELL_NUM_TICKS,
    fallbackDamage = BASE_RANK_DAMAGE,
    ramps          = RAMP_TICK_WEIGHTS,
    nameSources    = NAME_SOURCE_IDS,
    ranks          = RANK_BASE_IDS,           -- every rank ID -> base ID (matched before the name)
    hasPet         = true,                    -- pet portrait marker (Imp, Voidwalker...)
    labels = {                                -- option labels (core locale keys)
        channels = "OPT_DRAINS", channelsTip = "OPT_DRAINS_TIP",
        utility  = "OPT_CURSES", utilityTip  = "OPT_CURSES_TIP",
    },
})
