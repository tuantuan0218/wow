-- PBReader 改进版：
-- 1) 不靠聊天框（被 RestedXP 遮住），改为把读数写进 PixelBridgeDB
--    （那个 SavedVariables 已验证能正常落盘）
-- 2) 同时用 /pbread 打印，双保险
-- 3) 关键验证：独立插件能否在战斗中读到目标光环

PBReaderDB = PBReaderDB or { samples = {}, errs = {}, mode = "init" }

local f = CreateFrame("Frame")
local acc = 0
local lastSig = nil
local cmbSeen = false

local function safeStr(v)
  local ok, s = pcall(function() return tostring(v) end)
  return ok and s or "<secret>"
end

local function readTarget()
  if type(C_UnitAuras) ~= "table"
      or type(C_UnitAuras.GetAuraDataByIndex) ~= "function" then
    return nil, nil, "noapi"
  end
  if not UnitExists("target") then return 0, "", nil end
  local n, parts = 0, {}
  for i = 1, 40 do
    local ok, data = pcall(C_UnitAuras.GetAuraDataByIndex, "target", i, "HARMFUL")
    if not ok then
      local es = safeStr(data)
      return nil, nil, "THROW:" .. (es:match("^[^\n]*") or es)
    end
    if data == nil then break end
    n = n + 1
    if #parts < 10 then
      local okN, nm = pcall(function() return data.name end)
      local okS, sid = pcall(function() return data.spellId end)
      local okD, dur = pcall(function() return data.duration end)
      parts[#parts + 1] = (okN and safeStr(nm) or "?") ..
        "#" .. (okS and safeStr(sid) or "?") ..
        "@" .. (okD and safeStr(dur) or "?")
    end
  end
  return n, table.concat(parts, " | "), nil
end

local function snapshot(tag)
  local inCombat = UnitAffectingCombat("player")
  local hasTgt = UnitExists("target")
  local n, desc, e = readTarget()
  local rec = {
    t = time(), tag = tag,
    combat = inCombat, hasTarget = hasTgt,
    n = n, desc = desc, err = e,
  }
  table.insert(PBReaderDB.samples, rec)
  if #PBReaderDB.samples > 200 then table.remove(PBReaderDB.samples, 1) end
  -- 同步写进 PixelBridgeDB（已验证可落盘）
  if type(PixelBridgeDB) ~= "table" then PixelBridgeDB = {} end
  PixelBridgeDB.reader = rec
  PixelBridgeDB.readerAll = PBReaderDB.samples
  return rec
end

f:RegisterEvent("PLAYER_LOGIN")
f:SetScript("OnEvent", function(_, ev)
  if ev == "PLAYER_LOGIN" then
    print("|cff00ff00[PBReader]|r 只读探针已加载")
  end
end)

f:SetScript("OnUpdate", function(_, dt)
  acc = acc + dt
  if acc < 0.4 then return end
  acc = 0
  local ok = pcall(function()
    local inCombat = UnitAffectingCombat("player")
    local hasTgt = UnitExists("target")
    -- 战斗中每次状态变化都记；脱战只记一次
    local sig = tostring(inCombat) .. "|" .. tostring(hasTgt)
    if inCombat then
      cmbSeen = true
      -- 战斗中每 0.4s 都采（样本有限，够判断）
      local n, desc, e = readTarget()
      local s2 = sig .. "|" .. tostring(n) .. "|" .. tostring(e)
      if s2 ~= lastSig then
        lastSig = s2
        snapshot("combat")
      end
    else
      if sig ~= lastSig then
        lastSig = sig
        snapshot("peace")
      end
    end
  end)
  if not ok then
    table.insert(PBReaderDB.errs, { t = time(), err = "OnUpdate throw" })
  end
end)

SLASH_PBREAD1 = "/pbread"
SlashCmdList["PBREAD"] = function()
  local r = snapshot("manual")
  print(string.format("[PBReader] combat=%s tgt=%s n=%s err=%s",
    tostring(r.combat), tostring(r.hasTarget), tostring(r.n), tostring(r.err)))
  if r.desc and r.desc ~= "" then
    print("[PBReader] desc=" .. r.desc)
  end
end
