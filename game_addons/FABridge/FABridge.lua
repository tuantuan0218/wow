-- FABridge fa-bridge-4 — ForeverAuras → 外部产线状态桥（2026-12-14）
--
-- 架构（用户定案「两个打通」）：ForeverAuras 当眼睛（游戏内 aura 状态），
-- PBRotate 当脑子，dot_autopress 当手。本桥只做「眼睛 → 通道」：
--   按配置硬映射技能家族 → 读 trigger state → 写全局
--   → _G.FADOTSECS / _G.FAMBCD / _G.FALINK / _G.FASTAT / _G.FABEAT
--   外部 tools/pbread.py 全表走查直接读，无需注册。
--
-- fa-bridge-2 诊断实证（2026-12-14，47 aura 实测）：
--   * 暗牧包 痛/瘟疫/拥抱 = trigger.type=="secretAura"（私服机密光环系统），
--     state 只有 show/changed/progressType/value/total/name/icon/unit，
--     无 spellId/expirationTime/duration；计时明文在 native 层（Lua 拿不到）。
--   * 心爆 = 标准 spell trigger（Cooldown Progress (Spell)），
--     state 有 expirationTime/duration 可读。
--   ⇒ 定位法从「state.spellId 匹配」改为「WeakAuras.GetData 配置硬映射」。
--
-- fa-bridge-4 修复（2026-12-14）：①st.show 裸比较 == true 遇战斗中机密值会
--   抛错 → 外层 pcall 吞整拍 → 导出冻结失明；改为 pcall 读值 + isSecret 先验。
--   ②secretN 计数器从未自增（FASTAT sec= 恒 0）；已在机密路径补上。
--   ③seg() 的 SS 判据 `sflag and not shown` 是死代码（两者同时置位），
--   机密被冒充成 TT；改为 SS 优先于 TT。
-- 段格式：数字=剩余秒(00-99)；TT=在位但无计时(secretAura)；00=不在位；SS=机密。
--
-- 铁律：
--   1) 纯读+导出：绝不施法/绝不改宏/绝不写 SavedVariables。
--   2) 所有读值走 isSecret 防护（PBRotate 同款配方）。
--   3) 不碰 Private.regions；只调公开 API + trigger state 只读表。
--   4) 配置每 5s 重扫（包导入/删除自适应）；state 每拍（0.5s）读。

local TICK = 0.5
local REFRESH = 5.0
local TRIGGER_MAX = 8   -- 单 aura trigger 数上限（暗牧包实测富余）

_G.FAVER = "fa-bridge-4"
_G.FALINK = "boot"
_G.FADOTSECS = "--"
_G.FAMBCD = "--"
_G.FASTAT = "-"
_G.FASTAT2 = "-"
_G.FADIAG = "-"
_G.FABEAT = 0

-- ═ 技能家族（对齐 PBRotate DOTS/MB 表，2026-12-14 同源）═════════════
-- secretAura: auraRankSpellIDs / auraspellids；spell: spellName(数字)
local FAMILY = {
  [589]=1, [594]=1, [970]=1, [992]=1, [10953]=1, [10954]=1, [10955]=1,
  [10956]=1, [10957]=1, [48125]=1, [48126]=1, [48127]=1,   -- 痛 P
  [2944]=2, [19276]=2, [19277]=2, [19278]=2, [19279]=2, [19280]=2,  -- 瘟疫 L
  [15286]=3, [15290]=3, [15291]=3, [15292]=3,             -- 拥抱 D
  [8092]=4, [8102]=4, [8103]=4, [8104]=4, [8105]=4, [8106]=4,
  [10945]=4, [10946]=4, [10947]=4, [10948]=4,             -- 心爆 M
}
local FN = { "痛", "瘟疫", "拥", "爆" }

-- ═ 机密防护（PBRotate :374-389 同款配方）════════════════════════════
local function isSecret(v)
  if _G.issecretvalue then
    local ok, r = pcall(_G.issecretvalue, v)
    if ok then return r == true end
  end
  return false
end

local function Ask(func, ...)
  if not func then return nil end
  local ok, value = pcall(func, ...)
  if ok and not isSecret(value) then
    return value
  end
  return nil
end

-- ═ 配置硬映射：aura id → 家族号（1P/2L/3D/4M）════════════════════════
local auraIds = {}
local auraN = 0
local famOf = {}   -- auraId -> 1..4
local famCount = { 0, 0, 0, 0 }

local function mapIdNum(v, acc)
  local n = (type(v) == "number") and v or tonumber(v)
  if n then
    local f = FAMILY[n]
    if f then acc[#acc + 1] = f end
  end
end

local function mapAura(id)
  if type(WeakAuras) ~= "table" or type(WeakAuras.GetData) ~= "function" then
    return nil
  end
  local ok, data = pcall(WeakAuras.GetData, id)
  if not ok or type(data) ~= "table" then return nil end
  local trigs = data.triggers
  if type(trigs) ~= "table" then return nil end
  local found = {}
  for _, entry in ipairs(trigs) do
    local t = (type(entry) == "table") and entry.trigger or nil
    if type(t) == "table" then
      if t.type == "secretAura" then
        local ids = t.auraRankSpellIDs
        if type(ids) ~= "table" then ids = t.auraspellids end
        if type(ids) == "table" then
          for _, v in pairs(ids) do mapIdNum(v, found) end
        end
      elseif t.type == "spell" then
        mapIdNum(t.spellName, found)
      end
    end
  end
  return found[1]
end

local function refreshAuras()
  local n = 0
  local ok, auras = pcall(function()
    return ForeverAurasAPI and ForeverAurasAPI.GetAuras
       and ForeverAurasAPI:GetAuras() or nil
  end)
  if ok and type(auras) == "table" then
    for id in pairs(auras) do
      if type(id) == "string" then
        n = n + 1
        auraIds[n] = id
      end
    end
  end
  for i = #auraIds, n + 1, -1 do auraIds[i] = nil end
  auraN = n

  for i = 1, 4 do famCount[i] = 0 end
  for i = 1, auraN do
    local id = auraIds[i]
    famOf[id] = mapAura(id) or nil
    if famOf[id] then famCount[famOf[id]] = famCount[famOf[id]] + 1 end
  end
  return n
end

-- ═ 每拍扫描 ═════════════════════════════════════════════════════════
local scanN, secretN, hitN = 0, 0, 0
local left = { 0, 0, 0, 0 }        -- P/L/D/M 剩余（0=无）
local shown = { false, false, false, false }  -- 在位（secretAura show）
local sflag = { false, false, false, false }  -- 读到过机密

local dS, dMap = 0, 0

local function scanOnce()
  local now = GetTime()
  scanN = scanN + 1
  for i = 1, 4 do left[i] = 0; shown[i] = false; sflag[i] = false end
  dS = 0
  for ai = 1, auraN do
    local id = auraIds[ai]
    local fam = famOf[id]
    if fam then
      local states = Ask(function()
        return WeakAuras.GetTriggerStateForTrigger(id, 1)
      end)
      if type(states) == "table" then
        for _, st in pairs(states) do
          if type(st) == "table" then
            -- fa-bridge-4：show 可能是机密值（战斗中），裸比较 == true 会
            -- 抛错并被外层 pcall 吞整拍 → 导出冻结失明。先验后比。
            local showOk, show = pcall(function() return st.show end)
            if not showOk then show = nil end
            if isSecret(show) then
              -- show 本身机密：光环系统在战斗中加密 → 记 SS，不冒充
              dS = dS + 1
              shown[fam] = true
              sflag[fam] = true
              secretN = secretN + 1
            elseif show == true then
              dS = dS + 1
              shown[fam] = true
              -- 尝试读计时（spell trigger 有；secretAura 通常没有）
              local exp, dur = st.expirationTime, st.duration
              if isSecret(exp) then
                sflag[fam] = true
                secretN = secretN + 1
              elseif type(exp) == "number" and exp > 0 then
                if isSecret(dur) or type(dur) ~= "number" or dur > 0 then
                  local l = exp - now
                  if l > 0 and l > left[fam] then left[fam] = l end
                  hitN = hitN + 1
                end
              end
            end
          end
        end
      end
    end
  end

  -- 导出
  -- fa-bridge-4：SS 优先于 TT——机密时绝不冒充（sflag 与 shown 可同时置位，
  -- 旧式 `sflag and not shown` 判据是死代码，机密会被错标成 TT）。
  local function seg(i)
    if left[i] > 0 then
      local l = math.floor(left[i])
      if l > 99 then l = 99 end
      return string.format("%02d", l)
    elseif sflag[i] then
      return "SS"
    elseif shown[i] then
      return "TT"   -- 在位但无计时（secretAura：native 层计时）
    end
    return "00"
  end
  _G.FADOTSECS = seg(1) .. seg(2) .. seg(3)
  _G.FAMBCD = seg(4)
  _G.FALINK = string.format("on:%d", auraN)
  _G.FASTAT = string.format("scan=%d hit=%d sec=%d",
                            scanN, hitN, secretN)
  _G.FASTAT2 = string.format("S%d P%d L%d D%d M%d",
                             dS, famCount[1], famCount[2],
                             famCount[3], famCount[4])
  dMap = famCount[1] + famCount[2] + famCount[3] + famCount[4]
  _G.FADIAG = string.format("map=%d", dMap)
  _G.FABEAT = now
end

-- ═ 主循环 ═══════════════════════════════════════════════════════════
local f = CreateFrame("Frame", "FABridgeFrame", UIParent)
local lastT, lastRef = 0, 0
f:SetScript("OnUpdate", function(_, el)
  lastT = lastT + el
  if lastT < TICK then return end
  lastT = 0
  local now = GetTime()
  if now - lastRef >= REFRESH then
    lastRef = now
    pcall(refreshAuras)
  end
  pcall(scanOnce)
end)

-- 起动即枚举一次（包已在 → 首拍就有数）
pcall(refreshAuras)
print("[FABridge] fa-bridge-4 loaded, auras=" .. tostring(auraN)
      .. " map=" .. tostring(dMap))
