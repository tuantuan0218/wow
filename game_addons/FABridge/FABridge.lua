-- FABridge fa-bridge-5(v2 探针) — ForeverAuras → 外部产线状态桥（2026-12-14）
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
-- fa-bridge-5 探针（2026-12-14）：secretAura 在位/计时真值定向侦查，三导出：
--   FAPROBE 每映射 aura：l=region.blizzardAuraDisplay.listSignature 尾三段
--     （remaining:expirationTime:duration，nil=无计时，明文性由 tonumber 过滤保证）；
--     i=instances 数+显隐；c=首 instance 容器子帧数+显隐位（AuraContainer 是真实
--     frame，native 填充 DoT 时子帧状态可能变化 → 在位信号候选）。
--   FATRG  每映射 aura trigger1 state 全字段名=类型/值（机密→S）；
--     spell 触发器加 dobj=durationObject:GetRemainingDuration/EndTime/TotalDuration
--     （CDM 原生对象，源码注释称战斗中可读 → FAMBCD 战斗明文性候选）。
--   FALIST hooksecurefunc(WeakAuras,"SetAuraSpellList") 环形捕获后到的
--     spell list 推送（DoT 家族 list 若被后端推计时会在此现形；纯观察不改行为）。
-- 段格式（★语义 2026-12-14 源码定案修正）：数字=剩余秒(00-99)；
--   TT=「显示激活/unit 在」（secretAura st.show 恒真语义，SecretAuraTrigger.lua
--   146-171/183-187：show 与光环在位无关，纯 Lua 布尔）；00=显示未激活；SS=机密。
--   ★TT/00 不是 DoT 在位信号！在位/计时真值看 FAPROBE(listSignature)/
--   FATRG(durationObject)/fa_pix 像素通道。
--
-- 铁律：
--   1) 纯读+导出：绝不施法/绝不改宏/绝不写 SavedVariables。
--   2) 所有读值走 isSecret 防护（PBRotate 同款配方）。
--   3) 不碰 Private.regions；只调公开 API + trigger state 只读表。
--   4) 配置每 5s 重扫（包导入/删除自适应）；state 每拍（0.5s）读。

local TICK = 0.5
local REFRESH = 5.0
local TRIGGER_MAX = 8   -- 单 aura trigger 数上限（暗牧包实测富余）

_G.FAVER = "fa-bridge-7"
_G.FALINK = "boot"
_G.FADOTSECS = "--"
_G.FAMBCD = "--"
_G.FASTAT = "-"
_G.FASTAT2 = "-"
_G.FADIAG = "-"
_G.FABEAT = 0
_G.FAPROBE = "-"
_G.FATRG = "-"
_G.FALIST = "-"
_G.FAMAP = "-"
_G.FASPCD = "-"
_G.FAERR = "-"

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
local famOf = {}   -- auraId -> 1..4（主段：secretAura DoT 显示 + fam4 CD）
local cdFamOf = {} -- auraId -> 1..3（DoT 家族施法 CD 显示 → FASPCD，不进主段）
local famCount = { 0, 0, 0, 0 }

local function mapIdNum(v, acc)
  local n = (type(v) == "number") and v or tonumber(v)
  if n then
    local f = FAMILY[n]
    if f then acc[#acc + 1] = f end
  end
end

-- 返回 fam, isSpellCD：spell 触发器命中 DoT 家族(1-3)=该家族技能的施法 CD 显示
-- （★2026-12-14 分家：其 state.show=「CD 显示可见/就绪」，与 DoT 在位无关，
--   不得进 fam1-3 的 shown[]，单独导出 FASPCD）；secretAura 命中=DoT 显示本体。
local function mapAura(id)
  if type(WeakAuras) ~= "table" or type(WeakAuras.GetData) ~= "function" then
    return nil
  end
  local ok, data = pcall(WeakAuras.GetData, id)
  if not ok or type(data) ~= "table" then return nil end
  local trigs = data.triggers
  if type(trigs) ~= "table" then return nil end
  local found, isSpellCD = {}, false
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
        local before = #found
        mapIdNum(t.spellName, found)
        if #found > before then isSpellCD = true end
      end
    end
  end
  return found[1], isSpellCD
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
  for k in pairs(cdFamOf) do cdFamOf[k] = nil end
  for i = 1, auraN do
    local id = auraIds[i]
    local f, isCD = mapAura(id)
    if f and isCD and f <= 3 then
      cdFamOf[id] = f          -- DoT 家族的施法 CD 显示 → FASPCD
    elseif f then
      famOf[id] = f            -- secretAura(DoT 显示) / fam4 CD → 主段
      famCount[f] = famCount[f] + 1
    end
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
  local pok, perr = pcall(probeExport)
  _G.FAERR = pok and "ok" or tostring(perr):sub(1, 120)
  _G.FABEAT = now
end


-- ═ fa-bridge-5 探针（v2：全量普查版）═══════════════════════════════
local function valStr(v)
  if isSecret(v) then return "S" end
  local t = type(v)
  if t == "number" then return "n" .. string.format("%d", math.floor(v)) end
  if t == "boolean" then return v and "b1" or "b0" end
  if t == "string" then return "s" .. tostring(v):sub(1, 12) end
  return "x"
end

-- listSignature = key:ids...:name:icon:remaining:expirationTime:duration
local function sigTail(sig)
  if type(sig) ~= "string" then return "l?" end
  local rem, exp, dur = sig:match("([^:]*):([^:]*):([^:]*)$")
  if not rem then return "l?" end
  return "l" .. tostring(rem) .. ":" .. tostring(exp) .. ":" .. tostring(dur)
end

local function durObjStr(st)
  local dobj = st.durationObject
  if dobj == nil then return "" end
  local okIs, isD = pcall(function() return WeakAuras.IsDurationObject(dobj) end)
  if not okIs or not isD then return "|do=x" end
  local rem = select(2, pcall(function() return dobj:GetRemainingDuration() end))
  local fin = select(2, pcall(function() return dobj:GetEndTime() end))
  local tot = select(2, pcall(function() return dobj:GetTotalDuration() end))
  local function f(v)
    if v == nil then return "-" end
    if isSecret(v) then return "S" end
    if type(v) ~= "number" then return "x" .. type(v) end
    return string.format("%d", math.floor(v))
  end
  return "|do=" .. f(rem) .. "/" .. f(fin) .. "/" .. f(tot)
end

-- 单 state 转储：显式关键字段在前，pairs 杂项补后，cap 18。
local function dumpState(st)
  local keys = { "show", "expirationTime", "duration", "progressType",
                 "value", "total", "isReady", "isReady_secret",
                 "cdmGCDOnly", "cdmNativePaused", "spellCount",
                 "effectiveSpellId", "modRate", "changed", "name" }
  local out, seen = {}, {}
  for _, k in ipairs(keys) do
    if st[k] ~= nil then
      seen[k] = true
      out[#out + 1] = k .. "=" .. valStr(st[k])
    end
  end
  for k, v in pairs(st) do
    if #out >= 18 then break end
    if not seen[k] then out[#out + 1] = tostring(k) .. "=" .. valStr(v) end
  end
  return "{" .. table.concat(out, ",") .. "}" .. durObjStr(st)
end

-- 全触发器索引转储（1..4）
local function trigDump(id, fam)
  local parts = {}
  for ti = 1, 4 do
    local states = Ask(function()
      return WeakAuras.GetTriggerStateForTrigger(id, ti)
    end)
    if type(states) == "table" then
      for _, st in pairs(states) do
        if type(st) == "table" then
          parts[#parts + 1] = "t" .. ti .. dumpState(st)
          break
        end
      end
    end
  end
  if #parts == 0 then return fam .. "{nostate}" end
  return fam .. table.concat(parts, "|")
end

-- saFlags：有 secretAura 触发器的 aura（famOf 漏检时的 DoT 显示候选全集）
local saFlags = {}

-- FAMAP：全 aura 触发器类型普查（60 aura 实测必需——映射漏检的形态鉴定）
local TYPE_CH = { secretAura = "sa", spell = "sp", cooldownViewer = "cv",
                  unit = "un", buff = "bf", item = "it", custom = "cu" }
local function mapExport()
  for k in pairs(saFlags) do saFlags[k] = nil end
  local parts = {}
  for ai = 1, auraN do
    local id = auraIds[ai]
    local fam = famOf[id]
    local tys, skey = {}, nil
    local ok, data = pcall(WeakAuras.GetData, id)
    if ok and type(data) == "table" and type(data.triggers) == "table" then
      for _, entry in ipairs(data.triggers) do
        local t = (type(entry) == "table") and entry.trigger or nil
        if type(t) == "table" then
          tys[#tys + 1] = TYPE_CH[t.type] or (t.type or "?"):sub(1, 3)
          if t.type == "secretAura" then saFlags[id] = true end
          if type(t.secretSpellList) == "string" and t.secretSpellList ~= "" then
            skey = t.secretSpellList:sub(1, 10)
          end
        end
      end
    end
    local s = tostring(fam or ".") .. ":" .. (next(tys) and table.concat(tys, "+") or "?")
    if skey then s = s .. "@" .. skey end
    parts[#parts + 1] = s
    if #parts >= 62 then break end
  end
  return #parts > 0 and table.concat(parts, ";") or "-"
end

-- FAPROBE v2：secretSpellList aura 的 region 结构（listSignature 计时尾段等）
local function probeAura(id, fam)
  local ok, region = pcall(WeakAuras.GetRegion, id)
  if not ok then return fam .. "!r:" .. tostring(region):sub(1, 24) end
  if type(region) ~= "table" then return fam .. "!rt" .. type(region) end
  local native = region.blizzardAuraDisplay
  if type(native) ~= "table" then return fam .. "!n0:" .. tostring(region.type):sub(1, 12) end
  local parts = { sigTail(native.listSignature) }
  local inst = native.instances
  if type(inst) == "table" then
    local vis = {}
    for _, it in ipairs(inst) do
      -- fa-bridge-7：it.visible 可能是 secret boolean，裸真值测试同 392 雷型
      local vis_char = "h"
      if type(it) == "table" then
        local okV, vis_v = pcall(function() return it.visible end)
        if okV and isSecret(vis_v) then
          vis_char = "s"
        elseif okV then
          vis_char = vis_v and "v" or "h"
        end
      end
      vis[#vis + 1] = vis_char
    end
    parts[#parts + 1] = "i" .. #vis .. "(" .. table.concat(vis) .. ")"
    local c = type(inst[1]) == "table" and inst[1].container or nil
    if c then
      local okN, n = pcall(c.GetNumChildren, c)
      if okN and type(n) == "number" then
        local bits = {}
        if n > 0 then
          local okC, kids = pcall(function() return { c:GetChildren() } end)
          if okC and type(kids) == "table" then
            for j = 1, math.min(#kids, 6) do
              local k = kids[j]
              local okS, sh = pcall(k.IsShown, k)
              -- fa-bridge-7：IsShown 返回值可能是 secret boolean，直接真值测试
              -- 会被客户端拒绝（392 行 FAERR，handler 每拍死亡）——
              -- 走 isSecret 先验：secret 标 's'，明文才测真值（isSecret 先验配方）。
              local bit = "0"
              if okS then
                if isSecret(sh) then
                  bit = "s"
                else
                  bit = sh and "1" or "0"
                end
              end
              bits[#bits + 1] = bit
            end
          end
        end
        parts[#parts + 1] = "c" .. n .. ":" .. table.concat(bits)
      else
        parts[#parts + 1] = "c?"
      end
    else
      parts[#parts + 1] = "c-"
    end
  else
    parts[#parts + 1] = "i?"
  end
  return fam .. "!" .. table.concat(parts, "!")
end

-- FALIST：SetAuraSpellList 环形捕获（后到 8 条）。纯观察。
local listRing, listHead = {}, 0
if type(WeakAuras) == "table" and type(WeakAuras.SetAuraSpellList) == "function" then
  hooksecurefunc(WeakAuras, "SetAuraSpellList", function(key, list)
    if type(list) ~= "table" then list = {} end
    local n = type(list.spellIDs) == "table" and #list.spellIDs or -1
    local rem = list.remaining; if isSecret(rem) then rem = "S" end
    local exp = list.expirationTime; if isSecret(exp) then exp = "S" end
    local dur = list.duration; if isSecret(dur) then dur = "S" end
    listHead = listHead + 1
    listRing[(listHead - 1) % 8] = tostring(key) .. "="
      .. tostring(rem) .. ":" .. tostring(exp) .. ":" .. tostring(dur) .. ":" .. n
  end)
end

-- 全局：定义在 scanOnce 之后，须以全局名解析（局部会 nil → 拍拍 pcall 吞错）。
local lastMapT = 0
function probeExport()
  -- FAMAP 每 REFRESH 全量重建一次；state/probe 每拍
  if GetTime() - lastMapT >= REFRESH then
    lastMapT = GetTime()
    _G.FAMAP = mapExport()
  end
  local pr, tr = {}, {}
  for ai = 1, auraN do
    local id = auraIds[ai]
    local fam = famOf[id]
    -- 探针覆盖：映射命中(fam) ∪ secretAura 触发器(sa，含映射漏检的 DoT 显示)
    if fam then
      pr[#pr + 1] = probeAura(id, fam)
      tr[#tr + 1] = trigDump(id, fam)
    elseif saFlags[id] and #pr < 20 then
      pr[#pr + 1] = probeAura(id, "s")
    end
  end
  _G.FAPROBE = #pr > 0 and table.concat(pr, ";") or "-"
  _G.FATRG = #tr > 0 and table.concat(tr, ";") or "-"
  local li = {}
  for i = 0, 7 do
    if listRing[i] then li[#li + 1] = listRing[i] end
  end
  _G.FALIST = #li > 0 and table.concat(li, ";") or "-"
  -- FASPCD：DoT 家族(1-3)施法 CD。show=CD 显示可见非 DoT 在位；剩余秒来自
  -- expirationTime（spell trigger，脱战明文）；机密=S；isReady+isReady_secret
  -- 同真附加 !rS（背离观察口，语义战斗实弹定）。
  local cd = {}
  for id, fam in pairs(cdFamOf) do
    local states = Ask(function()
      return WeakAuras.GetTriggerStateForTrigger(id, 1)
    end)
    if type(states) == "table" then
      for _, st in pairs(states) do
        if type(st) == "table" then
          local okS, show = pcall(function() return st.show end)
          if okS and show == true and not isSecret(show) then
            local v
            local exp = st.expirationTime
            if isSecret(exp) then
              v = "S"
            elseif type(exp) == "number" and exp > 0 then
              local l = math.floor(exp - GetTime())
              v = l > 0 and string.format("%02d", math.min(l, 99)) or "00"
            else
              v = "00"
            end
            local okR, rdy = pcall(function() return st.isReady end)
            local okRS, rdyS = pcall(function() return st.isReady_secret end)
            if okR and rdy == true and okRS and rdyS == true then v = v .. "!rS" end
            cd[#cd + 1] = fam .. "=" .. v
          end
          break
        end
      end
    end
  end
  table.sort(cd)
  _G.FASPCD = #cd > 0 and table.concat(cd, ";") or "-"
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
  -- PBPOS：世界坐标导出（UnitPosition 优先；失败回退地图坐标）。
  -- 用途：Lumine2 视觉代理的位置真值（pbread 读 _G.PBPOS）+ 卡住检测。
  local okP, px, py, pz = pcall(UnitPosition, "player")
  if okP and type(px) == "number" then
    _G.PBPOS = string.format("%.2f,%.2f,%.2f", px, py, pz or 0)
  else
    local okM, mlx, mly = pcall(GetPlayerMapPosition, "player")
    if okM and type(mlx) == "number" then
      _G.PBPOS = string.format("map %.4f,%.4f", mlx, mly)
    else
      _G.PBPOS = "-"
    end
  end
end)

-- 起动即枚举一次（包已在 → 首拍就有数）
pcall(refreshAuras)
print("[FABridge] fa-bridge-4 loaded, auras=" .. tostring(auraN)
      .. " map=" .. tostring(dMap))
