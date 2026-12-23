-- Warlock FA pack builder (issue #6) — runs inside lupa Lua 5.1 with real libs.
-- Inputs (globals set by Python): LIBSTUB, LIBDEFLATE, LIBSERIALIZE, PACKPATH, OUTPATH
strmatch = string.match; strgmatch = string.gmatch; strgsub = string.gsub
strlower = string.lower; strupper = string.upper; strsub = string.sub
strlen = string.len; strfind = string.find; strrep = string.rep
strbyte = string.byte; strchar = string.char; strformat = string.format
tinsert = table.insert; tremove = table.remove

dofile(LIBSTUB); dofile(LIBDEFLATE); dofile(LIBSERIALIZE)
local LD = LibStub:GetLibrary("LibDeflate")
local LS = LibStub:GetLibrary("LibSerialize")

local f = io.open(PACKPATH, "r")
local text = f:read("*a"); f:close()
text = text:gsub("^%s*(.-)%s*$", "%1")
local payload = text:match("^!WA:2!(.+)$")
local decoded = LD:DecodeForPrint(payload)
local ser = LD:DecompressDeflate(decoded)
local ok, data = LS:Deserialize(ser)
assert(ok, "deserialize failed")

local function clone(t)
  local r = {}
  for k, v in pairs(t) do
    if type(v) == "table" then r[k] = clone(v) else r[k] = v end
  end
  return r
end

local CH = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789()"
math.randomseed(20261223)
local function genUid()
  local s = {}
  for i = 1, 11 do
    local p1 = math.random(1, #CH)
    s[i] = CH:sub(p1, p1)
  end
  return table.concat(s)
end

local PNAME = "Forever Auras | Warlock"
local RNAME = PNAME .. " | Rotation"
local swp = data.c[8]      -- Shadow Word: Pain
local rotation = data.c[7] -- Rotation group
local castbar = data.c[18] -- Cast bar (unit Cast trigger)

local function setWarn(condList, warn)
  for _, cond in pairs(condList) do
    if type(cond) == "table" and cond.check and cond.check.variable == "faAuraRemaining" then
      cond.check.value = tostring(warn)
    end
  end
end

local function mkDoT(src, name, ids, opt)
  opt = opt or {}
  local c = clone(src)
  c.id = RNAME .. " | " .. name
  c.uid = genUid()
  c.parent = RNAME
  local tr = c.triggers[1] or c.triggers["1"]
  tr.trigger.auraRankSpellIDs = ids
  if tr.trigger.auraspellids ~= nil then tr.trigger.auraspellids = ids end
  c.load.class.single = "WARLOCK"
  c.load.class.multi = {}
  c.load.spellknown = ids[1]
  if opt.unit then tr.trigger.unit = opt.unit end
  if opt.debuffType then tr.trigger.debuffType = opt.debuffType end
  if opt.warn then setWarn(c.conditions, opt.warn) end
  if opt.color then c.color = opt.color end
  if opt.x then c.xOffset = opt.x end
  if opt.nospellknown then
    c.load.use_spellknown = false
    c.load.spellknown = nil
  end
  if opt.conds then c.conditions = opt.conds end
  return c
end

local corr = mkDoT(swp, "Corruption", { 172, 6222, 6223, 7648, 11671, 11672 }, { x = -120 })
local bane = mkDoT(swp, "Bane of Agony", { 980, 1014, 6217, 11711, 11712, 11713 }, { x = -70 })
local sip  = mkDoT(swp, "Siphon Life", { 18265, 18879, 18880, 18881 }, { x = -20 })
local elem = mkDoT(swp, "Curse of Elements", { 440892, 1311676, 1311677, 1311680 }, { warn = 5, x = 30 })

-- Nightfall: proc buff on player (HELPFUL), dim when absent, blue tint
local nfConds = {
  { check = { variable = "faAuraActive", value = 0, trigger = 1 },
    changes = { { property = "desaturate", value = true }, { property = "alpha", value = 0.15 } } },
  { check = { variable = "faAuraActive", value = 1, trigger = 1 },
    changes = { { property = "sub.3.glow", value = true } } },
}
local nf = mkDoT(swp, "Nightfall", { 17941 },
  { unit = "player", debuffType = "HELPFUL", x = 80, color = { 0.35, 0.55, 1, 1 },
    nospellknown = true, conds = nfConds })

-- Torment channel: unit Cast trigger with localized name
local tor = clone(castbar)
tor.id = RNAME .. " | Torment"
tor.uid = genUid()
tor.parent = RNAME
local ttr = tor.triggers[1] or tor.triggers["1"]
ttr.trigger.spellNames = { "折磨" }
tor.load.class.single = "WARLOCK"
tor.load.class.multi = {}
if tor.load.use_spellknown ~= nil then tor.load.use_spellknown = false end
tor.load.spellknown = nil
tor.xOffset = 130

local rot = clone(rotation)
rot.id = RNAME
rot.uid = genUid()
rot.parent = PNAME
rot.load.class.single = "WARLOCK"
rot.load.class.multi = {}
rot.controlledChildren = { corr.id, bane.id, sip.id, elem.id, tor.id, nf.id }

local root = clone(data.d)
root.id = PNAME
root.uid = genUid()
root.desc = "Forever Auras warlock pack 1.0.0 (issue #6 2026-12-23). Rotation: Corruption / Bane of Agony / Siphon Life / Curse of Elements secretAura (server-learned rank ids from LockBook), Nightfall proc, Torment channel. Warlock only."
root.controlledChildren = { RNAME }
root.load.class.single = "WARLOCK"
root.load.class.multi = {}

local transmit = {
  m = "d",
  d = root,
  v = 2000,
  s = "1.4.3",
  c = { rot, corr, bane, sip, elem, tor, nf },
}

local serialized = LS:SerializeEx({ errorOnUnserializableType = false }, transmit)
local compressed = LD:CompressDeflate(serialized, { level = 9 })
local encoded = "!WA:2!" .. LD:EncodeForPrint(compressed)

local out = io.open(OUTPATH, "w")
out:write(encoded)
out:close()

-- 自校验：解码回来数孩子
local re = LD:DecodeForPrint(encoded:sub(7))
local re_ser = LD:DecompressDeflate(re)
local ok2, re_data = LS:Deserialize(re_ser)
assert(ok2, "roundtrip deserialize failed")
local ids = {}
for i, ch in ipairs(re_data.c) do ids[i] = ch.id end
return encoded, table.concat(ids, "\n")
