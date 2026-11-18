-- PBProbeCD — Phase 1 探针 v0.2（2026-11-19 goal）
-- 目的：
--   1) 动作条槽位 1-132 的 CD 读取明文性实证（GetActionCooldown /
--      C_ActionBar.GetActionCooldown / C_Spell.GetSpellCooldown /
--      C_Spell.GetSpellCooldownDuration duration 对象 / 机密谓词）
--   2) UnitName("target") 机密值 SetText 透传渲染实证（大字号上屏，
--      capture_wow.py 截图判真伪）
-- 纪律（v13 冻结教训 + SV 膨胀教训）：
--   - 一切读值 pcall 包裹，任何机密值只判 issecretvalue 后丢弃，绝不入 DB
--     （SV 序列化遇机密值可能抛错，毁掉整个 /reload 落盘）
--   - 快照按战斗状态分桶：slotsC/spellsC/nameC（战斗内）与 slotsP/spellsP/
--     nameP（脱战）各留最后一份到落盘 —— 战斗内机密证据不被自动扫描冲掉
--   - 自动扫描只对「相对同桶上次的变化」打 delta 日志；日志环形上限 200 条
--   - 手动 /pbcd：无条件全量记录
-- 数据消费：/reload 落盘 → archive/probes/pbcd_parse.py 判读

local SCAN_MAX = 132          -- 10 杆 ×12 + 荣誉/姿态容差
local LOG_CAP = 200
local AUTO_EVERY = 3.0        -- 自动扫描间隔（秒）

local f = CreateFrame("Frame", "PBProbeCDFrame", UIParent)

PBProbeCDDB = PBProbeCDDB or {}
local DB = PBProbeCDDB
DB.meta = DB.meta or {}
DB.log = DB.log or {}
DB.slotsC, DB.slotsP = DB.slotsC or {}, DB.slotsP or {}
DB.spellsC, DB.spellsP = DB.spellsC or {}, DB.spellsP or {}
DB.nameC, DB.nameP = DB.nameC or {}, DB.nameP or {}
DB.perf = DB.perf or {}

-- issecretvalue 全局可用性快照（缺失时 iss() 恒 false，须防误读）
DB.meta.issGlobal = type(issecretvalue)
DB.meta.build = DB.meta.build or {}
table.insert(DB.meta.build, string.format("%s|iss=%s", date("%m-%d %H:%M:%S"), DB.meta.issGlobal))
if #DB.meta.build > 10 then table.remove(DB.meta.build, 1) end

local iss = function(v)
  if type(issecretvalue) ~= "function" then return false end
  local ok, r = pcall(issecretvalue, v)
  return (ok and r == true) or false
end

-- 可读值序列化：机密/失败一律 nil（不写 SV）
local function R(v)
  if v == nil or iss(v) then return nil end
  if type(v) == "number" then
    local ok, s = pcall(function() return math.floor(v * 100 + 0.5) / 100 end)
    return ok and s or nil
  end
  if type(v) == "boolean" then return v end
  if type(v) == "string" then
    if #v > 64 then return nil end
    return v
  end
  return nil
end

local function inCombat()
  local ok, c = pcall(UnitAffectingCombat, "player")
  return (ok and c) and 1 or 0
end

-- 按战斗状态取桶（slots/spells/name 通用）
local function bucket(prefix, combat)
  local key = prefix .. ((combat == 1) and "C" or "P")
  DB[key] = DB[key] or {}
  return DB[key], key
end

-- 环形日志：tag + 关键载荷（全部可读值）
local function log(tag, payload)
  payload = payload or {}
  payload.tag = tag
  payload.t = date("%H:%M:%S")
  payload.c = inCombat()
  DB.log[#DB.log + 1] = payload
  while #DB.log > LOG_CAP do table.remove(DB.log, 1) end
end

-- 条目签名（浅层确定性序列化，用于变化检测；不写入 DB）
-- 探针条目只含可读值/旗标，无机密值，ser 安全
local function ser(v, depth)
  depth = (depth or 0) + 1
  if depth > 4 then return "#" end
  local t = type(v)
  if t == "table" then
    local parts = {}
    for k, val in pairs(v) do
      parts[#parts + 1] = tostring(k) .. "=" .. ser(val, depth)
    end
    table.sort(parts)
    return "{" .. table.concat(parts, ",") .. "}"
  end
  if t == "number" or t == "boolean" or t == "string" then
    return tostring(R(v))
  end
  return "n"
end

-- ══ 特殊 spellID 深查 ═══════════════════════════════════════════════
-- 痛 589 / 心爆 8092 / 瘟疫 2944 / 拥抱 15286 / SWD 服别名 1309595（v13 冻结嫌疑）/ SWD 常规阶
local SPECIAL_IDS = { 589, 8092, 2944, 15286, 1309595, 32379, 32996, 48158, 48159 }

local function probeSpellCooldown(sid)
  local e = {}
  -- C_Spell.GetSpellCooldown（表返回，现代客户端）
  if type(C_Spell) == "table" and type(C_Spell.GetSpellCooldown) == "function" then
    local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
    if ok and type(info) == "table" then
      e.cd = {
        st = R(info.startTime), du = R(info.duration),
        stSec = iss(info.startTime) and 1 or nil,
        duSec = iss(info.duration) and 1 or nil,
        act = R(info.isActive), en = R(info.isEnabled),
      }
    elseif not ok then
      e.cd = { err = R(info) }
    end
  end
  -- duration 对象（Musca 配方：GetRemainingDuration 可读 = 不碰机密数字段）
  if type(C_Spell) == "table" and type(C_Spell.GetSpellCooldownDuration) == "function" then
    local okD, dur = pcall(C_Spell.GetSpellCooldownDuration, sid, true)
    if okD and type(dur) == "userdata" then
      local d = { obj = 1 }
      local okR, rem = pcall(dur.GetRemainingDuration, dur)
      d.rem = R(rem); if okR and rem ~= nil and iss(rem) then d.remSec = 1 end
      local okZ, zero = pcall(dur.IsZero, dur)
      d.zero = R(zero)
      local okE, exp = pcall(dur.HasExpired, dur)
      d.expired = R(exp)
      if not (okR or okZ or okE) then d.objErr = 1 end
      e.dur = d
    elseif okD then
      e.dur = { obj = 0, typ = R(type(dur)) }
    else
      e.dur = { err = R(dur) }
    end
  end
  -- 旧全局 GetSpellCooldown（多值返回）
  if type(GetSpellCooldown) == "function" then
    local okG, g1, g2 = pcall(GetSpellCooldown, sid)
    if okG then e.gcd = { v1 = R(g1), v2 = R(g2) } end
  end
  return e
end

local function probeSpecial(tag)
  local combat = inCombat()
  local tgt, key = bucket("spells", combat)
  for _, sid in ipairs(SPECIAL_IDS) do
    local e = probeSpellCooldown(sid)
    e.combat = combat
    e.at = date("%H:%M:%S")
    tgt[tostring(sid)] = e
  end
  log(tag or "special", { k = key, n = #SPECIAL_IDS })
end

-- ══ 动作条全槽扫描 ═══════════════════════════════════════════════════
local function probeSlot(slot)
  local e = {}
  -- 有无动作
  if type(HasAction) == "function" then
    local okH, has = pcall(HasAction, slot)
    e.has = okH and (has and 1 or 0) or -1
  else
    e.has = -2
  end
  if e.has == 0 then return e end
  if e.has == -1 then e.has = nil end   -- API 缺失时照扫（HasAction 可能不可用）

  -- 槽位内容
  if type(C_ActionBar) == "table" and type(C_ActionBar.GetActionInfo) == "function" then
    local okI, info = pcall(C_ActionBar.GetActionInfo, slot)
    if okI and type(info) == "table" then
      e.typ = R(info.type); e.id = R(info.id); e.sub = R(info.subType)
      if e.typ == nil and info.type ~= nil then e.typSec = 1 end
      if e.id == nil and info.id ~= nil then e.idSec = 1 end
    elseif not okI then
      e.infoErr = R(info)
    end
  elseif type(GetActionInfo) == "function" then
    local okI, t1, id1, sub1 = pcall(GetActionInfo, slot)
    if okI then e.typ = R(t1); e.id = R(id1); e.sub = R(sub1) end
  end

  -- CD（经典全局，多值返回）
  if type(GetActionCooldown) == "function" then
    local okC, st, du, en, mr = pcall(GetActionCooldown, slot)
    if okC then
      e.st = R(st); e.du = R(du); e.en = R(en); e.mr = R(mr)
      if st ~= nil and e.st == nil then e.stSec = 1 end
      if du ~= nil and e.du == nil then e.duSec = 1 end
    else
      e.cdErr = R(st)
    end
  end
  -- CD（C_ActionBar）
  if type(C_ActionBar) == "table" and type(C_ActionBar.GetActionCooldown) == "function" then
    local okC2, info2 = pcall(C_ActionBar.GetActionCooldown, slot)
    if okC2 and type(info2) == "table" then
      e.cst = R(info2.startTime); e.cdu = R(info2.duration)
      if info2.startTime ~= nil and e.cst == nil then e.cstSec = 1 end
    end
  end
  -- 机密谓词
  if type(C_Secrets) == "table" and type(C_Secrets.ShouldActionCooldownBeSecret) == "function" then
    local okP, s = pcall(C_Secrets.ShouldActionCooldownBeSecret, slot)
    e.p = okP and (s and 1 or 0) or -1
  end

  -- 底层法术 CD + duration 对象（spell 槽）
  if e.typ == "spell" and type(e.id) == "number" then
    e.sp = probeSpellCooldown(e.id)
  end
  -- 宏槽：GetMacroSpell 参数是「宏索引」（GetActionInfo 宏条目的 id），
  -- 不是动作条槽位 —— 2026-11-19 修 bug（旧版传 slot 读到无关宏）
  if e.typ == "macro" and type(e.id) == "number" then
    if type(GetMacroSpell) == "function" then
      local okM, msp = pcall(GetMacroSpell, e.id)
      if okM and msp ~= nil then
        if iss(msp) then e.mspSec = 1
        elseif type(msp) == "number" then e.msp = msp; e.sp2 = probeSpellCooldown(msp) end
      end
    end
  end
  return e
end

local scansDone = {}   -- 每战斗状态的会话首扫标记（仅内存，/reload 重置）
local function scanAll(tag, force)
  local combat = inCombat()
  local tgt, key = bucket("slots", combat)
  local t0 = debugprofilestop()
  local changed = 0
  for slot = 1, SCAN_MAX do
    local e = probeSlot(slot)
    local old = tgt[slot]
    local sigNew = (e.has == 0) and "empty" or ser(e)
    local sigOld = (old == nil or old.has == 0) and "empty" or ser(old)
    if sigNew ~= sigOld then changed = changed + 1 end
    if e.has == 0 then
      tgt[slot] = nil
    else
      tgt[slot] = e
    end
  end
  local ms = debugprofilestop() - t0
  if not scansDone[key] or force then
    scansDone[key] = true
    log(tag or "full", { k = key, ms = R(ms), changed = changed })
  elseif changed > 0 then
    log(tag or "delta", { k = key, changed = changed })
  end
  DB.perf[key] = { ms = R(ms), at = date("%H:%M:%S"), combat = combat }
  DB.perf.maxMs = math.max(DB.perf.maxMs or 0, ms)
end

-- ══ 名字探针（SetText 透传渲染）═══════════════════════════════════════
local nf = CreateFrame("Frame", "PBProbeCDName", UIParent)
nf:SetFrameStrata("TOOLTIP")
nf:SetIgnoreParentScale(true)
nf:ClearAllPoints()
nf:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 24, -96)
nf:SetSize(560, 120)
local bg = nf:CreateTexture(nil, "BACKGROUND")
bg:SetAllPoints()
bg:SetColorTexture(0, 0, 0, 0.85)
local line1 = nf:CreateFontString(nil, "OVERLAY")   -- UnitName 原样（可能机密）
line1:SetPoint("TOPLEFT", 6, -6)
local line2 = nf:CreateFontString(nil, "OVERLAY")   -- 旗标（人看）
line2:SetPoint("TOPLEFT", 6, -44)
local line3 = nf:CreateFontString(nil, "OVERLAY")   -- GetUnitName 变体
line3:SetPoint("TOPLEFT", 6, -74)

local FONT_CANDIDATES = { "Fonts\\ARKai_T.ttf", "Fonts\\ARHei.ttf",
                          "Fonts\\ARKai_C.ttf", "Fonts\\FRIZQT__.ttf" }
local font = "Fonts\\FRIZQT__.ttf"
for _, p in ipairs(FONT_CANDIDATES) do
  local ok = pcall(line1.SetFont, line1, p, 13, "OUTLINE")
  if ok and line1:GetFont() then font = p; break end
end
line1:SetFont(font, 30, "OUTLINE")
line1:SetTextColor(1, 0.9, 0.2)
line2:SetFont(font, 12, "OUTLINE")
line2:SetTextColor(0.6, 0.9, 1)
line3:SetFont(font, 18, "OUTLINE")
line3:SetTextColor(0.4, 1, 0.5)

local function probeName(tag)
  local combat = inCombat()
  -- 旗标先查（全部 pcall，只存可读布尔）
  local flags = {}
  if type(C_Secrets) == "table" and type(C_Secrets.ShouldUnitIdentityBeSecret) == "function" then
    local okP, s = pcall(C_Secrets.ShouldUnitIdentityBeSecret, "target")
    flags.idP = okP and (s and 1 or 0) or -1
  end
  local okU, name = pcall(UnitName, "target")
  local isSec = iss(name)
  flags.unitName = okU and (isSec and "secret" or (name ~= nil and "plain" or "nil")) or "throw"
  local okG, gname = pcall(GetUnitName, "target", false)
  flags.getUnitName = okG and (iss(gname) and "secret" or (gname ~= nil and "plain" or "nil")) or "throw"

  -- 渲染：line1 直接 SetText（机密值也照喂 —— 这就是要实证的通道）
  if okU and name ~= nil then
    pcall(line1.SetText, line1, name)
  else
    line1:SetText("<no UnitName>")
  end
  line2:SetText(string.format(
    "UnitName=%s GetUnitName=%s idP=%s combat=%d %s",
    flags.unitName, flags.getUnitName, tostring(flags.idP), combat,
    date("%H:%M:%S")))
  if okG and gname ~= nil and not iss(gname) then
    line3:SetText(gname)
  else
    line3:SetText("<secret or nil>")
  end

  -- DB 按战斗状态分桶，只存旗标与可读名字（机密字符串绝不入 DB）
  local tgt, key = bucket("name", combat)
  if okU and type(name) == "string" and not isSec then
    tgt.text = name
  else
    tgt.text = nil
  end
  tgt.flags = flags
  tgt.combat = combat
  tgt.at = date("%H:%M:%S")
  log(tag or "name", { k = key, u = flags.unitName, g = flags.getUnitName })
end

-- ══ 调度 ═════════════════════════════════════════════════════════════
local sinceAuto = 999
f:SetScript("OnUpdate", function(_, el)
  sinceAuto = sinceAuto + el
  if sinceAuto < AUTO_EVERY then return end
  sinceAuto = 0
  local ok, err = pcall(function()
    scanAll("auto")
    probeName("auto")
  end)
  if not ok then log("tickErr", { e = R(tostring(err)) }) end
end)

f:RegisterEvent("PLAYER_REGEN_DISABLED")   -- 进战斗
f:RegisterEvent("PLAYER_TARGET_CHANGED")
f:RegisterEvent("PLAYER_LOGIN")
f:SetScript("OnEvent", function(_, ev)
  local ok, err = pcall(function()
    if ev == "PLAYER_LOGIN" then
      probeSpecial("login")
      scanAll("loginFull", true)
      probeName("login")
    elseif ev == "PLAYER_REGEN_DISABLED" then
      probeSpecial("combatStart")     -- 战斗打响瞬间深查（机密窗口关键样本）
      scanAll("combatFull", true)
      probeName("combatStart")
    elseif ev == "PLAYER_TARGET_CHANGED" then
      probeName("tgt")
    end
  end)
  if not ok then log("evErr", { ev = ev, e = R(tostring(err)) }) end
end)

-- ══ 手动命令 ═════════════════════════════════════════════════════════
SLASH_PBPROBECD1 = "/pbcd"
SlashCmdList.PBPROBECD = function(msg)
  msg = (msg or ""):lower()
  if msg:find("name") then
    probeName("manual")
    print("[PBProbeCD] 名字探针已刷新")
  elseif msg:find("sp") then
    probeSpecial("manual")
    print("[PBProbeCD] 特殊法术深查完成（/reload 后解析）")
  else
    scanAll("manual", true)
    probeSpecial("manual")
    probeName("manual")
    local n = 0
    for _ in pairs(DB.slotsC) do n = n + 1 end
    for _ in pairs(DB.slotsP) do n = n + 1 end
    print(string.format("[PBProbeCD] 全槽扫描完成 %d 槽（C+P）ms=%s（/reload 落盘后解析）",
      n, tostring(DB.perf.maxMs)))
  end
end

print("|cff00ff00[PBProbeCD 0.2]|r 载入：/pbcd 全量扫描 · /pbcd name 名字探针 · /pbcd sp 法术深查")
