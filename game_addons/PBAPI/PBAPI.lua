-- PBAPI v4 — 单文件完成：API 枚举 + 可读性探测 + 关键线索探测
--
-- 为什么合并：PBAPI2/PBAPI3 作为额外文件时 DB 不落盘（原因未明），
-- 而 PBAPI.lua 本身已验证可正常落盘。所以全部合进一个文件。
--
-- 输出：PBApiDB（SavedVariables，/reload 落盘，外部直接读文件）
--
-- 三条探测线：
--   A) 全量枚举：_G + 所有 C_* 命名空间
--   B) 可读性：逐个调用，标注 boolean/number/secret/throw
--   C) 关键线索：
--        C_Secrets 全部开关  → 本客户端到底禁了什么
--        autocast 相关 API   → DoT 在允许自动施放名单里，找启用入口
--        C_CooldownViewer    → 冷却管理器的 API 读法（替代截图）

local out = {}
local function E(s) out[#out + 1] = s end

local function safeType(v)
  local ok, t = pcall(type, v)
  if not ok then return "ERR" end
  return t
end

-- 统一探测：记录 返回值类型 + 值 + 异常分类
local function P(label, fn)
  local ok, v = pcall(fn)
  if not ok then
    local e = tostring(v)
    local tag = "THROW"
    if e:find("secret") then tag = "SECRET"
    elseif e:find("[Aa]uras cannot") then tag = "AURA_BLOCK"
    elseif e:find("[Pp]rotected") then tag = "PROTECTED"
    elseif e:find("[Bb]lock") then tag = "BLOCKED"
    elseif e:find("taint") then tag = "TAINT"
    end
    E(label .. "|" .. tag .. "|" .. e:sub(1, 90))
    return nil
  end
  local okS, s = pcall(tostring, v)
  if not okS then E(label .. "|SECRET_VAL|") return nil end
  local t = type(v)
  E(label .. "|" .. t .. "|" .. s:sub(1, 80))
  return v
end

-- ══ A) 枚举 ══════════════════════════════════════════════════════════
local function enumAll()
  local n, fn, tb, other = 0, 0, 0, 0
  local nsNames = {}
  for k, v in pairs(_G) do
    if type(k) == "string" then
      n = n + 1
      local t = safeType(v)
      if t == "function" then fn = fn + 1
      elseif t == "table" then
        tb = tb + 1
        if k:sub(1, 2) == "C_" then nsNames[#nsNames + 1] = k end
      else other = other + 1 end
      E("G|" .. k .. "|" .. t)
    end
  end
  table.sort(nsNames)
  E("SUMMARY|globals=" .. n .. "|functions=" .. fn .. "|tables=" .. tb
    .. "|other=" .. other .. "|C_ns=" .. #nsNames)
  E("NSLIST|" .. table.concat(nsNames, ","))

  -- 每个 C_* 命名空间的函数名
  for _, nm in ipairs(nsNames) do
    local t = _G[nm]
    if type(t) == "table" then
      local fns = {}
      pcall(function()
        for k2, v2 in pairs(t) do
          if type(k2) == "string" and type(v2) == "function" then
            fns[#fns + 1] = k2
          end
        end
      end)
      if #fns > 0 then
        table.sort(fns)
        E("NS|" .. nm .. "|" .. table.concat(fns, ","))
      end
    end
  end
end

-- ══ B) 关键 API 可读性 ═══════════════════════════════════════════════
local function probeReadability()
  E("--- 可读性探测 ---|--|")
  P("UnitAffectingCombat", function()
    return UnitAffectingCombat("player") end)
  P("UnitExists.t", function() return UnitExists("target") end)
  P("UnitIsDead.t", function() return UnitIsDead("target") end)
  P("UnitHealth.p", function() return UnitHealth("player") end)
  P("UnitHealthMax.p", function() return UnitHealthMax("player") end)
  P("UnitHealth.t", function() return UnitHealth("target") end)
  P("UnitHealthMax.t", function() return UnitHealthMax("target") end)
  P("UnitPower.p", function() return UnitPower("player") end)
  P("UnitPowerMax.p", function() return UnitPowerMax("player") end)
  P("UnitLevel.p", function() return UnitLevel("player") end)
  P("UnitClass.p", function() return UnitClass("player") end)
  P("UnitGUID.p", function() return UnitGUID("player") end)
  P("UnitGUID.t", function() return UnitGUID("target") end)
  P("UnitName.p", function() return UnitName("player") end)
  P("UnitName.t", function() return UnitName("target") end)
  P("UnitCanAttack", function()
    return UnitCanAttack("player", "target") end)
  P("UnitThreatSituation", function()
    return UnitThreatSituation("player", "target") end)
  P("UnitDetailedThreatSituation", function()
    return UnitDetailedThreatSituation("player", "target") end)
  P("UnitIsEnemy", function() return UnitIsEnemy("player", "target") end)
  P("UnitInRange.t", function() return UnitInRange("target") end)
  P("UnitCastingInfo.p", function() return UnitCastingInfo("player") end)
  P("UnitChannelInfo.p", function() return UnitChannelInfo("player") end)
  if type(C_Spell) == "table" then
    P("C_Spell.GetSpellName.589", function()
      return C_Spell.GetSpellName(589) end)
    P("C_Spell.GetSpellTexture.589", function()
      return C_Spell.GetSpellTexture(589) end)
    P("C_Spell.IsSpellInRange.589", function()
      return C_Spell.IsSpellInRange(589, "target") end)
    P("C_Spell.GetSpellCooldown.15286", function()
      local i = C_Spell.GetSpellCooldown(15286)
      if type(i) ~= "table" then return "notable" end
      return "isActive=" .. tostring(i.isActive) end)
    P("C_Spell.GetSpellChargeDuration", function()
      return C_Spell.GetSpellChargeDuration(589) end)
  end
  if type(C_UnitAuras) == "table" then
    P("C_UnitAuras.GetPlayerAuraBySpellID.589", function()
      return C_UnitAuras.GetPlayerAuraBySpellID(589) end)
    P("C_UnitAuras.GetAuraDataByIndex.t", function()
      return C_UnitAuras.GetAuraDataByIndex("target", 1, "HARMFUL") end)
    P("C_UnitAuras.GetAuraDataBySpellName.t", function()
      return C_UnitAuras.GetAuraDataBySpellName("target", "Shadow Word: Pain") end)
  end
  P("UnitAura.t", function() return UnitAura("target", 1) end)
  P("UnitDebuff.t", function() return UnitDebuff("target", 1) end)
  P("UnitBuff.p", function() return UnitBuff("player", 1) end)
  P("UnitAuraSlots.t", function() return UnitAuraSlots("target") end)
end

-- ══ C1) C_Secrets 全部开关 ════════════════════════════════════════════
local function probeSecrets()
  E("--- C_Secrets 开关 ---|--|")
  if type(C_Secrets) ~= "table" then
    E("C_Secrets|MISSING|") return
  end
  local names = {}
  for k, v in pairs(C_Secrets) do
    if type(k) == "string" and type(v) == "function" then
      names[#names + 1] = k
    end
  end
  table.sort(names)
  for _, k in ipairs(names) do
    P("SEC." .. k, C_Secrets[k])
  end
  E("SEC_COUNT|" .. #names .. "|")
  if type(C_RestrictedActions) == "table" then
    for k, v in pairs(C_RestrictedActions) do
      if type(k) == "string" and type(v) == "function" then
        P("RESTRICT." .. k, v)
      end
    end
  else
    E("C_RestrictedActions|MISSING|")
  end
end

-- ══ C2) autocast 线索 ═══════════════════════════════════════════════
local function probeAutocast()
  E("--- autocast 线索 ---|--|")
  local g = {
    "SetSpellAutocast", "GetSpellAutocast", "ToggleSpellAutocast",
    "SetAutocast", "GetAutocast", "ToggleAutocast",
    "SpellHasRange", "SetSpellAutoCastEnabled",
  }
  for _, n in ipairs(g) do
    E("GA|" .. n .. "|" .. type(_G[n]))
  end
  -- 在 C_* 里搜 autocast / cast 相关
  for _, ns in ipairs({ "C_Spell", "C_SpellBook", "C_ActionBar",
                        "C_UnitAuras", "C_PlayerInfo", "C_SpellActivationOverlay" }) do
    local t = _G[ns]
    if type(t) == "table" then
      local hits = {}
      pcall(function()
        for k, v in pairs(t) do
          if type(k) == "string" then
            local lk = k:lower()
            if lk:find("autocast") or lk:find("cast$")
                or lk:find("^cast") then
              hits[#hits + 1] = k .. ":" .. type(v)
            end
          end
        end
      end)
      if #hits > 0 then
        table.sort(hits)
        E("AC|" .. ns .. "|" .. table.concat(hits, ","))
      end
    end
  end
  -- 三个 DoT 的 autocast 读取尝试
  for _, t in ipairs({ { 589, "痛" }, { 2944, "瘟疫" },
                       { 15286, "拥抱" }, { 8092, "震爆" },
                       { 15407, "鞭笞" } }) do
    if type(_G["GetSpellAutocast"]) == "function" then
      P("AC[" .. t[2] .. "].GetSpellAutocast", function()
        return GetSpellAutocast(t[1]) end)
    end
    if type(C_Spell) == "table"
        and type(C_Spell.GetSpellAutocast) == "function" then
      P("AC[" .. t[2] .. "].C_Spell", function()
        return C_Spell.GetSpellAutocast(t[1]) end)
    end
  end
end

-- ══ C3) 冷却管理器 API ═══════════════════════════════════════════════
local function probeCooldownViewer()
  E("--- 冷却管理器 ---|--|")
  if type(C_CooldownViewer) ~= "table" then
    E("C_CooldownViewer|MISSING|") return
  end
  E("CDV_EXISTS|1|")
  for k, v in pairs(C_CooldownViewer) do
    if type(k) == "string" and type(v) == "function" then
      P("CDV." .. k, v)
    end
  end
  P("CDV.IsCooldownViewerAvailable()", function()
    return C_CooldownViewer.IsCooldownViewerAvailable() end)
  P("CDV.GetValidAlertTypes()", function()
    return C_CooldownViewer.GetValidAlertTypes() end)
  P("CDV.GetLayoutData()", function()
    return C_CooldownViewer.GetLayoutData() end)
  P("CDV.GetGroupBuffItems()", function()
    return C_CooldownViewer.GetGroupBuffItems() end)
  for cat = 0, 6 do
    P("CDV.GetCooldownViewerCategorySet(" .. cat .. ")", function()
      return C_CooldownViewer.GetCooldownViewerCategorySet(cat) end)
  end
  -- 试着对已跟踪的法术取冷却信息
  for _, sid in ipairs({ 589, 2944, 15286, 8092, 15407 }) do
    P("CDV.GetCooldownViewerCooldownInfo(" .. sid .. ")", function()
      return C_CooldownViewer.GetCooldownViewerCooldownInfo(sid) end)
  end
end

-- ══ 主流程 ═══════════════════════════════════════════════════════════
local function run()
  out = {}
  E("_t|" .. time() .. "|")
  pcall(probeSecrets)
  pcall(probeReadability)
  pcall(probeAutocast)
  pcall(probeCooldownViewer)
  pcall(enumAll)
  E("_done|" .. #out .. "|")

  local chunks, cur = {}, {}
  for _, s in ipairs(out) do
    cur[#cur + 1] = s
    if #cur >= 200 then chunks[#chunks + 1] = cur cur = {} end
  end
  if #cur > 0 then chunks[#chunks + 1] = cur end
  PBApiDB = { _t = time(), total = #out, chunks = chunks }
  print("|cff00ff00[PBAPI]|r v4 完成，共 " .. #out .. " 条")
end

local f = CreateFrame("Frame")
f:RegisterEvent("PLAYER_LOGIN")
f:SetScript("OnEvent", function()
  C_Timer.After(4, function()
    local ok, err = pcall(run)
    if not ok then
      PBApiDB = { _t = time(), error = tostring(err) }
      print("[PBAPI] 出错: " .. tostring(err):sub(1, 120))
    end
  end)
end)

SLASH_PBAPI1 = "/pbapi"
SlashCmdList["PBAPI"] = function()
  local ok, err = pcall(run)
  print(ok and "[PBAPI] 完成" or ("[PBAPI] 出错: " .. tostring(err)))
end
