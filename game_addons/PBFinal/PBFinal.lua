-- PBFinal — 决定性实验探针（四项合一，一次 /reload 全部完成）
--
-- 实验项：
--   ① C_AssistedCombat.GetNextCastSpell 实测
--      官方"下一步该按什么"API。关键问题：战斗中返回真实 spellID 还是机密？
--   ② 单位令牌可比矩阵
--      官方谓词 RequiresComparableUnitTokens 预言：player/target 可比，
--      nameplate×boss 不可比。逐对实测验证。
--   ③ debug.getinfo 源码溯源
--      抓全局函数的 source/linedefined/nparams —— 文件:行号 级溯源
--   ④ C_Secrets 开关快照（战斗/脱战对照）
--
-- 全程 pcall 包裹；结果写 PBFinalDB（SavedVariables，/reload 落盘）。
-- 采样策略：登录后立即采一次（脱战基线），之后每次进入战斗采一次。

local DB_SAMPLES_MAX = 12
local samples = {}
local srcinfo = {}
local matrix = {}
local secSnap = {}

local function S(k, v)
  local ok, t = pcall(type, v)
  if not ok then return "SECRET_TYPE" end
  if t == "boolean" then
    local okS, s = pcall(tostring, v)
    return okS and ("bool:" .. s) or "SECRET_VAL"
  elseif t == "number" then
    local okS, s = pcall(tostring, v)
    return okS and ("num:" .. s) or "SECRET_VAL"
  elseif t == "string" then
    return "str:" .. v:sub(1, 60)
  elseif t == "nil" then
    return "nil"
  end
  return t
end

-- ══ ① 辅助战斗 ═══════════════════════════════════════════════════════
local function probeAssist(tag)
  local r = { tag = tag, t = time(),
              combat = S("combat", UnitAffectingCombat("player")) }
  if type(C_AssistedCombat) == "table" then
    r.api = "EXISTS"
    local ok, v = pcall(C_AssistedCombat.GetNextCastSpell, false)
    if not ok then
      r.next = "THROW:" .. tostring(v):sub(1, 80)
    else
      local okT, t2 = pcall(type, v)
      if not okT then r.next = "SECRET_TYPE"
      elseif t2 == "nil" then r.next = "nil"
      else
        local okS, s2 = pcall(tostring, v)
        r.next = okS and (t2 .. ":" .. s2) or "SECRET_VAL"
        -- 若是数字，记录它是否像合法 spellID
        if t2 == "number" then
          local okN, nv = pcall(math.floor, v)
          r.spellID = okN and nv or nil
        end
      end
    end
    -- 其它辅助战斗函数
    for k, f in pairs(C_AssistedCombat) do
      if type(k) == "string" and type(f) == "function" then
        local ok2, v2 = pcall(f)
        r["f_" .. k] = not ok2 and ("THROW:" .. tostring(v2):sub(1, 50))
          or S(k, v2)
      end
    end
  else
    r.api = "MISSING"
  end
  return r
end

-- ══ ② 单位令牌可比矩阵 ═══════════════════════════════════════════════
local UNIT_PAIRS = {
  { "player", "target" }, { "target", "player" },
  { "player", "pet" },    { "pet", "target" },
  { "player", "mouseover" }, { "player", "focus" },
  { "player", "party1" }, { "player", "raid1" },
  { "player", "nameplate1" }, { "nameplate1", "target" },
  { "nameplate1", "boss1" }, { "boss1", "target" },
  { "target", "focus" }, { "pet", "nameplate1" },
}
local UNIT_FNS = {
  "UnitCanAttack", "UnitCanAssist", "UnitIsFriend", "UnitIsEnemy",
  "UnitIsUnit", "UnitHealth", "UnitHealthMax", "UnitPower",
  "UnitThreatSituation", "UnitAffectingCombat",
}
local function probeMatrix(tag)
  local rows = {}
  for _, pair in ipairs(UNIT_PAIRS) do
    local a, b2 = pair[1], pair[2]
    local row = { a = a, b = b2 }
    for _, fn in ipairs(UNIT_FNS) do
      local f = _G[fn]
      if type(f) == "function" then
        local ok, v = pcall(f, a, b2)
        if not ok then
          row[fn] = "THROW:" .. tostring(v):sub(1, 50)
        else
          local okT, t2 = pcall(type, v)
          if not okT then row[fn] = "SECRET_TYPE"
          elseif t2 == "boolean" then
            local okS, s2 = pcall(tostring, v)
            row[fn] = okS and s2 or "SECRET_VAL"
          elseif t2 == "nil" then row[fn] = "nil"
          else
            local okS, s2 = pcall(tostring, v)
            row[fn] = okS and (t2 .. ":" .. s2:sub(1, 20)) or "SECRET_VAL"
          end
        end
      end
    end
    rows[#rows + 1] = row
  end
  return { tag = tag, t = time(), rows = rows }
end

-- ══ ④ C_Secrets 快照 ═════════════════════════════════════════════════
local function probeSecrets(tag)
  local snap = { tag = tag, t = time() }
  if type(C_Secrets) == "table" then
    for k, f in pairs(C_Secrets) do
      if type(k) == "string" and type(f) == "function" then
        -- 无参开关才调
        local info = debug.getinfo(f, "S")
        if info and info.what == "C" then
          local ok, v = pcall(f)
          if ok then
            local okS, s = pcall(tostring, v)
            snap[k] = okS and s or "SECRET_VAL"
          else
            local e = tostring(v)
            snap[k] = e:find("secret") and "SECRET_THROW"
              or ("THROW:" .. e:sub(1, 40))
          end
        end
      end
    end
  end
  return snap
end

-- ══ ③ 源码溯源（一次性，登录后）══════════════════════════════════════
local function scanSources()
  local out, files = {}, {}
  local seen = { [_G] = true }
  local function probeFn(path, fn)
    local ok, info = pcall(debug.getinfo, fn, "S")
    if ok and type(info) == "table" then
      local okW, what = pcall(function() return info.what end)
      local okS, src = pcall(function() return info.source end)
      local okL, ld = pcall(function() return info.linedefined end)
      local okN, np = pcall(function() return info.nparams end)
      local okV, va = pcall(function() return info.isvararg end)
      out[#out + 1] = path .. "|" .. (okW and what or "?") .. "|"
        .. (okS and src or "?") .. "|"
        .. (okL and ld or "?") .. "|"
        .. (okN and np or "?") .. "|"
        .. (okV and ((va and "1") or "0") or "?")
      if okS and src and src ~= "=[C]" then
        local st = files[src]
        if not st then
          files[src] = { n = 1 }
        else
          st.n = st.n + 1
        end
      end
    end
  end
  local function walk(tbl, path, depth, seenT)
    if seenT[tbl] or depth > 1 then return end
    seenT[tbl] = true
    local ks = {}
    pcall(function()
      for k in pairs(tbl) do
        if type(k) == "string" then ks[#ks + 1] = k end
      end
    end)
    table.sort(ks)
    for _, k in ipairs(ks) do
      local ok, v = pcall(function() return tbl[k] end)
      if ok then
        if type(v) == "function" then
          probeFn(path .. "." .. k, v)
        elseif type(v) == "table" and depth < 1 then
          local okG, ot = pcall(function() return v.GetObjectType end)
          if not (okG and ot) then
            walk(v, path .. "." .. k, depth + 1, seenT)
          end
        end
      end
    end
  end
  walk(_G, "_G", 0, { [_G] = true })
  local fl = {}
  for f, d in pairs(files) do
    fl[#fl + 1] = f .. "|" .. d.n
  end
  table.sort(fl)
  return out, fl
end

-- ══ 主控 ═════════════════════════════════════════════════════════════
local function sample(tag)
  local s1 = probeAssist(tag)
  local s2 = probeMatrix(tag)
  local s3 = probeSecrets(tag)
  samples[#samples + 1] = { assist = s1, matrix = s2, secrets = s3 }
  while #samples > DB_SAMPLES_MAX do table.remove(samples, 1) end
  PBFinalDB.samples = samples
  PBFinalDB.last_tag = tag
  PBFinalDB._t = time()
end

local f = CreateFrame("Frame")
local inCombat = false

f:RegisterEvent("PLAYER_LOGIN")
f:RegisterEvent("PLAYER_REGEN_DISABLED")   -- 进入战斗
f:RegisterEvent("PLAYER_REGEN_ENABLED")    -- 脱战
f:SetScript("OnEvent", function(_, ev)
  if ev == "PLAYER_LOGIN" then
    PBFinalDB = PBFinalDB or {}
    -- 登录基线（脱战）
    C_Timer.After(4, function()
      pcall(sample, "login")
      -- 源码溯源（一次性，可能较慢，放最后）
      C_Timer.After(1, function()
        local ok, out, fl = pcall(scanSources)
        if ok then
          PBFinalDB.src = out
          PBFinalDB.files = fl
          PBFinalDB.src_count = #out
          print("|cff00ff00[PBFinal]|r 源码溯源完成："
            .. #out .. " 个函数，"
            .. #fl .. " 个源文件")
        end
        print("|cff00ff00[PBFinal]|r 登录基线完成。"
          .. "进战斗后自动采样。/pbf 查看状态。")
      end)
    end)
  elseif ev == "PLAYER_REGEN_DISABLED" then
    C_Timer.After(1, function() pcall(sample, "combat_enter") end)
    C_Timer.After(5, function() pcall(sample, "combat_mid") end)
  elseif ev == "PLAYER_REGEN_ENABLED" then
    C_Timer.After(0.5, function() pcall(sample, "combat_exit") end)
  end
end)

SLASH_PBF1 = "/pbf"
SlashCmdList["PBF"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "now" then
    pcall(sample, "manual")
    print("[PBFinal] 手动采样完成")
  else
    print("[PBFinal] 采样数=" .. #samples
      .. " 源码函数=" .. tostring(PBFinalDB and PBFinalDB.src_count or 0))
    if PBFinalDB and PBFinalDB.samples then
      local last = PBFinalDB.samples[#PBFinalDB.samples]
      if last and last.assist then
        print("  最近 assist.next = " .. tostring(last.assist.next))
      end
    end
  end
  pcall(function() PBFinalDB._t = time() end)
end
