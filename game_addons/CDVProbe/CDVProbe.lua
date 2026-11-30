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

local WATCH = { [589] = 'pain', [2944] = 'plague', [15286] = 'embrace' }

local function toNum(v)
  -- 铁律一：secret 值不可比较/算术，全部 pcall 包住
  local ok, n = pcall(function() return tonumber(v) end)
  if ok and type(n) == 'number' then return n end
  return nil
end

-- 从 info 表里取 spellID / 剩余秒（字段名按文档多候选尝试）
local function pick(info)
  local sid = toNum(info.spellID) or toNum(info.spellId)
              or toNum(info.overrideSpellID)
  local rem = toNum(info.remaining) or toNum(info.cooldownRemaining)
              or toNum(info.duration)
  local active = info.isActive
  local okA, act = pcall(function() return active == true end)
  return sid, rem, (okA and act)
end

local lastRaw = ''     -- 诊断：上次扫描的原始行（/cdv 打印）

local function scan()
  if type(C_CooldownViewer) ~= 'table' then
    _G.CDVSTATE = 'noapi'
    return
  end
  local parts, seen = {}, {}
  local diag = {}
  for cat = 0, 8 do
    local okC, ids = pcall(C_CooldownViewer.GetCooldownViewerCategorySet, cat)
    if okC and type(ids) == 'table' then
      for _, cid in ipairs(ids) do
        local okI, info = pcall(
          C_CooldownViewer.GetCooldownViewerCooldownInfo, cid)
        if okI and type(info) == 'table' then
          local sid, rem, act = pick(info)
          if sid then
            seen[#seen + 1] = sid
            if diag[#diag] < 12 then
              diag[#diag + 1] = string.format('cat%d cid%s sid%s rem%s %s',
                cat, tostring(cid), tostring(sid),
                rem and string.format('%.1f', rem) or 'nil',
                act and 'A' or '-')
            end
            if WATCH[sid] then
              parts[#parts + 1] = sid .. '='
                .. string.format('%.1f', rem or 0)
                .. (act and '!' or '')
            end
          end
        end
      end
    end
  end
  lastRaw = table.concat(diag, ' | ')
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
  -- 详细列出被追踪的法术（前 12 条）
  if lastRaw ~= '' then
    print('[CDVProbe] 明细: ' .. lastRaw)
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
