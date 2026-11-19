-- PBProbeGoal v1.2 — 全动作条 CD + 目标名字 双探针（2026-11-20 goal Phase 1）
--
-- 探什么：
--   A. 动作条槽位 1-120 的 CD 可读性（login/战斗开始/战斗中/战斗后四段采样）
--      · GetActionCooldown(slot) 与 C_ActionBar.GetActionCooldown(slot)（如有）
--      · C_Secrets.ShouldActionCooldownBeSecret(slot) 谓词
--      · spell 槽：C_Spell.GetSpellCooldown(spellID) 逐字段
--      · duration 对象方法电池：GetRemainingDuration（Musca 实证主通道，
--        SecretRestrictions.lua:117）+ IsZero/HasExpired/GetSeconds/
--        GetMilliseconds/.seconds —— 旧探针只试过后三个，全部补齐
--   B. 目标名字：UnitName("target") 机密态记录 + SetText 透传渲染
--   C. follow 行：灭(1309595) 槽的 CD 原始值三路透传渲染
--      （GetActionCooldown.duration / duration对象.GetRemainingDuration /
--      GetSpellCooldown.duration），不判密、不比较，截图判读是
--      「引擎遮罩 vs 渲染真值」的唯一可靠答案
--
-- 防炸铁律（README 事故五/七 + v13 冻结 + 2026-11-20 复盘，v1.2 全量收紧）：
--   · 机密检测只用 issecretvalue；对可能机密的值绝不 type()/比较/运算/
--     真值测试（if v then 也算测试）——旧 CD 通道 left<=0.01 就是这么死的
--   · 判别一律 tag() 先行（全 pcall）：机密/明文/nil/userdata 只看返回串
--   · 对象字段索引也算触碰：dur.GetSeconds 必须包 pcall
--     （Musca SecretRestrictions.lua:117 同款）
--   · 落盘前全部过 tag() 转纯文本，防 /reload 序列化崩溃
--   · 本探针独立帧/事件驱动，绝不碰 PBRotate/PixelBridge 的任何路径
--
-- 用法：
--   /pbgoal scan    立即全量扫描 120 槽
--   /pbgoal name    立即采样目标名字
--   /pbgoal wipe    清空 DB（下次落盘生效）
--   登录 5s 后自动扫描一次；进战/脱战自动扫描；战斗中每 3s 滚动采样
--   （只记活 CD 槽 + 灭/GCD 见证，上限 30 份）
--
-- 取证：/reload 后读 SavedVariables\PBProbeGoalDB.lua；
--       名字/follow 渲染需在 /reload 前截屏（渲染不落盘）。

local VERSION = "v1.3"
local isv = issecretvalue
local FOLLOW_SPELL = 1309595     -- 灭（本服自定义 ID，v13 冻结事故主角）

-- ── tag(): 任意值 → 纯文本描述（唯一安全判别器，绝不返回 secret 本体） ─
local function tag(v)
  local ok, r = pcall(function()
    if isv and isv(v) then return "SEC" end
    local t = type(v)
    if t == "nil" then return "nil" end
    -- 布尔归一为 b:1/b:0（2026-11-19 教训：tostring 产生 b:true，与消费端
    -- 的 b:1 比较全部漂移，probe_slot 提前返回丢掉全部 info/acd）
    if t == "boolean" then return v and "b:1" or "b:0" end
    if t == "number" then return "n:" .. tostring(v) end
    if t == "string" then return "s:" .. v end
    if t == "table" then return "tbl" end
    if t == "userdata" then return "ud" end
    return t
  end)
  if ok then return r end
  return "THROW"
end

-- 永不抛的调用 → 各返回值的 tag 串表
local function call(fn, ...)
  local ok, a, b, c, d, e = pcall(fn, ...)
  if not ok then return { "THROW:" .. tag(a) } end
  return { tag(a), tag(b), tag(c), tag(d), tag(e) }
end

-- ── duration 对象方法电池（tag 先行；索引也包 pcall） ─────────────────
-- 方法索引/字段索引都可能抛（forbidden object），一律 pcall（Musca :117 同款）。
local DOBJ_METHODS = {
  { name = "GetRemainingDuration", key = "rem" },   -- Musca 实证主通道
  { name = "IsZero",                key = "dz" },
  { name = "HasExpired",            key = "dex" },
  { name = "GetSeconds",            key = "dgs" },
  { name = "GetMilliseconds",       key = "dgm" },
}

local function probe_methods(dur, row, prefix)
  for _, m in ipairs(DOBJ_METHODS) do
    local okI, meth = pcall(function() return dur[m.name] end)
    if okI and meth ~= nil then
      local okC, r = pcall(meth, dur)
      row[prefix .. "_" .. m.key] = okC and tag(r) or "THROW"
    else
      row[prefix .. "_" .. m.key] = okI and "nomethod" or "THROW"
    end
  end
  local okSec, sec = pcall(function() return dur.seconds end)
  row[prefix .. "_dsf"] = okSec and tag(sec) or "THROW"
end

local function probe_dobj(sid, row, prefix)
  if not (C_Spell and C_Spell.GetSpellCooldownDuration) then return end
  local ok, dur = pcall(C_Spell.GetSpellCooldownDuration, sid, true)
  if not ok then
    row[prefix .. "_dobj"] = "THROW"
    return
  end
  local t = tag(dur)             -- 机密/nil/userdata 只看 tag 串
  row[prefix .. "_dobj"] = t
  if t ~= "ud" then return end   -- nil/SEC/THROW/其他：不进方法电池
  probe_methods(dur, row, prefix)
end

local function probe_spell(sid, row, prefix)
  row[prefix .. "_cd"] = call(C_Spell.GetSpellCooldown, sid)
  if C_Secrets and C_Secrets.ShouldSpellCooldownBeSecret then
    row[prefix .. "_cdSecret"] = call(C_Secrets.ShouldSpellCooldownBeSecret, sid)
  end
  probe_dobj(sid, row, prefix)
end

-- ── 特定 ID 探测 ─────────────────────────────────────────────────────
local SPECIAL_IDS = {
  FOLLOW_SPELL, -- 灭（本服自定义 ID）
  32379,        -- 灭 retail ID（对照）
  589,          -- 痛（GCD 见证：无真 CD，CD 表项只反映 GCD）
  2944,         -- 噬灵瘟疫
  15286,        -- 吸血鬼拥抱
  8092,         -- 心灵震爆
  17,           -- 真言术：盾
  7128, 602,    -- 心灵之火
  2791,         -- 韧（+2791 自定义 rank）
  14752,        -- 神圣之灵
}

local function special_probe()
  local out = {}
  for i, sid in ipairs(SPECIAL_IDS) do
    local row = { id = sid }
    if C_Spell then probe_spell(sid, row, "p") end
    if C_Spell and C_Spell.IsSpellInSpellBook then
      row.inBook = call(C_Spell.IsSpellInSpellBook, sid)
    end
    if C_Spell and C_Spell.IsSpellKnown then
      row.known = call(C_Spell.IsSpellKnown, sid)
    end
    out[i] = row
  end
  return out
end

-- ── 单槽 CD 探测 ─────────────────────────────────────────────────────
local function probe_slot(slot)
  local row = { slot = slot }
  local okH, has = pcall(HasAction, slot)
  row.has = okH and tag(has) or "THROW"
  if not (okH and row.has == "b:1") then return row end

  row.acd = call(GetActionCooldown, slot)
  row.acdSecret = (C_Secrets and C_Secrets.ShouldActionCooldownBeSecret)
    and call(C_Secrets.ShouldActionCooldownBeSecret, slot) or nil
  if C_ActionBar and C_ActionBar.GetActionCooldown then
    row.acd2 = call(C_ActionBar.GetActionCooldown, slot)
  end

  local okI, atype, aid = pcall(GetActionInfo, slot)
  if not okI then row.info = "THROW" return row end
  row.info = tag(atype) .. ":" .. tag(aid)
  -- 机密则置 nil（比较前先判密，绝不拿机密值做 ==）
  local at = (isv and isv(atype)) and nil or atype
  local sid
  if at == "spell" then
    if not (isv and isv(aid)) then sid = aid end
  elseif at == "macro" and type(GetMacroSpell) == "function" then
    local okM, mspell = pcall(GetMacroSpell, aid)
    if okM and not (isv and isv(mspell))
        and type(mspell) == "number" then
      sid = mspell
    end
  end
  -- sid 只在证实非机密时被赋值，~= nil 安全
  if sid ~= nil and C_Spell then probe_spell(sid, row, "sp") end
  return row
end

-- ── 灭槽位发现（follow 渲染用；判密后才比较） ────────────────────────
local followSlot = nil
local function find_follow_slot()
  followSlot = nil
  for slot = 1, 120 do
    local okH, has = pcall(HasAction, slot)
    if okH and tag(has) == "b:1" then
      local okI, atype, aid = pcall(GetActionInfo, slot)
      local at = (not okI) and nil or ((isv and isv(atype)) and nil or atype)
      if at == "spell" then
        if not (isv and isv(aid)) and aid == FOLLOW_SPELL then
          followSlot = slot
          return slot
        end
      elseif at == "macro" and type(GetMacroSpell) == "function" then
        local okM, mspell = pcall(GetMacroSpell, aid)
        if okM and not (isv and isv(mspell))
            and type(mspell) == "number" and mspell == FOLLOW_SPELL then
          followSlot = slot
          return slot
        end
      end
    end
  end
  return nil
end

-- ── 扫描落盘 ─────────────────────────────────────────────────────────
local function record(rows, extra)
  local DB = PBProbeGoalDB
  DB.scans = DB.scans or {}
  local n = #DB.scans + 1
  DB.scans[n] = extra
  DB.scans[n].rows = rows
  if n > 12 then table.remove(DB.scans, 1) end   -- 上限防膨胀
end

local function full_scan(tagName)
  local rows = {}
  local t0 = debugprofilestop and debugprofilestop() or 0
  local swdSlot = find_follow_slot()
  for slot = 1, 120 do
    rows[slot] = probe_slot(slot)
  end
  local ms = debugprofilestop and (debugprofilestop() - t0) or -1
  local DB = PBProbeGoalDB
  DB.follow = { slot = swdSlot or "nil", spell = FOLLOW_SPELL }
  record(rows, {
    tag = tagName, ms = string.format("%.1f", ms),
    gcdSecret = (C_Secrets and C_Secrets.ShouldCooldownsBeSecret)
      and tag(C_Secrets.ShouldCooldownsBeSecret()) or "n/a",
    swdSlot = swdSlot or "nil",
    special = special_probe(),
  })
  print(("[PBProbeGoal] 扫描已记录: %s（耗时 %.1fms，灭槽=%s）")
    :format(tagName, ms, tostring(swdSlot)))
end

-- ── 战斗中滚动采样（每槽独立 pcall；tag 先行，绝不比较机密） ──────────
local MID_MAX = 30

local function mid_sample()
  local DB = PBProbeGoalDB
  DB.mid = DB.mid or {}
  local snap = { t = string.format("%.0f", GetTime() or -1) }
  local active = {}
  for slot = 1, 120 do
    local okH, has = pcall(HasAction, slot)
    if okH and tag(has) == "b:1" then
      local okA, s, d = pcall(GetActionCooldown, slot)
      -- tag 先行判密；证实非机密才数值化比较
      local td = okA and tag(d) or "THROW"
      if td:sub(1, 2) == "n:" then
        local num = tonumber(td:sub(3))
        if num and num > 3 then
          active[#active + 1] = slot .. "=" .. string.format("%.0f", num)
        end
      end
    end
  end

  snap.actives = #active
  snap.slots = active
  -- 名字（H3 复检 2026-11-20）：战斗中 UnitName 机密态，与 name_sample 同款 tag 先行
  snap.nm_exists = tag(UnitExists("target"))
  local okN, nm = pcall(UnitName, "target")
  snap.nm = okN and tag(nm) or "THROW"
  local okG2, gm = pcall(GetUnitName, "target", true)
  snap.nm_g = okG2 and tag(gm) or "THROW"
  if C_Secrets and C_Secrets.ShouldUnitIdentityBeSecret then
    local okS2, sec = pcall(C_Secrets.ShouldUnitIdentityBeSecret, "target")
    snap.nmSec = okS2 and tag(sec) or "THROW"
  end
  -- 灭 CD 逐帧观察（冻结检测核心：值应随时间递减）
  local okS, info = pcall(C_Spell.GetSpellCooldown, FOLLOW_SPELL)
  if okS then
    local ti = tag(info)
    if ti == "tbl" or ti == "ud" then
      local okD, du = pcall(function() return info.duration end)
      local okT, st = pcall(function() return info.startTime end)
      local okA, ac = pcall(function() return info.isActive end)
      snap.swd = (okD and tag(du) or "THROW") .. "/"
      .. (okT and tag(st) or "THROW") .. "/"
      .. (okA and tag(ac) or "THROW")
    else
      snap.swd = ti
    end
  else
    snap.swd = "THROW"
  end
  -- GCD 见证：589 的 duration 对象 GetRemainingDuration
  local okG, gdur = pcall(C_Spell.GetSpellCooldownDuration, 589, true)
  if okG then
    local t = tag(gdur)
    if t == "ud" then
      local gr = {}
      probe_methods(gdur, gr, "g")
      snap.gcd589 = gr["g_rem"] or "nil"
    else
      snap.gcd589 = t
    end
  else
    snap.gcd589 = "THROW"
  end
  DB.mid[#DB.mid + 1] = snap
  if #DB.mid > MID_MAX then table.remove(DB.mid, 1) end
end

-- ── 渲染 UI（名字 2 行 + follow 3 行，全部原样 SetText 不判密） ──────
local nameFS, nameFS2, acdFS, dobjFS, swdFS, hdrFS

local function pick_font()
  local candidates = {}
  if GetLocale() == "zhCN" then candidates[#candidates + 1] = "ARHei.ttf" end
  for _, name in ipairs({ "ARKai_T.ttf", "ARHei.ttf", "FRIZQT__.CJX" }) do
    candidates[#candidates + 1] = name
  end
  local probe = UIParent:CreateFontString(nil, "BACKGROUND")
  for _, name in ipairs(candidates) do
    local ok = pcall(probe.SetFont, probe, "Fonts\\" .. name, 26, "OUTLINE")
    if ok and probe:GetFont() then return "Fonts\\" .. name end
  end
  return nil
end

local function name_sample()
  local DB = PBProbeGoalDB
  DB.names = DB.names or {}
  local entry = { t = string.format("%.0f", GetTime() or -1) }
  entry.exists = tag(UnitExists("target"))
  local okN, name = pcall(UnitName, "target")
  entry.name = okN and tag(name) or "THROW"
  local okG, gname = pcall(GetUnitName, "target", true)
  entry.gname = okG and tag(gname) or "THROW"
  if C_Secrets and C_Secrets.ShouldUnitIdentityBeSecret then
    entry.idSecret = call(C_Secrets.ShouldUnitIdentityBeSecret, "target")
  end
  DB.names[#DB.names + 1] = entry
  if #DB.names > 20 then table.remove(DB.names, 1) end

  -- 渲染：原样 SetText，无真值测试/比较（Musca Text.lua:236-240 同款）。
  -- SetText(nil) = 清空，安全。机密值走透传，屏幕渲染真伪由截图判读。
  pcall(nameFS.SetText, nameFS, name)
  pcall(nameFS2.SetText, nameFS2, gname)
  hdrFS:SetText("PBProbeGoal " .. VERSION .. "  name=" .. entry.name
    .. "  idSecret=" .. (entry.idSecret and tag(entry.idSecret) or "n/a"))
  return entry
end

-- follow 行：灭槽 CD 三路原始值透传（0.2s 节流，绝不判密/比较）
local function follow_tick()
  -- ACD：GetActionCooldown(灭槽).duration 原样
  if followSlot then
    local okA, s, d = pcall(GetActionCooldown, followSlot)
    if okA then pcall(acdFS.SetText, acdFS, d) end
  else
    acdFS:SetText("-")
  end
  -- DOBJ：GetRemainingDuration 返回值原样（机密数字就在这里透传）
  if C_Spell and C_Spell.GetSpellCooldownDuration then
    local ok, dur = pcall(C_Spell.GetSpellCooldownDuration, FOLLOW_SPELL, true)
    if ok then
      local t = tag(dur)
      if t == "ud" then
        local okI, meth = pcall(function() return dur.GetRemainingDuration end)
        if okI and meth ~= nil then
          local okR, rem = pcall(meth, dur)
          if okR then
            pcall(dobjFS.SetText, dobjFS, rem)
          else
            dobjFS:SetText("ERR")
          end
        else
          dobjFS:SetText(okI and "nomethod" or "ERR")
        end
      else
        dobjFS:SetText(t)
      end
    else
      dobjFS:SetText("ERR")
    end
  else
    dobjFS:SetText("n/a")
  end
  -- SWDCD：C_Spell.GetSpellCooldown(1309595).duration 原样
  local okS, info = pcall(C_Spell.GetSpellCooldown, FOLLOW_SPELL)
  if okS then
    local ti = tag(info)
    if ti == "tbl" or ti == "ud" then
      local okD, d = pcall(function() return info.duration end)
      if okD then pcall(swdFS.SetText, swdFS, d) end
    else
      swdFS:SetText(ti)
    end
  else
    swdFS:SetText("ERR")
  end
end

-- ── 框架接线 ──────────────────────────────────────────────────────────
local f = CreateFrame("Frame")
local since_mid, since_follow = 0, 0

f:RegisterEvent("PLAYER_LOGIN")
f:RegisterEvent("PLAYER_TARGET_CHANGED")
f:RegisterEvent("PLAYER_REGEN_DISABLED")
f:RegisterEvent("PLAYER_REGEN_ENABLED")
f:RegisterEvent("PLAYER_LOGOUT")
f:SetScript("OnEvent", function(_, event)
  pcall(function()
    if event == "PLAYER_LOGIN" then
      C_Timer.After(5, function()
        pcall(full_scan, "login")
        pcall(name_sample)
      end)
    elseif event == "PLAYER_TARGET_CHANGED" then
      pcall(name_sample)
    elseif event == "PLAYER_REGEN_DISABLED" then
      pcall(full_scan, "combat_start")
    elseif event == "PLAYER_REGEN_ENABLED" then
      pcall(full_scan, "combat_end")
    elseif event == "PLAYER_LOGOUT" then
      -- 落盘前尽力刷版本标记（2026-11-20 实证：SV 落盘值来自重载前旧内存，
      -- 本事件在本服是否可靠触发未验证——版本判据看 SV 新字段，不依赖这里；
      -- logoutAt 键有无 = 本事件触发与否的自证键）
      PBProbeGoalDB.build = VERSION
      PBProbeGoalDB.buildAt = date and date("%Y-%m-%d %H:%M:%S") or "?"
      PBProbeGoalDB.logoutAt = date and date("%Y-%m-%d %H:%M:%S") or "?"
    end
  end)
end)

f:SetScript("OnUpdate", function(_, elapsed)
  pcall(function()
    elapsed = elapsed or 0
    -- follow 行：任何时刻都刷（含脱战），0.2s 节流
    since_follow = since_follow + elapsed
    if since_follow >= 0.2 then
      since_follow = 0
      follow_tick()
    end
    -- 战斗中滚动采样：3s 节流
    local okC, inCombat = pcall(UnitAffectingCombat, "player")
    if okC and tag(inCombat) == "b:1" then
      since_mid = since_mid + elapsed
      if since_mid >= 3 then
        since_mid = 0
        mid_sample()
      end
    else
      since_mid = 0
    end
  end)
end)

-- ── UI 创建 ───────────────────────────────────────────────────────────
do
  local anchor = CreateFrame("Frame", "PBProbeGoalHost", UIParent)
  anchor:SetSize(700, 190)
  -- 上移避开并行会话 PBProbeCD 的同位 overlay（其占 BOTTOM+240 一带）
  anchor:SetPoint("BOTTOM", UIParent, "BOTTOM", 0, 460)
  anchor:SetFrameStrata("TOOLTIP")
  local path = pick_font()
  local function mk(size, r, g, b)
    local fs = anchor:CreateFontString(nil, "OVERLAY")
    if path then fs:SetFont(path, size, "OUTLINE") end
    fs:SetTextColor(r or 1, g or 1, b or 1, 1)
    return fs
  end
  hdrFS = mk(12, 0.8, 0.8, 0.8);  hdrFS:SetPoint("TOP", anchor, "TOP", 0, 0)
  nameFS = mk(26);                nameFS:SetPoint("TOP", anchor, "TOP", 0, -14)
  nameFS2 = mk(26, 1, 0.82, 0);   nameFS2:SetPoint("TOP", anchor, "TOP", 0, -46)
  -- follow 三行：左标签（静态纯文本）+ 右值（原样透传）
  local function labeled(labelText, y)
    local lab = mk(18, 0.6, 0.9, 1)
    lab:SetPoint("TOP", anchor, "TOP", -280, y)
    lab:SetText(labelText)
    local val = mk(18, 1, 1, 1)
    val:SetPoint("TOP", anchor, "TOP", 0, y)
    return val
  end
  acdFS = labeled("ACD", -78)
  dobjFS = labeled("DOBJ", -106)
  swdFS = labeled("SWDCD", -134)
  hdrFS:SetText("PBProbeGoal " .. VERSION .. " 初始化…")
  nameFS:SetText("")
  nameFS2:SetText("")
  acdFS:SetText("-")
  dobjFS:SetText("-")
  swdFS:SetText("-")
end

-- ── 命令 ──────────────────────────────────────────────────────────────
SLASH_PBGOAL1 = "/pbgoal"
SlashCmdList["PBGOAL"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "scan" then
    pcall(full_scan, "manual")
  elseif msg == "name" then
    local e = name_sample()
    print("[PBProbeGoal] name=" .. e.name .. " idSecret=" .. tag(e.idSecret))
  elseif msg == "wipe" then
    PBProbeGoalDB = { wiped = string.format("%.0f", GetTime() or -1) }
    print("[PBProbeGoal] DB 已清空")
  else
    print("[PBProbeGoal] 用法: scan | name | wipe")
  end
end

-- SavedVariables 载入后初始化
PBProbeGoalDB = PBProbeGoalDB or {}
PBProbeGoalDB.build = VERSION
PBProbeGoalDB.buildAt = date and date("%Y-%m-%d %H:%M:%S") or "?"
