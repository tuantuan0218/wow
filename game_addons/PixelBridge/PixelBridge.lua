-- PixelBridge v1 — Secret 值像素桥
-- 合法通道（wuxianwow API 手册实证）：机密值可原样交给 FontString:SetText
--   （SecretArguments: AllowedWhenTainted）；运算/比较/分支直接报错。
-- 架构：每个数值渲染在独立背景色的固定格子里，外部 Python 截屏按色定位、
--   从校准条自动建字形模板解码 —— 免 OCR 库、免字体文件、自适应 UI 缩放。
-- 与 HPProbe 的区别：HPProbe 用 == 比较问值（机密值比较=报错，已证死路）；
--   本插件只做 SetText 透传，零机密值运算。

local CW, CH, GAP = 64, 22, 4
local ROWS = 4      -- 2026-11-30：+MANA 格（14 格 = 4 行；第 4 行只有 1 格）
local COLS = 4

-- 调试：每个 key 只打一次错误到聊天框（外部 OCR 定位根因用）
local _seen = {}
local function dbg(key, err)
  if not _seen[key] then
    _seen[key] = true
    print("[PBDBG]", key, tostring(err))
  end
end

-- 动作条槽位定位：GetActionInfo 长期被认为缺失（旧注释：API 手册 0 命中），
-- 但 2026-11-19 PBProbeGoal 探针实证它可用（脱战 info=spell:n:... 全量返回）。
-- 另一关键实证：本服法术 CD 不映射到槽位层（灭槽 55 GetActionCooldown 恒
-- st=0/du=0）——槽层冷却只对物品/某些宏有效，法术 CD 必须走法术层
-- duration 对象（见下方 CDMUX 块的 cd_final_sec）。
-- （CDREADY/CDLEFT 已移除：战斗中恒机密遮罩，由 PSPCCD/PCDUI 探针取代）

-- 时长对象 → 秒（LuaDurationObject 成员未知，逐个探测）
-- 2026-11-19：GetRemainingDuration 提到首位（Musca IsDurationObject 实证的
-- 主通道，SecretRestrictions.lua:117；旧电池只有 GetSeconds/.seconds/
-- GetMilliseconds 三个，漏了最关键的一个）。方法/字段索引全 pcall。
local function duration_sec(d)
  if d == nil then return nil end
  local okM, mRem = pcall(function() return d.GetRemainingDuration end)
  if okM and mRem ~= nil then
    local okR, r = pcall(mRem, d)
    if okR and r ~= nil then return r end
  end
  local ok, r = pcall(function() return d:GetSeconds() end)
  if ok and r ~= nil then return r end
  ok, r = pcall(function() return d.seconds end)
  if ok and r ~= nil then return r end
  ok, r = pcall(function() return d:GetMilliseconds() end)
  if ok and r ~= nil then return r / 1000 end
  return nil
end

-- ═══ CDMUX / SWDCD / TGTHASH 三格导出（Phase 3，2026-11-19）═══════════
-- 目标（goal）：全动作条 CD + 目标名字哈希的非视觉导出。
-- 铁律：
--   · 独立于 PBRotate：数据源 GetActionCooldown(槽位)/C_Spell，绝不碰
--     decide()/tickFunc（v13 冻结教训：spellCdLeft 进关键路径即冻结）
--   · 可能机密的值一律 pcall 包裹，绝不上抛；读不出 → "--"/999 标记
--   · OnUpdate 里的 mux_step 单独 pcall，抛错只丢本拍不丢整帧
--
-- CDMUX 编码（6 位数字 "SSSCCC"）：
--   SSS = 动作条槽位 001-120，每拍轮转一个有内容的槽（65 槽 ≈ 1.3s 一轮）
--   CCC = 该槽剩余秒 000-998；999 = 机密/不可读
--   000000 = 无任何有内容槽位
--   Python 逐帧采样累积成 slot→剩余秒 快照（带时间戳老化）。
-- SWDCD 编码（3 位数字）：灭 剩余秒，999 = 不可读，-- = API 缺失。
-- ★2026-12-04：ID 由 1309595 → 1309633。SlotDump v2 全槽枚举实证服务端已换 ID
--（槽 7 = spell:1309633:暗言术：灭；旧 1309595 已不存在——GetSpellCooldown 对
-- 不存在的 ID 恒返 ready → 000 假「可放」，比没有通道更毒）。
-- 旧 ID 实证存档：archive/probes/PBCD_FINDINGS.md（11-19 combatlog 1309595）。
-- TGTHASH 编码（6 位数字）：目标名哈希（byte×31 累积 mod 1e6，明文名才
--   算得动；机密名 → "--"）。000000 = 无目标。仅日志/识别，不入控制流。
local MUX_SWD_SPELL = 1309635    -- ★2026-12-07 换代：SLOTDUMP 实证 1309633→1309635
                                 --（旧 ID 被服务端复用→GetSpellCooldown 恒 998）

-- ★2026-12-07 战斗免疫 CD：SPELL_CAST_SUCCESS 打时间戳自算（mbCastT 同款扩展）。
--   背景：法术层 GetSpellCooldown 战斗中恒 998（机密遮罩），灭/星辰/震爆三键
--   的战斗 CD 只有这条可靠路径。键 = CLEU spellName 明文；时长为实测值。
local PB_CASTTS = {}             -- spellName -> last cast GetTime()
local PB_LAST_COMBAT = nil       -- ★castts-30：最后战斗旗标墙钟（OOC 重播种尾迹门）
_G.PBVER = "castts-38"            -- ★插桩：非 nil = 本补丁已加载
_G.PBCASTN = 0
_G.PBCLUEVT = 0            -- ★插桩：加载即存在，0=事件从未触发
_G.PBUSCSN = 0            -- ★插桩：同上（兜底通道）
_G.PBCLUEVT = 0            -- ★插桩：加载即存在，0=事件从未触发
_G.PBUSCSN = 0            -- ★插桩：同上（兜底通道）                   -- ★插桩：成功记录的施放次数
_G.PBCASTDBG = "-"               -- ★插桩：最近一次 cast 的 id/name 可读性样本
-- ★时长用 PBRotate/学习表权威值：震爆 cd=0（PBRotate L287：本服无真 CD，只有 GCD）
--   → 不进自算集；灭 28.007（12-05 学习表）；星辰 30.012（12-05 实测 Δ0.012）
local PB_CD_DUR = {
  ["暗言术：灭"] = 18.0,   -- ★2026-12-07 用户报实值（旧 28 是 12-05 学习值，服务器已改）
  ["星辰碎片"] = 30.0,   -- ★2026-12-07 定案：12-05 学习表权威值 30.012（用户确认实测）；
                         --   24 是倒数中段首见值被误当时长——"CD 没走完就翻页"的根因
  ["心灵震爆"] = 5.5,    -- ★2026-12-07 用户二次确认实值 5.5（推翻"无 CD"误判——
                         --   当时把"系统没判心爆 CD"误读成了"游戏无 CD"）
}
-- ★2026-12-07 真值通道（castts-21）：按钮冷却框直读（战斗中不遮罩！实测
--   GetCooldownTimes 返回 (startTime_ms, duration_ms)。★口径定案（castts-20
--   _pbct_watch.log 硬证据）：首返≈45.1e6=uptime 毫秒域=startTime；次返=时长
--   （1500=GCD/24000=瘟疫/30000=星辰/5500=震爆），不是剩余！剩余必须 Lua 侧算
--   st+du-GetTime()*1000。当年"duration, remainingTime"注释字段标反，
--   cd_channel 旧 parse 把 duration 当 rem 均源于此，勿再相信旧注释。
--   FindSpellActionButtons(sid) → 按钮名 → _G[name..Cooldown]。
--   返回 rem_ms（剩余毫秒，>1500 才算真 CD；≤1500 = GCD/就绪）；不可用 → nil。
-- ★2026-12-07 按名直读（castts-27）：castts-20 的 PBCT 探针实证
--   _G["ActionButton7Cooldown"]:GetCooldownTimes() 返回真值（18000/5500ms）。
--   语义：当前页 pos7 的 CD（rotator 翻到哪页，它就报谁的——正好是 R 的目标）。
local function pb_frame_rem_by_name(fname)
  local f = _G[fname]
  if type(f) ~= "table" or type(f.GetCooldownTimes) ~= "function" then
    return nil
  end
  local okT, st, du = pcall(f.GetCooldownTimes, f)
  if not okT or type(st) ~= "number" or type(du) ~= "number" then
    return nil
  end
  if du <= 1500 then return 0 end
  local rem = st + du - GetTime() * 1000.0
  if rem < 0 then rem = 0 end
  return math.floor(rem)
end

-- ★2026-12-07 真值通道终版（castts-25）：按动作条槽位号找框架，直读其冷却框。
--   枚举证实框架层有真值（MultiBarRightButton7 曾实测 14250→183ms 倒数）。
--   槽位坐标（SLOTDUMP）：7=灭(动态页) 179=灭(静态兜底) 19=瘟疫 31=拥抱 43=震爆 55=星辰
local PB_SLOT_NAME = {"ActionButton", "MultiBarBottomLeftButton",
                      "MultiBarBottomRightButton", "MultiBarLeftButton",
                      "MultiBarRightButton", "MultiBar5Button",
                      "MultiBar6Button", "MultiBar7Button"}
local function pb_frame_rem_by_slot(slotId)
  if type(slotId) ~= "number" then return nil end
  for _, base in ipairs(PB_SLOT_NAME) do
    for i = 1, 12 do
      local btn = _G[base .. i]
      if type(btn) == "table" then
        local act = btn.action
        if type(act) ~= "number" then
          local okA, a2 = pcall(function() return btn:GetAttribute("action") end)
          if okA and type(a2) == "number" then act = a2 end
        end
        if act == slotId then
          local f = _G[base .. i .. "Cooldown"]
          if f == nil and type(btn.Cooldown) == "table" then f = btn.Cooldown end
          if type(f) == "table" and type(f.GetCooldownTimes) == "function" then
            local okT, st, du = pcall(f.GetCooldownTimes, f)
            if okT and type(st) == "number" and type(du) == "number" then
              if du <= 1500 then return 0 end
              local rem = st + du - GetTime() * 1000.0
              if rem < 0 then rem = 0 end
              return math.floor(rem)
            end
          end
        end
      end
    end
  end
  return nil
end

local function pb_frame_rem_ms(sid)
  if type(sid) ~= "number" then return nil end
  if type(C_ActionBar) ~= "table"
      or type(C_ActionBar.FindSpellActionButtons) ~= "function" then
    return nil
  end
  local okB, btns = pcall(C_ActionBar.FindSpellActionButtons, sid)
  if not okB or type(btns) ~= "table" or #btns == 0 then return nil end
  -- ★2026-12-07（castts-24）：返回的是按钮对象（非名字串）——
  --   双路取冷却框：GetName()..Cooldown 拼名 / 直接取子框架
  local btn = btns[1]
  local f = nil
  if type(btn) == "table" then
    if type(btn.GetName) == "function" then
      f = _G[tostring(btn:GetName()) .. "Cooldown"]
    end
    if f == nil and type(btn.Cooldown) == "table" then
      f = btn.Cooldown
    end
  elseif type(btn) == "string" then
    f = _G[btn .. "Cooldown"]
  end
  if f == nil or type(f.GetCooldownTimes) ~= "function" then return nil end
  local okT, st, du = pcall(f.GetCooldownTimes, f)
  if not okT or type(st) ~= "number" or type(du) ~= "number" then return nil end
  if du <= 1500 then return 0 end          -- GCD/就绪
  local nowMs = GetTime() * 1000.0
  local rem = st + du - nowMs
  if rem < 0 then rem = 0 end
  return math.floor(rem)
end

local PB_FRAME_T = nil        -- ★框架枚举节流锚（2s）
local PB_FRAME_CACHE = ""    -- ★框架枚举缓存

local function pb_cast_left_str(name, sid)
  local dur = PB_CD_DUR[name] or 0
  -- ★castts-28：取 name/sid 两键中史新的时间戳。旧逻辑 name 键优先——
  --   战斗中 GetSpellInfo 名字解析被机密化时只有 sid 键在更新，name 键
  --   停留在旧时间戳 → 30s 后恒报 "000" 假就绪（07:31 战斗实证
  --   PBSTARCD 000 + PBSTARID 不存在的病根）。
  local ts = PB_CASTTS[name]
  if sid ~= nil then
    local ts2 = PB_CASTTS[sid]
    if ts2 ~= nil and (ts == nil or ts2 > ts) then ts = ts2 end
  end
  if ts == nil then return nil end
  local left = dur - (GetTime() - ts)
  if left <= 0 then return "000" end
  return string.format("%03d", math.floor(left + 0.999))
end    -- 灭（12-04 SlotDump 实证换 ID；旧 1309595 已失效）
local muxSlot = 0                -- CDMUX 游标（1-120）
local muxOut = "000000"

local function pb_cd_left_sec(st, du)
  -- 明文数字对 → 剩余秒（floor）；任一环机密/异常 → nil（消费端打 999）
  local ok, left = pcall(function()
    if type(st) == "number" and type(du) == "number" and du > 0 then
      local l = st + du - GetTime()
      if l > 0 then return math.floor(l) end
      return 0
    end
    return 0
  end)
  if ok then return left end
  return nil
end

-- 槽→法术缓存（2026-11-19 实证：本服法术 CD 不映射到槽位层——灭在槽 55
-- 但 GetActionCooldown 恒 st=0/du=0，纯槽层 mux 会恒导 000）。法术层
-- duration 对象 GetRemainingDuration 才是真值（探针 dobj=ud rem 可读）。
-- GetActionInfo 探针实证可用（info=spell:n:...）；全 pcall，缓存 10s 重建。
local slotSpell = {}
local slotSpellAt = 0

local function resolve_slot_spell(slot)
  if type(GetActionInfo) ~= "function" then return nil end
  local ok, atype, aid = pcall(GetActionInfo, slot)
  if not ok then return nil end
  local okS, isStr = pcall(function() return type(atype) == "string" end)
  if not (okS and isStr) then return nil end
  if atype == "spell" and type(aid) == "number" then return aid end
  if atype == "macro" and type(GetMacroSpell) == "function"
      and type(aid) == "number" then
    local okM, mspell = pcall(GetMacroSpell, aid)
    if okM and type(mspell) == "number" then return mspell end
  end
  return nil
end

local function slot_spell(slot)
  local now = GetTime() or 0
  if now - slotSpellAt > 10 then
    slotSpellAt = now
    for k in pairs(slotSpell) do slotSpell[k] = nil end
  end
  local v = slotSpell[slot]
  if v == nil then
    v = resolve_slot_spell(slot) or false
    slotSpell[slot] = v
  end
  return v or nil
end

-- 法术层剩余秒 → (秒, uncertain)：duration 对象 GetRemainingDuration
-- （Musca 主通道）。nil 返回时 uncertain=true 表示「对象在但读不出」
-- （可能机密在 CD），false 表示「对象不存在/无从读」。rem 算术全 pcall
-- （机密数字 floor 即抛，与 issecretvalue 判定等效且少一个全局依赖）。
local function spell_rem_sec(sid)
  if not (C_Spell and C_Spell.GetSpellCooldownDuration) then
    return nil, false
  end
  local okO, dObj = pcall(C_Spell.GetSpellCooldownDuration, sid, true)
  if not okO then return nil, false end
  local okN, isNil = pcall(function() return dObj == nil end)
  if okN and isNil then return nil, false end
  local okI, meth = pcall(function() return dObj.GetRemainingDuration end)
  if not (okI and meth ~= nil) then return nil, false end
  local okR, rem = pcall(meth, dObj)
  if not okR then return nil, true end
  local okF, f = pcall(function() return math.floor(rem) end)
  if okF and f ~= nil then return f, false end
  return nil, true
end

-- 合并槽层/法术层读数（mux 与 SWDCD 共用，语义唯一）：法术层可读 → 真值
-- 优先；对象在但读不出（uncertain）→ 999 机密标记；两层都无信息 → 0
-- （v1 语义：视为 ready，README 已注明）。
local function cd_final_sec(slot_sec, sid)
  local sec = slot_sec
  if sid then
    local rem, uncertain = spell_rem_sec(sid)
    if rem ~= nil then
      sec = rem
    elseif uncertain then
      sec = 999
    end
  end
  if sec == nil then sec = 0 end
  if sec > 998 then sec = 998 end
  return sec
end

local function pb_cd_mux_step()
  -- 每拍推进一个有内容槽位；120 次找不到（全空）→ 导出 000000
  for _ = 1, 120 do
    muxSlot = muxSlot % 120 + 1
    local okH, has = pcall(HasAction, muxSlot)
    if okH and has == true then        -- HasAction 布尔明文（探针 b:1 实证）
      local sec                        -- nil=读不出；0=无 CD
      local okA, st, du = pcall(GetActionCooldown, muxSlot)
      if okA then sec = pb_cd_left_sec(st, du) end
      -- 槽层读不出或 du=0（本服实证）→ cd_final_sec 内落法术层 duration 对象
      sec = cd_final_sec(sec, slot_spell(muxSlot))
      muxOut = string.format("%03d%03d", muxSlot, sec)
      return
    end
  end
  muxOut = "000000"
end

local function pb_cd_mux()
  return muxOut
end

-- ═══ 通用法术层 CD（2026-12-04 重构：SWD/星辰/震爆 共用一份实现，R5 反重复）══
-- 读 C_Spell.GetSpellCooldown(sid) 五字段 → 明文数字对算剩余秒 →
-- 机密/字段异常 → cd_final_sec 内落 duration 对象回退。
-- 返回 3 位数字字符串（"NNN" 剩余秒 / "999" 机密 / "998" 封顶）。
-- API 缺失或 info 为 nil → 返回 noapi 标记（SWD 历史语义 "--"；星辰 "-"=未解析）。
local function spell_cd_str(sid, noapi)
  if type(C_Spell) ~= "table"
      or type(C_Spell.GetSpellCooldown) ~= "function" then
    return "--"
  end
  local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
  if not ok or info == nil then return noapi end
  -- info 是普通 table（探针实证 tbl）；字段可能机密 → 取数全 pcall
  local okD, du = pcall(function() return info.duration end)
  local okT, st = pcall(function() return info.startTime end)
  local sec = nil
  if okD and okT then sec = pb_cd_left_sec(st, du) end
  -- 字段机密/读不出 → cd_final_sec 内落 duration 对象回退（共用合并语义）
  sec = cd_final_sec(sec, sid)
  return string.format("%03d", sec)
end

local function pb_swd_cd()
  return spell_cd_str(MUX_SWD_SPELL, "--")
end

-- ═══ 星辰碎片 CD（键 9，2026-12-04 CD 判断问题）═══════════════════
-- 本服无静态 ID（SlotDump v1 定案：官方 spellID 记录找不到，私服自定义），
-- 运行期两级解析（10s 缓存）：
--   ① 名字→ID：C_Spell.GetSpellInfo(名字).spellID，兜底 GetSpellInfo 第 7 返回值
--   ② 兜底：枚举 1..120 动作条槽，GetActionInfo=spell 且技能名同名
--   两级都失败 → 无 ID。
-- 导出 _G.PBSTARCD，编码与 PBSWDCD 同款外加一态：
--   "--"=API 缺失  "-"=未解析到技能（键位/名字都找不到）  "999"=机密  "NNN"=剩余秒
-- 消费方 tools/cd_watch.py；三种空必须分开（同 PBSWDCD 的三态纪律）。
local STAR_NAME = "星辰碎片"
local starSid, starAt = nil, 0

local function spell_id_by_name(name)
  if type(C_Spell) == "table" and type(C_Spell.GetSpellInfo) == "function" then
    local ok, info = pcall(C_Spell.GetSpellInfo, name)
    if ok and type(info) == "table" and type(info.spellID) == "number" then
      return info.spellID
    end
    if ok and type(info) == "number" then return info end
  end
  if type(GetSpellInfo) == "function" then
    -- classic GetSpellInfo(name) → name,rank,icon,castTime,minRange,maxRange,spellID
    local ok, _, _, _, _, _, sid = pcall(GetSpellInfo, name)
    if ok and type(sid) == "number" then return sid end
  end
  return nil
end

local function star_sid_by_bar()
  if type(GetActionInfo) ~= "function" then return nil end
  -- 2026-12-04：范围 120 → 192。SLOTBARS frame 探针实证本服 MultiBar5/6/7
  -- 映射槽位 145-180（键 5-0 = MULTIACTIONBAR6BUTTON1-6 = 槽 157-162），
  -- 旧 1..120 枚举永远扫不到键位区。
  for slot = 1, 192 do
    local ok, atype, aid = pcall(GetActionInfo, slot)
    if ok and atype == "spell" and type(aid) == "number" then
      local nm = nil
      if type(C_Spell) == "table" and type(C_Spell.GetSpellInfo) == "function" then
        local okI, info = pcall(C_Spell.GetSpellInfo, aid)
        nm = (okI and type(info) == "table") and info.name or nil
      elseif type(GetSpellInfo) == "function" then
        local okN, n1 = pcall(GetSpellInfo, aid)
        nm = okN and n1 or nil
      end
      if nm == STAR_NAME then return aid end
    end
  end
  return nil
end

local function star_resolve()
  local now = GetTime() or 0
  if now - starAt < 10 then return starSid end
  starAt = now
  starSid = spell_id_by_name(STAR_NAME) or star_sid_by_bar()
  return starSid
end

local function pb_star_cd()
  local sid = star_resolve()
  if not sid then return "-" end
  return spell_cd_str(sid, "-")
end

-- ═══ 心灵震爆 CD（键 8 → 页4 R，本服 10945）══
-- 11-19 实测本服 cd=0（无真 CD，只看 GCD），但服务端已换过 spellID
-- （灭 1309595→1309633 实证会热更）——活通道强于冻结假设：
-- 本服若无 CD 恒导 000；若有 8s CD 则如实递减。消费方 cd_watch。
local MB_SPELL = 10945
local function pb_mb_cd()
  return spell_cd_str(MB_SPELL, "--")
end

local function pb_tgt_hash()
  local ok, name = pcall(UnitName, "target")
  if not ok then return "--" end
  -- 明文名才算得动哈希；机密名任何 string 运算都抛 → pcall 兜住 → "--"
  local okH, h = pcall(function()
    if name == nil then return 0 end   -- 明文 nil = 无目标（机密时这行会抛）
    local n = 0
    for i = 1, #name do
      n = (n * 31 + string.byte(name, i)) % 1000000
    end
    return n
  end)
  if not okH or h == nil then return "--" end
  return string.format("%06d", h)
end

-- （cooldown_left_sec 已移除：唯一消费者 CDREADY/CDLEFT 已删，见上）

-- 读条/引导的结束时刻（统一折算成"秒"口径返回剩余秒数）
-- 注意：endTime 是第 6 个返回值（1-4 位是名字/子文本/文本/贴图）。
-- 旧代码取第 4 位拿到贴图字符串，这是 casting=true 但 castleft=0 的根因。
-- 返回值逐个 pcall 探测数字：老/新客户端索引不同，机密值 type() 会抛错。
local function cast_left_sec()
  if type(UnitCastingInfo) ~= "function" then return nil end
  local r = {UnitCastingInfo("player")}
  if r[1] == nil and type(UnitChannelInfo) == "function" then
    r = {UnitChannelInfo("player")}
  end
  if r[1] == nil then return 0 end
  local last, secret = nil, false
  for i = 1, 12 do
    local ok, isnum = pcall(function() return type(r[i]) == "number" end)
    if not ok then secret = true          -- 机密值：type() 抛错
    elseif isnum then last = r[i] end     -- startTime<endTime，取最后一个数字
  end
  if last == nil then
    if secret then return nil end         -- 数字全被掩码 → "--"，别报假 0
    return 0
  end
  local left
  if last > 1e11 then                     -- Unix epoch 毫秒
    left = last - time() * 1000
  elseif last > 1e8 then                  -- GetTime 口径毫秒
    left = last - GetTime() * 1000
  else                                    -- 秒口径
    left = last - GetTime()
    if left <= 0 then return 0 end
    return math.floor(left + 0.999)
  end
  if left <= 0 then return 0 end
  return math.floor(left / 1000 + 0.999)  -- 毫秒 → 剩余整数秒（向上取整）
end

-- 心灵之火全阶 ID（588 只是 1 阶；本服实际施法挂的是高阶光环，单查 588 恒 nil
-- → BUFFMISS 恒报缺火 → Python 每 8s 重按烧蓝。实证：buffs=2/auraok=2 仍 bm=2，
-- 施法成功 mp-64 后 bm 不清）。判据：任一阶 ID 命中 或 光环名 == "心灵之火"。
-- 2026-11-19 SV 扫描表实锤：本服心灵之火 Aura ID = 7128 / 602（自定义
-- rank），标准阶表全漏 → has_inner_fire 恒 false → 缺位码恒 5 无限重按。
-- 经验：本服技能 ID 全以 SV 扫描表为准，标准 rank ID 只当兜底。
local INNER_FIRE_IDS = { 7128, 602, 588, 1004, 1005, 1006, 10892, 10893,
    10894, 10895, 10896, 10897, 10898, 17081, 17082, 17083,
    252862, 252863, 252864 }
local function has_inner_fire()
  if type(C_UnitAuras) ~= "table"
      or type(C_UnitAuras.GetPlayerAuraBySpellID) ~= "function" then
    return nil
  end
  for _, sid in ipairs(INNER_FIRE_IDS) do
    local ok, a = pcall(C_UnitAuras.GetPlayerAuraBySpellID, sid)
    if ok and a ~= nil then return true end
  end
  -- 按名兜底（阶数/改版 ID 未收录时）：非机密态可直读名字
  if type(C_UnitAuras.GetAuraDataByIndex) == "function" then
    for i = 1, 40 do
      local ok, data = pcall(C_UnitAuras.GetAuraDataByIndex, "player", i, "HELPFUL")
      if not ok or data == nil then break end
      local okN, nm = pcall(function() return data.name end)
      if okN and nm == "心灵之火" then return true end
    end
  end
  return false
end

-- 真言术：韧全阶 ID（1244 只是 2 阶；高阶挂在身上时单查 1244 恒 nil
-- → bm 恒报缺韧 → Python 缺补规则 + 插件 keeper 无限补 → GCD 卡死，2026-11-10 实锤）
-- 2026-11-19 SV 扫描表：本服韧 Aura ID 含 2791（自定义 rank，补收）。
local PF_IDS = { 1243, 1244, 1245, 1246, 2791, 10937, 10938, 48161, 48162,
    253892, 253893 }
local function has_pf()
  if type(C_UnitAuras) ~= "table"
      or type(C_UnitAuras.GetPlayerAuraBySpellID) ~= "function" then
    return nil
  end
  for _, sid in ipairs(PF_IDS) do
    local ok, a = pcall(C_UnitAuras.GetPlayerAuraBySpellID, sid)
    if ok and a ~= nil then return true end
  end
  -- 按名兜底（阶数/改版 ID 未收录时）：非机密态可直读名字
  if type(C_UnitAuras.GetAuraDataByIndex) == "function" then
    for i = 1, 40 do
      local ok, data = pcall(C_UnitAuras.GetAuraDataByIndex, "player", i, "HELPFUL")
      if not ok or data == nil then break end
      local okN, nm = pcall(function() return data.name end)
      if okN and (nm == "真言术：韧" or nm == "真言术:韧") then return true end
    end
  end
  return false
end

-- 神圣之灵全阶 ID（WoW Forever 游戏文件实证：r1=14752 r2=14818 r3=14819
-- r4=27841；2026-11-13 bindonforever.com）。本服高阶可能再出自定义 ID
-- （IF/PF 前科），故与 IF/PF 同款按名兜底：任一阶 ID 命中 或 光环名命中。
local DS_IDS = { 14752, 14818, 14819, 27841 }
local function has_ds()
  if type(C_UnitAuras) ~= "table"
      or type(C_UnitAuras.GetPlayerAuraBySpellID) ~= "function" then
    return nil
  end
  for _, sid in ipairs(DS_IDS) do
    local ok, a = pcall(C_UnitAuras.GetPlayerAuraBySpellID, sid)
    if ok and a ~= nil then return true end
  end
  -- 按名兜底（阶数/改版 ID 未收录时）：非机密态可直读名字
  if type(C_UnitAuras.GetAuraDataByIndex) == "function" then
    for i = 1, 40 do
      local ok, data = pcall(C_UnitAuras.GetAuraDataByIndex, "player", i, "HELPFUL")
      if not ok or data == nil then break end
      local okN, nm = pcall(function() return data.name end)
      -- 精神祷言（Prayer of Spirit）：同属性互斥团buff，在位也该算"不缺"，
      -- 否则 bit16 常亮 → 键 0 反复重按进 60s 退避死循环
      if okN and (nm == "神圣之灵" or nm == "精神祷言"
                  or nm == "Prayer of Spirit") then return true end
    end
  end
  return false
end

-- 光环剩余秒（韧/心灵之火 <60s 提前补用，2026-11-09 02:0x 用户定案）
-- 返回："0"=未找到（缺失）/ 剩余整数秒 / "--"=未知（机密态/时长不可读）
-- duration 优先用 LuaDurationObject:GetSeconds()，兜底 expirationTime-GetTime()
local function aura_left_sec(target_ids, target_names)
  if type(C_Secrets) == "table"
      and type(C_Secrets.ShouldAurasBeSecret) == "function" then
    local okS, secret = pcall(C_Secrets.ShouldAurasBeSecret)
    if okS and secret then return "--" end
  end
  if type(C_UnitAuras) ~= "table"
      or type(C_UnitAuras.GetAuraDataByIndex) ~= "function" then
    return "--"
  end
  local idset = {}
  for _, sid in ipairs(target_ids) do idset[sid] = true end
  for i = 1, 40 do
    local ok, data = pcall(C_UnitAuras.GetAuraDataByIndex, "player", i, "HELPFUL")
    if not ok or data == nil then break end
    local okS, sid = pcall(function() return data.spellId end)
    local okN, nm = pcall(function() return data.name end)
    local hit = (okS and idset[sid] == true)
    if not hit and okN and target_names then
      for _, tn in ipairs(target_names) do
        if nm == tn then hit = true break end
      end
    end
    if hit then
      local okD, d = pcall(function() return data.duration end)
      if okD and d ~= nil then
        local s = duration_sec(d)
        if s ~= nil then return tostring(math.floor(s + 0.999)) end
      end
      local okE, exp = pcall(function() return data.expirationTime end)
      if okE and type(exp) == "number" and exp > 0 then
        local left = exp - GetTime()
        if left < 0 then left = 0 end
        return tostring(math.floor(left + 0.999))
      end
      return "--"
    end
  end
  return "0"
end

-- ═══ APIProbe 合并区（rows 5-7）：战斗机密态读取矩阵 + 事件状态机 ═══
-- 编码：0=API缺失 1=明文可读 2=调用/字段抛错=机密 3=返回但不可读/nil 4=机密表 6=C_系明文
-- 战斗锁定期间 RegisterEvent 被禁 → 注册全部 pcall + OnUpdate 重试（防战斗中 reload 打死插件）
PixelBridgeDB = PixelBridgeDB or { probe = {} }
local P = {
  logn = 0, logsid = "9", sidReadable = false, sidThrown = false,
  aurapay = nil, spccd = "--", usable = "--", rng17 = "--", cdui = "--",
  autoc = "--", bookok = "--", tgtdot = "--", mode = 1,
  ifst = 9, wsst = 9, shield_t = nil, acc = 0, batt = 0,
  tgtApply = 0, tgtRemove = 0, selfAura = 0, castOk = 0, ver = "0",
  pdisp = { 0, 0, 0, 0 },
  -- v2 攻击层状态（2026-11-11）
  failCode = 0, failT = 0, failSeq = 0, dmgSeq = 0, killSeq = 0, tgtSeq = 0,
  lastCastT = 0, glyphCache = {},
  -- 战斗态 CLEU 专项探针（一次性诊断用）
  cluCombat = nil, cluSidSample = nil, cluEventSample = nil,
  cluN = 0, cluErrN = 0,
  tgtDotEvents = 0,
}
local PB_SHIELD_IDS = { [17]=true,[592]=true,[600]=true,[3747]=true,[6065]=true,
  [10901]=true,[10902]=true,[11427]=true,[11428]=true }
local PB_IF_IDS = { [7128]=true,[602]=true,[588]=true,[1004]=true,
  [1005]=true,[1006]=true,[10892]=true,[10893]=true,[10894]=true,
  [10895]=true,[10896]=true,[10897]=true,[10898]=true,[17081]=true,
  [17082]=true,[17083]=true }
local PB_PWS_CD = 30

-- ═══ v2 攻击层：施法失败归因 + 战斗计数 ═══════════════════════════════
-- failType 在战斗机密态可能抛错（tostring 不可读）→ code 8。
-- 编码见 CONTRACT.md §3：1=距离 2=法力 3=目标无效 4=朝向 5=冷却 6=移动
--                       7=其它 8=不可读 9=未知
local FAIL_PAT = {
  { 1, { "距离", "out of range", "too far" } },
  { 2, { "法力", "mana" } },
  { 3, { "无效", "invalid", "no target", "必须有一个目标" } },
  { 4, { "正面", "front", "behind", "facing" } },
  { 5, { "冷却", "cooldown", "not ready", "尚未恢复" } },
  { 6, { "移动", "moving", "can't do that while" } },
}
local function pb_fail_code(ft)
  local ok, s = pcall(function() return string.lower(tostring(ft)) end)
  if not ok then return 8 end
  if s == nil or s == "" or s == "nil" then return 9 end
  for _, row in ipairs(FAIL_PAT) do
    local code, pats = row[1], row[2]
    for _, p in ipairs(pats) do
      if string.find(s, p, 1, true) then return code end
    end
  end
  return 7
end

-- 数值转字符串，机密值走 SetText 原样透传（唯一合法通道）
-- 关键：绝不对 v 做 ==/nil 比较（机密值比较必抛错），只用 pcall 包裹
local function pb_num(api, unit)
  local ok, v = pcall(api, unit)
  if not ok then return "--" end
  local okF, s = pcall(function() return string.format("%s", v) end)
  if okF then
    if s == nil or s == "" or s == "nil" then return "--" end
    return s
  end
  return v      -- 机密值：交给 SetText 透传
end
local function pb_bool(fn, nil_default)
  local ok, v = pcall(fn)
  if not ok then return "--" end
  local okT, t = pcall(type, v)
  if not okT then return "--" end
  if t == "nil" then return nil_default or "--" end
  if t ~= "boolean" then return "--" end
  return v and "1" or "0"
end

-- 法力读取：UnitPower("player") 在本服返回的是**机密数值**
-- （2026-11-11 /pbdiag 实证：UnitPower1 = nil --[[ secret value ]]，
--  对它做 math.floor 直接抛 "attempt to perform arithmetic on local 'n'
--  (a secret number value)"；而 UnitPowerMax 返回普通数字，所以 PWRMAX 正常）。
-- 机密值的唯一合法通道就是原样 SetText 透传 —— 这里绝不做 tonumber/取整，
-- 直接把 API 返回值交回去，让 OnUpdate 的 pcall(fs.SetText) 渲染。
local function pb_power(unit)
  local ok, v = pcall(UnitPower, unit)
  if not ok then return "--" end
  local okT, t = pcall(type, v)
  if not okT then return v end              -- 机密：原样透传，绝不运算
  if t == "nil" then return "--" end
  if t == "number" then
    -- 普通数值直接交给 SetText（format 会把 1050 变成 "1050"）
    return v
  end
  return "--"
end

local function pb_power_max(unit)
  local ok, v = pcall(UnitPowerMax, unit)
  if not ok then return "--" end
  local okT, t = pcall(type, v)
  if not okT then return v end
  if t == "nil" then return "--" end
  if t == "number" then return v end
  return "--"
end

-- ═══ 目标 DoT 追踪（用户 2026-11-11 定案的输出循环依赖）═══════════════
-- 需要知道目标身上有没有：暗言术：痛 / 噬灵瘟疫 / 吸血鬼拥抱。
-- 战斗机密态下 C_UnitAuras 的字段读不出来（/pbdiag 实证 tgtdot=3），
-- 所以主路走战斗日志事件（spellId 在 CLEU 里是明文），
-- 脱战且非机密时再用直读兜底自愈。
-- 全程只维护**普通 Lua 数字**，输出成 0..7 拖码给整数格 —— 零机密运算。
local PB_SWP_IDS = { 589, 594, 970, 992, 2767, 10892, 10893, 10894 }
local PB_DP_IDS  = { 2944, 19276, 19277, 19278, 19279, 19280 }
local PB_VE_IDS  = { 15286, 15290 }
local PB_MB_IDS  = { 8092, 8102, 8103, 8104, 8105, 8106,
                     10945, 10946, 10947 }
local PB_SWP_NAMES = { "暗言术：痛", "暗言术:痛", "Shadow Word: Pain" }
local PB_DP_NAMES  = { "噬灵瘟疫", "Devouring Plague" }
local PB_VE_NAMES  = { "吸血鬼拥抱", "Vampiric Embrace" }
local PB_MB_NAMES  = { "心灵震爆", "Mind Blast" }

local function pb_idset(ids)
  local t = {}
  for _, v in ipairs(ids) do t[v] = true end
  return t
end
local SWP_SET, DP_SET, VE_SET, MB_SET =
    pb_idset(PB_SWP_IDS), pb_idset(PB_DP_IDS),
    pb_idset(PB_VE_IDS), pb_idset(PB_MB_IDS)

-- 纯整数位运算（不碰任何机密值）：
--   bit_or(现状, 新位)       → 置位
--   bit_and_not(现状, 清位)  → 清位
-- 自己实现而不用 bit.bor，是为了不依赖是否加载了 bit 库。
local function bit_or(a, b)
  local r, m = 0, 1
  for _ = 1, 8 do
    if (a % (m * 2) >= m) or (b % (m * 2) >= m) then r = r + m end
    m = m * 2
  end
  return r
end
local function bit_and_not(a, b)
  local r, m = 0, 1
  for _ = 1, 8 do
    if (a % (m * 2) >= m) and (b % (m * 2) < m) then r = r + m end
    m = m * 2
  end
  return r
end

-- spellId/名字 → DoT 位（1=痛 2=瘟疫 4=拥抱），不认识返回 0
local function pb_dot_bit(spellId, name)
  local ok, sid = pcall(function() return spellId end)
  if ok and sid ~= nil then
    local okN, n = pcall(function() return tonumber(sid) end)
    if okN and n ~= nil then
      if SWP_SET[n] then return 1 end
      if DP_SET[n] then return 2 end
      if VE_SET[n] then return 4 end
    end
  end
  local okM, nm = pcall(function() return name end)
  if okM and nm ~= nil then
    local okS, ns = pcall(function() return tostring(nm) end)
    if okS and ns ~= nil then
      for _, v in ipairs(PB_SWP_NAMES) do
        if ns == v then return 1 end
      end
      for _, v in ipairs(PB_DP_NAMES) do
        if ns == v then return 2 end
      end
      for _, v in ipairs(PB_VE_NAMES) do
        if ns == v then return 4 end
      end
    end
  end
  return 0
end

-- 直读目标 debuff（仅非机密态）：把当前目标的 DoT 状态整体重算一遍
local function pb_dot_rescan()
  if type(C_Secrets) == "table"
      and type(C_Secrets.ShouldAurasBeSecret) == "function" then
    local okS, secret = pcall(C_Secrets.ShouldAurasBeSecret)
    if okS and secret then return end          -- 机密态：不碰，保留事件状态
  end
  if type(C_UnitAuras) ~= "table"
      or type(C_UnitAuras.GetAuraDataByIndex) ~= "function" then
    return
  end
  local bits = 0
  for i = 1, 40 do
    local ok, data = pcall(C_UnitAuras.GetAuraDataByIndex,
                           "target", i, "HARMFUL")
    if not ok or data == nil then break end
    local b = pb_dot_bit(data.spellId, data.name)
    if b ~= 0 then bits = bits + b end
  end
  P.tgtDot = bits
end

-- 格子用：只在**确实能读到**目标光环时返回数字，否则 "--"。
-- 为什么不能直接报 P.tgtDot（事件维护值）：战斗机密态下 CLEU 的 spellId
-- 也是 secret，位永远累积不起来，恒为 0。而 0 对 Python 是「合法结果 =
-- 目标身上什么都没有」→ 每 1.6 秒重按一次痛，无限循环（2026-11-11 实测）。
-- 报 "--" 让 Python 走本地推定（按键置位、到期清位），才是正确分工。
local function pb_tgt_dot_readable()
  if type(C_Secrets) == "table"
      and type(C_Secrets.ShouldAurasBeSecret) == "function" then
    local okS, secret = pcall(C_Secrets.ShouldAurasBeSecret)
    if okS and secret then return "--" end
  end
  if type(C_UnitAuras) ~= "table"
      or type(C_UnitAuras.GetAuraDataByIndex) ~= "function" then
    return "--"
  end
  -- 关键判据（2026-11-11 真机翻车后补的）：
  -- 战斗中目标光环列表会返回**空表**而不抛错，此时 bits=0 是个看起来完全
  -- 合法的"目标身上什么 DoT 都没有"，Python 每 1.6s 重按一次痛。
  -- 而实战里敌对目标身上不可能一个 debuff 都没（至少有自己的 DoT/减速/流血）。
  -- 所以：只要在战斗中，一律报 "--"，交由 Python 本地推定。
  local okC, inCombat = pcall(UnitAffectingCombat, "player")
  if okC and inCombat then return "--" end
  local bits = 0
  for i = 1, 40 do
    local ok, data = pcall(C_UnitAuras.GetAuraDataByIndex, "target", i, "HARMFUL")
    if not ok then return "--" end            -- 字段读不了 = 机密态
    if data == nil then break end
    local okS, sid = pcall(function() return data.spellId end)
    if not okS then return "--" end
    local okN, nm = pcall(function() return data.name end)
    if not okN then return "--" end
    local b = pb_dot_bit(sid, nm)
    if b ~= 0 then bits = bits + b end
  end
  return tostring(bits)
end

-- ═══ 原始字段直出（诊断用）：把单个法术的五个字段各占一格 ══════════════
-- 不再用位掩码猜测语义，直接把 C_Spell.GetSpellCooldown 的字段原文报出来，
-- 人工核对 duration/startTime/isActive/isEnabled 到底什么意思。
-- 返回 "s<startTime取整> d<duration> a<isActive 0/1> e<isEnabled 0/1>"
local function pb_raw_cd(sid)
  if type(C_Spell) ~= "table"
      or type(C_Spell.GetSpellCooldown) ~= "function" then
    return "--"
  end
  local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
  if not ok or type(info) ~= "table" then return "--" end
  local function g(f)
    local okF, v = pcall(function() return info[f] end)
    if not okF then return nil end
    return v
  end
  local st, du = g("startTime"), g("duration")
  local ac, en = g("isActive"), g("isEnabled")
  local function n(v)
    if v == nil then return "?" end
    local okN, x = pcall(function() return tonumber(v) end)
    if not okN or x == nil then return "?" end
    return tostring(math.floor(x))
  end
  local function b(v)
    if v == nil then return "?" end
    return v and "1" or "0"
  end
  return "s" .. n(st) .. "d" .. n(du) .. "a" .. b(ac) .. "e" .. b(en)
end

-- ═══ DoT 在位检测：AuraSlot 方案 ═══════════════════════════════════════
-- 依据本机实测：AddAuraSlot 返回真实按钮对象，其 IsShown() 返回普通 boolean。
-- 游戏自己读到了 aura 并画了图标；我们只读"图标画没画"，不碰 aura 数据。
-- 三个 DoT 各一个 slot，用 candidateFilters.includeSpellIDs 精确指定。
local PB_DOT_SLOTS = {
  -- 2026-11-17：全阶 ID 与 PBRotate DOTS 严格对齐（事故八：缺高阶 rank
  -- → 槽位恒不亮 → 探针误判「识别不到」）。
  { key = "痛", ids = { 589, 594, 970, 992, 10953, 10954, 10955, 10956,
      10957, 48125, 48126, 48127 } },
  { key = "噬灵瘟疫", ids = { 2944, 19276, 19277, 19278, 19279, 19280 } },
  { key = "吸血鬼拥抱", ids = { 15286, 15290, 15291, 15292 } },
}

-- AuraSlot 方案的容器与按钮（懒创建）——必须在 pb_slotsInit 之前声明
local pb_slotContainer = nil
local pb_slotFrames = nil

pb_slotsInit = function()
  PB_SLOTS_STEP = 'enter(' .. tostring(pb_slotContainer) .. ')'
  if pb_slotContainer ~= nil then return pb_slotContainer end
  -- 必须用**匿名**创建（第二个参数 nil）。
  -- 带名字时 CreateFrame("AuraContainer", "某名字", ...) 静默返回 nil ——
  -- 这就是 TGTDOT=21 的根因。探针当初用 nil 才成功（2026-11-11 实证）。
  local ok, cont = pcall(CreateFrame, "AuraContainer", nil,
                         UIParent, "CustomAuraContainerTemplate")
  -- 2026-11-12 实测：本服代理对象 `cont == nil` 会误判真（slotsDbg=
  -- true|table|table 却走了 return nil）。判空一律改 pcall(type)。
  local okT, tv = pcall(type, cont)
  PB_SLOTS_DBG = tostring(ok) .. '|' .. tostring(cont)
                  .. '|' .. tostring(tv)
  if not ok or not okT or tv ~= 'table' then
    PB_SLOTS_STEP = 'badcreate:' .. tostring(ok) .. '/' .. tostring(tv)
    return nil
  end
  PB_SLOTS_STEP = 'created'
  pcall(function()
    cont:SetSize(1, 1)
    cont:SetPoint("TOPLEFT", UIParent, "TOPLEFT", -200, -200)  -- 屏幕外
    cont:SetAlpha(0)                                           -- 完全透明
    cont:SetUnit("target")
  end)
  pb_slotContainer = cont
  PB_SLOTS_STEP = 'assigned'
  pb_slotFrames = pb_slotFrames or {}
  local nOK = 0
  for i, grp in ipairs(PB_DOT_SLOTS) do
    local okS, frame = pcall(cont.AddAuraSlot, cont, "dot" .. i,
                             "HARMFUL|PLAYER", {
      maxFrameCount = 1,
      sortMethod = Enum.AuraContainerSortMethod and
                   Enum.AuraContainerSortMethod.ExpirationOnly or nil,
      initializeFrame = function(button)
        pcall(function() button:SetSize(4, 4) end)
        local t = button:CreateTexture(nil, "OVERLAY")
        pcall(function() t:SetAllPoints(button) end)
        pcall(function() button:SetIcon(t) end)
      end,
    })
    if okS then
      pb_slotFrames[grp.key] = frame
      nOK = nOK + 1
    end
    -- 精确指定只匹配这几个法术
    pcall(function()
      cont:SetAuraSlotCandidateFilters("dot" .. i,
        { includeSpellIDs = grp.ids })
    end)
  end
  PB_SLOTS_STEP = 'done:' .. nOK
  return cont
end

-- 判空安全版：本服代理对象 == nil / ~= nil 不可信（2026-11-12 实测）
local function pb_is_obj(x)
  local okT, tv = pcall(type, x)
  return okT and tv == 'table' or tv == 'frame'
end

-- 读某个 DoT 的 slot 是否显示（= 目标身上有）
local function pb_dot_slot_shown(key)
  if not pb_is_obj(pb_slotContainer) then return nil end
  local fr = (pb_slotFrames or {})[key]
  if not pb_is_obj(fr) then return nil end
  local ok, shown = pcall(function() return fr:IsShown() end)
  if not ok then return nil end
  local okT, tv = pcall(type, shown)
  if not okT or tv ~= "boolean" then return nil end
  return shown
end

-- 拖码：bit0=痛 bit1=瘟疫 bit2=拥抱，1=在位
local function pb_dot_mask_from_slots()
  if not pb_is_obj(pb_slotContainer) then return "--" end
  local bits, known = 0, 0
  local order = { { "痛", 1 }, { "噬灵瘟疫", 2 }, { "吸血鬼拥抱", 4 } }
  for _, row in ipairs(order) do
    local v = pb_dot_slot_shown(row[1])
    if v ~= nil then
      known = known + 1
      if v then bits = bits + row[2] end
    end
  end
  if known == 0 then return "--" end
  return tostring(bits)
end

-- 心灵震爆剩余冷却整秒：0 = 可以打。基准 8s（vanilla），
-- 由 SPELL_CAST_SUCCESS 打的时间戳自算，避开 C_Spell 的机密遮罩。
-- ═══ 技能可放性（本客户端唯一战斗中可读的判据）═══════════════════════
-- 实测：C_Spell.GetSpellCooldown 五个字段在战斗/脱战都可读，全是明文：
--   duration/startTime/modRate = number, isActive/isEnabled = boolean
-- 判据：isEnabled == true 且 isActive == false  → 现在就能放。
-- 技能 ID 映射已用 C_Spell.GetSpellInfo 实测确认（见 SPELLNAME_* 探针）。
local PB_SKILL_IDS = {
  ["痛"]         = { 589, 594, 970, 992 },
  ["噬灵瘟疫"]   = { 2944, 19276, 19277 },
  ["吸血鬼拥抱"] = { 15286, 15290 },
  ["心灵震爆"]   = { 8092, 8102, 8103 },
  ["精神鞭笞"]   = { 15407 },
}

-- 返回 1=可放 / 0=不可放（冷却中或不可用）/ nil=读不到
local function pb_skill_usable(name)
  local ids = PB_SKILL_IDS[name]
  if ids == nil then return nil end
  if type(C_Spell) ~= "table"
      or type(C_Spell.GetSpellCooldown) ~= "function" then
    return nil
  end
  local anyKnown = false
  for _, sid in ipairs(ids) do
    local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
    if ok and type(info) == "table" then
      local okA, act = pcall(function() return info.isActive end)
      local okE, en = pcall(function() return info.isEnabled end)
      if okA and okE then
        anyKnown = true
        -- 所有阶都不可用才算不可用；任一阶可用即可放
        if en == true and act == false then return 1 end
      end
    end
  end
  if anyKnown then return 0 end
  return nil
end

-- 剩余冷却秒（用于显示）：0 = 可放
local function pb_skill_cd_left(name)
  local ids = PB_SKILL_IDS[name]
  if ids == nil then return nil end
  if type(C_Spell) ~= "table"
      or type(C_Spell.GetSpellCooldown) ~= "function" then
    return nil
  end
  local best = nil
  for _, sid in ipairs(ids) do
    local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
    if ok and type(info) == "table" then
      local okS, st = pcall(function() return info.startTime end)
      local okD, du = pcall(function() return info.duration end)
      local okA, act = pcall(function() return info.isActive end)
      if okS and okD and okA then
        local nS = tonumber(st)
        local nD = tonumber(du)
        if nS ~= nil and nD ~= nil then
          local left = 0
          if act == true and nD > 0 and nS > 0 then
            left = nS + nD - GetTime()
            if left < 0 then left = 0 end
          end
          if best == nil or left < best then best = left end
        end
      end
    end
  end
  return best
end

-- 三个 DoT 里最小的剩余冷却（0 = 至少一个可放）
local function pb_dot_cd_min()
  local minv = nil
  for _, nm in ipairs({"痛", "噬灵瘟疫", "吸血鬼拥抱"}) do
    local v = pb_skill_cd_left(nm)
    if v ~= nil and (minv == nil or v < minv) then minv = v end
  end
  if minv == nil then return "--" end
  return tostring(math.floor(minv + 0.999))
end

-- 每个技能的 isActive 位掩码：bit0=痛 bit1=瘟疫 bit2=拥抱 bit3=震爆 bit4=鞭笞
-- isActive=true 表示该技能**正在冷却**（= 刚刚确实放出去了）。
-- 这是本客户端唯一能验证"施法成功"的信号：
--   Python 按下 5 → 下一拍看 bit0 是否变 1 → 变 1 即成功，否则失败回滚。
-- isEnabled 只能说明"技能没被封锁"，不看距离/目标，所以不能用作判据。
local function pb_skill_active_mask()
  local bits = 0
  local known = 0
  local order = { "痛", "噬灵瘟疫", "吸血鬼拥抱", "心灵震爆", "精神鞭笞" }
  for i, nm in ipairs(order) do
    local ids = PB_SKILL_IDS[nm]
    if ids ~= nil then
      local hitActive, hitKnown = false, false
      for _, sid in ipairs(ids) do
        local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
        if ok and type(info) == "table" then
          local okA, act = pcall(function() return info.isActive end)
          if okA then
            hitKnown = true
            if act == true then hitActive = true end
          end
        end
      end
      if hitKnown then
        known = known + 1
        if hitActive then bits = bits + (2 ^ (i - 1)) end
      end
    end
  end
  if known == 0 then return "--" end
  return tostring(bits)
end

-- 心灵震爆剩余冷却整秒：0 = 可以打。基准 8s（vanilla），
-- 由 SPELL_CAST_SUCCESS 打的时间戳自算，避开 C_Spell 的机密遮罩。
-- ═══ DoT 技能剩余冷却（本客户端唯一可读的技能时序）═══════════════════
-- C_Spell.GetSpellCooldown 返回 { startTime, duration }，两者都是普通数字。
-- 实测：吸血鬼拥抱(15286) 曾返回 dur=30 start=195479.243，动态且真实。
-- 剩余 = startTime + duration - GetTime()；startTime=0 表示从未用过 → 0。
local PB_DOT_SPELLS = {
  { key = "痛",       ids = { 589, 594, 970, 992 } },
  { key = "噬灵瘟疫", ids = { 2944, 19276, 19277 } },
  { key = "吸血鬼拥抱", ids = { 15286, 15290 } },
}

local function pb_cd_left(sid)
  if type(C_Spell) ~= "table"
      or type(C_Spell.GetSpellCooldown) ~= "function" then
    return nil
  end
  local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
  if not ok or type(info) ~= "table" then return nil end
  local okS, st = pcall(function() return info.startTime end)
  local okD, du = pcall(function() return info.duration end)
  -- 字段可能仍是 secret（个别法术），读不到就当未知
  if not okS or not okD then return nil end
  local okTN, sTn = pcall(function() return tonumber(st) end)
  local okDN, sDn = pcall(function() return tonumber(du) end)
  if not okTN or not okDN then return nil end
  if sTn == nil or sDn == nil then return nil end
  if sDn <= 0 then return 0 end
  if sTn <= 0 then return 0 end          -- 从未使用 = 可用
  local left = sTn + sDn - GetTime()
  if left <= 0 then return 0 end
  return left
end

-- 某个 DoT 技能的最短剩余 CD（多个阶取最小，任一可用即算可用）
local function pb_dot_cd(key)
  for _, grp in ipairs(PB_DOT_SPELLS) do
    if grp.key == key then
      local best = nil
      for _, sid in ipairs(grp.ids) do
        local v = pb_cd_left(sid)
        if v ~= nil and (best == nil or v < best) then best = v end
      end
      return best
    end
  end
  return nil
end

-- 三个 DoT 里最小的剩余 CD；0 = 至少一个可放
local function pb_dot_cd_min()
  local minv = nil
  for _, grp in ipairs(PB_DOT_SPELLS) do
    local v = pb_dot_cd(grp.key)
    if v ~= nil and (minv == nil or v < minv) then minv = v end
  end
  if minv == nil then return "--" end
  return tostring(math.floor(minv + 0.999))
end

local PB_MB_CD = 8.0
local function pb_mb_left()
  local last = P.mbCastT
  if last == nil then return 0 end
  local left = PB_MB_CD - (GetTime() - last)
  if left <= 0 then return 0 end
  return math.floor(left + 0.999)
end

-- GCD 剩余整数秒（自算 1.5s 公共冷却，避开 C_Spell 的机密遮罩）
local function pb_gcd_left()
  local left = 1.5 - (GetTime() - (P.lastCastT or 0))
  if left <= 0 then return 0 end
  return math.floor(left + 0.999)
end

-- 失败码读取：3 秒无新事件自动回落 0（避免粘滞导致外部误判）
local function pb_fail_current()
  if (P.failCode or 0) ~= 0 and GetTime() - (P.failT or 0) > 3 then
    return 0
  end
  return P.failCode or 0
end


local function pb_spccd()
  if type(C_Spell) ~= "table" or type(C_Spell.GetSpellCooldown) ~= "function" then
    return "0"
  end
  local ok, info = pcall(C_Spell.GetSpellCooldown, 17)
  if not ok then return "2" end
  local okT, iT = pcall(type, info)
  if not okT then return "4" end
  if iT ~= "table" then return "3" end
  local okS, isNum = pcall(function() return type(info.startTime) == "number" end)
  if not okS then return "2" end
  return isNum and "1" or "3"
end

local function pb_usable()
  if type(IsUsableSpell) == "function" then
    local ok, u = pcall(IsUsableSpell, 588)
    if not ok then return "2" end
    local okT, t = pcall(type, u)
    if not okT then return "2" end
    if t == "boolean" then return "1" end
    return "3"
  end
  if type(C_Spell) == "table" and type(C_Spell.IsSpellUsable) == "function" then
    local ok, u = pcall(C_Spell.IsSpellUsable, 588)
    if not ok then return "5" end
    local okT, t = pcall(type, u)
    if not okT then return "5" end
    return (t == "boolean") and "6" or "3"
  end
  return "0"
end

local function pb_rng()
  if type(IsSpellInRange) == "function" then
    local ok, r = pcall(IsSpellInRange, 17, "target")
    if not ok then return "2" end
    local okT, t = pcall(type, r)
    if not okT then return "2" end
    if t == "number" then return "1" end
    return "3"
  end
  if type(C_Spell) == "table" and type(C_Spell.IsSpellInRange) == "function" then
    local ok, r = pcall(C_Spell.IsSpellInRange, 17, "target")
    if not ok then return "5" end
    local okT, t = pcall(type, r)
    if not okT then return "5" end
    return (t == "number") and "6" or "3"
  end
  return "0"
end

local function pb_cdui()
  local names = { "ActionButton1Cooldown", "ActionBarActionButton1Cooldown",
    "BT4Button1Cooldown", "CooldownFrame1" }
  for _, nm in ipairs(names) do
    local cf = _G[nm]
    if cf then
      PixelBridgeDB.probe.cdframe = nm
      local ok1, a = pcall(function() return cf:GetCooldownTimes() end)
      if ok1 and a ~= nil then
        local okT, t = pcall(type, a)
        if not okT then return "2" end
        if t == "number" then return "1" end
      end
      local ok2, d = pcall(function() return cf:GetCooldownDisplayDuration() end)
      if ok2 and d ~= nil then
        local okT, t = pcall(type, d)
        if not okT then return "2" end
        if t == "number" then return "3" end
      end
      return "4"
    end
  end
  return "0"
end

local function pb_autoc()
  if type(C_Spell) ~= "table" or type(C_Spell.GetSpellAutoCast) ~= "function" then
    return "0"
  end
  local ok, allowed = pcall(C_Spell.GetSpellAutoCast, 588)
  if not ok then return "2" end
  local okT, t = pcall(type, allowed)
  if not okT then return "2" end
  return (t == "boolean") and "1" or "3"
end

local function pb_book()
  if type(C_SpellBook) ~= "table"
      or type(C_SpellBook.GetSpellBookItemInfo) ~= "function" then
    return "0"
  end
  local ok, info = pcall(C_SpellBook.GetSpellBookItemInfo, 1, 0)
  if not ok then return "2" end
  local okT, t = pcall(type, info)
  if not okT then return "4" end
  if t ~= "table" then return "3" end
  local okS, isNum = pcall(function() return type(info.spellID) == "number" end)
  if not okS then return "2" end
  return isNum and "1" or "3"
end

local function pb_tgtdot()
  if type(C_UnitAuras) ~= "table"
      or type(C_UnitAuras.GetAuraDataByIndex) ~= "function" then
    return "0"
  end
  local ok, data = pcall(C_UnitAuras.GetAuraDataByIndex, "target", 1, "HARMFUL")
  if not ok then return "2" end
  local okT, t = pcall(type, data)
  if not okT then return "4" end
  if t ~= "table" then return "3" end
  local okS, isNum = pcall(function() return type(data.spellId) == "number" end)
  if not okS then return "2" end
  return isNum and "1" or "3"
end

local function pb_mode()
  local ok, r = pcall(UnitAffectingCombat, "player")
  if ok and r then return "2" end
  if type(C_Secrets) == "table"
      and type(C_Secrets.ShouldAurasBeSecret) == "function" then
    local okS, s = pcall(C_Secrets.ShouldAurasBeSecret)
    if okS and s then return "3" end
  end
  return "1"
end

local function pb_battery()
  P.spccd = pb_spccd()
  P.usable = pb_usable()
  P.rng17 = pb_rng()
  P.cdui = pb_cdui()
  P.autoc = pb_autoc()
  P.bookok = pb_book()
  P.tgtdot = pb_tgtdot()
  P.mode = pb_mode()
  -- ── 光环 API 全家桶战斗实测（2026-11-10：用户质疑"机密墙"，矩阵化验证）──
  -- 编码同探针：0=API缺失 1=明文可读(字段可访问) 2=调用抛错 3=返回但字段不可读/nil 4=机密表
  local sweep = {}
  local function verdict(apiCall, fieldName)
    local ok, r = pcall(apiCall)
    if not ok then return "2" end
    if r == nil then return "3" end
    local okT, t = pcall(type, r)
    if not okT then return "4" end
    if t == "table" then
      local okF, fv = pcall(function() return r[fieldName] end)
      if not okF then return "2" end
      if fv == nil then return "3" end
      local okFT, ft = pcall(type, fv)
      if not okFT then return "2" end
      return "1"
    end
    return "1"
  end
  -- 1. 旧版 UnitAura（Deprecated 兼容层）
  if type(UnitAura) == "function" then
    sweep.unitaura = verdict(function() return (UnitAura("player", 1, "HELPFUL")) end, 1)
  else
    sweep.unitaura = "0"
  end
  -- 2. 旧版 UnitBuff
  if type(UnitBuff) == "function" then
    sweep.unitbuff = verdict(function() return (UnitBuff("player", 1, "HELPFUL")) end, 1)
  else
    sweep.unitbuff = "0"
  end
  -- 3. 旧版 UnitAuraBySpellID（韧 1244 无光环时 nil 属正常 → 探测当前光环存在性）
  if type(UnitAuraBySpellID) == "function" then
    sweep.unitaurabyspellid = verdict(function() return (UnitAuraBySpellID("player", 1)) end, 1)
  else
    sweep.unitaurabyspellid = "0"
  end
  -- 4. C_UnitAuras.GetAuraDataBySpellID
  if type(C_UnitAuras) == "table"
      and type(C_UnitAuras.GetAuraDataBySpellID) == "function" then
    sweep.getauradatabyspellid = verdict(
        function() return C_UnitAuras.GetAuraDataBySpellID("player", 1244) end, "spellId")
  else
    sweep.getauradatabyspellid = "0"
  end
  -- 5. C_UnitAuras.GetAuraDataBySlot + UnitAuraSlots
  if type(C_UnitAuras) == "table"
      and type(C_UnitAuras.GetAuraDataBySlot) == "function"
      and type(UnitAuraSlots) == "function" then
    local okS, slots = pcall(UnitAuraSlots, "player", "HELPFUL")
    if okS and slots ~= nil then
      local first = (type(slots) == "table") and slots[1] or select(1, slots)
      sweep.getauradatabyslot = verdict(
          function() return C_UnitAuras.GetAuraDataBySlot("player", first) end, "spellId")
    else
      sweep.getauradatabyslot = "3"
    end
  else
    sweep.getauradatabyslot = "0"
  end
  -- 6. GetPlayerAuraBySpellID（已知战斗 nil，对照用）
  if type(C_UnitAuras) == "table"
      and type(C_UnitAuras.GetPlayerAuraBySpellID) == "function" then
    sweep.getplayeraurabyspellid = verdict(
        function() return C_UnitAuras.GetPlayerAuraBySpellID(1244) end, "spellId")
  else
    sweep.getplayeraurabyspellid = "0"
  end
  sweep.clu_sid = tostring(P.logsid)
  sweep.mode = tostring(P.mode)
  PixelBridgeDB.probe.auraSweep = sweep
  -- 事件覆盖判定：1=目标挂上+消失、自身光环、施法 全采到 2=部分 0=无
  -- 事件覆盖判定：1=目标挂上+消失、自身光环、施法 全采到 2=部分 0=无
  local ta, tr = P.tgtApply or 0, P.tgtRemove or 0
  local sa, co = P.selfAura or 0, P.castOk or 0
  if ta > 0 and tr > 0 and sa > 0 and co > 0 then
    P.ver = "1"
  elseif (ta + tr + sa + co) > 0 then
    P.ver = "2"
  else
    P.ver = "0"
  end
  P.batt = P.batt + 1
  -- 原生自动施法状态落盘（/pbauto off 是否真生效的实证）
  if type(C_Spell) == "table"
      and type(C_Spell.GetSpellAutoCast) == "function" then
    local ac = PixelBridgeDB.probe.autocastState
    if type(ac) ~= "table" then ac = {} PixelBridgeDB.probe.autocastState = ac end
    for _, sid in ipairs({ 1244, 588 }) do
      local okA, allowed, enabled = pcall(C_Spell.GetSpellAutoCast, sid)
      if okA then
        local okT, tA = pcall(type, allowed)
        local okE, tE = pcall(type, enabled)
        ac[tostring(sid)] = (okT and tA == "boolean" and allowed and "a" or "-")
            .. "|" .. (okE and tE == "boolean" and enabled and "e" or "-")
      end
    end
  end
  if P.mode ~= (P.lastMode or "") or P.batt % 15 == 0 then
    local snap = {
      t = time(), mode = P.mode, spccd = P.spccd, usable = P.usable,
      rng17 = P.rng17, cdui = P.cdui, autoc = P.autoc, bookok = P.bookok,
      tgtdot = P.tgtdot, logn = P.logn, ifst = P.ifst, wsst = P.wsst,
    }
    local h = PixelBridgeDB.probe.snaps
    if type(h) ~= "table" then h = {} PixelBridgeDB.probe.snaps = h end
    h[#h + 1] = snap
    if #h > 80 then table.remove(h, 1) end
    P.lastMode = P.mode
  end
end

local function pb_onCLU()
  -- dst GUID → 队友槽位（1-4）
  local function party_slot(guid)
    for i = 1, 4 do
      local ok, g = pcall(UnitGUID, "party" .. i)
      if ok and g ~= nil and g == guid then return i end
    end
    return nil
  end
  local ok, t, e, h, sg, sn, sf, srf, dg, dn, df, drf, a, b, c, d =
      pcall(CombatLogGetCurrentEventInfo)
  if not ok then P.logsid = "2" return end
  P.logn = P.logn + 1
  local okE, eT = pcall(type, e)
  if not okE or eT ~= "string" then return end
  if a ~= nil then
    local okT, ta = pcall(type, a)
    if okT and ta == "number" then
      P.sidReadable = true
    elseif not okT then
      P.sidThrown = true
    end
    P.logsid = (P.sidReadable and P.sidThrown) and "3"
        or (P.sidReadable and "1" or "2")
  end
  -- ── 战斗态 CLEU 专项采样（只记第一次，不刷屏） ──
  do
    local okC, inC = pcall(UnitAffectingCombat, "player")
    if okC and inC then
      P.cluN = (P.cluN or 0) + 1
      if P.cluCombat == nil then
        -- 记下事件名，确认 CLEU 在战斗中真的触发
        local okE2, es = pcall(function() return tostring(e) end)
        P.cluCombat = true
        P.cluEventSample = okE2 and es or "<secret>"
        -- 记下 spellId 的可读性：这是能否做真实 DoT 追踪的判据
        local okA, av = pcall(function() return tostring(a) end)
        if not okA then
          P.cluErrN = (P.cluErrN or 0) + 1
          P.cluSidSample = "THROW"
        else
          P.cluSidSample = av
        end
      end
    end
  end
  local pg = UnitGUID("player")
  -- ── 目标 DoT 状态机（TGTDOT 的唯一数据源）─────────────────────────
  -- 用户输出循环要问「目标身上有没有痛/噬灵瘟疫/吸血鬼拥抱」。
  -- 战斗机密态读不到 aura 字段，但 CLEU 里的 destGUID 与 spellId 是明文，
  -- 所以用事件维护 P.tgtDot 这个普通整数，绝不参与任何机密运算。
  local tg = UnitGUID("target")
  if tg ~= nil and dg ~= nil then
    local okT, onTarget = pcall(function() return dg == tg end)
    if okT and onTarget then
      local bit = pb_dot_bit(a, b)
      if bit ~= 0 then
        if e == "SPELL_AURA_APPLIED" or e == "SPELL_AURA_REFRESH" then
          P.tgtDot = bit_or(P.tgtDot or 0, bit)
          P.tgtDotEvents = (P.tgtDotEvents or 0) + 1
        elseif e == "SPELL_AURA_REMOVED" then
          P.tgtDot = bit_and_not(P.tgtDot or 0, bit)
        end
      end
    end
  end
  -- 心灵震爆冷却：自己成功放出去就记时间戳（MBCD 的数据源）
  if pg ~= nil and dg ~= nil and e == "SPELL_CAST_SUCCESS" then
    local okS, selfHit = pcall(function() return sg == pg end)
    if okS and selfHit then
      -- ★2026-12-07：双键记自施法时间戳（spellId 主键=明文实证；名字辅键）
      -- pcall 包裹：a 若机密/nil 不能打断后续 mbCastT（头部铁律，v9.9d 事故形态）
      pcall(function() PB_CASTTS[a] = GetTime() end)
      -- ★2026-12-07 GCD 实时：自施法即 1.5s 公共冷却（标准值；rotator 据此等
      --   GCD 结束才翻页——页面落地时正好可按 R，不再撞 GCD 空按）
      P.gcdUntil = GetTime() + 1.5
      local okN, nmC = pcall(function() return tostring(b) end)
      if okN and nmC then PB_CASTTS[nmC] = GetTime() end
      -- ★插桩：id/name 可读性实测（别再引注释当结论）
      pcall(function()
        _G.PBCASTN = (_G.PBCASTN or 0) + 1
        local idR = "throw"
        local okA, av = pcall(function() return tostring(a) end)
        if okA then idR = av end
        local nmR = "throw"
        if okN then nmR = tostring(nmC) end
        _G.PBCASTDBG = "id=" .. idR .. ",name=" .. nmR
      end)
      local okB, mb = pcall(function() return MB_SET[a] end)
      if okB and mb then P.mbCastT = GetTime() end
    end
  end
  -- ── v2 攻击层计数：只依赖 GUID / 事件名，不碰 spellId 机密比较 ──
  if pg ~= nil then
    if dg ~= nil then
      local okS, selfHit = pcall(function() return sg == pg end)
      if okS and selfHit then
        if e == "SPELL_CAST_SUCCESS" then
          P.lastCastT = GetTime()
        elseif e == "SPELL_CAST_FAILED" then
          P.failCode = pb_fail_code(d)
          P.failT = GetTime()
          P.failSeq = P.failSeq + 1
        end
      end
      local okD, selfDest = pcall(function() return dg == pg end)
      if okD and not selfDest then
        if e == "PARTY_KILL" or e == "UNIT_DIED" then
          P.killSeq = P.killSeq + 1
        end
      end
    end
    if e == "SWING_DAMAGE" or e == "SPELL_DAMAGE" or e == "RANGE_DAMAGE"
        or e == "SPELL_PERIODIC_DAMAGE" or e == "DAMAGE_SHIELD"
        or e == "SWING_DAMAGE_LANDED" then
      local okS, selfHit = pcall(function() return sg == pg end)
      if okS and selfHit then P.dmgSeq = P.dmgSeq + 1 end
    end
  end
  if dg == pg then
    if e == "SPELL_AURA_APPLIED" or e == "SPELL_AURA_REFRESH" then
      if a == 6788 then P.wsst = 1 end
      if PB_IF_IDS[a] then P.ifst = 1 end
    elseif e == "SPELL_AURA_REMOVED" then
      if a == 6788 then P.wsst = 0 end
      if PB_IF_IDS[a] then P.ifst = 0 end
    elseif e == "SPELL_CAST_SUCCESS" then
      if PB_SHIELD_IDS[a] then P.shield_t = GetTime() end
    end
    -- 自身事件覆盖计数（光环挂上/消失 + 施法）
    if e == "SPELL_AURA_APPLIED" or e == "SPELL_AURA_REFRESH"
        or e == "SPELL_AURA_REMOVED" then
      P.selfAura = P.selfAura + 1
    end
    if e == "SPELL_CAST_SUCCESS" or e == "SPELL_CAST_START"
        or e == "SPELL_CAST_FAILED" then
      P.castOk = P.castOk + 1
    end
  end
  -- 目标光环事件覆盖（挂上+消失两类都要采到，2026-11-10 验证要求）
  local tg = UnitGUID("target")
  if tg ~= nil and dg == tg then
    if e == "SPELL_AURA_APPLIED" or e == "SPELL_AURA_REFRESH" then
      P.tgtApply = P.tgtApply + 1
    elseif e == "SPELL_AURA_REMOVED" then
      P.tgtRemove = P.tgtRemove + 1
    end
  end
  -- 队友 debuff 计数（CLU 通道）：DEBUFF 挂上 +1 / 移除 -1
  if e == "SPELL_AURA_APPLIED" or e == "SPELL_AURA_REFRESH" then
    local okD, at = pcall(function() return tostring(d) end)
    if okD and at == "DEBUFF" then
      local slot = party_slot(dg)
      if slot then
        P.pdisp[slot] = math.min(9, (P.pdisp[slot] or 0) + 1)
      end
    end
  elseif e == "SPELL_AURA_REMOVED" then
    local slot = party_slot(dg)
    if slot then
      P.pdisp[slot] = math.max(0, (P.pdisp[slot] or 0) - 1)
    end
  end
end

local function pb_onAura(...)
  P.uacount = (P.uacount or 0) + 1
  if P.aurapay == nil then
    local nargs = select("#", ...)
    P.aurapay = nargs
    local shape = tostring(nargs)
    for i = 1, math.min(nargs, 4) do
      local okT, t = pcall(type, select(i, ...))
      shape = shape .. ":" .. (okT and t or "SECRET")
    end
    PixelBridgeDB.probe.aurapayShape = shape
  end
end

local function pb_cd17_str()
  if not P.shield_t then return "--" end
  local left = PB_PWS_CD - (GetTime() - P.shield_t)
  if left <= 0 then return "0" end
  return tostring(math.floor(left + 0.999))
end

-- 登录枚举：原生自动施法面 + 各 C_ 命名空间函数清单（落 PixelBridgeDB）
local function pb_enum()
  local probe = PixelBridgeDB.probe
  if type(C_Spell) == "table" and type(C_Spell.GetSpellAutoCast) == "function"
      and type(C_SpellBook) == "table"
      and type(C_SpellBook.GetSpellBookItemInfo) == "function" then
    local out = {}
    local misses = 0
    for slot = 1, 500 do
      local ok, info = pcall(C_SpellBook.GetSpellBookItemInfo, slot, 0)
      if not ok or info == nil then
        misses = misses + 1
        if misses > 40 then break end
      else
        misses = 0
        local okS, sid = pcall(function() return info.spellID end)
        if okS and type(sid) == "number" then
          local okA, allowed, enabled = pcall(C_Spell.GetSpellAutoCast, sid)
          if okA and allowed ~= nil then
            local okT, t = pcall(type, allowed)
            if okT and t == "boolean" then
              local okN, nm = pcall(function() return info.name end)
              out[#out + 1] = sid .. "=" .. tostring(nm or "?")
                  .. (allowed and "+a" or "-a") .. (enabled and "+e" or "")
            end
          end
        end
      end
    end
    probe.autocastAllowed = out
  end
  local function fns(t)
    local out = {}
    if type(t) == "table" then
      for k, v in pairs(t) do
        local okT, tv = pcall(type, v)
        if okT and tv == "function" then out[#out + 1] = tostring(k) end
      end
    end
    return out
  end
  probe.surfaces = {
    c_secrets = fns(C_Secrets),
    c_cooldownviewer = fns(C_CooldownViewer),
    c_damagemeter = fns(C_DamageMeter),
    c_encountertimeline = fns(C_EncounterTimeline),
  }
end

-- AuraSlot 方案的容器与按钮：声明在 pb_slotsInit 之前（2026-11-12 修复：
-- 原先 1182 行的 local 声明遮蔽了 446 行初始化函数写的全局同名变量，
-- 导致 done:3 却「帧 = nil」、诊断 hasContainer 恒 false 的名字分裂）

-- ═══ 数值格直读（2026-11-12 半自动接线）═══════════════════════════════
-- 血量：与 pb_power 同款透传策略 —— UnitHealth 本服可能返回机密数值，
-- 机密时 pcall(SetText) 自己兜，这里绝不 tonumber/运算。
local function pb_health(unit)
  local ok, v = pcall(UnitHealth, unit)
  if not ok then return "--" end
  local okT, t = pcall(type, v)
  if not okT then return v end
  if t == "nil" then return "--" end
  if t == "number" then return v end
  return "--"
end

local function pb_health_max(unit)
  local ok, v = pcall(UnitHealthMax, unit)
  if not ok then return "--" end
  local okT, t = pcall(type, v)
  if not okT then return v end
  if t == "nil" then return "--" end
  if t == "number" then return v end
  return "--"
end

-- 施法剩余秒数：UnitCastingInfo = name, text, texture, startTime(ms), endTime(ms)
-- 全部运算在 pcall 内 —— 撞上机密值就整体回落 "--"。
local function pb_castleft()
  local ok, out = pcall(function()
    if type(_G.UnitCastingInfo) ~= "function" then return "--" end
    local name, _, _, st, et = _G.UnitCastingInfo("player")
    if name == nil then return "0" end
    if type(st) ~= "number" or type(et) ~= "number" then return "--" end
    local left = math.ceil((et - GetTime() * 1000) / 1000)
    if left < 0 then left = 0 end
    if left > 99 then left = 99 end
    return tostring(left)
  end)
  return ok and out or "--"
end

-- GCD 剩余秒数：61304 是 GCD 法术。C_Spell.GetSpellCooldown 五字段明文
-- （行为矩阵实证），startTime/duration 为 ms；撞机密回落 "--"。
local function pb_gcdleft()
  local ok, out = pcall(function()
    local info
    if type(C_Spell) == "table"
        and type(C_Spell.GetSpellCooldown) == "function" then
      info = C_Spell.GetSpellCooldown(61304)
    end
    if type(info) ~= "table" then return "--" end
    local st, du = info.startTime, info.duration
    if type(st) ~= "number" or type(du) ~= "number" then return "--" end
    if du <= 0 then return "0" end
    local left = math.ceil((st + du - GetTime() * 1000) / 1000)
    if left < 0 then left = 0 end
    if left > 99 then left = 99 end
    return tostring(left)
  end)
  return ok and out or "--"
end

-- ═══ PBRotate 决策通道（v12 半自动核心）═══════════════════════════════
-- PBRotate 每 0.25s 导出 _G.PBRNextSpellID（脱战/无目标/目标死 = 0；
-- GCD 期间保持上一次决策，≤1.4s 时滞）。这里映射成技能序号画上屏：
--   1=暗言术：痛  2=噬灵瘟疫  3=吸血鬼拥抱  4=心灵震爆  0=待机
-- Python 端 hint 模式读 SKILLMASK → 提示对应静态宏键（5/6/7/8）。
-- 注意：run --attack 旧 brain 把 skillmask 位2/4 当"瘟疫/拥抱在位"消费，
-- 接全自动前 Python 端需同步换成本序号语义。
-- 2026-11-18 用户定案「不补 buff」：false 时 keep_tick 直接返回、
-- pb_skill_index 恒导 0（缺位码 5/6/7 不再上屏）。翻回改 true；
-- Python 侧 pixelbridge.py AUTO_BUFF 需同步。
-- 注意：Lua local 词法作用域只向后可见，必须放在 pb_skill_index
-- 与 KEEP/keep_tick 两个使用点之前（放后面会变成全局引用恒 nil）。
local AUTO_BUFF = true
local PB_SKILL_MAP = {
  -- 2026-11-17 与 PBRotate DOTS/MB 全阶 ID 对齐（事故八：缺高阶 rank → 恒'--'）
  [589] = 1, [594] = 1, [970] = 1, [992] = 1,
  [10953] = 1, [10954] = 1, [10955] = 1, [10956] = 1, [10957] = 1,
  [48125] = 1, [48126] = 1, [48127] = 1,
  [2944] = 2, [19276] = 2, [19277] = 2, [19278] = 2, [19279] = 2, [19280] = 2,
  [15286] = 3, [15290] = 3, [15291] = 3, [15292] = 3,
  [8092] = 4, [8102] = 4, [8103] = 4, [8104] = 4, [8105] = 4, [8106] = 4,
  [10945] = 4, [10946] = 4, [10947] = 4, [10948] = 4,
}
local function pb_skill_index()
  local ok, out = pcall(function()
    local sid = _G.PBRNextSpellID
    if sid == nil then return "--" end
    local n = tonumber(sid)
    if n == nil then return "--" end
    local idx = PB_SKILL_MAP[n]
    if idx then return tostring(idx) end
    if n == 0 then
      -- 2026-11-17 用户定案：脱战 buff「缺即补」（秒补，不等 120s 盲窗）。
      -- 脱战光环 API 明文（ShouldAurasBeSecret=false 实证，oocVerify 同源）；
      -- 机密/未知 → 0（不猜）。值域扩展 5/6/7，与 Python HINT_KEYS 同步：
      --   5=缺心灵之火(键/) 6=缺真言术：韧(键.) 7=缺神圣之灵(键,)
      -- 2026-11-18 用户定案「不补 buff」：AUTO_BUFF=false → 恒导 0，
      -- Python 缺即补/盲补同关（pixelbridge.py AUTO_BUFF）。翻回改 true。
      if not AUTO_BUFF then return "0" end
      local sec = "noc"
      if type(C_Secrets) == "table"
          and type(C_Secrets.ShouldAurasBeSecret) == "function" then
        local okS, s = pcall(C_Secrets.ShouldAurasBeSecret)
        if not okS then
          sec = "err"
        else
          local okT, b = pcall(function() return tostring(s) end)
          sec = okT and b or "secret"
        end
      end
      -- 仅当确证为 true（机密）才放弃；nil/noc 不阻止（脱战本就明文）
      if sec == "true" then
        _G.PBRBuffDiag = "sec=true"
        return "0"
      end
      -- 节流：全阶 ID 遍历 ~50 次 pcall，每帧跑会拖慢渲染
      local now = GetTime()
      local bc = _G.PBRBuffCheck
      if type(bc) ~= "table" or now - (bc.t or 0) >= 0.25 then
        local ifp, pf, ds = has_inner_fire(), has_pf(), has_ds()
        local v = "0"
        if ifp ~= nil and pf ~= nil and ds ~= nil then
          if not ifp then v = "5"
          elseif not pf then v = "6"
          elseif not ds then v = "7" end
        end
        bc = { t = now, v = v }
        _G.PBRBuffCheck = bc
        _G.PBRBuffDiag = "sec=" .. sec .. " if=" .. tostring(ifp)
          .. " pf=" .. tostring(pf) .. " ds=" .. tostring(ds) .. " v=" .. v
      end
      return bc.v
    end
    return "--"
  end)
  return ok and out or "--"
end

-- 施法距离：C_Spell.IsSpellInRange 返回 boolean；老 API 返回 0/1/nil。
-- 拿暗言术：痛(589) 当距离探针 —— 能放痛就等于在施法距离内。
local function pb_rngspell()
  local ok, out = pcall(function()
    local v
    if type(C_Spell) == "table"
        and type(C_Spell.IsSpellInRange) == "function" then
      v = C_Spell.IsSpellInRange(589, "target")
    elseif type(_G.IsSpellInRange) == "function" then
      v = _G.IsSpellInRange(589, "target")
    end
    if v == nil then return "--" end
    if v == true then return "1" end
    if v == false then return "0" end
    if v == 1 then return "1" end
    if v == 0 then return "0" end
    return "--"
  end)
  return ok and out or "--"
end
-- BUFFMISS 位编码（Python 端语义对齐）：1=缺韧 2=缺火 4=骑乘 8=喝水
-- 16=缺神圣之灵（2026-11-13 扩位）。
-- 机密态下 GetPlayerAuraBySpellID 恒 nil 会误报缺失 → 整体报 "--"（同 v1 判据）。
local function pb_buffmiss()
  local ok, out = pcall(function()
    if type(C_Secrets) == "table"
        and type(C_Secrets.ShouldAurasBeSecret) == "function" then
      local okS, secret = pcall(C_Secrets.ShouldAurasBeSecret)
      if okS and secret then return "--" end
    end
    local pf = has_pf()
    if pf == nil then return "--" end
    local ifp = has_inner_fire()
    if ifp == nil then return "--" end
    local ds = has_ds()
    if ds == nil then return "--" end
    local v = 0
    if not pf then v = v + 1 end
    if not ifp then v = v + 2 end
    if not ds then v = v + 16 end
    if type(IsMounted) == "function" then
      local okM, m = pcall(IsMounted)
      if okM and m then v = v + 4 end
    end
    local okD, drink = pcall(C_UnitAuras.GetPlayerAuraBySpellID, 430)
    if okD and drink ~= nil then v = v + 8 end
    return tostring(v)
  end)
  return ok and out or "--"
end

-- 虚弱灵魂：CLEU 事件维护（6788 明文），初值 9 = 未知 → "--"
local function pb_ws()
  if P.wsst == 1 then return "1" end
  if P.wsst == 0 then return "0" end
  return "--"
end

-- v2 攻击层计数格：全部是插件自维护的普通整数，零机密运算。
-- FAILCODE 3 秒无新失败自动回落 0（pb_fail_current 内置）。
local function pb_seq(v)
  return tostring(v or 0)
end

-- aura_left_sec 的名字兜底表提为局部变量：
-- CELLS 的 fn 里不能写嵌套 {}（contract 解析正则跨不了嵌套大括号）。
local PB_PF_NAMES = { "真言术：韧", "真言术:韧" }
local PB_IF_NAMES = { "心灵之火" }

-- ═══ DoT 剩余秒（2026-11-19 用户定案）═══════════════════════════
-- 数据源 = PBRotate 的 _G.PBRDotSecs（dotState 回执账：SUCCEEDED 记 exp，
-- 纯减法零 API；痛本服无真 CD，GetSpellCooldown 给不出痛真值）。
-- 编码：8 位数字 "PPLLDDSW"——痛/瘟疫/拥抱/灭各 2 位（00-99 秒），如
-- "18002400" = 痛 18s 瘟疫 0s 拥抱 24s 灭 0s（灭段 = GetSpellCooldown
-- 真值，v13 2026-11-19）。纯数字 → Python 走现成数值解码管线，
-- 不做字母 OCR（糊名事故的根因就是自由文本）。
local function pb_dot_secs()
  local ok, out = pcall(function()
    local v = _G.PBRDotSecs
    if type(v) ~= "string" then return "--" end
    if v == "--" then return "--" end
    return v          -- 6 位数字原样透传（PBRotate 已格式化）
  end)
  return ok and out or "--"
end

local CELLS = {
  -- 2026-11-30 勘误：现役 12 格 4×3 满排（slot 10-12 CDMUX/SWDCD/TGTHASH
  -- 为 2026-11-19 Phase 3 追加；旧注释"一行 7 格"过时）。与 pixelbridge.py
  -- CELLS 严格同步，改格位先读 CONTRACT.md §0 铁律。
  -- 退役格（CASTING/BUFFMISS/TGTDOT/SEQ 等）全部删除；
  -- 代价：读条保护失效（GCD 锁兜底）、脱战 buff 不自动补（用户知情）。
  { slot = 1,  id = "CAL",       label = "校准", bg = {255,  0,255}, cal = true },
  { slot = 2,  id = "HP",        label = "我的血", bg = {200,  30,  30},
    fn = function() return pb_health("player") end },
  { slot = 3,  id = "HPMAX",     label = "血上限", bg = { 30, 200,  30},
    fn = function() return pb_health_max("player") end },
  { slot = 4,  id = "COMBAT",    label = "战斗中", bg = { 25,  25,  25},
    fn = function()
      local ok, v = pcall(function()
        if UnitAffectingCombat("player") then return "1" end
        return "0"
      end)
      return ok and v or "--"
    end },
  { slot = 5,  id = "TGTEXIST",  label = "有目标", bg = { 60, 190,  60},
    fn = function() return pb_bool(function()
      return UnitExists("target") end) end },
  { slot = 6,  id = "SKILLMASK", label = "决策", bg = { 40, 120, 200},
    fn = function() return pb_skill_index() end },
  { slot = 7,  id = "TGTHPMAX",  label = "敌血上限", bg = { 60,  60, 190},
    fn = function() return pb_health_max("target") end },
  -- TGTHP：目标当前血量，机密值 SetText 原样透传（v1 合法通道，pb_health
  -- 同款零运算）；Python 侧斩杀灭（键 9）的判定数据源，插件不做决策。
  { slot = 8,  id = "TGTHP",     label = "敌当前血", bg = {160,  40, 220},
    fn = function() return pb_health("target") end },
  -- ── 2026-11-19 用户定案：DoT 剩余秒由 PBRotate 回执账算，色块透传 ──
  -- 源 = _G.PBRDotSecs（"PPLLDD" 6 位数字，痛/瘟疫/拥抱各 2 位）。
  -- 取代 DoTimer 截图 OCR（糊名 + 误补根因）。-- = PBRotate 未运行。
  { slot = 9,  id = "DOTSECS",   label = "DoT剩余", bg = {190, 120,  30},
    fn = function() return pb_dot_secs() end },
  -- ── 2026-11-19 Phase 3（goal）：全栏位 CD mux + 灭 CD 真值 + 目标名哈希 ──
  -- 数据源与铁律见文件头 CDMUX 块注释。Python 端 CELLS 同步新增。
  { slot = 10, id = "CDMUX",     label = "栏CD",   bg = { 30, 160, 160},
    fn = function() return pb_cd_mux() end },
  { slot = 11, id = "SWDCD",     label = "灭CD",   bg = {150, 150,  30},
    fn = function()
      -- ★2026-12-04：逐拍 _G 导出（挂在既有渲染 fn 里，零新增 API 调用，
      -- 不会冻结在单次赋值——v13 冻结事故的同款失败形态已避开）。
      -- 消费方 tools/cd_watch.py 读它监控灭的 CD；本服灭 = 1309595。
      -- ★2026-12-07 真值导出（castts-21/23）：每技能直读 + 定向枚举（2s 节流）
      pcall(function()
        _G.PBRT_SWD  = tostring(pb_frame_rem_ms(MUX_SWD_SPELL) or "-")
        _G.PBRT_STAR = tostring(pb_frame_rem_ms(starSid) or "-")
        _G.PBRT_MB   = tostring(pb_frame_rem_ms(10945) or "-")
        -- ★castts-25：按槽位直读五键真值（"1234"=ms；"-"=不可读；"0"=就绪/GCD）
        local function s2(v) return v == nil and "-" or tostring(v) end
        -- ★castts-27 修正：179=星辰（SLOTDUMP 实证，之前错钉成灭）；
        --   灭 = ActionButton7Cooldown 按名直读（PBCT 探针实证路径）
        _G.PBRS_SWD     = s2(pb_frame_rem_by_name("ActionButton7Cooldown"))
        _G.PBRS_PLAGUE  = s2(pb_frame_rem_by_slot(19))
        _G.PBRS_EMBRACE = s2(pb_frame_rem_by_slot(31))
        _G.PBRS_MB      = s2(pb_frame_rem_by_slot(43))
        _G.PBRS_STAR    = s2(pb_frame_rem_by_slot(55))
        -- 诊断：FindSpellActionButtons 是否可用
        local fb = "noapi"
        if type(C_ActionBar) == "table"
            and type(C_ActionBar.FindSpellActionButtons) == "function" then
          local okB, btns = pcall(C_ActionBar.FindSpellActionButtons, 1309635)
          fb = okB and (type(btns) == "table" and tostring(#btns) or tostring(btns)) or "throw"
        end
        _G.PBRTDBG = "swdbtns=" .. fb
        -- 定向枚举：SLOTDUMP 坐标钉死（星辰=MBL7、心爆=MBR7、灭=AB7 动态页）
        --   + 全条扫描兜底，2s 节流缓存（不逐帧扫，防 FPS 卡顿）
        if PB_FRAME_T == nil or GetTime() - PB_FRAME_T > 1.0 then
          PB_FRAME_T = GetTime()
          local BASES = {"ActionButton", "MultiBarBottomLeftButton",
                         "MultiBarBottomRightButton", "MultiBarLeftButton",
                         "MultiBarRightButton", "MultiBar5Button",
                         "MultiBar6Button", "MultiBar7Button"}
          local parts = {}
          local nowMs = GetTime() * 1000.0
          for _, base in ipairs(BASES) do
            for i = 1, 12 do
              local f = _G[base .. i .. "Cooldown"]
              if type(f) == "table" and type(f.GetCooldownTimes) == "function" then
                local okT, st, du = pcall(f.GetCooldownTimes, f)
                if okT and type(st) == "number" and type(du) == "number"
                    and du > 1500 then
                  local rem = st + du - nowMs
                  if rem < 0 then rem = 0 end
                  parts[#parts + 1] = string.sub(base, 1, 10) .. i .. ":"
                                     .. math.floor(rem)
                end
              end
            end
          end
          PB_FRAME_CACHE = table.concat(parts, "|")
        end
        _G.PBRT_ALL = PB_FRAME_CACHE
      end)
      -- ★2026-12-07 Cooldown 框架真值测试（castts-20）：按钮转圈是核心渲染的真值，
      --   框架内部数据可能绕开法术层遮罩。GetCooldownTimes() 返回 (startTime_ms,
      --   duration_ms)（口径定案见 :93 注释；当年标 duration,remainingTime 是错的）。
      pcall(function()
        local f = _G["ActionButton7Cooldown"]   -- 当前页 pos7（翻到哪页报谁）
        if f == nil then
          _G.PBCT = "noframe"
        elseif f.GetCooldownTimes == nil then
          _G.PBCT = "noapi"
        else
          -- ★castts-28：槽位+剩余 同串原子导出（cd_channel 真值锚用，防跨 tick
          --   错位把 A 页的 rem 记到 B 技能头上投毒真值表）。
          --   GetCooldownTimes 返回 (startTime, duration)（ms 域，pb_frame_rem_by_name
          --   同款公式）；剩余必须 Lua 侧算好（st+du-GetTime()*1000）。
          --   槽位从 ActionButton7.action 读（当前页 pos7 的动作槽号：
          --   7=灭 19=瘟疫 31=拥抱 43=震爆 55=星辰，SLOTDUMP 实证）。
          local btn = _G["ActionButton7"]
          local slot = (btn and type(btn.action) == "number") and btn.action or 0
          local st, du = f:GetCooldownTimes()
          local rem = 0
          if type(st) == "number" and type(du) == "number" and du > 1500 then
            rem = st + du - GetTime() * 1000.0
            if rem < 0 then rem = 0 end
          end
          _G.PBCT = "slot=" .. tostring(slot)
            .. ";st=" .. tostring(st) .. ";dur=" .. tostring(du)
            .. ";rem=" .. tostring(math.floor(rem))
        end
      end)
      -- ★2026-12-07 槽位层重测（castts-18）：直读三键所在槽的 GetActionCooldown。
      --   11-19 的"槽层 du=0"结论是 71139 时代的，71309 已变天（机密遮罩都在变），
      --   必须重测。若此处吐真值 → 外推法（PB_CASTTS）整台退役，CD 走真值直读。
      --   槽位：7=灭 6/43=震爆 55=星辰（SLOTDUMP 实证）。
      pcall(function()
        local function slot_cd_txt(slot)
          if type(GetActionCooldown) ~= "function" then return "noapi" end
          local ok, st, du = pcall(GetActionCooldown, slot)
          if not ok then return "throw" end
          if type(st) ~= "number" or type(du) ~= "number" then return "secret" end
          if du <= 0 then return "rdy" end
          local left = st + du - GetTime()
          if left < 0 then left = 0 end
          return string.format("%.1f", left)
        end
        _G.PBSLOT_SWD  = slot_cd_txt(7)    -- 灭
        _G.PBSLOT_MB   = slot_cd_txt(6)    -- 震爆（动作条1）
        _G.PBSLOT_STAR = slot_cd_txt(55)   -- 星辰碎片
      end)
      -- ★2026-12-07 OOC 重播种（castts-17）：/reload 清空 PB_CASTTS 后，
      --   v4 会把还在跑 CD 的技能当"未知"翻引导页（按 R 落空）。
      --   脱战时法术层是真值：CD 在跑 → 用 startTime 直接种回（GetTime 域零换算）；
      --   ready → 删时间戳（进战斗走 v4 引导，此时引导必成功）。OOC 一拍消除全部假页。
      -- ★castts-30 战斗尾迹 5s 门：战斗中旗标合法闪断 2s（换目标后没施法没挨打）
      --   会让本块在战斗中执行 → else 分支把活时间戳抹掉 → 回到战斗后
      --   pb_cast_left_str 返 nil → PBSWDCD/PBSTARCD 变 998 → rotator 当未知乱引导。
      --   实锤：23:11:53 与 01:02 两场（倒数结束后 998 长达十几秒）。
      --   修：进过战斗后 5s 内不重播不抹（与 cd_channel 5s 尾迹同口径）。
      pcall(function()
        local okC, inC = pcall(UnitAffectingCombat, "player")
        if okC and inC then
          PB_LAST_COMBAT = GetTime()   -- 尾迹锚：战斗中每拍刷新
          return
        end
        if PB_LAST_COMBAT and GetTime() - PB_LAST_COMBAT < 5.0 then
          return                        -- 刚脱战（或闪断）→ 缓 5s 再动账
        end
        local ids = { {"暗言术：灭", MUX_SWD_SPELL},
                      {"星辰碎片", starSid},
                      {"心灵震爆", 10945} }
        for _, kv in ipairs(ids) do
          local nm2, sid2 = kv[1], kv[2]
          if type(sid2) == "number" then
            local okI, info = pcall(C_Spell.GetSpellCooldown, sid2)
            if okI and type(info) == "table" then
              local okS, st = pcall(function() return info.startTime end)
              local okD, du = pcall(function() return info.duration end)
              if okS and okD and type(st) == "number" and type(du) == "number"
                 and du > 0 and st > 0 then
                -- ★2026-12-07 单位归一（castts-19）：本服 startTime 是毫秒域
                --   （铁证：pb_gcdleft 用 st+du-GetTime()*1000；拥抱实测
                --   start=195479 对应 GetTime≈195.5s）。PB_CASTTS 是秒域。
                local tsSec = st
                if st > GetTime() * 2 then tsSec = st / 1000.0 end
                -- ★castts-29 GCD 拦截门：API 对无个人 CD 技能返的是 GCD
                --   （st=GCD 起点，du=1.5s），旧门 `du>0` 拦不住 → 把「现在」
                --   当施法时刻种进去，left 算成满 CD。实锤：23:11:51 灭/星辰
                --   同时跳 '018'/'030'（当时只在施心爆开 GCD）→ rotator 骗翻
                --   鞭子兜底页 → 用户按 R 落空（“无法判断 CD”主犯）。
                --   修法：du 同 st 归一到秒（>100 视为 ms），要求 ≥ 权威时长-2s
                --   （灭≥16 / 星辰≥28 / 心爆≥3.5），GCD 1.5s 必拦、真 CD 必过。
                local duSec = du
                if duSec > 100 then duSec = duSec / 1000.0 end
                local dur = PB_CD_DUR[nm2]
                -- ★窗口校验：种子必须落在 [now-dur-1, now] 内才算合法，
                --   duration 一律用 PB_CD_DUR 权威值（不信 API 的 du，单位同样存疑）。
                if dur and duSec >= dur - 2.0
                   and tsSec <= GetTime() and tsSec >= GetTime() - dur - 1.0 then
                  PB_CASTTS[sid2] = tsSec
                  PB_CASTTS[nm2] = tsSec
                end
                -- 校验不过 → 跳过本拍不种（保守失败，不碰现有时间戳）
              else
                PB_CASTTS[sid2] = nil
                PB_CASTTS[nm2] = nil
              end
            end
          end
        end
      end)
      local v = pb_swd_cd()
      -- ★2026-12-07：战斗免疫覆盖（有施放时间戳时自算值优先于机密遮罩 998）
      local cl = pb_cast_left_str("暗言术：灭", MUX_SWD_SPELL)
      if cl ~= nil then v = cl end
      _G.PBSWDCD = v
      -- ★2026-12-04 同款逐拍导出：星辰碎片（键 9）CD + 解析到的 spellID 观测值。
      -- 零新增格位，13 格布局不动。PBSTARID 供 cd_watch 显示解析身份
      --（名字解析可能命中不同 rank，与 SLOTDUMP 槽位实证 19303 对账用）。
      local star = pb_star_cd()
      local cl2 = pb_cast_left_str("星辰碎片", starSid)
      if cl2 ~= nil then star = cl2 end
      _G.PBSTARCD = star
      _G.PBSTARID = starSid
      -- ★GCD 剩余导出（rotator 翻页门；无 gcdUntil = 0 就绪）
      pcall(function()
        local g = 0
        if P.gcdUntil then
          g = P.gcdUntil - GetTime()
          if g < 0 then g = 0 end
        end
        _G.PBGCD = string.format("%03d", math.floor(g + 0.999))
      end)
      local mbv = pb_mb_cd()
      local cl3 = pb_cast_left_str("心灵震爆")
      if cl3 ~= nil then mbv = cl3 end
      -- ★2026-12-07 恢复：心爆 5.5s CD（用户二次确认），mbCastT 消费端回归。
      --   到期锁 000（不回退战斗遮罩 998）；mbCastT 未记录时回退法术层。
      pcall(function()
        if P.mbCastT then
          -- ★时长单一真值源 v2（castts-33）：优先 PBRotate 在线学习值
          --   （_G.PBRMBCD_LEARN，从成功/拒绝回执双向夹逼收敛的服务器真值），
          --   本表只作 /reload 后首拍兑底——03:0x 实测 121 次施法最小间隔
          --   4s，证明 5.5s 先验本身偏大，静态表永远错半拍。
          local DUR = tonumber(_G.PBRMBCD_LEARN)
                      or PB_CD_DUR["心灵震爆"] or 5.5
          local l = DUR - (GetTime() - P.mbCastT)
          if l <= 0 then
            mbv = "000"
          else
            mbv = string.format("%03d", math.floor(l + 0.999))
          end
        end
      end)
      _G.PBMBCD = mbv
      -- ★castts-34：CD 数值直读探针——三 API 原始透传，不过滤不判断。
      --   用户令「不要学习要直接读取数值」。三个可能持真值的通道全部
      --   原始导出（含 throw/遮罩标记），是遮罩是直读一战斗定案：
      --   ① GetSpellCooldown(施法rank) ② C_Spell.GetSpellCooldown（混合客户端
      --   新API） ③ 冷却帧 GetCooldownTimes（键8=MAB6B4=心爆、键9=MAB6B5=星辰、
      --   方括号=MAB6B9=灭——帧是客户端画转圈用的数据源，若未遮罩即为真值）。
      pcall(function()
        if PB_PROBE_T == nil or GetTime() - PB_PROBE_T > 0.5 then
          PB_PROBE_T = GetTime()
          local out = {}
          -- ★castts-35：双 ID 并测（10946=心爆本服实证；灭现行=1309633，
          --   1309595 已死 SlotDump v2 实证——advisor 指正采纳）。
          local okA, sA, dA = pcall(C_Spell.GetSpellCooldown, 10946)
          if okA and type(sA) == "table" then
            out[#out+1] = "CSC_MB=" .. tostring(sA.startTime)
              .. "," .. tostring(sA.duration)
          else
            out[#out+1] = "CSC_MB=throw," .. tostring(sA)
          end
          local okA2, sA2, dA2 = pcall(C_Spell.GetSpellCooldown, 1309633)
          if okA2 and type(sA2) == "table" then
            out[#out+1] = "CSC_SWD=" .. tostring(sA2.startTime)
              .. "," .. tostring(sA2.duration)
          else
            out[#out+1] = "CSC_SWD=throw," .. tostring(sA2)
          end
          -- ★advisor#4：帧读数配 GetActionInfo 校验法术身份，防止按钮换绑
          --   /页面漂移把 A 技能读成 B（PBCT 读成震爆即现成案例）。
          for _, _fp in ipairs({
            { "FRM_MB",   "MultiBar6Button4Cooldown" },
            { "FRM_STAR", "MultiBar6Button5Cooldown" },
            { "FRM_SWD",  "MultiBar6Button9Cooldown" } }) do
            local f = _G[_fp[2]]
            if f and f.GetCooldownTimes then
              local okF, stF, duF = pcall(f.GetCooldownTimes, f)
              local aid = "?"
              pcall(function()
                local actn = f.action
                if type(actn) == "number" then
                  local t1, t2 = GetActionInfo(actn)
                  aid = tostring(actn) .. ":" .. tostring(t1)
                    .. ":" .. tostring(t2)
                end
              end)
              out[#out+1] = _fp[1] .. "=" .. tostring(stF) .. ","
                .. tostring(duF) .. ",act=" .. aid
            else
              out[#out+1] = _fp[1] .. "=noframe"
            end
          end
          _G.PBCDPROBE = table.concat(out, "|")
        end
        -- ★castts-38：①C_Spell/C_ActionBar 名空间函数名枚举（找被留下的
        --   未遮罩 API——"已经有人做到了"，通道必在此中之一）②全槽图：
        --   槽1-120 GetActionInfo + 每个有法术的槽 GetActionCooldown 原始值
        --   （旧 PBSLOT 用过时槽号，从未在正确槽位测过槽层 API）。
        if PB_SLOTMAP_T == nil or GetTime() - PB_SLOTMAP_T > 3.0 then
          PB_SLOTMAP_T = GetTime()
          pcall(function()
            local out2 = {}
            if type(C_Spell) == "table" then
              local names = {}
              for k in pairs(C_Spell) do names[#names+1] = tostring(k) end
              table.sort(names)
              out2[#out2+1] = "CSpell:" .. table.concat(names, ",")
            end
            if type(C_ActionBar) == "table" then
              local names = {}
              for k in pairs(C_ActionBar) do names[#names+1] = tostring(k) end
              table.sort(names)
              out2[#out2+1] = "CActionBar:" .. table.concat(names, ",")
            end
            _G.PBAPINAMES = table.concat(out2, "\n")
          end)
          pcall(function()
            local watch = {
              ["1309633"]="SWD", ["10946"]="MB", ["19304"]="STAR",
              ["19303"]="STAR2", ["589"]="PAIN", ["2944"]="PLAG", ["15286"]="EMB" }
            local map, cds = {}, {}
            for slot = 1, 120 do
              local ok, atype, aid = pcall(GetActionInfo, slot)
              if ok and atype == "spell" and aid then
                map[#map+1] = slot .. "=" .. tostring(aid)
                local k = watch[tostring(aid)]
                if k then
                  local okC, stC, duC = pcall(GetActionCooldown, slot)
                  cds[#cds+1] = k .. "@" .. slot .. "="
                    .. tostring(stC) .. "," .. tostring(duC)
                end
              end
            end
            _G.PBSLOTMAP = "MAP " .. table.concat(map, "|")
              .. " CD " .. table.concat(cds, "|")
          end)
        end
      end)
      return v
    end },
  { slot = 12, id = "TGTHASH",   label = "名哈希", bg = {120,  60, 180},
    fn = function() return pb_tgt_hash() end },
  -- ── 2026-11-30 增量 48：MANA 蓝量格（keeper 蓝量门禁数据源）──
  -- UnitPower("player") 机密值 SetText 原样透传（pb_power 同款零运算）。
  -- /reload 前旧布局无此格：Python 解码 None → 门禁 dormant fail-open。
  { slot = 13, id = "MANA",      label = "法力",   bg = { 60, 120,  60},
    fn = function() return pb_power("player") end },
}

local host = CreateFrame("Frame", "PixelBridgeHost", UIParent)
host:SetFrameStrata("TOOLTIP")
host:SetIgnoreParentScale(true)  -- 固定物理像素：1.0 缩放，解码端尺寸无关
host:ClearAllPoints()
host:SetPoint("RIGHT", UIParent, "RIGHT", -8, 0)
-- 2026-11-17 用户定案：可拖拽 —— 按住左键拖到任意位置，位置存档重登保持。
host:EnableMouse(true)          -- 缺失导致拖不动：无鼠标事件就没有 drag start
host:SetMovable(true)
host:SetClampedToScreen(true)
host:RegisterForDrag("LeftButton")
host:SetScript("OnDragStart", host.StartMoving)
host:SetScript("OnDragStop", function(self)
  self:StopMovingOrSizing()
  if PixelBridgeDB then
    PixelBridgeDB.hostPoint = { self:GetPoint(1) }
    local ok = pcall(function()
      local rf, rp, _, xo, yo = self:GetPoint(1)
      PixelBridgeDB.hostPos = { rf = rf:GetName() or "UIParent", rp = rp,
                                xo = xo, yo = yo }
    end)
  end
end)
-- 重登恢复拖拽后位置：挪至 ADDON_LOADED 分支（SavedVariables 时机，同 cdTimer）
host:SetSize(COLS * (CW + GAP) + GAP, ROWS * (CH + GAP) + GAP)

-- ── 中文标签字体解析（整插件只做一次）────────────────────────────────
-- FRIZQT__ 没有中文字形，用它画标签只会得到方块（2026-11-15 用户实测）。
-- 候选顺序与同客户端已跑通的 DungeonsForever/Core/Core.lua 一致：
-- zhCN 先 ARHei，再 ARKai 系；全失效才退回 GameFontNormal / FRIZQT__。
local PB_SHOW_LABELS = false   -- 2026-11-17 用户定案：格子标签关闭

local LAB_FONT = (function()
  local candidates = {}
  if GetLocale() == "zhCN" then
    candidates[#candidates + 1] = "ARHei.ttf"
  end
  for _, name in ipairs({ "ARKai_T.ttf", "ARHei.ttf", "ARKai_C.ttf" }) do
    candidates[#candidates + 1] = name
  end
  local probe = UIParent:CreateFontString(nil, "BACKGROUND")
  local picked
  for _, name in ipairs(candidates) do
    local path = ("Fonts\\%s"):format(name)
    if pcall(probe.SetFont, probe, path, 10, "OUTLINE") and probe:GetFont() then
      picked = path
      break
    end
  end
  if not picked then
    local okG, path = pcall(function() return GameFontNormal:GetFont() end)
    if okG and type(path) == "string" then picked = path end
  end
  probe:Hide()
  if picked then return picked end
  if type(STANDARD_TEXT_FONT) == "string" then return STANDARD_TEXT_FONT end
  return "Fonts\\FRIZQT__.TTF"
end)()

-- ══ CD 计时器（2026-12-08 用户定案：灭18 瘟疫24 拥抱30 星辰30）══════════
-- 服务器对客户端隐藏个人 CD（castts-35 探针铁证：三通道数据层删除），
-- 本计时器显示回执账推算值——与自动化同源同账，该服唯一可得的真值。
-- 数据源：_G.PBSWDCD / PBSTARCD / PBMBCD（3位剩余秒）+ PBRDotSecs（DoT账）。
-- 可拖拽，位置存 PixelBridgeDB.cdTimerPos（重登保持）。
local cdTimer = CreateFrame("Frame", "PBCDTimerFrame", UIParent)
cdTimer:SetFrameStrata("MEDIUM")
cdTimer:SetHeight(22)
cdTimer:SetWidth(360)
cdTimer:SetPoint("TOP", UIParent, "TOP", 0, -6)
cdTimer:EnableMouse(true)
cdTimer:SetMovable(true)
cdTimer:SetClampedToScreen(true)
cdTimer:RegisterForDrag("LeftButton")
cdTimer:SetScript("OnDragStart", cdTimer.StartMoving)
cdTimer:SetScript("OnDragStop", function(self)
  self:StopMovingOrSizing()
  if PixelBridgeDB then
    -- ★存全五元组（自锚点+参照帧+参照点+偏移）——只存 3/5 恢复时会漂
    local pt, rf, rp, xo, yo = self:GetPoint(1)
    PixelBridgeDB.cdTimerPos = { pt = pt,
      rf = rf:GetName() or "UIParent", rp = rp, xo = xo, yo = yo }
  end
end)
-- 恢复函数：SavedVariables 在 ADDON_LOADED 才可读（文件执行期 DB 还是空表），
-- 故由事件分支调用（2026-12-08 修：原文件执行期恢复永远读不到存档）。
function cdTimer.RestorePos()
  if PixelBridgeDB and PixelBridgeDB.cdTimerPos then
    pcall(function()
      local p = PixelBridgeDB.cdTimerPos
      cdTimer:ClearAllPoints()
      cdTimer:SetPoint(p.pt or "TOP", _G[p.rf] or UIParent,
        p.rp or "TOP", p.xo or 0, p.yo or 0)
    end)
  end
end
local cdText = cdTimer:CreateFontString(nil, "OVERLAY")
cdText:SetAllPoints()
cdText:SetFont(LAB_FONT, 14, "OUTLINE")
cdText:SetTextColor(1, 0.92, 0.35)
cdText:SetJustifyH("CENTER")
cdTimer:SetScript("OnUpdate", function(self, el)
  self._t = (self._t or 0) + el
  if self._t < 0.15 then return end
  self._t = 0
  local function sec(s)
    if type(s) ~= "string" or #s ~= 3 or s == "998" or s == "999"
        or not s:find("^%d%d%d") then return nil end
    local v = tonumber(s)
    if not v then return nil end
    if v == 0 then return "✓" end
    return tostring(v)
  end
  local parts = {}
  local swd = sec(_G.PBSWDCD)
  parts[#parts+1] = "灭" .. (swd or "?")
  local star = sec(_G.PBSTARCD)
  parts[#parts+1] = "星" .. (star or "?")
  local mb = sec(_G.PBMBCD)
  parts[#parts+1] = "心" .. (mb or "?")
  local ds = _G.PBRDotSecs
  if type(ds) == "string" and #ds == 6 and ds:find("^%d%d%d%d%d%d") then
    local pain = tonumber(ds:sub(1, 2))
    local plag = tonumber(ds:sub(3, 4))
    local embr = tonumber(ds:sub(5, 6))
    parts[#parts+1] = "痛" .. (pain and pain > 0 and pain or "-")
    parts[#parts+1] = "瘟" .. (plag and plag > 0 and plag or "-")
    parts[#parts+1] = "拥" .. (embr and embr > 0 and embr or "-")
  else
    parts[#parts+1] = "DoT?"
  end
  cdText:SetText(table.concat(parts, "  "))
end)
cdTimer:Show()

for i, c in ipairs(CELLS) do
  local slot = c.slot or i
  local row = math.floor((slot - 1) / COLS)
  local col = (slot - 1) % COLS
  local f = CreateFrame("Frame", "PixelBridgeCell_" .. c.id, host)
  f:SetPoint("TOPLEFT", host, "TOPLEFT",
             GAP + col * (CW + GAP), -(GAP + row * (CH + GAP)))
  f:SetSize(CW, CH)
  f:SetFrameLevel(host:GetFrameLevel() + 10 + i)

  local t = f:CreateTexture(nil, "BACKGROUND")
  t:SetAllPoints(f)
  t:SetColorTexture(c.bg[1] / 255, c.bg[2] / 255, c.bg[3] / 255, 1)

  local fs = f:CreateFontString(nil, "OVERLAY")
  local sz = c.cal and 9 or 15  -- 回归已验证几何：64×22 格 + 值 15pt/校准 9pt
  -- 2026-11-19 教训：DOTSECS 试 11pt（8 位）→ 0 的横笔丢失、中空字形
  -- 被列扫描切碎，"000000" 解成 12 个 "1"。协议回 6 位 + 15pt。
  -- 用户可读标签：2026-11-17 用户定案关闭（界面上"一堆框和绿红小字"
  -- 投诉，色块已够 Python 解码，标签只服务人眼调试）。需要时改回 true。
  if PB_SHOW_LABELS then
    local lab = f:CreateFontString(nil, "OVERLAY")
    -- 中文标签：用解析出的本地化中文字体（LAB_FONT），否则只会显示方块
    lab:SetFont(LAB_FONT, 10, "OUTLINE")
    lab:SetTextColor(1, 1, 0, 1)  -- 黄色：深色背景上最显眼
    lab:SetJustifyH("CENTER")
    lab:SetPoint("BOTTOM", f, "TOP", 0, -1)
    lab:SetText(c.label or c.id)
  end
  fs:SetFont("Fonts\\FRIZQT__.TTF", sz)  -- 无 OUTLINE：黑边会吃掉数字间隙，解码端靠白核
  fs:SetTextColor(1, 1, 1, 1)
  fs:SetJustifyH("CENTER")
  fs:SetJustifyV("MIDDLE")
  fs:SetAllPoints(f)
  c.fs = fs
  if c.cal then
    fs:SetText("0123456789") -- 校准条：Python 端在此自建 0-9 字形模板
  end
end

-- 主循环：0.2s 一拍，全部 SetText 透传 + pcall 保护
-- ── 自动保持 buff（全插件内闭环，零聊天命令，Python 只读屏幕）──────────
-- 开关 AUTO_BUFF 见上方 PB_SKILL_MAP 前（~1314 行）：false = 不自动补 buff。
local KEEP = {
  -- 2026-11-14 二次定案：恢复补心灵之火——/pbauto 原生自动施法在本服无效
  -- （探针 588="-|-"），插件内闭环继续负责 IF 的脱战补挂。
  spells = { { sid = 1244, label = "PF" }, { sid = 588, label = "IF" } },
  slots = {}, lastTry = {}, lastSecret = 0,
  acc = 0, note = "init",
}
local function keep_scan(sid)
  if type(C_SpellBook) ~= "table"
      or type(C_SpellBook.GetSpellBookItemInfo) ~= "function" then
    return nil
  end
  local misses = 0
  for slot = 1, 400 do
    local ok, info = pcall(C_SpellBook.GetSpellBookItemInfo, slot, 0)
    if not ok or info == nil then
      misses = misses + 1
      if misses > 30 then break end
    else
      misses = 0
      local okS, s = pcall(function() return info.spellID end)
      if okS and s == sid then return slot end
    end
  end
  return nil
end
local function keep_note(txt, dur)
  dbgText:SetText("[PB] " .. txt)
  dbgFrame:Show()
  dbgLeft = dur or 5
end
local keep_tick
keep_tick = function(tick)
  if not AUTO_BUFF then return end   -- 2026-11-18 用户定案：不自动补 buff
  -- 战斗/机密态 → 只记时间不动作（战斗态检测不可靠且施法易被吃）
  local secret = false
  if type(C_Secrets) == "table"
      and type(C_Secrets.ShouldAurasBeSecret) == "function" then
    local ok, s = pcall(C_Secrets.ShouldAurasBeSecret)
    secret = ok and s or false
  end
  if secret then
    KEEP.lastSecret = GetTime()
    return
  end
  if GetTime() - KEEP.lastSecret < 3 then return end  -- 刚脱战 3 秒缓冲
  if type(C_SpellBook) ~= "table"
      or type(C_SpellBook.CastSpellBookItem) ~= "function" then
    return
  end
  -- 骑乘中照样补（2026-11-14 用户定案：脱战不补火/韧是事故）——
  -- 韧/火/灵施放不下马；旧"骑乘不施法"门已删，"不掉坐骑"仅指不按会下马的键。
  -- 喝水中（Drink 430）：不施法（不打断喝水引导）
  -- 喝水只查 buff（2026-11-09 用户定案），蓝条上涨推断已删：
  -- 自然回蓝逐帧上涨会把缺失 buff 永久挡住不补（Python 端 01:44 实锤同理）。
  local okD, drink = pcall(C_UnitAuras.GetPlayerAuraBySpellID, 430)
  if okD and drink ~= nil then return end
  -- 纯缺补（2026-11-09 定案，与 Python 端一致）：在位=零动作。
  -- 旧逻辑 `or since>=55` 无条件刷是"心灵之火反复补"的插件内一源，已删。
  for _, sp in ipairs(KEEP.spells) do
    local missing
    if sp.sid == 588 then
      local present = has_inner_fire()
      if present == nil then return end
      missing = not present
    else
      -- PF（1244）全阶识别：高阶韧在身上时单查 1244 恒 nil → 无限补（2026-11-10 实锤）
      local present = has_pf()
      if present == nil then return end
      missing = not present
    end
    local since = GetTime() - (KEEP.lastTry[sp.label] or 0)
    -- 只在缺失且距上次 >=8s 时补
    if missing and since >= 8 then
      KEEP.lastTry[sp.label] = GetTime()
      local slot = keep_scan(sp.sid)
      if slot then
        KEEP.slots[sp.label] = slot
        local okC, err = pcall(C_SpellBook.CastSpellBookItem, slot, 0, true)
        if missing then
          keep_note("keeper: recast " .. sp.label .. " slot" .. slot .. " "
                    .. (okC and "sent" or tostring(err)), 5)
        end
      else
        keep_note("keeper: " .. sp.label .. " not in spellbook", 5)
      end
    end
  end
end

local acc = 0

-- ── 事件绑定：战斗锁定下 RegisterEvent 被禁 → pcall 注册 + OnUpdate 重试 ──
local f = CreateFrame("Frame")
local _pend = { "ADDON_LOADED", "PLAYER_LOGIN", "COMBAT_LOG_EVENT_UNFILTERED",
  "UNIT_AURA", "SPELL_ACTIVATION_OVERLAY_GLOW_SHOW",
  "PLAYER_REGEN_DISABLED", "PLAYER_REGEN_ENABLED",
  "PLAYER_TARGET_CHANGED", "UNIT_DIED",
  "UNIT_SPELLCAST_SUCCEEDED",   -- ★2026-12-07 兜底：不走战斗日志的施放事件
  "UNIT_SPELLCAST_FAILED",      -- ★插桩：施放失败（灭 HP 门判定用）
  "UI_ERROR_MESSAGE" }          -- ★castts-31：客户端报错文本（蓝/距离/未准备好）
local function reg_try()
  for i = #_pend, 1, -1 do
    if pcall(f.RegisterEvent, f, _pend[i]) then
      table.remove(_pend, i)
    end
  end
end
reg_try()
f:SetScript("OnEvent", function(_, ev, ...)
  -- 外层总保险：事件处理里任何漏网的异常同样会冒到全局 error handler
  -- 刷聊天框。这里兜一层，异常只记到 PB_EVT_ERR 供 /pbdiag 查。
  --
  -- 关键：不能写 pcall(function() 用到可变参数 end) ——
  -- 那个匿名函数不是 vararg 函数，可变参数会直接编译失败
  -- （错误：cannot use ... outside a vararg function），
  -- 整个文件加载中止、锚点全消失。2026-11-11 实证踩过。
  -- 正确做法：先在 vararg 作用域里把参数打包成表，再交给闭包。
  local nargs = select("#", ...)
  local args = { n = nargs, ... }
  local okEvt, errEvt = pcall(function()
    local function arg(i)
      if i > args.n then return nil end
      return args[i]
    end
    if ev == "ADDON_LOADED" then
      if type(HPProbeDB) ~= "table" or type(HPProbeDB.samples) ~= "table" then
        HPProbeDB = { samples = {} }
      end
      -- ★2026-12-08：拖拽位置恢复（SavedVariables 此刻才载入完成——
      --   文件执行期 DB 是空表，原恢复块永远读不到存档，11-17 起失效）。
      pcall(function()
        if PixelBridgeDB and PixelBridgeDB.hostPos then
          local p = PixelBridgeDB.hostPos
          host:ClearAllPoints()
          host:SetPoint(p.rp, _G[p.rf] or UIParent, p.rp, p.xo, p.yo)
        end
      end)
      pcall(function() cdTimer.RestorePos() end)
    elseif ev == "PLAYER_LOGIN" then
      host:Show()  -- 防止任何 Hide 状态残留
      local okI, rI = pcall(pb_slotsInit)
      print("|cff00ff00[PixelBridge v2]|r AuraSlot 容器 = "
            .. tostring(rI) .. " / 帧 = " .. tostring(pb_slotFrames)
            .. " / 步 = " .. tostring(PB_SLOTS_STEP)
            .. " / ok = " .. tostring(okI))
      -- 2026-11-12：登录干净态建容器（战斗/污染态建出来的是毒化代理，== nil 误判真）
      pcall(pb_enum)
      print("|cff00ff00[PixelBridge v2]|r 已加载：" .. (#CELLS - 1)
            .. " 格锚点 @ 屏幕左上角。")
      print("|cff00ff00[PixelBridge v2]|r 标签字体 = " .. tostring(LAB_FONT))
    elseif ev == "COMBAT_LOG_EVENT_UNFILTERED" then
      _G.PBCLUEVT = (_G.PBCLUEVT or 0) + 1   -- ★插桩：CLEU 触发计数
      pcall(pb_onCLU)
    elseif ev == "UNIT_SPELLCAST_FAILED" then
      -- ★插桩：施放失败入历史环（灭 HP 门判定——满血按灭会 FAIL）
      pcall(function()
        local unit, _tn, _cg, sid = arg(1), arg(2), arg(3), arg(4)
        if type(sid) ~= "number" then
          sid = arg(3)
          if type(sid) ~= "number" then sid = arg(2) end
        end
        if unit ~= "player" then return end
        local nmF = "nil"
        if type(GetSpellInfo) == "function" then
          local okN, n1 = pcall(GetSpellInfo, sid)
          if okN and type(n1) == "string" then nmF = n1 end
        end
        _G.PBLOG = tostring(_G.PBLOG or "") .. "|FAIL:" .. tostring(sid) .. ":" .. nmF
        if #_G.PBLOG > 300 then
          local cut = string.find(_G.PBLOG, "|", 2, true)
          if cut then _G.PBLOG = string.sub(_G.PBLOG, cut) end
        end
        -- ★castts-31：心爆失败定向导出（02:0x 三场按 8 零施法零反馈实锤——
        --   FAILED 的 b 参数位=明文 spellID，SavedVariables hist 已证）。
        --   消费方 cd_channel 轮询 _G.PBMBFAIL，变化即打印，一场战斗即可
        --   区分「按了没施法」的具体拒绝原因（配合 PBUIERR 文本）。
        if sid == 8092 or sid == 8102 or sid == 8103 or sid == 10793
           or (sid >= 10945 and sid <= 10948) or nmF == "心灵震爆" then
          _G.PBMBFAIL_N = (_G.PBMBFAIL_N or 0) + 1
          _G.PBMBFAIL = string.format("n=%d;t=%.1f;sid=%s",
            _G.PBMBFAIL_N, GetTime(), tostring(sid))
        end
      end)
    elseif ev == "UI_ERROR_MESSAGE" then
      -- ★castts-31：客户端报错文本透传（法力不足/距离太远/还没有准备好…）。
      --   3.3.5 签名 = (message)；混合客户端参数位以首个 string 为准。
      pcall(function()
        local msg
        for i = 1, args.n do
          if type(arg(i)) == "string" and arg(i) ~= "" then msg = arg(i) break end
        end
        if msg then
          _G.PBUIERR_N = (_G.PBUIERR_N or 0) + 1
          -- 同文去重：连续同错只更新计数（cd_channel 靠字符串变化打印）
          _G.PBUIERR = string.format("n=%d;t=%.1f;msg=%s",
            _G.PBUIERR_N, GetTime(), msg)
        end
      end)
    elseif ev == "UNIT_SPELLCAST_SUCCEEDED" then
      -- ★2026-12-07 兜底通道：unit/player 施放回执（不走 CLEU，脱战可测）。
      --   现代签名 = unit, targetName, castGUID, spellID；旧式无 targetName。
      pcall(function()
        local unit, _tn, _cg, sid = arg(1), arg(2), arg(3), arg(4)
        -- ★2026-12-07 参数位兜底：本客户端实证 USCS 3 参 (unit, castGUID,
        --   spellID)（PBRotate.lua:140），sid 落在 arg(3)；4 参签名时 arg(4)。
        if type(sid) ~= "number" then
          sid = arg(3)
          if type(sid) ~= "number" then sid = arg(2) end
        end
        if unit ~= "player" then return end
        _G.PBUSCSN = (_G.PBUSCSN or 0) + 1
        local nmShown = "nil"
        if type(sid) == "number" then
          PB_CASTTS[sid] = GetTime()
          -- ★名字解析：老核 GetSpellInfo 优先（1.60.1 老核大概率无 C_Spell）
          local nm = nil
          if type(GetSpellInfo) == "function" then
            local okN, n1 = pcall(GetSpellInfo, sid)
            if okN and type(n1) == "string" then nm = n1 end
          end
          if nm == nil and type(C_Spell) == "table"
              and type(C_Spell.GetSpellInfo) == "function" then
            local okI, info = pcall(C_Spell.GetSpellInfo, sid)
            if okI and type(info) == "table" then nm = info.name
            elseif okI and type(info) == "string" then nm = info end
          end
          if type(nm) == "string" then
            PB_CASTTS[nm] = GetTime()
            nmShown = nm
          end
          -- ★MB 数据源修复：P.mbCastT 原 CLEU 路径已死（PBCLUEVT=0 实证），
          --   USCS 是唯一活路。MB ids：8092/8102/8103、10945-10948、
          --   ★10793（2026-12-07 实弹 PBCASTDBG 实证的本服施法 id）；
          --   名字兜底：nm=="心灵震爆"（防未来再出新 rank id）。
          if sid == 8092 or sid == 8102 or sid == 8103 or sid == 10793 or
             (sid >= 10945 and sid <= 10948) or nm == "心灵震爆" then
            P.mbCastT = GetTime()
          end
        end
        _G.PBCASTN = (_G.PBCASTN or 0) + 1
        _G.PBCASTDBG = "uscs id=" .. tostring(sid) .. ",name=" .. nmShown
        -- ★插桩：灭命中判定（sid/id 集 or 名字）
        if sid == 1309635 or sid == 1309633 or nmShown == "暗言术：灭" then
          _G.PBSWDHIT = GetTime()
        end
        -- ★2026-12-07 施放历史环（最近 10 次）：last-only 抓不全 rank 变体 id
        _G.PBLOG = tostring(_G.PBLOG or "")
        _G.PBLOG = _G.PBLOG .. "|" .. tostring(sid) .. ":" .. nmShown
        if #_G.PBLOG > 300 then
          -- ★在 "|" 边界裁掉最旧条目（裸字节截断会把最旧 id 掐半）
          local cut = string.find(_G.PBLOG, "|", 2, true)
          if cut then _G.PBLOG = string.sub(_G.PBLOG, cut) end
        end
      end)
    elseif ev == "UNIT_AURA" then
      pcall(pb_onAura, unpack and unpack(args) or nil)
    elseif ev == "SPELL_ACTIVATION_OVERLAY_GLOW_SHOW" then
      P.glow = (P.glow or 0) + 1
    elseif ev == "PLAYER_REGEN_DISABLED" or ev == "PLAYER_REGEN_ENABLED" then
      pcall(pb_battery)
    elseif ev == "PLAYER_TARGET_CHANGED" then
      P.tgtSeq = (P.tgtSeq or 0) + 1
      P.failCode = 0          -- 换目标清失败码，避免粘滞
      -- 换目标时 DoT 位清零（新目标身上什么都没挂），随后由 CLEU 重新累积
      P.tgtDot = 0
    elseif ev == "UNIT_DIED" then
      -- 全参数扫一遍比对目标；每个都用 pcall 比，防 secret 值让 == 抛错
      local okG, tg = pcall(UnitGUID, "target")
      if okG and tg ~= nil then
        local hit = false
        for i = 1, args.n do
          local v = args[i]
          local ok, same = pcall(function() return v == tg end)
          if ok and same then hit = true break end
        end
        if hit then P.killSeq = (P.killSeq or 0) + 1 end
      end
    end
  end)
  if not okEvt then PB_EVT_ERR = tostring(errEvt) end
end)

-- 自动落盘累加器：必须声明在 OnUpdate 之前，否则 OnUpdate 读到全局 nil，
-- 每拍 `nil + tick` 抛错 → 打爆 ForeverHub 令牌桶 → 聊天框刷
-- 「错误过多，捕获已暂停片刻」。2026-11-11 实证踩过这个坑。
local _diagAcc = 0
local _diagDone = false

-- 前置声明：OnUpdate 里会调它，真正的实现在文件末尾。
-- 不前置的话 OnUpdate 拿到的是全局 nil，pcall 静默吞掉 → diag 永不更新
-- （2026-11-11 实测：diag 时间戳停在 02:12，之后一直没动）。
-- 注意末尾实现必须写成 `-- ═══ 目标 debuff 读取通路全量探针（一次性诊断，结论写进 SavedVariables）═══
-- 每条通路独立 pcall，报告：能不能调用 / 返回了什么类型 / 字段能不能读。
-- 目标是找出"战斗中仍可读"的那一条，而不是靠本地猜。
pb_aura_probe = function()
  local out = {}
  local function rec(name, fn)
    local ok, v = pcall(fn)
    if not ok then
      local okE, es = pcall(function() return tostring(v) end)
      out[name] = okE and ("THROW:" .. es) or "THROW:<secret>"
      return
    end
    local okT, t = pcall(type, v)
    if not okT then out[name] = "RET_SECRET" return end
    if t == "nil" then out[name] = "nil" return end
    if t ~= "table" then
      local okS, sv = pcall(function() return tostring(v) end)
      out[name] = t .. ":" .. (okS and sv or "<secret>")
      return
    end
    -- 表：只报字段可读性，不报内容
    local parts = {}
    for _, f in ipairs({"name", "spellId", "icon", "applications",
                        "duration", "expirationTime", "auraInstanceID"}) do
      local okF, fv = pcall(function() return v[f] end)
      if not okF then
        parts[#parts + 1] = f .. "=THROW"
      elseif fv == nil then
        parts[#parts + 1] = f .. "=nil"
      else
        local okFT, ft = pcall(type, fv)
        parts[#parts + 1] = f .. "=" .. (okFT and ft or "SECRET")
      end
    end
    out[name] = "table{" .. table.concat(parts, ",") .. "}"
  end

  out._combat = tostring(UnitAffectingCombat("player"))
  out._tgt = tostring(UnitExists("target"))

  -- 1. C_UnitAuras.GetAuraDataByIndex（已知在战斗中被掩码）
  rec("getAuraDataByIndex", function()
    return C_UnitAuras.GetAuraDataByIndex("target", 1, "HARMFUL")
  end)

  -- 2. 旧版 UnitAura
  rec("UnitAura", function() return UnitAura("target", 1, "HARMFUL") end)

  -- 3. 旧版 UnitDebuff
  rec("UnitDebuff", function() return UnitDebuff("target", 1) end)

  -- 4. C_UnitAuras.GetDebuffDataByIndex（有些客户端有）
  rec("getDebuffDataByIndex", function()
    return C_UnitAuras.GetDebuffDataByIndex("target", 1)
  end)

  -- 5. AuraUtil.ForEachAura：回调次数 = debuff 数量（数量是普通数字）
  rec("forEachAura_count", function()
    if type(AuraUtil) ~= "table" or type(AuraUtil.ForEachAura) ~= "function" then
      return nil
    end
    local n = 0
    pcall(AuraUtil.ForEachAura, "target", "HARMFUL", nil,
          function() n = n + 1 end, true)
    return n
  end)

  -- 6. UnitAuraSlots + GetAuraDataBySlot
  rec("unitsAuraSlots", function()
    if type(UnitAuraSlots) ~= "function" then return nil end
    local slots = UnitAuraSlots("target", "HARMFUL")
    if slots == nil then return "nilslots" end
    local n = 0
    for _ in pairs(slots) do n = n + 1 end
    return n
  end)

  -- 7. C_TooltipInfo：能不能拿到 debuff 的 tooltip 文本
  rec("tooltipInfo", function()
    if type(C_TooltipInfo) ~= "table"
        or type(C_TooltipInfo.GetUnitDebuff) ~= "function" then
      return nil
    end
    local info = C_TooltipInfo.GetUnitDebuff("target", 1)
    if info == nil then return "nilinfo" end
    local okL, lines = pcall(function() return info.lines end)
    if not okL then return "lines=THROW" end
    if lines == nil then return "lines=nil" end
    local n = 0
    for _ in pairs(lines) do n = n + 1 end
    return "lines=" .. n
  end)

  -- 8. 目标框体上的 debuff 图标（UI 层面，可能不受 secret 限制）
  rec("targetDebuffButton1", function()
    for _, nm in ipairs({"TargetFrameDebuff1", "TargetFrameBuff1",
                         "Boss1Debuff1"}) do
      local f = _G[nm]
      if f then
        local shown = f:IsShown() and "shown" or "hidden"
        local icon = f.Icon or (f.icon)
        return nm .. ":" .. shown .. (icon and ":hasIcon" or ":noIcon")
      end
    end
    return nil
  end)

  -- 9. 光环名直读（如果 name 能读，整个问题就解决了）
  rec("auraName_readable", function()
    local d = C_UnitAuras.GetAuraDataByIndex("target", 1, "HARMFUL")
    if d == nil then return "noaura" end
    local nm = d.name
    if nm == nil then return "nameless" end
    return nm
  end)


  -- 10. 关键：非污染帧能不能读（taint 与"机密态"是两个独立条件）
  -- 探针本身在 OnUpdate 里跑，一定被污染。这里只报告当前污染状态，
  -- 真正的非污染读取要在 COMBAT_LOG_EVENT 回调或 secure 环境里做。
  rec("issecure", function() return issecure() end)
  rec("inCombatLockdown", function() return InCombatLockdown() end)
  rec("secretAuras", function()
    if type(C_Secrets) ~= "table"
        or type(C_Secrets.ShouldAurasBeSecret) ~= "function" then
      return nil
    end
    return C_Secrets.ShouldAurasBeSecret()
  end)
  out.cluCombat = tostring(P.cluCombat)
  out.cluN = tostring(P.cluN)
  out.cluEventSample = tostring(P.cluEventSample)
  out.cluSidSample = tostring(P.cluSidSample)
  out.cluErrN = tostring(P.cluErrN)
  out.tgtDot_raw = tostring(P.tgtDot)
  out.tgtDotEvents = tostring(P.tgtDotEvents)
  out.logsid = tostring(P.logsid)
  out.logn = tostring(P.logn)
  out.secretAuras = (function()
    if type(C_Secrets) ~= "table"
        or type(C_Secrets.ShouldAurasBeSecret) ~= "function" then
      return "noapi"
    end
    local ok, v = pcall(C_Secrets.ShouldAurasBeSecret)
    if not ok then return "THROW" end
    local okT, tv = pcall(function() return tostring(v) end)
    return okT and tv or "SECRET"
  end)()
  out.issecure = (function()
    local ok, v = pcall(issecure)
    return ok and tostring(v) or "THROW"
  end)()
  -- 每个 harmful debuff 的详情（脱战可读，用来学真实持续时间）
  out.debuffDump = (function()
    if type(C_UnitAuras) ~= 'table'
        or type(C_UnitAuras.GetAuraDataByIndex) ~= 'function' then
      return 'noapi'
    end
    local parts = {}
    for i = 1, 15 do
      local ok, d = pcall(C_UnitAuras.GetAuraDataByIndex, 'target', i, 'HARMFUL')
      if not ok then return 'THROW@' .. i end
      if d == nil then break end
      local okN, nm = pcall(function() return d.name end)
      local okS, sid = pcall(function() return d.spellId end)
      local okD, dur = pcall(function() return d.duration end)
      local okE, exp = pcall(function() return d.expirationTime end)
      local okA, app = pcall(function() return d.applications end)
      parts[#parts + 1] = tostring(okN and nm or '?') ..
        '{sid=' .. tostring(okS and sid or '?') ..
        ',dur=' .. tostring(okD and type(dur)=='number' and dur or tostring(dur)) ..
        ',app=' .. tostring(okA and app or '?') .. '}'
    end
    return table.concat(parts, ' ; ')
  end)()
  out.dotExpireDump = (function()
    local t = {}
    for k, v in pairs(P.dotExpire or {}) do
      t[#t + 1] = k .. '=' .. tostring(math.floor(v - GetTime() + 0.5))
    end
    table.sort(t)
    return table.concat(t, ',')
  end)()
  out.dotDurDump = (function()
    local t = {}
    for k, v in pairs(P.dotDur or {}) do t[#t + 1] = k .. '=' .. tostring(v) end
    table.sort(t)
    return table.concat(t, ',')
  end)()
  out._t = time()
  return out
end


-- 前置声明：OnUpdate 里会调它，真正的实现在文件末尾。
-- 不前置的话 OnUpdate 拿到的是全局 nil，pcall 静默吞掉 → diag 永不更新。
-- 末尾实现必须写成纯赋值 -- ═══ 全量 API 能力扫描 ══════════════════════════════════════════════
-- 逐条测试所有"可能读到单位状态"的 API，报告：存在性 / 返回值 / 可读性。
-- 输出到 SavedVariables，一条条看，不靠猜。
-- ═══ 第二波：C_UnitAuras 间接 API + 冷却字段细查 ══════════════════════
pb_api_scan2 = function()
  local out = {}
  local function safeStr(v)
    local ok, sv = pcall(function() return tostring(v) end)
    return ok and sv or "<secret>"
  end
  local function call(name, fn)
    local ok, v = pcall(fn)
    if not ok then
      local es = safeStr(v)
      out[name] = "THROW:" .. (es:match("^[^\n]*") or es)
      return nil
    end
    local okT, t = pcall(type, v)
    if not okT then out[name] = "RET_SECRET" return nil end
    if t == "nil" then out[name] = "nil" return nil end
    if t == "table" then
      local n = 0
      for _ in pairs(v) do n = n + 1 end
      out[name] = "table#" .. n
      return v
    end
    out[name] = t .. ":" .. safeStr(v)
    return v
  end

  out._combat = safeStr(UnitAffectingCombat("player"))
  out._ver = safeStr(select(1, GetBuildInfo()))

  -- 先拿到目标的 aura instance ID 列表（这一步关键：ID 是普通数字的话就通了）
  local ids = call("E1_GetUnitAuraInstanceIDs", function()
    return C_UnitAuras.GetUnitAuraInstanceIDs("target", "HARMFUL")
  end)
  if type(ids) == "table" then
    local n = 0
    local sample = {}
    for k, v in pairs(ids) do
      n = n + 1
      if n <= 5 then
        sample[#sample + 1] = safeStr(k) .. "=>" .. safeStr(v)
      end
    end
    out.E1_detail = "n=" .. n .. " sample{" .. table.concat(sample, ";") .. "}"
  end

  -- 用 instance ID 逐个查（如果 E1 通，这条路就绕开了 ByIndex 的 taint）
  if type(ids) == "table" then
    local firstKey, firstVal
    for k, v in pairs(ids) do firstKey, firstVal = k, v break end
    if firstVal ~= nil then
      call("E2_GetAuraDataByAuraInstanceID", function()
        return C_UnitAuras.GetAuraDataByAuraInstanceID("target", firstVal)
      end)
      call("E3_GetAuraDuration", function()
        return C_UnitAuras.GetAuraDuration("target", firstVal)
      end)
      call("E4_GetAuraBaseDuration", function()
        return C_UnitAuras.GetAuraBaseDuration("target", firstVal)
      end)
      call("E5_DoesAuraHaveExpirationTime", function()
        return C_UnitAuras.DoesAuraHaveExpirationTime("target", firstVal)
      end)
      call("E6_GetAuraCasterGUID", function()
        return C_UnitAuras.GetAuraCasterGUID("target", firstVal)
      end)
    end
  end

  -- GetAuraSlots：另一个取槽位的入口
  call("E7_GetAuraSlots", function()
    local r = C_UnitAuras.GetAuraSlots("target", "HARMFUL", nil, nil)
    if r == nil then return "nil" end
    local n = 0
    for _ in pairs(r) do n = n + 1 end
    return "n=" .. n
  end)

  -- GetUnitAuras：批量取（可能一次返回整表）
  call("E8_GetUnitAuras", function()
    return C_UnitAuras.GetUnitAuras("target", "HARMFUL")
  end)

  -- GetUnitAuraBySpellID：直接按法术 ID 查（最理想，能精确问"有没有痛"）
  call("E9_GetUnitAuraBySpellID_589", function()
    return C_UnitAuras.GetUnitAuraBySpellID("target", 589, true)
  end)
  call("E10_GetUnitAuraBySpellName", function()
    return C_UnitAuras.GetUnitAuraBySpellName("target", "暗言术：痛", true)
  end)

  -- GetAuraDataBySpellName
  call("E11_GetAuraDataBySpellName", function()
    return C_UnitAuras.GetAuraDataBySpellName("target", "暗言术：痛", "HARMFUL")
  end)

  -- ═══ 冷却细查：C_Spell.GetSpellCooldown 的每个字段 ═══
  do
    local ok, info = pcall(C_Spell.GetSpellCooldown, 8092)
    if ok and type(info) == "table" then
      local parts = {}
      for k, v in pairs(info) do
        local okT, tv = pcall(type, v)
        if not okT then
          parts[#parts + 1] = safeStr(k) .. "=SECRET"
        else
          parts[#parts + 1] = safeStr(k) .. "=" .. tv .. "(" .. safeStr(v) .. ")"
        end
      end
      table.sort(parts)
      out.F1_cooldown_8092 = table.concat(parts, ",")
    else
      out.F1_cooldown_8092 = "notable"
    end
  end
  -- 试几个关键法术的冷却
  for _, sid in ipairs({589, 2944, 15286, 8092, 15407}) do
    local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
    if ok and type(info) == "table" then
      local okD, dur = pcall(function() return info.duration end)
      local okS, st = pcall(function() return info.startTime end)
      out["F_cd_" .. sid] = "dur=" .. safeStr(okD and dur or "?") ..
                            " start=" .. safeStr(okS and st or "?")
    else
      out["F_cd_" .. sid] = "notable"
    end
  end

  -- ═══ 关键：spellId 能不能反查名字（判断法术表是否可读）═══
  call("G1_C_Spell_GetSpellInfo_589", function()
    local info = C_Spell.GetSpellInfo(589)
    if info == nil then return nil end
    return safeStr(info.name)
  end)
  call("G2_C_Spell_GetSpellName", function()
    return C_Spell.GetSpellName(589)
  end)

  out._t = time()
  return out
end


-- ═══ AuraContainer 可用性探测 ═══════════════════════════════════════
-- 依据 GitHub wealdly/JustAC 的 AURA_CONTAINER_12.1.md：
-- 12.1.0 关闭了所有 tainted 读光环路径，唯一出路是用
-- Blizzard_AuraContainer 的模板（带 allowUntaintedCreation="true"）
-- 让暴雪代我们读。
-- ═══ 关键路径验证：GetUnitAuraInstanceIDs（GitHub Cyber_Deck 实证可行）═══
-- 这个 API 返回**实例 ID 列表**（普通数字数组），不是被掩码的 aura data。
-- 所以"目标身上有几个我上的 debuff"这个数量可读 —— 而这正是我们需要的。
-- ═══ AuraContainer 对象表面穷举 ═══════════════════════════════════════
-- 游戏能画图标 = 它读到了数据。那对象上必有可观察状态。
-- 逐个成员试，报告：类型 / 返回值是否可读（非 secret）。

-- slot 创建专项诊断
-- ═══ 目标框体 debuff 图标：按名字直查（不递归，绝不枚举子元素）═══════
-- 上次递归调 GetChildren() 崩在 MixinUtil dirtyFlags（Blizzard 内部 mixin）。
-- 这次只用 _G[name] 索引，每个都独立 pcall，出问题也只是那一个名字没了。
pb_tf_debuff_probe = function()
  local out = {}
  -- 只读一个数字/布尔的小工具
  local function R(fr, method)
    local ok = pcall(function() return fr[method] end)
    if not ok then return "X" end
    local ok2, v = pcall(function() return fr[method](fr) end)
    if not ok2 then return "X" end
    local ok3, sv = pcall(function() return tostring(v) end)
    return ok3 and sv or "S"
  end

  local tf = _G["TargetFrame"]
  out.tf_exists = tostring(tf ~= nil)
  if tf ~= nil then
    out.tf_shown = R(tf, "IsShown")
    out.tf_left = R(tf, "GetLeft")
    out.tf_top = R(tf, "GetTop")
    out.tf_w = R(tf, "GetWidth")
    out.tf_h = R(tf, "GetHeight")
  end

  -- 逐个名字试（不递归）
  local hits = {}
  local patterns = {
    "TargetFrameDebuff%d", "TargetFrameBuff%d",
    "TargetDebuffButtonTemplate%d", "TargetFrameDebuffButton%d",
  }
  for _, pat in ipairs(patterns) do
    for i = 1, 12 do
      local nm = string.format(pat, i)
      local fr = _G[nm]
      if fr ~= nil then
        hits[#hits + 1] = nm .. "|shown=" .. R(fr, "IsShown") ..
                          "|L=" .. R(fr, "GetLeft") ..
                          "|T=" .. R(fr, "GetTop") ..
                          "|W=" .. R(fr, "GetWidth") ..
                          "|H=" .. R(fr, "GetHeight")
      end
    end
  end
  out.hits = table.concat(hits, " ;; ")
  out.hitCount = tostring(#hits)

  -- 新版可能挂在 TargetFrame 的表字段上（只读字段，不递归）
  if tf ~= nil then
    local fields = {}
    for _, fn in ipairs({ "debuffFrames", "buffFrames", "debuffs",
                          "units", "content" }) do
      local okF, fv = pcall(function() return tf[fn] end)
      if okF then
        local okT, tv = pcall(type, fv)
        fields[#fields + 1] = fn .. "=" .. (okT and tv or "SECRET")
      else
        fields[#fields + 1] = fn .. "=THROW"
      end
    end
    out.fields = table.concat(fields, ",")
  end

  -- 全局是否有 TargetFrame_Update 之类的钩子（只查存在性）
  out.hasTargetFrameUpdate = tostring(type(TargetFrame_Update))
  out._t = time()
  return out
end


-- UI 逻辑坐标 → 物理像素坐标
-- GetLeft/GetTop 是相对 UIParent 的逻辑单位，实际像素要乘有效缩放。
-- 乘以 UIParent 的 GetEffectiveScale() 才与屏幕像素对齐。
local function pb_ui_to_px(fr)
  local ok1, l = pcall(function() return fr:GetLeft() end)
  local ok2, t = pcall(function() return fr:GetTop() end)
  local ok3, w = pcall(function() return fr:GetWidth() end)
  local ok4, h = pcall(function() return fr:GetHeight() end)
  if not (ok1 and ok2 and ok3 and ok4) then return nil end
  if l == nil or t == nil then return nil end
  local okS, sc = pcall(function() return UIParent:GetEffectiveScale() end)
  local scale = (okS and type(sc) == "number") and sc or 1
  local okH, ph = pcall(function() return GetPhysicalScreenSize() end)
  return math.floor(l * scale), math.floor(t * scale),
         math.floor((w or 0) * scale), math.floor((h or 0) * scale), scale
end

-- 一次报出所有 debuff 图标的物理像素坐标（供 Python 定点截图）
pb_debuff_pixels = function()
  local out = {}
  local okS, sc = pcall(function() return UIParent:GetEffectiveScale() end)
  out.scale = tostring(okS and sc or "?")
  local parts = {}
  for i = 1, 6 do
    local fr = _G["TargetFrameToTDebuff" .. i]
    if fr ~= nil then
      local l, t, w, h, s = pb_ui_to_px(fr)
      local okSh, sh = pcall(function() return fr:IsShown() end)
      if l ~= nil then
        parts[#parts + 1] = string.format("%d:%d,%d,%d,%d:%s",
          i, l, t, w, h, tostring(okSh and sh or "?"))
      end
    end
  end
  out.debuffs = table.concat(parts, ";")
  return out
end

-- 绝对安全的坐标换算：不碰任何 Blizzard mixin 框体。
-- 自己的 frame 读 GetLeft/GetTop 不会触发 dirtyFlags。
-- 只读"我自己"的 debuff 图标位置：用已成功过的 _G 直查方式，
-- 每个字段独立 pcall，不调任何 mixin 方法（避免 dirtyFlags 崩溃）。
-- 目标：拿到每个 Debuff 框的 L/T/W/H 与 IsShown，供 Python 定点截图。
pb_tot_probe = function()
  local out = {}
  local function one(nm)
    local fr = _G[nm]
    if fr == nil then return nil end
    local seg = {}
    local ok, v = pcall(function() return fr:IsShown() end)
    seg[1] = ok and tostring(v) or "X"
    local ok2, l = pcall(function() return fr:GetLeft() end)
    local ok3, t = pcall(function() return fr:GetTop() end)
    local ok4, w = pcall(function() return fr:GetWidth() end)
    local ok5, h = pcall(function() return fr:GetHeight() end)
    seg[2] = (ok2 and l) and string.format("%.0f", l) or "X"
    seg[3] = (ok3 and t) and string.format("%.0f", t) or "X"
    seg[4] = (ok4 and w) and string.format("%.0f", w) or "X"
    seg[5] = (ok5 and h) and string.format("%.0f", h) or "X"
    return nm .. "|" .. table.concat(seg, "|")
  end
  local parts = {}
  for i = 1, 6 do
    local r = one("TargetFrameToTDebuff" .. i)
    if r then parts[#parts + 1] = r end
  end
  out.tot = table.concat(parts, " ;; ")
  -- 也试 buff 框
  local parts2 = {}
  for i = 1, 6 do
    local r = one("TargetFrameToTBuff" .. i)
    if r then parts2[#parts2 + 1] = r end
  end
  out.tob = table.concat(parts2, " ;; ")
  out._t = time()
  return out
end

pb_coord_probe = function()
  local out = {}
  local f = _G["PBCoordProbe"]
  if f == nil then
    local ok, nf = pcall(CreateFrame, "Frame", "PBCoordProbe", UIParent)
    if not ok or nf == nil then out.err = "createfail" return out end
    f = nf
    f:SetSize(10, 10)
    f:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, 0)
    f:Hide()
  end
  -- 自己框：左上角 (0,0)
  local ok1, l0 = pcall(function() return f:GetLeft() end)
  local ok2, t0 = pcall(function() return f:GetTop() end)
  out.selfLeft = ok1 and tostring(l0) or "X"
  out.selfTop = ok2 and tostring(t0) or "X"
  -- UIParent 的尺寸与缩放
  local okS, sc = pcall(function() return UIParent:GetEffectiveScale() end)
  out.scale = okS and tostring(sc) or "X"
  local okW, w = pcall(function() return UIParent:GetWidth() end)
  local okH, h = pcall(function() return UIParent:GetHeight() end)
  out.uiW = okW and tostring(w) or "X"
  out.uiH = okH and tostring(h) or "X"
  -- 屏幕物理尺寸
  local okP, pw, ph = pcall(GetPhysicalScreenSize)
  if okP then out.physW = tostring(pw) out.physH = tostring(ph) end
  out._t = time()
  return out
end

pb_slot_diag = function()
  local out = {}
  local function S(k, v)
    local ok, sv = pcall(function() return tostring(v) end)
    out[k] = ok and sv or 'SECRET'
  end
  S('hasContainer', pb_is_obj(pb_slotContainer))
  S('hasFrames', pb_is_obj(pb_slotFrames))
  if pb_slotFrames then
    local n = 0
    local names = {}
    for k, v in pairs(pb_slotFrames) do
      n = n + 1
      names[#names + 1] = tostring(k) .. '=' .. tostring(type(v))
    end
    S('frameCount', n)
    S('frameNames', table.concat(names, ','))
    for k, fr in pairs(pb_slotFrames) do
      if fr ~= nil then
        local okS, sh = pcall(function() return fr:IsShown() end)
        S('shown_' .. tostring(k), okS and tostring(sh) or 'THROW')
        local okT, tt = pcall(function() return fr:GetObjectType() end)
        S('type_' .. tostring(k), okT and tostring(tt) or 'THROW')
      end
    end
  end
  -- 手动跑一次 init 看抛什么
  local okI, errI = pcall(pb_slotsInit)
  S('initOK', okI)
  if not okI then
    local okE, es = pcall(function() return tostring(errI) end)
    S('initErr', okE and (es:match('^[^\n]*') or es) or '?')
  end
  -- 2026-11-12 探针：三种 CreateFrame 姿势，定位静默 nil
  local function cf(...)
    local okC, r = pcall(CreateFrame, ...)
    if not okC then return 'throw' end
    return r == nil and 'nil' or ('ok:' .. tostring(r:GetObjectType()))
  end
  S('cf_anon_tpl', cf('AuraContainer', nil, UIParent, 'CustomAuraContainerTemplate'))
  S('cf_anon_notpl', cf('AuraContainer', nil, UIParent))
  S('cf_bare', cf('AuraContainer'))
  S('slotsDbg', PB_SLOTS_DBG)
  S('afterInitContainer', pb_is_obj(pb_slotContainer))
  if pb_slotFrames then
    local n2 = 0
    for _ in pairs(pb_slotFrames) do n2 = n2 + 1 end
    S('afterInitFrames', n2)
  end
  S('tgt', UnitExists('target'))
  S('_t', time())
  return out
end

pb_container_surface = function()
  local out = {}
  local function safeStr(v)
    local ok, sv = pcall(function() return tostring(v) end)
    return ok and sv or "<secret>"
  end
  local function probe(label, fn)
    local ok, v = pcall(fn)
    if not ok then
      local es = safeStr(v)
      out[label] = "THROW:" .. (es:match("^[^\\n]*") or es)
      return nil
    end
    local okT, tv = pcall(type, v)
    if not okT then out[label] = "RET_SECRET" return nil end
    if tv == "nil" then out[label] = "nil" return nil end
    if tv == "table" then
      local n = 0
      pcall(function() for _ in pairs(v) do n = n + 1 end end)
      out[label] = "table#" .. n
      return v
    end
    if tv == "userdata" or tv == "function" then
      out[label] = tv
      return v
    end
    out[label] = tv .. ":" .. safeStr(v)
    return v
  end

  -- 创建容器
  local cont = probe("create", function()
    return CreateFrame("AuraContainer", nil, UIParent,
                       "CustomAuraContainerTemplate")
  end)
  if type(cont) ~= "table" then
    out._fail = "container not created"
    return out
  end

  -- 枚举对象上所有非 nil 成员（含元表）
  local members = {}
  pcall(function()
    for k, v in pairs(cont) do
      local okT, tv = pcall(type, v)
      members[#members + 1] = tostring(k) .. ":" .. (okT and tv or "SECRET")
    end
  end)
  table.sort(members)
  out.members = table.concat(members, ",")

  -- 元表里的方法（CreateFrame 对象的方法多在元表）
  local meta = {}
  pcall(function()
    local mt = getmetatable(cont)
    if mt and mt.__index then
      for k, v in pairs(mt.__index) do
        local okT, tv = pcall(type, v)
        if okT and tv == "function" then meta[#meta + 1] = tostring(k) end
      end
      -- __index 可能是表也可能有元表
      local mt2 = getmetatable(mt.__index)
      if mt2 and mt2.__index then
        for k, v in pairs(mt2.__index) do
          local okT, tv = pcall(type, v)
          if okT and tv == "function" then meta[#meta + 1] = tostring(k) end
        end
      end
    end
  end)
  table.sort(meta)
  out.metaMethods = table.concat(meta, ",")

  -- 绑定目标
  probe("SetUnit", function() cont:SetUnit("target") return "ok" end)

  -- 加一个光环组：只要我上的 DoT
  local group = probe("AddAuraGroup", function()
    return cont:AddAuraGroup("dotGroup", "HARMFUL|PLAYER", {
      maxFrameCount = 5,
      initializeFrame = function(button)
        pcall(function() button:SetSize(32, 32) end)
        local t = button:CreateTexture(nil, "OVERLAY")
        pcall(function() t:SetAllPoints(button) end)
        pcall(function() button:SetIcon(t) end)
      end,
    })
  end)

  -- 关键：容器上所有"数量/状态"类方法逐个试
  local tries = {
    "GetAuraGroupFrameCount", "GetFrameCount", "GetNumAuras",
    "GetAuraCount", "IsShown", "IsVisible", "GetNumChildren",
    "GetNumRegions", "GetWidth", "GetHeight", "GetAlpha",
    "GetEffectiveAlpha", "GetFrameLevel", "GetID", "GetName",
    "GetObjectType", "GetDebugName", "IsVisible",
  }
  for _, m in ipairs(tries) do
    probe("call_" .. m, function()
      local f = cont[m]
      if type(f) ~= "function" then return nil end
      return f(cont)
    end)
  end

  -- 子元素（图标按钮）数量与可见性
  probe("numChildren", function()
    local n = select("#", cont:GetChildren())
    return n
  end)
  probe("child1_visible", function()
    local c1 = select(1, cont:GetChildren())
    if c1 == nil then return "nochild" end
    return tostring(c1:IsShown()) .. "/" .. tostring(c1:IsVisible())
  end)

  -- AddAuraSlot 版本：单槽，更容易读
  probe("AddAuraSlot", function()
    return cont:AddAuraSlot("slot1", "HARMFUL|PLAYER", {})
  end)

  pcall(function() cont:Hide() end)
  out._combat = tostring(UnitAffectingCombat("player"))
  out._t = time()
  return out
end


pb_instanceid_probe = function()
  local out = {}
  local function set(k, v)
    local ok, sv = pcall(function() return tostring(v) end)
    out[k] = ok and sv or "SECRET"
  end
  -- 最外层兜底：任何异常都变成字段
  local okAll, errAll = pcall(function()
    set("_combat", UnitAffectingCombat("player"))
    set("_tgt", UnitExists("target"))

    -- API 是否存在
    set("hasGetUnitAuraInstanceIDs",
        type(C_UnitAuras) == "table"
        and type(C_UnitAuras.GetUnitAuraInstanceIDs) or "no")

    local ids = nil
    local ok1 = pcall(function()
      ids = C_UnitAuras.GetUnitAuraInstanceIDs("target", "HARMFUL", 1, 40)
    end)
    set("call1_ok", ok1)
    set("call1_type", type(ids))

    if type(ids) == "table" then
      local n = 0
      local firstID = nil
      local sampleParts = {}
      local iterOk = pcall(function()
        for k, v in pairs(ids) do
          n = n + 1
          if firstID == nil then firstID = v end
          if n <= 6 then
            sampleParts[#sampleParts + 1] = tostring(k) .. "->" .. tostring(v)
          end
        end
      end)
      set("iter_ok", iterOk)
      set("ids_count", n)
      set("ids_sample", table.concat(sampleParts, ","))
      set("firstID_type", type(firstID))

      if firstID ~= nil then
        local aura = nil
        local ok2 = pcall(function()
          aura = C_UnitAuras.GetAuraDataByAuraInstanceID("target", firstID)
        end)
        set("call2_ok", ok2)
        set("aura_type", type(aura))
        if type(aura) == "table" then
          local fields = {}
          local okF = pcall(function()
            local nm = aura.name
            local sid = aura.spellId
            local dur = aura.duration
            fields[#fields + 1] = "name=" .. tostring(nm)
            fields[#fields + 1] = "sid=" .. tostring(sid)
            fields[#fields + 1] = "dur=" .. tostring(dur)
          end)
          set("aura_fields_ok", okF)
          set("aura_fields", table.concat(fields, "|"))
        end
        -- GetAuraDuration
        local durObj = nil
        local ok3 = pcall(function()
          durObj = C_UnitAuras.GetAuraDuration("target", firstID)
        end)
        set("call3_ok", ok3)
        set("durObj_type", type(durObj))
      end
    end

    -- HARMFUL|PLAYER（只要我上的）
    local mine = nil
    local ok4 = pcall(function()
      mine = C_UnitAuras.GetUnitAuraInstanceIDs(
          "target", "HARMFUL|PLAYER", 1, 40)
    end)
    set("call4_ok", ok4)
    if type(mine) == "table" then
      local mn = 0
      pcall(function()
        for _ in pairs(mine) do mn = mn + 1 end
      end)
      set("mine_count", mn)
    else
      set("mine_count", "notable")
    end
  end)
  set("_all_ok", okAll)
  if not okAll then
    set("_all_err", (function()
      local okS, sv = pcall(function() return tostring(errAll) end)
      return okS and (sv:match("^[^\n]*") or sv) or "?"
    end)())
  end
  set("_t", time())
  return out
end

-- ═══ 输出通道探测：能否改窗口标题 ═══════════════════════════════════
-- 若能，外部程序可用 Win32 GetWindowText 实时读取战斗状态，零遮挡。
pb_channel_probe = function()
  local out = {}
  local function S(k, v)
    local ok, sv = pcall(function() return tostring(v) end)
    out[k] = ok and sv or "SECRET"
  end
  -- 1) 相关 API 是否存在
  S("SetWindowTitle", type(_G["SetWindowTitle"]))
  S("GetWindowTitle", type(_G["GetWindowTitle"]))
  -- 2) 尝试设置标题
  local ok, err = pcall(function()
    if type(_G["SetWindowTitle"]) == "function" then
      _G["SetWindowTitle"]("PBS combat=0")
      return "called"
    end
    return "noapi"
  end)
  S("trySet", ok and (err or "ok") or ("THROW:" .. tostring(err)))
  -- 3) 读回标题确认
  if type(_G["GetWindowTitle"]) == "function" then
    local okR, t = pcall(_G["GetWindowTitle"])
    S("readback", okR and t or "THROW")
  else
    S("readback", "noapi")
  end
  -- 4) 剪贴板
  S("SetClipboard", type(_G["SetClipboard"]))
  S("GetClipboard", type(_G["GetClipboard"]))
  -- 5) 其他可能的实时输出面
  S("C_Widget", type(_G["C_Widget"]))
  S("C_UIWidgetManager", type(_G["C_UIWidgetManager"]))
  out._t = time()
  return out
end


pb_aura_container_probe = function()
  local out = {}
  local function t(label, fn)
    local ok, v = pcall(fn)
    if not ok then
      local okS, sv = pcall(function() return tostring(v) end)
      out[label] = 'THROW:' .. (okS and (sv:match('^[^\n]*') or sv) or '?')
      return nil
    end
    local okT, tv = pcall(type, v)
    if not okT then out[label] = 'SECRET' return nil end
    local okS, sv = pcall(function() return tostring(v) end)
    out[label] = (okT and tv) .. ':' .. (okS and sv or 'SECRET')
    return v
  end
  t('globalAuraContainer', function() return rawget(_G, 'AuraContainer') end)
  t('C_CurveUtil', function() return type(C_CurveUtil) end)
  t('LuaCurveType', function()
    if type(Enum) ~= 'table' then return nil end
    return type(Enum.LuaCurveType)
  end)
  local fr = t('create', function()
    return CreateFrame('AuraContainer', nil, UIParent,
                       'CustomAuraContainerTemplate')
  end)
  if fr ~= nil and type(fr) == 'table' then
    t('SetUnit_field', function() return type(fr.SetUnit) end)
    t('AddAuraGroup_field', function() return type(fr.AddAuraGroup) end)
    t('AddAuraSlot_field', function() return type(fr.AddAuraSlot) end)
    t('SetUnit_call', function() fr:SetUnit('target') return 'ok' end)
    pcall(function() fr:Hide() end)
  end
  -- 模板名逐个试
  local tpl = {}
  for _, nm in ipairs({'CustomAuraContainerTemplate','AuraContainerTemplate',
                       'CustomAuraButtonTemplate'}) do
    local okC = pcall(CreateFrame, 'Frame', nil, UIParent, nm)
    tpl[#tpl + 1] = nm .. '=' .. (okC and 'ok' or 'FAIL')
  end
  out.templates = table.concat(tpl, ',')
  out._t = time()
  return out
end

pb_api_scan = function()
  local out = {}
  local function T(name)
    local ok, t = pcall(function() return type(_G[name]) end)
    return ok and t or "ERR"
  end
  local function call(name, fn, ...)
    if not fn then out[name] = "MISSING" return end
    local ok, v = pcall(fn, ...)
    if not ok then
      local okE, es = pcall(function() return tostring(v) end)
      -- 只留错误首行，避免刷爆
      local line = okE and (es:match("^[^\n]*") or es) or "<secret>"
      out[name] = "THROW:" .. line
      return
    end
    local okT, t = pcall(type, v)
    if not okT then out[name] = "RET_SECRET" return end
    if t == "nil" then out[name] = "nil" return end
    if t == "table" then
      local n = 0
      for _ in pairs(v) do n = n + 1 end
      local fields = {}
      for _, f in ipairs({"name", "spellId", "duration", "expirationTime",
                          "applications", "auraInstanceID", "icon"}) do
        local okF, fv = pcall(function() return v[f] end)
        if not okF then fields[#fields + 1] = f .. "=THROW"
        elseif fv == nil then fields[#fields + 1] = f .. "=nil"
        else
          local okFT, ft = pcall(type, fv)
          fields[#fields + 1] = f .. "=" .. (okFT and ft or "SECRET")
        end
      end
      out[name] = "table#" .. n .. "{" .. table.concat(fields, ",") .. "}"
      return
    end
    local okS, sv = pcall(function() return tostring(v) end)
    out[name] = t .. ":" .. (okS and sv or "<secret>")
  end

  out._build = tostring(select(4, GetBuildInfo()))
  out._ver = tostring(select(1, GetBuildInfo()))
  out._combat = tostring(UnitAffectingCombat("player"))
  out._tgt = tostring(UnitExists("target"))
  out._tgtName = (function()
    local ok, n = pcall(UnitName, "target")
    if not ok then return "THROW" end
    local okS, sv = pcall(function() return tostring(n) end)
    return okS and sv or "SECRET"
  end)()

  -- ═══ A. 光环读取：所有已知入口 ═══
  call("A1_C_UnitAuras_type", function() return type(C_UnitAuras) end)
  out.C_UnitAuras_fns = (function()
    if type(C_UnitAuras) ~= "table" then return "notable" end
    local t = {}
    for k, v in pairs(C_UnitAuras) do
      local ok, tv = pcall(type, v)
      if ok and tv == "function" then t[#t + 1] = tostring(k) end
    end
    table.sort(t)
    return table.concat(t, ",")
  end)()
  call("A2_GetAuraDataByIndex_HARMFUL",
       function() return C_UnitAuras.GetAuraDataByIndex("target", 1, "HARMFUL") end)
  call("A3_GetAuraDataByIndex_HELPFUL",
       function() return C_UnitAuras.GetAuraDataByIndex("player", 1, "HELPFUL") end)
  call("A4_GetAuraDataByIndex_selfHarm",
       function() return C_UnitAuras.GetAuraDataByIndex("player", 1, "HARMFUL") end)
  call("A5_GetDebuffDataByIndex",
       function() return C_UnitAuras.GetDebuffDataByIndex("target", 1) end)
  call("A6_GetBuffDataByIndex",
       function() return C_UnitAuras.GetBuffDataByIndex("player", 1) end)
  call("A7_GetAuraDataBySpellID_SWP",
       function() return C_UnitAuras.GetAuraDataBySpellID("target", 589) end)
  call("A8_GetPlayerAuraBySpellID_PF",
       function() return C_UnitAuras.GetPlayerAuraBySpellID(1244) end)
  call("A9_GetAuraDataBySlot",
       function() return C_UnitAuras.GetAuraDataBySlot("target", 1) end)
  call("A10_UnitAuraSlots_kind", function()
    if type(UnitAuraSlots) ~= "function" then return "MISSING" end
    return type(UnitAuraSlots("target", "HARMFUL"))
  end)

  -- forEachAura 真跑一遍，把每次回调的字段可读性记下来
  out.A11_forEachAura = (function()
    if type(AuraUtil) ~= "table"
        or type(AuraUtil.ForEachAura) ~= "function" then
      return "MISSING"
    end
    local n, detail = 0, nil
    local ok = pcall(AuraUtil.ForEachAura, "target", "HARMFUL", nil,
      function(aura, data)
        n = n + 1
        if detail == nil then
          local parts = {}
          for _, f in ipairs({"name", "spellId", "duration", "expirationTime"}) do
            local okF, fv = pcall(function() return (data or aura)[f] end)
            if not okF then parts[#parts + 1] = f .. "=THROW"
            elseif fv == nil then parts[#parts + 1] = f .. "=nil"
            else
              local okS, sv = pcall(function() return tostring(fv) end)
              parts[#parts + 1] = f .. "=" .. (okS and sv or "SECRET")
            end
          end
          detail = table.concat(parts, ",")
        end
      end, true)
    return "ok=" .. tostring(ok) .. " n=" .. n .. " first{" .. tostring(detail) .. "}"
  end)()

  -- ═══ B. 单位基础状态（哪些是明文）═══
  call("B1_UnitHealth_target", function() return UnitHealth("target") end)
  call("B2_UnitHealthMax_target", function() return UnitHealthMax("target") end)
  call("B3_UnitPower_player", function() return UnitPower("player") end)
  call("B4_UnitLevel_target", function() return UnitLevel("target") end)
  call("B5_UnitClass_target", function() return UnitClass("target") end)
  call("B6_UnitIsDead_target", function() return UnitIsDead("target") end)
  call("B7_UnitCanAttack", function() return UnitCanAttack("player", "target") end)
  call("B8_UnitThreatSituation", function()
    return UnitThreatSituation("player", "target") end)
  call("B9_UnitGUID_target", function() return UnitGUID("target") end)
  call("B10_UnitGUID_player", function() return UnitGUID("player") end)

  -- ═══ C. 技能/冷却（判断"能不能放"）═══
  call("C1_GetSpellCooldown_8092", function() return GetSpellCooldown(8092) end)
  call("C2_C_Spell_GetSpellCooldown", function()
    return C_Spell.GetSpellCooldown(8092) end)
  call("C3_IsSpellInRange", function() return IsSpellInRange("心灵震爆", "target") end)
  call("C4_C_Spell_IsSpellInRange", function()
    return C_Spell.IsSpellInRange(8092, "target") end)
  call("C5_IsUsableSpell", function() return IsUsableSpell(8092) end)
  call("C6_GetSpellInfo_589", function() return GetSpellInfo(589) end)
  call("C7_C_Spell_GetSpellInfo", function() return C_Spell.GetSpellInfo(589) end)
  call("C8_GetSpellCharges", function() return GetSpellCharges(8092) end)

  -- ═══ D. 事件系统（哪些事件真的会触发）═══
  out.D1_frames = (function()
    local t = {}
    for _, nm in ipairs({"COMBAT_LOG_EVENT_UNFILTERED", "UNIT_AURA",
                         "UNIT_COMBAT", "UNIT_HEALTH",
                         "UNIT_SPELLCAST_SUCCEEDED", "PLAYER_TARGET_CHANGED"}) do
      t[#t + 1] = nm
    end
    return table.concat(t, ",")
  end)()
  out.D2_CLUapi = type(CombatLogGetCurrentEventInfo)
  out.D3_hookable = (function()
    local ok = pcall(function() return CombatLogGetCurrentEventInfo end)
    return tostring(ok)
  end)()

  out._t = time()
  return out
end


-- 前置声明：OnUpdate 里会调它，真正的实现在文件末尾。
-- 不前置的话 OnUpdate 拿到的是全局 nil，pcall 静默吞掉 → diag 永不更新。
-- 末尾实现必须写成纯赋值 pb_diag_collect = function()，
-- 不能写 local function pb_diag_collect()，否则会新建局部变量、前置声明失效。
local pb_diag_collect

host:SetScript("OnUpdate", function(_, dt)
  acc = acc + dt
  if acc < 0.02 then return end
  local tick = acc
  acc = 0
  -- 总保险：OnUpdate 里任何未捕获异常都会冒到全局 error handler
  -- （ForeverHub 的令牌桶一秒钟只允许几个错误，超了就刷
  --  "错误过多，捕获已暂停片刻" 到聊天框）。所以整个 tick 体包一层 pcall，
  -- 出任何问题都只是本拍跳过，绝不污染聊天框。
  local okTick, errTick = pcall(function()
  -- CDMUX 游标推进：独立 pcall，抛错只丢本拍不丢整帧渲染
  pcall(pb_cd_mux_step)
  for _, c in ipairs(CELLS) do
    if not c.cal then
      -- 铁律：secret 值不可参与任何比较（连 `v ~= nil` 都抛错）。
      -- 所以「有没有值」完全靠 pcall 成败判断，绝不写 v ~= nil；
      -- nil / secret 引起的失败由 pcall 接住，回落 "--"。
      local ok, v = pcall(c.fn)
      if not ok or not pcall(c.fs.SetText, c.fs, v) then
        pcall(c.fs.SetText, c.fs, "--")
      end
    end
  end
  KEEP.acc = KEEP.acc + tick
  if KEEP.acc >= 1 then
    KEEP.acc = 0
    pcall(keep_tick, tick)
  end
  if #_pend > 0 then reg_try() end
  P.acc = P.acc + tick
  if P.acc >= 2 then
    P.acc = 0
    pcall(pb_battery)
  end
  -- 自动诊断：登录 6s 后记一次，之后每 60s 刷新（无需任何命令输入）
  _diagAcc = _diagAcc + tick
  if _diagAcc >= (_diagDone and 60 or 6) then
    _diagAcc = 0
    _diagDone = true
    pcall(function()
      PixelBridgeDB = PixelBridgeDB or {}
      PixelBridgeDB.diag = pb_diag_collect()
      pcall(function()
        PixelBridgeDB.auraProbe = pb_aura_probe()
      end)
      pcall(function()
        PixelBridgeDB.auraContainer = pb_aura_container_probe()
      end)
      pcall(function()
        PixelBridgeDB.instanceProbe = pb_instanceid_probe()
  local okSD, errSD = pcall(function()
    PixelBridgeDB.slotDiag = pb_slot_diag()
  end)
  if not okSD then
    local okE2, es2 = pcall(function() return tostring(errSD) end)
    PixelBridgeDB.slotDiag = { _error = okE2 and es2 or "?" }
  end
      end)
      pcall(function()
        PixelBridgeDB.apiScan2 = pb_api_scan2()
      end)
    end)
  end
  end)                                  -- 闭合 tick 的 pcall
  if not okTick then
    PB_TICK_ERR = tostring(errTick)   -- 只记最后一次，供 /pbdiag 查看
  end
end)

SLASH_PIXELBRIDGE1 = "/pixelbridge"
SlashCmdList["PIXELBRIDGE"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "hide" then
    -- 单靠 Hide() 实测无效：OnUpdate 每帧仍在给子 FontString 写 SetText，
    -- 区域刷新会把它们拉回可见。所以移出屏幕 + 全透明，双保险。
    pcall(function()
      host:Hide()
      host:ClearAllPoints()
      host:SetPoint("TOPLEFT", UIParent, "TOPLEFT", -4000, -4000)
      host:SetAlpha(0)
      host:EnableMouse(false)
    end)
    pcall(function()
      if PixelBridgeDebug then PixelBridgeDebug:Hide() end
    end)
    print("|cff00ff00[PixelBridge]|r 已收起。/pixelbridge show 恢复。")
  else
    pcall(function()
      host:ClearAllPoints()
host:SetPoint("RIGHT", UIParent, "RIGHT", -8, 0)
      host:SetAlpha(1)
    end)
    host:Show()
    print("|cff00ff00[PixelBridge]|r 锚点已显示（左上角）。/pixelbridge hide 收起。")
  end
end

-- /pbuff：把当前 buff 的 spellId+名字显示到锚点下方的调试浮窗（聊天框可能被隐藏）
local dbgFrame = CreateFrame("Frame", "PixelBridgeDebug", UIParent)
dbgFrame:SetFrameStrata("TOOLTIP")
dbgFrame:SetPoint("TOPLEFT", host, "BOTTOMLEFT", 0, -8)
dbgFrame:SetSize(420, 110)
local dbgBg = dbgFrame:CreateTexture(nil, "BACKGROUND")
dbgBg:SetAllPoints()
dbgBg:SetColorTexture(1, 0.39, 0, 1)  -- 不透明橙 (255,100,0)：唯一色，外部精确定位
local dbgText = dbgFrame:CreateFontString(nil, "OVERLAY")
dbgText:SetFont(LAB_FONT, 14)  -- buff 名是中文：FRIZQT__ 无中文字形 → 方块
dbgText:SetTextColor(1, 1, 1)
dbgText:SetJustifyH("LEFT")
dbgText:SetJustifyV("TOP")
dbgText:SetAllPoints()
dbgFrame:Hide()
local dbgLeft = 0
dbgFrame:SetScript("OnUpdate", function(_, dt)
  dbgLeft = dbgLeft - dt
  if dbgLeft <= 0 then dbgFrame:Hide() end
end)

SLASH_PBBUFF1 = "/pbuff"
SlashCmdList["PBBUFF"] = function()
  if type(C_UnitAuras) ~= "table"
      or type(C_UnitAuras.GetAuraDataByIndex) ~= "function" then
    dbgText:SetText("[PB] C_UnitAuras unavailable")
    dbgFrame:Show(); dbgLeft = 20
    return
  end
  local parts = {}
  for i = 1, 40 do
    local ok, desc = pcall(function()
      local data = C_UnitAuras.GetAuraDataByIndex("player", i, "HELPFUL")
      if data == nil then return nil end
      local okS, sid = pcall(function() return data.spellId end)
      local okN, name = pcall(function() return data.name end)
      return tostring(sid or "?") .. ":" .. tostring(name or "?")
    end)
    if not ok then
      parts[#parts + 1] = i .. ":<secret>"
      break                        -- 机密态：字段访问抛错，到此为止
    end
    if desc == nil then break end  -- 槽位用尽
    parts[#parts + 1] = desc
  end
  print("[PB] buffs(" .. #parts .. "): " .. (table.concat(parts, ", ") or "-"))
  dbgText:SetText("[PB] buffs: " .. (table.concat(parts, ", ") or "-"))
  dbgFrame:Show()
  dbgLeft = 20
end

-- /pbcast pf|if：由插件直接施法（vanilla 口径 CastSpellByName，若被保护会报错）
SLASH_PBCAST1 = "/pbcast"
SlashCmdList["PBCAST"] = function(msg)
  msg = (msg or ""):lower()
  local sid = msg == "pf" and 1244 or msg == "if" and 588 or nil
  if sid == nil then
    dbgText:SetText("[PB] usage: /pbcast pf|if")
    dbgFrame:Show(); dbgLeft = 10
    return
  end
  if type(GetSpellInfo) ~= "function" then
    dbgText:SetText("[PB] GetSpellInfo unavailable")
    dbgFrame:Show(); dbgLeft = 10
    return
  end
  local okN, name = pcall(GetSpellInfo, sid)
  if not okN or name == nil then
    dbgText:SetText("[PB] spell " .. sid .. " unknown")
    dbgFrame:Show(); dbgLeft = 10
    return
  end
  if type(C_Spell) == "table" and type(C_Spell.GetSpellInfo) == "function" then
    local okI, info = pcall(C_Spell.GetSpellInfo, sid)
    local name = "?"
    if okI and type(info) == "table" then
      local okN, n = pcall(function() return info.name end)
      if okN then name = tostring(n) end
    elseif okI then
      name = tostring(info)
    end
    local okC, err = nil, "CastSpellBookItem unavailable"
    if type(C_SpellBook) == "table"
        and type(C_SpellBook.CastSpellBookItem) == "function" then
      okC = true
    end
    dbgText:SetText("[PB] spell " .. sid .. " name=" .. name
                    .. " | book-cast available=" .. tostring(okC))
    dbgFrame:Show()
    dbgLeft = 30
    print("[PB] spell " .. sid .. " name=" .. name)
    return
  end
  dbgText:SetText("[PB] spell " .. sid .. " name=?")
  dbgFrame:Show()
  dbgLeft = 30
end

-- /pbauto on|off：开关 1244(韧)/588(心灵火) 的游戏原生自动施法
SLASH_PBAUTO1 = "/pbauto"
SlashCmdList["PBAUTO"] = function(msg)
  msg = (msg or ""):lower()
  local enable = (msg ~= "off")
  if type(C_Spell) ~= "table"
      or type(C_Spell.SetSpellAutoCastEnabled) ~= "function" then
    dbgText:SetText("[PB] C_Spell.SetSpellAutoCastEnabled unavailable")
    dbgFrame:Show(); dbgLeft = 20
    return
  end
  local function status(sid)
    local ok, allowed, enabled = pcall(C_Spell.GetSpellAutoCast, sid)
    if not ok then return "err" end
    return tostring(allowed) .. "/" .. tostring(enabled)
  end
  local okA, errA = pcall(C_Spell.SetSpellAutoCastEnabled, 1244, enable)
  local okB, errB = pcall(C_Spell.SetSpellAutoCastEnabled, 588, enable)
  dbgText:SetText("[PB] autocast " .. (enable and "ON" or "OFF")
      .. " | PF allowed/enabled=" .. status(1244)
      .. " | IF=" .. status(588)
      .. " | okA=" .. tostring(okA) .. (okA and "" or (" err=" .. tostring(errA)))
      .. " okB=" .. tostring(okB) .. (okB and "" or (" err=" .. tostring(errB))))
  dbgFrame:Show()
  dbgLeft = 30
end

-- /pbbook：扫法术书找 1244(韧)/588(心灵火) 的槽位（供 CastSpellBookItem 用）
-- 找到的槽位同时写入全局 PB_PF_SLOT / PB_IF_SLOT，供 /script 施法验证
SLASH_PBBOOK1 = "/pbbook"
SlashCmdList["PBBOOK"] = function()
  if type(C_SpellBook) ~= "table"
      or type(C_SpellBook.GetSpellBookItemInfo) ~= "function" then
    dbgText:SetText("[PB] C_SpellBook unavailable")
    dbgFrame:Show(); dbgLeft = 20
    return
  end
  local found = {}
  local misses = 0
  local pfSlot, ifSlot = nil, nil
  for slot = 1, 400 do
    local ok, info = pcall(C_SpellBook.GetSpellBookItemInfo, slot, 0)
    if not ok then misses = misses + 1
    elseif info == nil then misses = misses + 1
    else
      misses = 0
      local okS, sid = pcall(function() return info.spellID end)
      if okS and sid == 1244 then
        pfSlot = slot; found[#found + 1] = "PF@" .. slot
      elseif okS and sid == 588 then
        ifSlot = slot; found[#found + 1] = "IF@" .. slot
      end
      if #found == 2 then break end
    end
    if misses > 30 then break end
  end
  PB_PF_SLOT = pfSlot   -- 全局，供 /script 施法
  PB_IF_SLOT = ifSlot
  dbgText:SetText("[PB] book: " .. (table.concat(found, " ") or "not found")
      .. " (bank=player, globals set)")
  dbgFrame:Show()
  dbgLeft = 30
end

-- /pbdumpbook：全量收集法术书 spellID → PixelBridgeDB.bookDump（供外部读取）
-- 用法：/pbdumpbook 后 /reload 或退出登录，SavedVariables 落盘
SLASH_PBDUMPBOOK1 = "/pbdumpbook"
SlashCmdList["PBDUMPBOOK"] = function()
  if type(C_SpellBook) ~= "table"
      or type(C_SpellBook.GetSpellBookItemInfo) ~= "function" then
    dbgText:SetText("[PB] C_SpellBook unavailable")
    dbgFrame:Show(); dbgLeft = 20
    return
  end
  local ids = {}
  local misses = 0
  for slot = 1, 400 do
    local ok, info = pcall(C_SpellBook.GetSpellBookItemInfo, slot, 0)
    if not ok or info == nil then
      misses = misses + 1
      if misses > 30 then break end
    else
      misses = 0
      local okS, sid = pcall(function() return info.spellID end)
      if okS and type(sid) == "number" then
        ids[#ids + 1] = sid
      end
    end
  end
  if type(PixelBridgeDB) ~= "table" then PixelBridgeDB = {} end
  PixelBridgeDB.bookDump = ids
  dbgText:SetText("[PB] bookDump: " .. tostring(#ids) .. " spells (saved)")
  dbgFrame:Show()
  dbgLeft = 30
end

-- /pbslots：查 1244(韧)/588(心灵火) 在动作条 1-12 的槽位（闭环按键用）
SLASH_PBSLOTS1 = "/pbslots"
SlashCmdList["PBSLOTS"] = function()
  if type(C_ActionBar) ~= "table"
      or type(C_ActionBar.FindSpellActionButtons) ~= "function" then
    dbgText:SetText("[PB] C_ActionBar.FindSpellActionButtons unavailable")
    dbgFrame:Show(); dbgLeft = 20
    return
  end
  local function find(sid)
    local ok, btns = pcall(C_ActionBar.FindSpellActionButtons, sid)
    if not ok or type(btns) ~= "table" or #btns == 0 then return "?" end
    return tostring(btns[1])
  end
  local function sname(sid)
    if type(GetSpellInfo) ~= "function" then return "?" end
    local ok, n = pcall(GetSpellInfo, sid)
    if ok and n ~= nil then return n end
    return "?"
  end
  local line = "PF@" .. find(1244) .. "=" .. sname(1244)
              .. " IF@" .. find(588) .. "=" .. sname(588)
  print("[PB] slots: " .. line)
  dbgText:SetText("[PB] " .. line)
  dbgFrame:Show()
  dbgLeft = 30
end

-- /pbprobe：打印探针状态（战斗机密态读取矩阵 + 事件状态机）
SLASH_PBPROBE1 = "/pbprobe"
SlashCmdList["PBPROBE"] = function()
  print("[PB|probe] mode=" .. tostring(P.mode)
      .. " spccd=" .. tostring(P.spccd) .. " usable=" .. tostring(P.usable)
      .. " rng17=" .. tostring(P.rng17) .. " cdui=" .. tostring(P.cdui)
      .. " autoc=" .. tostring(P.autoc) .. " bookok=" .. tostring(P.bookok)
      .. " tgtdot=" .. tostring(P.tgtdot))
  print("[PB|probe] logsid=" .. tostring(P.logsid) .. " logn=" .. tostring(P.logn)
      .. " aurapay=" .. tostring(P.aurapay and PixelBridgeDB.probe.aurapayShape or "none")
      .. " ifst=" .. tostring(P.ifst) .. " wsst=" .. tostring(P.wsst)
      .. " cd17=" .. tostring(pb_cd17_str())
      .. " glow=" .. tostring(P.glow or 0)
      .. " pend_reg=" .. tostring(#_pend))
  local ac = PixelBridgeDB.probe.autocastAllowed or {}
  print("[PB|probe] autocast(" .. #ac .. "): " .. (table.concat(ac, ", ") or "-"))
  local sf = PixelBridgeDB.probe.surfaces or {}
  print("[PB|probe] surfaces: cdv=" .. tostring(#(sf.c_cooldownviewer or {}))
      .. " secrets=" .. tostring(#(sf.c_secrets or {}))
      .. " dm=" .. tostring(#(sf.c_damagemeter or {})))
end

-- /pbdiag：把攻击层关键量的**取数通路探测结果**落盘 PixelBridgeDB.diag
-- 用途：PWR/TGTHP 这类"格子恒 --"的根因定位 —— 屏幕只能看到 "--"，
-- 看不到是 API 缺失、调用抛错、还是返回 nil。落盘后从 SavedVariables 读。
pb_diag_collect = function()
  local d = {}
  local function rec(name, fn)
    local ok, v = pcall(fn)
    if not ok then
      -- 错误对象本身也可能含机密值（traceback 里带 secret 参数），
      -- 所以拼接前先 pcall 一次 tostring。
      local okE, es = pcall(function() return tostring(v) end)
      d[name] = okE and ("THROW:" .. es) or "THROW:<secret>"
      return
    end
    local okT, t = pcall(type, v)
    if not okT then d[name] = "SECRET" return end
    if t == "nil" then d[name] = "nil" return end
    local okS, s = pcall(function() return tostring(v) end)
    -- 机密值 tostring 会抛错（或返回被掩码的字符串），两种情况都标 SECRET，
    -- 绝不把可能机密的内容拼进诊断表。
    d[name] = okS and (t .. ":" .. s) or ("SECRET:" .. t)
  end
  -- ═══ 技能时序通道：本客户端唯一可读的"技能状态" ═══
  -- 第一波扫描已证 C_Spell.GetSpellCooldown 返回 duration=number（非 secret）。
  -- 这里把每个关键法术的完整冷却表打出来，判断能否用于 GCD 检测。
  do
    local ids = { 589, 594, 970, 992,      -- 暗言术：痛 各阶
                  2944, 19276, 19277,       -- 噬灵瘟疫 各阶
                  15286, 15290,             -- 吸血鬼拥抱
                  8092, 8102, 8103,         -- 心灵震爆 各阶
                  15407, 15408 }            -- 精神鞭笞 各阶
    for _, sid in ipairs(ids) do
      local key = "CD_" .. sid
      local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
      if not ok then
        d[key] = "THROW"
      elseif type(info) ~= "table" then
        d[key] = "notable:" .. type(info)
      else
        local parts = {}
        for k, v in pairs(info) do
          local okT, tv = pcall(type, v)
          if not okT then
            parts[#parts + 1] = tostring(k) .. "=SECRET"
          elseif tv == "nil" then
            parts[#parts + 1] = tostring(k) .. "=nil"
          else
            local okS, sv = pcall(function() return tostring(v) end)
            parts[#parts + 1] = tostring(k) .. "=" ..
                                (okS and (tv .. ":" .. sv) or "SECRET")
          end
        end
        table.sort(parts)
        d[key] = table.concat(parts, ",")
      end
    end
  end
  -- GCD 专用：查一个瞬发法术，看能否反映全局冷却
  rec("gcd_via_cd_589", function()
    local info = C_Spell.GetSpellCooldown(589)
    if type(info) ~= "table" then return "notable" end
    local okS, st = pcall(function() return info.startTime end)
    local okD, du = pcall(function() return info.duration end)
    if not okS or not okD then return "fieldthrow" end
    return tostring(st) .. "/" .. tostring(du)
  end)
  -- 施法状态：C_Spell 里有没有当前施法查询
  rec("C_Spell_fns", function()
    if type(C_Spell) ~= "table" then return "notable" end
    local t = {}
    for k, v in pairs(C_Spell) do
      local ok, tv = pcall(type, v)
      if ok and tv == "function" then t[#t + 1] = tostring(k) end
    end
    table.sort(t)
    return table.concat(t, ",")
  end)

  -- 法术 ID 反查名字（确认 589/2944/15286/8092/15407 对不对）
  for _, sid in ipairs({589, 594, 970, 992, 2944, 19276, 15286, 8092,
                        8102, 15407, 15408, 34914}) do
    local key = "SPELLNAME_" .. sid
    local ok, n = pcall(function()
      local info = C_Spell.GetSpellInfo(sid)
      if type(info) ~= "table" then return nil end
      return info.name
    end)
    if ok and n ~= nil then
      local okS, sv = pcall(function() return tostring(n) end)
      d[key] = okS and sv or "SECRET"
    else
      d[key] = ok and "nil" or "THROW"
    end
  end
  -- 冷却 API 在战斗 vs 脱战的差异（决定性判据）
  rec("CDcombat_589", function()
    local info = C_Spell.GetSpellCooldown(589)
    if type(info) ~= "table" then return "notable" end
    local okS, st = pcall(function() return info.startTime end)
    local okD, du = pcall(function() return info.duration end)
    if not okS then return "startTHROW" end
    if not okD then return "durTHROW" end
    return tostring(st) .. "/" .. tostring(du)
  end)
  rec("CDcombat_8092", function()
    local info = C_Spell.GetSpellCooldown(8092)
    if type(info) ~= "table" then return "notable" end
    local okS, st = pcall(function() return info.startTime end)
    if not okS then return "startTHROW" end
    return tostring(st)
  end)
  rec("CDcombat_15286", function()
    local info = C_Spell.GetSpellCooldown(15286)
    if type(info) ~= "table" then return "notable" end
    local okD, du = pcall(function() return info.duration end)
    if not okD then return "durTHROW" end
    return tostring(du)
  end)
  rec("UnitPower1", function() return UnitPower("player") end)
  rec("UnitPower2", function() return UnitPower("player", 0) end)
  rec("UnitPowerMax1", function() return UnitPowerMax("player") end)
  rec("UnitPowerType", function() return UnitPowerType("player") end)
  rec("C_UnitPower", function() return type(C_UnitPower) end)
  rec("SPELL_POWER_MANA", function() return SPELL_POWER_MANA end)
  rec("UnitHealthPlayer", function() return UnitHealth("player") end)
  rec("UnitHealthTarget", function() return UnitHealth("target") end)
  rec("UnitHealthMaxTarget", function() return UnitHealthMax("target") end)
  rec("UnitExistsTarget", function() return UnitExists("target") end)
  rec("UnitCanAttack", function() return UnitCanAttack("player", "target") end)
  rec("UnitIsDeadTarget", function() return UnitIsDead("target") end)
  rec("CheckInteract3", function()
    return CheckInteractDistance("target", 3) and "T" or "F" end)
  rec("CheckInteract1", function()
    return CheckInteractDistance("target", 1) and "T" or "F" end)
  rec("pb_power", function() return pb_power("player") end)
  rec("pb_power_max", function() return pb_power_max("player") end)
  rec("fmt_TargetHP", function()
    return string.format("%s", UnitHealth("target")) end)
  rec("fmt_Power", function()
    return string.format("%s", UnitPower("player")) end)
  -- 网格自证遥测（2026-11-19）：非视觉取证——reload 后读 SV 即知网格是否
  -- 在跑、在哪个锚点、透明度多少、格数/格名单。不依赖任何人看屏幕。
  -- 判据：cells_n=12 且 host_visible=T 且 host_alpha>0 才算新网格在跑。
  rec("host_visible", function()
    return (host and host:IsVisible()) and "T" or "F" end)
  rec("host_alpha", function()
    return host and host:GetAlpha() end)
  rec("host_point", function()
    local rf, rp, _, xo, yo = host:GetPoint(1)
    return tostring(rf) .. "|" .. tostring(rp) .. "|"
      .. tostring(math.floor(xo or 0)) .. "|" .. tostring(math.floor(yo or 0)) end)
  rec("cells_n", function() return #CELLS end)
  rec("cell_ids", function()
    local t = {}
    for i = 1, #CELLS do t[i] = CELLS[i].id end
    return table.concat(t, ",") end)
  d._t = time()
  return d
end

-- 自动落盘：登录后 6s 与之后每 60s 各记一次（无需输入任何命令）
-- （_diagAcc / _diagDone 已在 OnUpdate 之前声明，这里不能重复 local）

-- ═══ 全局错误兜底（2026-11-11）═══════════════════════════════════════
-- 症状：战斗里聊天框连刷 ForeverHub「错误过多，捕获已暂停片刻」。
-- 根因：BeforeHub 的 Grab() 有令牌桶限流（每秒只放 RATE 个），本插件
--   OnUpdate 每拍（50Hz）抛任何异常都会瞬间打爆令牌桶。
-- 治本：上面已经把两处总入口都包了 pcall；这里再加一道兜底 ——
--   本插件不接管 seterrorhandler（那会破坏 ForeverHub 的捕获），
--   而是把自身产生的 traceback 级错误导向一条静默记录，不进聊天框。
-- 判据：只有**本插件的文件路径**出现在错误里才吞，别人的错误照旧上报，
--   不干扰 ForeverHub 对其它插件的捕获。
local _origErrorHandler = geterrorhandler()
local function pb_isOurError(msg)
  local ok, s = pcall(function() return tostring(msg) end)
  if not ok or s == nil then return false end
  return string.find(s, "PixelBridge", 1, true) ~= nil
end
local function pb_errorFilter(msg)
  if pb_isOurError(msg) then
    PB_LAST_ERR = tostring(msg)     -- 只留最后一条，供 /pbdiag 查看
    return                          -- 直接吞掉，不进聊天框、不消耗令牌
  end
  if _origErrorHandler then _origErrorHandler(msg) end
end
local okSet, errSet = pcall(seterrorhandler, pb_errorFilter)
if not okSet then PB_SETHANDLER_ERR = tostring(errSet) end

SLASH_PBDEEP1 = "/pbdeep"
SlashCmdList["PBDEEP"] = function()
  PixelBridgeDB = PixelBridgeDB or {}
  PixelBridgeDB.apiScan2 = pb_api_scan2()
  print("[PB|api2] 完成，已写入")
end

SLASH_PBAPI1 = "/pbapi"
SlashCmdList["PBAPI"] = function()
  PixelBridgeDB = PixelBridgeDB or {}
  PixelBridgeDB.apiScan = pb_api_scan()
  print("[PB|api] 扫描完成，已写入 SavedVariables")
end

SLASH_PBAURA1 = "/pbaura"
SlashCmdList["PBAURA"] = function()
  PixelBridgeDB = PixelBridgeDB or {}
  PixelBridgeDB.auraProbe = pb_aura_probe()
  print("[PB|aura] 探针结果已写入 SavedVariables（/reload 后落盘）")
end

-- /pbdots：DoT 在位真值探针（AuraSlot）。战斗中也能读：只问"图标画没画"，
-- 不碰 aura 数据。位码 bit0=痛 bit1=瘟疫 bit2=拥抱。
SLASH_PBDOTS1 = "/pbdots"
SlashCmdList["PBDOTS"] = function()
  pcall(pb_slotsInit)
  local mask = pb_dot_mask_from_slots()
  local detail = {}
  for _, k in ipairs({ "痛", "噬灵瘟疫", "吸血鬼拥抱" }) do
    detail[#detail + 1] = k .. "=" .. tostring(pb_dot_slot_shown(k))
  end
  local tgt = "--"
  pcall(function() tgt = tostring(UnitExists("target")) end)
  local cmb = "--"
  pcall(function() cmb = tostring(UnitAffectingCombat("player")) end)
  print("[PB|dots] mask=" .. tostring(mask) .. "  " ..
        table.concat(detail, " ") ..
        "  | target=" .. tgt .. " combat=" .. cmb ..
        " | step=" .. tostring(PB_SLOTS_STEP))
  dbgText:SetText("[PB] dots mask=" .. tostring(mask) .. " " ..
                  table.concat(detail, " ") .. " step=" ..
                  tostring(PB_SLOTS_STEP))
  dbgFrame:Show()
  dbgLeft = 30
end

SLASH_PBDIAG1 = "/pbdiag"
SlashCmdList["PBDIAG"] = function()
  PixelBridgeDB = PixelBridgeDB or {}
  -- 每次显式调用都重跑全部探针，保证拿到当下战斗态数据
  pcall(function() PixelBridgeDB.instanceProbe = pb_instanceid_probe() end)
  local okS1, errS1 = pcall(function()
    pcall(function()
    PixelBridgeDB.channelProbe = pb_channel_probe()
  end)
  PixelBridgeDB.containerSurface = pb_container_surface()
  end)
  if not okS1 then
    local okE, es = pcall(function() return tostring(errS1) end)
    PixelBridgeDB.containerSurface = { _error = okE and es or '?' }
  end
  pcall(function() PixelBridgeDB.auraContainer = pb_aura_container_probe() end)
  pcall(function() PixelBridgeDB.auraProbe = pb_aura_probe() end)
  local d = pb_diag_collect()
  d.SLOT_READERR = PB_SLOT_READERR or "none"
  local okTOT, tot = pcall(pb_tot_probe)
  if okTOT and type(tot) == "table" then
    for k, v in pairs(tot) do d["TOT_" .. k] = v end
  end
  local okCD, cd = pcall(pb_coord_probe)
  if okCD and type(cd) == "table" then
    for k, v in pairs(cd) do d["CD_" .. k] = v end
  end
  local okTF, tfDump = pcall(pb_tf_debuff_probe)
  if okTF and type(tfDump) == "table" then
    for k, v in pairs(tfDump) do d["TF_" .. k] = v end
  else
    d.TF_error = "probe failed"
  end
  PixelBridgeDB.diag = d
  print("[PB|diag] 已写入 SavedVariables（/reload 或退出后落盘）")
  -- 关键：值可能是 secret 字符串，`k .. "=" .. tostring(v)` 会抛
  -- "attempt to compare a secret string value"（ForeverHub 日志实证）。
  -- 所以每个值单独 pcall 取字符串，取不到就写 <secret>。
  local lines = {}
  for k, v in pairs(d) do
    if k ~= "_t" then
      local okS, sv = pcall(function() return tostring(v) end)
      lines[#lines + 1] = k .. "=" .. (okS and sv or "<secret>")
    end
  end
  table.sort(lines)
  pcall(function()
    dbgText:SetText("[PB|diag] " .. table.concat(lines, "  "))
    dbgFrame:SetSize(760, 200)
    dbgFrame:Show()
    dbgLeft = 60
  end)
end

-- ═══ 独立事件监听帧（诊断专用）═════════════════════════════════════════
-- 目的：确认 COMBAT_LOG_EVENT_UNFILTERED 到底会不会触发。
-- 主帧的 logn 恒 0，必须先排除"事件本身不触发"还是"我们没收到"。
-- 这个帧用最朴素的方式注册，收到什么就记什么，结果落盘。
local diagEvents = { clu = 0, regen = 0, target = 0, aura = 0,
                     names = {}, cluSamples = {} }
local diagFrame = CreateFrame("Frame")
local diagWanted = {
  "COMBAT_LOG_EVENT_UNFILTERED", "PLAYER_REGEN_DISABLED",
  "PLAYER_REGEN_ENABLED", "PLAYER_TARGET_CHANGED", "UNIT_AURA",
  "UNIT_COMBAT", "UNIT_HEALTH", "UNIT_SPELLCAST_SUCCEEDED",
}
local diagRegOK = {}
for _, ev in ipairs(diagWanted) do
  local ok = pcall(diagFrame.RegisterEvent, diagFrame, ev)
  diagRegOK[ev] = ok and "ok" or "FAIL"
end
diagFrame:SetScript("OnEvent", function(_, ev, ...)
  if ev == "COMBAT_LOG_EVENT_UNFILTERED" then
    diagEvents.clu = diagEvents.clu + 1
    if #diagEvents.cluSamples < 5 then
      local ok, info = pcall(CombatLogGetCurrentEventInfo)
      if ok then
        local okT, t = pcall(type, info)
        local parts = {}
        for i = 1, 13 do
          local okI, v = pcall(select, i, CombatLogGetCurrentEventInfo())
          if not okI then
            parts[#parts + 1] = i .. "=THROW"
          else
            local okS, sv = pcall(function() return tostring(v) end)
            parts[#parts + 1] = i .. "=" .. (okS and sv or "SECRET")
          end
        end
        diagEvents.cluSamples[#diagEvents.cluSamples + 1] =
            table.concat(parts, "|")
      else
        diagEvents.cluSamples[#diagEvents.cluSamples + 1] = "CALL_THROW"
      end
    end
  elseif ev == "PLAYER_REGEN_DISABLED" or ev == "PLAYER_REGEN_ENABLED" then
    diagEvents.regen = diagEvents.regen + 1
  elseif ev == "PLAYER_TARGET_CHANGED" then
    diagEvents.target = diagEvents.target + 1
  elseif ev == "UNIT_AURA" then
    diagEvents.aura = diagEvents.aura + 1
  end
end)

-- 把诊断结果并进 /pbaura 的输出
local _oldAuraCmd = SlashCmdList["PBAURA"]
SlashCmdList["PBAURA"] = function()
  PixelBridgeDB = PixelBridgeDB or {}
  local d = pb_aura_probe() or {}
  d.diag_clu = tostring(diagEvents.clu)
  d.diag_regen = tostring(diagEvents.regen)
  d.diag_target = tostring(diagEvents.target)
  d.diag_aura = tostring(diagEvents.aura)
  d.diag_reg = (function()
    local t = {}
    for k, v in pairs(diagRegOK) do t[#t + 1] = k .. "=" .. v end
    table.sort(t)
    return table.concat(t, ",")
  end)()
  d.diag_cluSamples = table.concat(diagEvents.cluSamples, " || ")
  PixelBridgeDB.auraProbe = d
  print("[PB|aura] 已写入（含独立帧诊断）")
end



