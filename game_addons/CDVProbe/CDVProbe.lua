-- CDVProbe v1 — 冷却管理器真值导出（2026-12-01 新建，不碰现存插件）
--
-- 目的：从 C_CooldownViewer 拿「被跟踪法术的剩余时间」——游戏官方真值，
--       绕开 PBRotate 回执账（FAILED 误清 / 归因改写导致 dotsecs 抖动）。
--
-- 关键事实（来源：PBAPI 实测 + apibase/CooldownViewerDocumentation.lua）：
--   · C_CooldownViewer 本 build 可用（IsCooldownViewerAvailable=true）
--   · GetCooldownViewerCooldownInfo 入参是 **cooldownID**，不是 spellID
--     → 必须先 GetCooldownViewerCategorySet(cat) 拿 ID 列表
--   · 该 API 标 SecretArguments="AllowedWhenUntainted"，被 taint 会拒参 → 全程 pcall
--
-- 输出：_G.CDVSTATE
--   找到目标 DoT：  "ok|589=18.3,2944=12.1,15286=25.0"
--   没找到：        "none|n=<被跟踪总数>|sid1;sid2;..."（诊断）
--   API 不可用：    "noapi"
--   出错：          "err|<消息>"

-- ★2026-12-01 修正：痛的 rank 族（用户实指认图标）。
-- 冷却管理器跟踪的是具体 rank id（本服 48 级 = 10892），不是 base 589。
-- 实测对照：内存扫描曾见 caster=10892 dur=24000 剩=20.5s（目标 debuff），
-- 与此互证。So WATCH 全部 rank 全收。
local WATCH = {
  -- 暗言术：痛 rank 族
  [589] = 'pain', [594] = 'pain', [970] = 'pain', [992] = 'pain',
  [2767] = 'pain', [10892] = 'pain', [10893] = 'pain', [10894] = 'pain',
  [48125] = 'pain', [48126] = 'pain',
  -- 噬灵瘟疫 rank 族
  [2944] = 'plague', [19276] = 'plague', [19277] = 'plague',
  [19278] = 'plague', [25467] = 'plague', [48300] = 'plague', [48301] = 'plague',
  -- 吸血鬼的拥抱 rank 族
  [15286] = 'embrace', [15290] = 'embrace',
}

local function toNum(v)
  -- 铁律一：secret 值不可比较/算术，全部 pcall 包住
  local ok, n = pcall(function() return tonumber(v) end)
  if ok and type(n) == 'number' then return n end
  return nil
end

-- 从 info 表里取字段（按 2026-12-01 实测真实字段名）
-- 实测字段：buffSlot category charges cooldownID flags hasAura isInvisible
--           isKnown linkedSpellIDs overrideSpellID selfAura spellID
-- ★注意：无 remaining/duration 字段（冷却剩余在别的 API 或 linkedSpellIDs 里）
local function pick(info)
  local sid = toNum(info.spellID) or toNum(info.overrideSpellID)
  -- hasAura 是布尔（光环在不在）——这是「在不在」的直接答案
  local hasAura = nil
  local okH, h = pcall(function() return info.hasAura == true end)
  if okH then hasAura = h end
  -- selfAura / isInvisible 辅助判断
  local okS, self_ = pcall(function() return info.selfAura == true end)
  local okI, inv = pcall(function() return info.isInvisible == true end)
  return sid, hasAura, (okS and self_), (okI and inv)
end

local lastRaw = ''     -- 诊断：上次扫描的原始行（/cdv 打印）
local lastSeen = {}    -- 诊断：上次扫描到的全部 spellID
local lastBulk = ''    -- 诊断：GetUnitAuras 批量读结果

-- ★2026-12-01 官方路线（Gethe/wow-ui-source CooldownViewerItemData.lua）：
--   暴雪自己读目标 debuff 用 C_UnitAuras.GetUnitAuras(unit, filter)（批量），
--   不是 GetAuraDataByIndex（逐条）。本服封锁的可能只是逐条路径。
--   filter：敌对→"HARMFUL|PLAYER"，友方→"HELPFUL|PLAYER|INCLUDE_NAME_PLATE_ONLY"
local function bulkReadTarget()
  if type(C_UnitAuras) ~= 'table'
      or type(C_UnitAuras.GetUnitAuras) ~= 'function' then
    return 'noapi'
  end
  if not UnitExists or not UnitExists('target') then
    return 'notgt'
  end
  local filt = 'HARMFUL|PLAYER'
  local ok, auras = pcall(C_UnitAuras.GetUnitAuras, 'target', filt)
  if not ok then
    -- ★2026-12-04：60→200，与 BuffProbe 同口径。完整错误串才能看到
    -- "when secret while tainted by 'X'" 的尾部限定词（taint 源是谁）。
    return 'ERR:' .. tostring(auras):sub(1, 200)
  end
  if type(auras) ~= 'table' then
    return 'notable:' .. tostring(auras)
  end
  -- 表可能是 {auraData,...} 或 {auraDatas={...}}，两种都试
  local list = auras
  if type(auras.auraDatas) == 'table' then list = auras.auraDatas end
  local out = {}
  for _, d in ipairs(list) do
    if type(d) == 'table' then
      local sid = toNum(d.spellId) or toNum(d.spellID)
      local nm = '-'
      pcall(function()
        if type(d.name) == 'string' then nm = d.name end
      end)
      local exp = toNum(d.expirationTime)
      out[#out + 1] = tostring(sid) .. ':' .. nm
        .. (exp and ('@' .. string.format('%.0f', exp - GetTime())) or '')
    end
  end
  if #out == 0 then return 'empty' end
  return table.concat(out, ',')
end
local lastInfoDump = '' -- 诊断：info 表的真实字段

-- ★诊断：把 info 表的所有字段列出来（探查真实字段名）
local function dumpInfo(info)
  local ks = {}
  pcall(function()
    for k, v in pairs(info) do
      local ok, s = pcall(tostring, v)
      ks[#ks + 1] = tostring(k) .. '=' .. (ok and s:sub(1, 20) or 'SECRET')
    end
  end)
  table.sort(ks)
  return table.concat(ks, ' ')
end

local function scan()
  if type(C_CooldownViewer) ~= 'table' then
    _G.CDVSTATE = 'noapi'
    return
  end
  local parts, seen = {}, {}
  local diag, dumps = {}, {}
  for cat = 0, 8 do
    local okC, ids = pcall(C_CooldownViewer.GetCooldownViewerCategorySet, cat)
    if okC and type(ids) == 'table' then
      for _, cid in ipairs(ids) do
        local okI, info = pcall(
          C_CooldownViewer.GetCooldownViewerCooldownInfo, cid)
        if okI and type(info) == 'table' then
          local sid, hasAura, selfA, inv = pick(info)
          if sid then
            seen[#seen + 1] = sid
            -- ★修 bug：原为 diag[#diag] < 12，diag[0]=nil 比较即抛错
            if #diag < 60 then
              diag[#diag + 1] = string.format(
                'cat%d sid%s aura=%s self=%s',
                cat, tostring(sid), tostring(hasAura), tostring(selfA))
            end
            if #dumps < 2 then
              dumps[#dumps + 1] = 'sid' .. tostring(sid) .. ': '
                .. dumpInfo(info)
            end
            -- 记录所有 DoT 三族（rank id 全收，hasAura=在不在）
            if WATCH[sid] then
              parts[#parts + 1] = WATCH[sid] .. '(' .. sid .. ')='
                .. (hasAura and '1' or '0')
                .. (selfA and 'S' or '')
                .. (inv and 'I' or '')
            end
          end
        end
      end
    end
  end
  lastRaw = table.concat(diag, ' | ')
  lastSeen = seen
  lastInfoDump = table.concat(dumps, '\n  ')
  -- ★官方批量路线同时测
  lastBulk = bulkReadTarget()
  -- ★2026-12-04：批量读结果外显（以前只存局部变量 lastBulk，外部读不到；
  -- 战斗中它报什么错是判定「光环通道是否封死」的直接证据）。
  _G.CDVBULK = lastBulk
  if #parts > 0 then
    _G.CDVSTATE = 'ok|' .. table.concat(parts, ',')
  else
    _G.CDVSTATE = 'none|n=' .. #seen .. '|'
      .. table.concat(seen, ';', 1, math.min(#seen, 30))
  end
end

local f = CreateFrame('Frame')
local acc = 0
-- 1.0s 降频（原定 0.5s）：每次扫 9 个分类 × 每类几十个 cooldownID，
-- 每个 ID 都是一次 GetCooldownViewerCooldownInfo API 调用；战斗中 API
-- 调用过多有 taint/性能风险。DoT 判定不需要 0.5s 精度。
f:SetScript('OnUpdate', function(_, dt)
  acc = acc + dt
  if acc < 1.0 then return end
  acc = 0
  local ok, err = pcall(scan)
  if not ok then _G.CDVSTATE = 'err|' .. tostring(err):sub(1, 80) end
end)

SLASH_CDVPROBE1 = '/cdv'
SlashCmdList['CDVPROBE'] = function()
  _G.CDVSTATE = nil
  local ok, err = pcall(scan)
  print('[CDVProbe] CDVSTATE = ' .. tostring(_G.CDVSTATE))
  if not ok then print('  错误: ' .. tostring(err)) end
  print('[CDVProbe] 可用 = ' ..
    tostring(type(C_CooldownViewer) == 'table'))
  -- 详细列出被追踪的法术（全部打印）
  if lastRaw ~= '' then
    print('[CDVProbe] 明细(全部): ' .. lastRaw)
  end
  -- ★直接搜 589（痛）在不在列表里
  local has589 = false
  for _, s in ipairs(lastSeen or {}) do
    if s == 589 then has589 = true end
  end
  print('[CDVProbe] 589(痛) 在跟踪列表里 = ' .. tostring(has589))
  -- ★批量路线结果（决定性测试）
  print('[CDVProbe] GetUnitAuras(target) = ' .. tostring(lastBulk))
  -- ★info 表真实字段（探查字段名用）
  if lastInfoDump ~= '' then
    print('[CDVProbe] info 字段样例:')
    print('  ' .. lastInfoDump)
  end
  -- 列出每个分类的 ID 数量
  if type(C_CooldownViewer) == 'table' then
    for cat = 0, 8 do
      local okC, ids = pcall(C_CooldownViewer.GetCooldownViewerCategorySet, cat)
      if okC and type(ids) == 'table' and #ids > 0 then
        print('  cat=' .. cat .. ' → ' .. #ids .. ' 个 cooldownID')
      end
    end
  end
end
