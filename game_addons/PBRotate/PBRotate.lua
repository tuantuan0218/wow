-- PBRotate v11-gcd — 决策导出 + 单键分发（禁战斗宏编辑）
--
-- 用户规格（2026-11-12）：
--   缺痛   → 暗言术：痛
--   缺瘟疫 → 噬灵瘟疫
--   缺拥抱 → 吸血鬼拥抱
--   都在   → 心灵震爆
--
-- 架构：插件读 API（DoTimer 式确定性状态机：施法成功 → exp=GetTime()+duration，
--       每帧剩余=纯减法零 API）→ 决策 → 单键分发：PBRNEXT 静态宏固定为
--       /run CastSpellByID(PBRNextSpellID)。插件只导出下一个 spellID，不直施；
--       战斗中绝不 EditMacro。
--
-- 为什么不要外部通道（2026-11-12 实测）：
--   · C_Log.LogMessage 存在但不落盘（Logs/*.log 全查无输出）
--   · LoggingChat(true) 开了，WoWChatLog.txt 恒 0 字节
--   · SendChatMessage 被 taint 拦截
--   · SavedVariables 只在退出/重载时落盘
--   → 插件无法实时把状态送出来，闭环留在插件内是唯一路径。
--
-- 沿用研究成果：
--   [ForeverHub] Ask() 封装（pcall + issecretvalue 双重防护）
--   [PixelBridge] CLEU 光环回执（destGUID/spellId 明文）是战斗中唯一实证
--                可靠的在位判据；AuraSlot 框战斗中读不出（2026-11-13 实测）
--   [行为矩阵]   冷却五字段明文：duration/startTime=number, isActive/isEnabled=boolean

local TICK = 0.25
-- ★v10.6：PBRotate 自版本探针（castts-* PBVER 属 PixelBridge，勿混用；
--   /reload/重登后 pbread.read_string('PBRVER') 读到本值 = 新代码已加载）
_G.PBRVER = "v10.9-mbpreempt"

local ENABLED = true
local MACRO_NAME = "PBRNEXT"
local MACRO_BODY = "/run CastSpellByID(PBRNextSpellID)"
local MACRO_MODE = false     -- 兼容旧开关；v10.3 实际只走单键分发
local macroSlot = nil
local lastDecision, lastErr = "-", ""
local lastHistLabel = "-"  -- v10：决策变化检测（decide 恒返回，防 hist 每拍刷）
local hist, histN = {}, 0
local stats = { cast = 0, dot = 0, mb = 0, ok = 0, blocked = 0, castAll = 0,
                err = 0, nocom = 0, notgt = 0, dead = 0 }
local lastBeat = 0
local tainted = false
local started = false
local dotState          -- v10 DoT 确定性状态机（DoTimer Forever 同款）：{ key, dots }
local dotStateBy = {}   -- 按目标记忆的 dotState（key → state，脱战清空防膨胀）
local tgtSeq = 0        -- PLAYER_TARGET_CHANGED 计数（名字机密时的兜底 key）
local ResolveDotDuration -- 前向声明：onSpellcastSucceeded 先引用，DOTS 表后定义
local lastDirect = "-"
local DOTS, MB      -- 前向声明：onSpellcastSucceeded 先引用后定义
local onSpellcastSucceeded  -- 前向声明：onCastEvent(:96) 先引用，定义在 :104。2026-11-16 实战：缺此声明 → 全局 nil，每个 SUCCEEDED 抛 "attempt to call a nil value"（err=333），回执全灭、决策恒卡痛
local isSecret  -- 前向声明：onCastEvent(:85 SENT 分支) 先引用，定义在 :166。2026-11-16 补扫同病灶：缺声明 → 全局 nil，每个 SENT 抛 "attempt to call a nil value"
local painT = 0         -- 前向声明：痛在位窗口截止（v5），注释见 decide 上方
local PAIN_WINDOW = 16.0 -- 同上
local painMem = {}      -- 痛窗口按目标记忆：名字 → painT（v5.1，切回不重补；
                        -- 名字战斗中若也机密则退化为单槽 v5。同名怪共用槽）
-- ★2026-12-10 v18（用户报「已冷却了还不切」）：本地证据 GCD/引导冻结。
--   战斗中 GetSpellCooldown(589) 的 GCD 通道会被机密值 pcall 吞 → gcdActive()
--   误判非 GCD → 插件继续点名 → 外部按键被拒/吞，切技能反而显得迟钝。
--   SUCCEEDED 的 spellID 明文已实证（回执账唯一活路）→ 用它当事件冻结：
--   · lastSelfCastT：每次玩家 SUCCEEDED 刷；GCD 后 1.5s 内视为忙；
--   · busyUntil：读条/引导 START 起，STOP/CHANNEL_STOP/FAILED/INTERRUPTED 收口，
--     6s 上限兑底——漏事件时决不永久冻死（那会把 nxt 恒 0，比现状更糟）；
--   · gcdActive = API 判定 OR lastSelfCastT 冻结 OR busyUntil。
local lastSelfCastT = 0
local busyFrom, busyUntil = 0, 0
local BUSY_MAX_S = 6.0
local SELFCAST_GCD_S = 1.5
-- ★v10.7 决策原因探针：nxt=0 时不只沉默，导出“为什么不点名”，外部可读。
--   用途：区分 selfcast-GCD / busy-引导 / API-GCD / CD账 / 正常无目标等。
_G.PBRWhy = "-"
-- 决策归因（2026-11-19 用户定案非视觉路线）：SUCCEEDED 的 spellID 若是
-- secret（pcall 比较静默失败 → 永不记账），改用「最近 2.5s 内的 DoT 决策」
-- 归因记账——decide 返回 DOTS 成员时记录，GCD 冻结期间决策保持，归因窗
-- 安全。明文场景不受影响（归因只在 spellID 匹配全失败时启用）。
local lastDotDecision, lastDotT = nil, 0
-- v7 痛真值：暴雪原生 AuraContainer（Musca Auras 同款配方，GPL-2.0 实证
-- 在本服战斗中可用）。容器绑 "target"，candidateFilters.includeSpellIDs
-- 只放痛 12 阶；匹配到光环 → 按钮分配 → 按钮出现 = 痛在位。旗标是普通
-- 布尔（IsShown），零机密运算。切目标容器自动重评 → 同名怪问题根除。
local painCont = nil    -- AuraContainer 实例（nil = 不可用）
local painBtn = nil     -- initializeFrame 捕获的痛按钮
local painSeen = nil    -- true=在位 false=缺 nil=未知（未知→退回 v5 窗口）
local painContErr = "-" -- 最近一次容器初始化/读取错误（诊断用）
local painProbe = nil   -- v8 像素旗标帧（父=痛按钮，显隐跟随，见 painContInit）
local painProbeErr = "-" -- 探针帧建没建出来（诊断用）

-- ═ 施法归因（DoTimer Forever 同款移植，2026-11-16 定案）══════════════════
-- DoTimer 源码 tmp_ref/dtsrc/DoTimerForever/DoTimerForever.lua 归因路径：
--   SENT(:1602-1607)：参数 unit,目标名,castGUID,spellID；目标名非机密
--     非空字符串才记 sentTargets[castGUID]=destName（IsSecret 防撞）
--   START(:1609-1618)：pendingCasts[castGUID]=目标身份；
--     STOP/FAILED/INTERRUPTED(:1620-1624) 清两表
--   SUCCEEDED(:1626-1707)：参数 unit,castGUID,spellID（经典 3 参）；
--     GetSpellInfo(spellID).name → rank 表归 baseID(:1632-1633)；
--     目标 = pendingCasts → sentTargets → "target" 三级兜底(:1639-1652)；
--     命中 DoT → dots[base] = { expiration=GetTime()+duration }(:1694-1703)
-- 本服定案：SUCCEEDED 的 spellID 战斗中明文（stats.cast=45 实证）。
-- 比较不裸比：先 pcall 包住 ==（撞机密值会抛 → 静默跳过不中断），
-- rank id 表归族即 DoTimer ResolveBaseID 的本服简化版。
-- 沙箱纪律差异：DoTimer 在无沙箱服裸调 GetSpellInfo，本服全调用包 pcall，
-- 语义不变（读不到就不记账）。
local sentTargets, pendingCasts = {}, {}   -- DoTimer :1606/:1612 同款归因旁证账
-- ★2026-12-08 v17：UI 错误独立监听（CD 学习的拒绝原因过滤器）。
--   FAILED 的原因有「还没准备好/没有目标/法力不足」多种，只有「还没准备好」
--   才是 CD 下界证据——没有目标/法力不足的 FAILED 会把学习值推上天。
--   签名 (msg) 无 unit，与 castEvents 的 unit 前置过滤不兼容 → 单独一帧。
local uiErrT, uiErrMsg = 0, nil
local uiErrFrame = CreateFrame("Frame")
pcall(function() uiErrFrame:RegisterEvent("UI_ERROR_MESSAGE") end)
uiErrFrame:SetScript("OnEvent", function(_, ev, msg)
  if type(msg) == "string" and msg ~= "" then
    uiErrT, uiErrMsg = GetTime(), msg
  end
end)
local function onCastEvent(event, unit, a, b, c)
  if unit ~= "player" then return end
  if event == "UNIT_SPELLCAST_SENT" then
    local destName, castGUID = a, b
    if not isSecret(destName) and type(destName) == "string"
        and destName ~= "" then
      sentTargets[castGUID] = destName
    end
  elseif event == "UNIT_SPELLCAST_START" then
    if a then pendingCasts[a] = sentTargets[a] end
    -- v18 busy 冻结：读条开始。pcall 防机密值，6s 上限兑底防漏 STOP。
    pcall(function()
      busyFrom, busyUntil = GetTime(), GetTime() + BUSY_MAX_S
    end)
  elseif event == "UNIT_SPELLCAST_STOP" then
    -- 读条完成/取消都走 STOP（含心爆成功落地后的收尾）——只清归因账，
    -- 绝不能碰 dotState（否则心爆每发都会抹掉痛账 → 卡痛回归）。
    if a then
      pendingCasts[a] = nil
      sentTargets[a] = nil
    end
    -- v18 busy 收口：STOP 是读条结束的确定性证据。
    pcall(function() busyUntil = 0 end)
  elseif event == "UNIT_SPELLCAST_CHANNEL_START" then
    -- v18 引导（鞭子/星辰等）没有 STOP，必须独立收口；6s 上限兑底。
    pcall(function()
      busyFrom, busyUntil = GetTime(), GetTime() + BUSY_MAX_S
    end)
  elseif event == "UNIT_SPELLCAST_CHANNEL_STOP" then
    pcall(function() busyUntil = 0 end)
  elseif event == "UNIT_SPELLCAST_FAILED"
      or event == "UNIT_SPELLCAST_INTERRUPTED" then
    -- ★2026-12-01 诊断（不改清账行为）：确认本服 FAILED 的参数位到底是什么。
    -- 疑点：下方无条件 dotState.dots[589]=nil，若「痛已在身时再按589」也走 FAILED，
    -- 则账被清 → decide 再判缺 → 再按 → 再清 = 4s 一次的连发死循环
    -- （hist 实证 358898~358930 连发 9 次，间隔 4.0s=GCD）。
    -- 3.3.5 规范是 (unitTarget, castGUID, spellID, failedType)，但本服参数位可能不同，
    -- 所以先把四个参数全落 hist，跑一轮确认 b 是否 ==589，再改清账条件。
    -- 注意：DOT_ID_TO_BASE 在此处是全局 nil（定义在 :890，铁律三），不可引用。
    if unit == "player" then
      pcall(function()
        histN = histN + 1
        hist[histN] = histN .. ":FAILED:" .. tostring(event)
          .. " a=" .. tostring(a) .. " b=" .. tostring(b)
          .. " c=" .. tostring(c)
          .. " painRec=" .. tostring(dotState and dotState.dots
            and dotState.dots[589] ~= nil)
      end)
    end
    if a then
      pendingCasts[a] = nil
      sentTargets[a] = nil
    end
    -- v18 busy 收口：被打断/失败绝不能让 busy 冻满 6s。
    pcall(function() busyUntil = 0 end)
    -- 根因链（实弹三重证据）：
    --   ① FAILED ≠ debuff 消失：痛在身时再施放会因「已有更强法术」FAILED，
    --      旧账被这行误清 → 判缺 → 重按 → 又 FAILED → 死循环
    --      （watch_pain_drop 实测：8 次/150 秒归零，账 20+s 突归零后又秒回 23s）
    --   ② DoTimer 同一记账模型从不这么干（L1620 FAILED 只清归因账，
    --      不碰 DoT 账），跑了几个月零此问题
    --   ③ 真正的「掉了」由账自然到期处理（SUCCEEDED 才写账，
    --      FAILED 时账里本来就没有本次施法的记录，不清也无影响）
    -- 副作用评估：唯一变化是「施法失败后账保持」，若失败真意味着 debuff
    -- 没挂上，账里本就没有它，行为不变；若 debuff 其实在身（更强法术
    -- 拒绝），账保住 → 不再烧蓝重按。
    -- FAILED 参数诊断日志保留（上方），供后续审计。
    -- ★2026-12-08 v17：心爆 CD 学习——拒绝=下界证据。
    --   只有伴随「还没有准备好」UI 错误（0.5s 内）的 FAILED 才算 CD 证据
    --   （没有目标/法力不足也发 FAILED，会把 learnedCd 推上天）。
    --   下界：拒绝发生在 cast+X 秒 → 真 CD > X → learnedCd = X+0.2。
    if MB and b and type(b) == "number" then
      local isMB = false
      for _, mid in ipairs(MB.ids) do
        if b == mid then isMB = true break end
      end
      if isMB and uiErrT > 0 and GetTime() - uiErrT < 0.5
          and uiErrMsg and string.find(uiErrMsg, "准备好", 1, true) then
        if MB.lastSucc then
          local lb = GetTime() - MB.lastSucc
          if lb > (MB.learnedCd or 5.5) then
            MB.learnedCd = math.min(40, lb + 0.2)
            _G.PBRMBCD_LEARN = string.format("%.1f", MB.learnedCd)
          end
        end
        MB.rejSince = true
      end
    end
  elseif event == "UNIT_SPELLCAST_SUCCEEDED" then
    onSpellcastSucceeded(unit, a, b)   -- 参数位：castGUID, spellID
    if a then                          -- DoTimer :1639-1640：消费完即清
      pendingCasts[a] = nil
      sentTargets[a] = nil
    end
  end
end

function onSpellcastSucceeded(unit, castGUID, spellID)
  if unit ~= "player" then return end
  stats.castAll = (stats.castAll or 0) + 1
  -- ★2026-12-12 插桩：USCS 入口计数（区分「事件没进 handler」vs「进来没匹配」）
  _G.PBRCASTALL = stats.castAll
  -- ★v18：SUCCEEDED 是战斗中唯一明文的玩家自施法回执（castts 链已实证），
  --   刷 lastSelfCastT 给 gcdActive 兜底（API 通道战斗中会被机密值吞）。
  pcall(function() lastSelfCastT = GetTime() end)
  -- ★2026-12-01 决定性实验：本服 SUCCEEDED 的 spellID 到底是什么？
  -- 背景：castAll=584 而 cast=140（444 次未匹配）+ recAttr=175（归因兜底）
  -- + recSkip 字段不存在（→ 从未被判为 secret）。三者互斥，只能靠原值定案。
  -- 若 spellID 是明文但不在 DOTS 表 → rank 表过期（改表）；
  -- 若是 secret → 「按 spellID 过滤」类修法全部不成立（换路线）。
  pcall(function()
    local okSec, isSec = pcall(function()
      return isSecret(spellID)
    end)
    histN = histN + 1
    hist[histN] = histN .. ":SUCC:" .. tostring(spellID)
      .. " type=" .. type(spellID)
      .. " secret=" .. tostring(okSec and isSec or "ERR")
      .. " guid=" .. tostring(castGUID)
    -- ★2026-12-11 插桩：PBRotate 侧 USCS 明文 id（与 PixelBridge PBCASTDBG 对称），
    --   定案「同一 USCS 事件 PixelBridge 收到/PBRotate 没收到」的分歧点。
    _G.PBRLASTSUCC = "uscs id=" .. tostring(spellID)
      .. ",secret=" .. tostring(okSec and isSec or "ERR")
  end)
  if not spellID then return end
  for _, sp in ipairs(DOTS) do
    for _, knownID in ipairs(sp.ids) do
      -- spellID 撞机密值时 == 会抛错 → pcall 包住（DoTimer 比较语义同款）
      local ok, same = pcall(function() return spellID == knownID end)
      if ok and same then
        stats.cast = stats.cast + 1
        stats.dot = stats.dot + 1
        -- v10 状态机：施法成功即记账（DoTimer :1694-1703 同款）。
        -- 时长 = 硬编码基值 + GetSpellDescription 天赋覆盖（解析失败用基值）。
        if ResolveDotDuration then
          local dur = ResolveDotDuration(spellID, sp)
          dotState.dots[sp.ids[1]] = { exp = GetTime() + dur, duration = dur }
        end
        -- ★2026-12-07 v14：玩家全局 CD 账（cdUntil）。导出段源改走这里——
        --   目标死亡/切换清空 dotState 时，CD 账不受牵连（07:31 战斗实证：
        --   怪死瞬间 PBRDotSecs 假就绪 → rotator 翻冷却页 → 按 R 无反应）。
        --   CD 是玩家全局属性，与目标无关。上账主通道本来是 CLEU，但
        --   CLEU 战斗中死（PBCLUEVT=0），SUCCEEDED 是唯一活路。
        if sp.cd and sp.cd > 0 then
          sp.cdUntil = GetTime() + sp.cd
          -- ★2026-12-12 04:2x：全技能成功时刻导出（dot_autopress 地板用，
          --   与 PBRMBLASTSUCC 同款——PBSTARCD 整秒跳变不可靠，回执账才稳）
          _G.PBRSUCCT = string.format("%s@%.1f", sp.label, GetTime())
        end
        return
      end
    end
  end
  for _, knownID in ipairs(MB.ids) do
    local ok, same = pcall(function() return spellID == knownID end)
    if ok and same then
      stats.cast = stats.cast + 1
      stats.mb = stats.mb + 1
      -- ★2026-12-08 v16：PBRMBCAST 回执计数（dot_autopress 消费增量判「按 8
      --   是否真的施放」——02:0x 三场实锤：键 8 连按 4-9 次零施法零反馈，
      --   2s 盲重试刷屏。计数器是 USCS 活通道上的确定性回执，/reload 后从 0
      --   重新计数，消费方只看增量不看绝对值）。
      _G.PBRMBCAST = (_G.PBRMBCAST or 0) + 1
      -- ★2026-12-07 v15：心爆也上玩家全局 CD 回执账（cd=5.5）。
      --   旧代码只计数不上账 → decide 里心爆恒可放 → 每 GCD 点名 8092
      --   → dot_autopress 连按（23:14:05-11 实测 4 发全落空）。
      -- ★2026-12-08 v17：自适应 CD 学习（第一性原理：不再假设时长）。
      --   成功=上界证据：本次成功前有过「还没准备好」拒绝 → 真 CD ≤
      --   本次与上次成功的间隔 → 收紧学习值；拒绝=下界（FAILED 分支）。
      --   两向夹逼收敛到服务器真值；初驽 5.5，下限 2.0，上限 40。
      local nowL = GetTime()
      if MB.lastSucc and MB.rejSince then
        local cand = nowL - MB.lastSucc
        if cand < (MB.learnedCd or 5.5) then
          MB.learnedCd = math.max(2.0, cand - 0.3)
        end
      end
      MB.lastSucc = nowL
      MB.rejSince = false
      _G.PBRMBCD_LEARN = string.format("%.1f", MB.learnedCd or 5.5)
      -- ★2026-12-12 01:2x：心爆成功时刻权威导出——PixelBridge 的 USCS handler
      --   被污染（spellID 机密 → MB_SET 查不到 → mbCastT 不刷新 → PBMBCD 假就绪），
      --   本帧干净（PBRCASTALL/PBRMBCAST 实证）。PBMBCD 改读本值。
      _G.PBRMBLASTSUCC = string.format("%.1f", nowL)
      if MB.cd and MB.cd > 0 then
        MB.cdUntil = nowL + (MB.learnedCd or MB.cd)
      end
      return
    end
  end
  -- 2026-11-19 诊断（记账断嫌疑）：SUCCEEDED 的 spellID 在本服可能是
  -- secret —— pcall 比较静默失败 → 永不记账且无任何痕迹。recSkip 只计
  -- 「确认是 secret」的（心爆/鞭笞等非 DoT 技能不匹配不算 skip）。
  local okS, sec = pcall(function()
    return isSecret and isSecret(spellID)
  end)
  if okS and sec then
    stats.recSkip = (stats.recSkip or 0) + 1
  end
  -- 决策归因兜底（非视觉路线）：spellID 匹配全失败时，拿最近 2.5s 内的
  -- DoT 决策当真值记账。GCD 冻结期间 decide 返回 nil（决策保持），归因
  -- 窗安全；明文场景不会走到这（主路径已 return）。一次归因只用一次。
  -- 已知边角（可接受，recAttr 计数供事后审计）：灭/心爆的施法若落在某
  -- DoT 决策后 2.5s 内（用户在痛页没按 R 反手打了灭），会误记成该 DoT
  -- 在位 18-30s——战斗中要等账过期才纠，最多漏补一轮；比永不记账强。
  --
  -- ★2026-12-01 待定（勿改语义）：实测 recAttr=175 vs dot=77，归因次数是
  -- 真匹配的 2 倍多，且观测到痛账 21→23→21 回跳（疑为归因重写满值）。
  -- 但 castAll=584 vs cast=140 表明 444 次 SUCCEEDED 未匹配上表——若本服
  -- spellID 恒为 secret / 不在 rank 表，归因兜底就是**唯一**记账路径，
  -- 此时削弱它会直接导致「痛疯狂重按」。已部署 SUCC: 诊断（:150-160）
  -- 等 spellID 原值/type/secret 实测后再定：
  --   若是明文且不在表 → 补 rank 表（根治），归因可保留
  --   若是 secret      → 归因是唯一路径，不能削弱，得换 castGUID 反查
  if lastDotDecision and (GetTime() - lastDotT) <= 2.5 then
    local sp = lastDotDecision
    lastDotDecision = nil
    stats.recAttr = (stats.recAttr or 0) + 1
    if ResolveDotDuration then
      local dur = ResolveDotDuration(sp.ids[1], sp)
      dotState.dots[sp.ids[1]] = { exp = GetTime() + dur, duration = dur }
    end
    -- ★2026-12-07 v14：归因路径同样上 CD 账（与主路径同款，目标无关）
    if sp.cd and sp.cd > 0 then
      sp.cdUntil = GetTime() + sp.cd
    end
  end
end

-- ═ 一键宏导入 ═════════════════════════════════════════════════════════
local function findMacro()
  if macroSlot and macroSlot > 0 then return macroSlot end
  if type(GetMacroIndexByName) ~= "function" then return nil end
  local ok, idx = pcall(GetMacroIndexByName, MACRO_NAME)
  if ok and type(idx) == "number" and idx > 0 then
    macroSlot = idx
  end
  return macroSlot
end

local function ensureMacro()
  if InCombatLockdown() then return false, "战斗锁定" end
  local idx = findMacro()
  local body = MACRO_BODY
  if idx then
    local ok = pcall(EditMacro, idx, nil, nil, body)
    return ok == true, ok and "updated" or "edit-failed"
  end
  if type(CreateMacro) ~= "function" then return false, "API缺失" end
  local ok, newId = pcall(CreateMacro, MACRO_NAME, 1, body)
  if ok and type(newId) == "number" and newId > 0 then
    macroSlot = newId
    return true, "created"
  end
  return false, "create-failed"
end

-- ═ Ask 模式（ForeverHub 官方封装）════════════════════════════════════
function isSecret(value)
  if _G.issecretvalue then
    local ok, r = pcall(_G.issecretvalue, value)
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

-- ═ 技能表 ═════════════════════════════════════════════════════════════
DOTS = {
  { label = "痛",       name = "暗言术：痛", ids = { 589, 594, 970, 992,
      10953, 10954, 10955, 10956, 10957, 48125, 48126, 48127 },
    dur = 18.0, cd = 0, cdUntil = 0 },
  { label = "噬灵瘟疫", name = "噬灵瘟疫",   ids = { 2944, 19276, 19277,
      19278, 19279, 19280 },
    dur = 24.0, cd = 24.0, cdUntil = 0 },
  { label = "吸血鬼拥抱", name = "吸血鬼拥抱", ids = { 15286, 15290,
      15291, 15292 },
    dur = 30.0, cd = 30.0, cdUntil = 0 },
}
-- 心爆：★2026-12-07 用户二次确认实值 CD=5.5s（旧注释「本服无真 CD／回执间隔仅 GCD」
--   已实测推翻——PBMBCD 亲眼 006→003 递减，且 dot_autopress 连按 4 发 8 全落空）。
--   cd 必须非 0，否则 SUCCEEDED 分支不会上 cdUntil → decide 视心爆恒就绪
--   → 每个 GCD 都点名 8092（本轮「567890 循环有问题」的第二案）。
MB = { label = "心爆", name = "心灵震爆", ids = { 8092, 8102, 8103, 8104,
  8105, 8106, 10945, 10946, 10947, 10948 }, cd = 5.5, cdUntil = 0,
  cdEps = 0.4, learnedCd = 8.0, lastSucc = nil, rejSince = false }
-- ★id 表修正（2026-12-07）：加 10793 ——（2026-12-11 22:2x 推翻）10793 实为
--   坐骑「条纹夜刃豹」施法 id（PBCASTDBG 二次实证：uscs id=10793,name=条纹夜刃豹）。
--   留它 = PBRMBCAST/学习值被骑马污染：脱战骑马时段计数 27→32 仍在涨实锤。
--   真心爆 id=10945/10946（PBMBFAIL sid=10946 实证；PixelBridge 05:2x 已同步排除）。
--   ★learnedCd 5.5→8.0：5.5 是被 10793 污染的间隔夹逼出来的偏小值（7s 间隔仍被
--   服务器拒实证）；8.0 对齐 PixelBridge PB_MB_CD（11-19 独立实测）。v17 自适应
--   会从干净数据重新收敛，8.0 只是重启先验。
--   ★10951 排除（2026-12-12 00:5x PBMBTDBG 铁证：sid=10951 nm=心灵之火！
--   23:4x 误当心爆补入 → 心火施法污染 mbCastT/PBRMBCAST → PBMBCD 假就绪跳变）。
--   心火施法 id 动态变（8914 家族特性），10951 是其现行值。真心爆=10946。

-- ═ v10 DoT 确定性状态机（DoTimer Forever 同款，单目标先行）══════════════
-- 架构（DoTimerForever.lua :1663-1703）：施法成功 → dots[baseID] =
-- { exp = GetTime()+duration, duration = duration }；每帧剩余 = exp - GetTime()
-- 纯减法零 API。战斗中 aura 读取全机密 → 不读目标，只记自己的账。
-- duration：硬编码基值（dur 字段）+ C_Spell.GetSpellDescription 天赋加成
-- 覆盖（DoTimer :219-258 思路：描述文本不加密；0.5~2.5 倍合理性闸门防解析
-- 翻车；pcall 包裹，解析失败回退基值）。
-- 多目标扩展位：dotStateBy[目标key] 按目标换入换出（PLAYER_TARGET_CHANGED），
-- 决策层只看 dotState，扩多目标只加扫描不改本层。
dotState = { key = nil, dots = {} }   -- dots[baseID] = { exp, duration }
local DOT_DUR_DESC_PATTERNS = {
  "在%s*(%d+)%s*秒内",           -- zhCN：…在 18 秒内造成…伤害
  "Lasts%s+(%d+)%s*sec",         -- enUS
  "for%s+(%d+)%s*sec",           -- enUS 变体
}
local descDurCache = {}   -- rankID → 解析后的时长（每 rank 只解析一次）
ResolveDotDuration = function(spellID, base)
  local baseDur = (base and base.dur) or 18.0
  local hit = descDurCache[spellID]
  if hit ~= nil then return hit end
  local dur = baseDur
  local ok, desc = pcall(function()
    if C_Spell and C_Spell.GetSpellDescription then
      return C_Spell.GetSpellDescription(spellID)
    elseif GetSpellDescription then
      return GetSpellDescription(spellID)
    end
    return nil
  end)
  if ok and type(desc) == "string" and desc ~= "" then
    -- DoTimer :228 同款：归一化不换行空格 + 折叠空白
    desc = desc:gsub("\194\160", " "):gsub("\226\128\175", " ")
               :gsub("%s+", " ")
    for _, pat in ipairs(DOT_DUR_DESC_PATTERNS) do
      -- 合理性闸门（DoTimer :247 同款：0.5~2.5 倍基值才采信）
      local n = tonumber(desc:match(pat))
      if n and n >= baseDur * 0.5 and n <= baseDur * 2.5 then
        dur = n
        break
      end
    end
  end
  descDurCache[spellID] = dur
  return dur
end


-- ═ v7 痛原生容器（Musca Auras 配方，2026-11-13 挖源定案）═══════════════
-- 与 PixelBridge v2.5 失败版的差异（每条都是 Musca 源码实证的差异点）：
--   ① 容器保持**可见**（v2.5 SetAlpha(0)+屏幕外 —— 容器不可见可能整组
--      不分配光环）；② AddAuraSlot 后补 SetAuraSlotEnabled(true)
--      （v2.5 从未调用）；③ SetUnit 后调 UpdateAllAuras()（v2.5 从未调）；
--   ④ includeSpellIDs 传 [id]=true 集合（v2.5 传数组）；⑤ 补
--      SetAuraProcessingPolicy(None) + SetAuraSlotSortMethod。
-- 瘟疫/拥抱不进容器（用户定案：都有 CD 兜着，驱散 gap 不值得扩；
-- 痛无 CD 才是驱散真正咬人的地方，只有它需要真值旗标）。
-- v9.3 Musca 颜色曲线阈值：剩余秒数低于此值 → 文字转黄（= 该续挂了）。
-- 取 4s：痛持续 18s，Python 侧 16s 窗口提前续挂；4s 给引擎判定留足余量，
-- 且曲线是 Step 型，只有跨越该点才变色，不受帧率抖动影响。
local PAIN_EXPIRE_AT = 4.0

local PAIN_IDSET = {}
for _, v in ipairs(DOTS[1].ids) do PAIN_IDSET[v] = true end

local painContInit  -- 前向声明（tgtEvents/regenEvents/boot 都要引用）

-- ═ v9.3 Musca 配方：SetDurationText 颜色曲线 ═══════════════════════════
-- 来源 tmp_ref/SecretAuraSingleRemaining.lua:88-107（Musca GPL-2.0，同类引擎
-- 实证可用）。原理：把「剩余时间」这个 secret 值交给引擎，由 C_CurveUtil 的
-- Step 曲线逐帧求值 → 插件只看到**颜色**，零 secret 运算。
-- 判据：剩余 < PAIN_EXPIRE_AT 秒 → 文字黄；否则青。
-- 幂等 + 可重试：initializeFrame 与 painContPoll 都会调，成功一次后不再动作。
-- 只在 initializeFrame 里绑的话，一次失败就永久失败（之后回调不再跑）。
local tryBindCurve

local function painContRebind()
  if not painCont then return end
  painSeen = nil   -- 换目标后旧旗标作废，等下一拍轮询刷新
  local okU = pcall(function()
    painCont:SetUnit("target")
    painCont:SetShown(true)
    painCont:SetEnabled(true)
    painCont:UpdateAllAuras()
  end)
  if not okU then painContErr = "rebind" end
end

tryBindCurve = function()
  if _G.PBRCurveBound then return end        -- 已成功绑定，不再重试
  if not painBtn or not painProbe then return end   -- 还没就绪
  if not (C_CurveUtil and C_CurveUtil.CreateColorCurve
          and Enum and Enum.LuaCurveType
          and Enum.DurationTextBindingProperty) then
    _G.PBRCurveErr = "api:missing"
    return
  end
  local okC, errC = pcall(function()
    local caption = painProbe.spinText
    if caption == nil then
      caption = painProbe:CreateFontString(nil, "OVERLAY")
      caption:SetPoint("CENTER")
      caption:SetFont("Fonts\\FRIZQT__.TTF", 14)
      painProbe.spinText = caption
    end
    local curve = C_CurveUtil.CreateColorCurve()
    curve:SetType(Enum.LuaCurveType.Step)
    -- Musca RemainingColorCurve 语义：Step 曲线在 [point_i, point_i+1)
    -- 区间取 point_i 的颜色。剩余 < 4s → 黄；>= 4s → 青。
    curve:AddPoint(0, CreateColor(1, 0.85, 0, 1))
    curve:AddPoint(PAIN_EXPIRE_AT, CreateColor(0, 0.9, 0.9, 1))
    -- Musca:93 同款顺序：先 ClearDurationText 再 SetDurationText。
    painBtn:ClearDurationText()
    local okS, errS = pcall(painBtn.SetDurationText, painBtn, caption, {
      textColor = {
        property = Enum.DurationTextBindingProperty.RemainingDuration,
        curve = curve,
      },
    })
    if not okS then
      error("SetDurationText:" .. tostring(errS))
    end
  end)
  -- 落盘诊断：成功记时刻，失败记原文。只记成功时刻会让「改了但没生效」
  -- 变成无声失败（pcall 吞掉一切）。
  if okC then
    _G.PBRCurveBound = GetTime()
    _G.PBRCurveErr = "-"
  else
    _G.PBRCurveErr = tostring(errC):sub(1, 200)
  end
end

painContInit = function()
  if painCont then return true end
  -- v8.7（官方源码 Gethe/wow-ui-source 实证）：
  -- ① DisableUntrustedLayoutScriptsTemplate 会把容器自己的 OnUpdate 也禁掉
  --   → MarkDirty 后 ProcessDirtyFlags 永不重跑 → 按钮显隐卡死。
  --   BigWigs 用这套 API 时根本不加此模板 → 去掉。
  -- ② SetAuraProcessingPolicy.None 也会阻断更新管线 → 用 Default。
  local okC, cont = pcall(CreateFrame, "AuraContainer", nil, UIParent,
    "CustomAuraContainerTemplate")
  local okT, tv = pcall(type, cont)
  if not okC or not okT or tv ~= "table" then
    painContErr = "create:" .. tostring(okC) .. "/" .. tostring(tv)
    return false
  end
  local okS = pcall(function()
    cont:SetSize(64, 22)
    -- 可见但避开解码网格（网格在 (16,16) 起 6 行）：放网格下方空白处
    cont:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 20, -230)
    cont:SetFrameStrata("LOW")
    cont:SetClipsChildren(false)
    cont:AddAuraSlot("PAIN", "HARMFUL", {
      candidateFilters = { includeSpellIDs = PAIN_IDSET },
      initializeFrame = function(button)
        painBtn = button
        pcall(function()
          button:EnableMouse(false)
          -- Musca 配方：按钮必须撞满容器，否则 0x0 不可见
          button:SetAllPoints(cont)
        end)
        -- v8 像素旗标（2026-11-15 /pbrpain 实证：按钮是 forbidden object，
        -- tainted 代码 14 条读通道全灭；但 initializeFrame 回调运行在
        -- 安全上下文里可建子帧——Musca 配方 CreateFrame("Frame", nil, button)。
        -- 子帧父=按钮 → 显隐由安全渲染路径自动跟随痛按钮；锚=PixelBridge
        -- 网格第 29 槽位（row5 col3 空槽），画纯青色块（0,230,230，网格 28 色
        -- 无此色、容差 12 撞不上）。Python find_cell 找青块 = 痛在位。
        local host = _G["PixelBridgeHost"]
        -- v8.4 诊断：initializeFrame 被调即写时间戳（区分「回调从未跑」和「OnUpdate 不触发」）
        _G.PBRInitFrameAt = GetTime()
        -- v9.3（2026-11-16）：计数 + 时间序列。容器每次为某个光环分配新按钮
        -- 都会调本回调 → 计数增长 = 容器确实在 populate；恒为 1 = 只在初始化
        -- 时建过一次，即「容器认定目标身上没有痛」。这比猜按钮可见性可靠。
        _G.PBRInitCount = (_G.PBRInitCount or 0) + 1
        _G.PBRInitLog = _G.PBRInitLog or {}
        if #_G.PBRInitLog < 20 then
          _G.PBRInitLog[#_G.PBRInitLog + 1] =
            string.format("%.1f", GetTime())
        end
        if painProbe == nil then
          pcall(function()
            if host == nil then painProbeErr = "probe:nohost" return end
            local f = CreateFrame("Frame", nil, button)
            -- v8.7：回到网格下方标准位（v8.6 屏幕中央仅诊断用）
            f:SetPoint("TOPLEFT", host, "TOPLEFT",
                       4 + 3 * (64 + 4), -(4 + 5 * (22 + 4)))
            f:SetSize(64, 22)
            local t = f:CreateTexture(nil, "OVERLAY")
            t:SetAllPoints(f)
            t:SetColorTexture(0, 230 / 255, 230 / 255, 1)
            -- v8.5 渲染旗标：SetScript 被 DisableUntrustedLayoutScriptsTemplate
            -- 禁掉（PBRInitFrameAt 有值但 OnUpdate 从未触发）→ 唯一剩下的
            -- 通道是引擎渲染本身：痛按钮隐藏时引擎连子帧一起不画。
            -- Python 端全屏找青块 = 痛在位。f:Show() 保留，脚本删除。
            f:Show()
            painProbe = f
            painProbeErr = "-"
          end)
          if painProbe == nil and painProbeErr == "-" then
            painProbeErr = "probe:create"
          end
        end
        -- ═ v9.3 Musca 配方：SetDurationText 颜色曲线 ═══════════════════
        -- 绑定逻辑抽成 tryBindCurve()，initializeFrame 与 painContPoll 都调：
        -- 只在 initializeFrame 里绑的话，一次失败就永久失败（之后回调不再跑）。
        tryBindCurve()
      end,
    })
    cont:SetAuraSlotFilterString("PAIN", "HARMFUL")
    cont:SetAuraSlotCandidateFilters("PAIN", { includeSpellIDs = PAIN_IDSET })
    cont:SetAuraSlotSortMethod("PAIN", AuraContainerSortMethod.Default,
                               AuraContainerSortDirection.Normal)
    cont:SetAuraSlotEnabled("PAIN", true)
    cont:SetUnit("target")
    cont:SetShown(true)      -- Musca 配方（Instances.Refresh）：可见+启用+刷新
    cont:SetEnabled(true)
    cont:UpdateAllAuras()
  end)
  if not okS then
    painContErr = "config"
    return false
  end
  painCont = cont
  painContErr = "-"
  return true
end

-- 每拍轮询按钮可见性（0.25s 决策粒度足够；HookScript 对原生模板按钮
-- 可能被 DisableUntrustedLayoutScriptsTemplate 拒掉，轮询不依赖它）。
local function painContPoll()
  if not painCont then return end
  -- v8.1：光环变化（痛挂上/驱散）不触发 PLAYER_TARGET_CHANGED，
  -- 只在换目标时 UpdateAllAuras 不够 → 每拍都刷新，让引擎重评按钮显隐。
  pcall(function()
    painCont:UpdateAllAuras()
  end)
  -- ═ v9.8 计数法（2026-11-16 网上插件生态实证的 secret-safe 通道）══════
  -- C_UnitAuras.GetUnitAuras(unit, "HARMFUL|PLAYER")：过滤在 C++ 层完成，
  -- 返回条数**非机密**（Amadeus 12a 指南 §GetUnitAuras：identifier 字段
  -- secret，但列表本身可迭代）。我们是暗牧，自己上的 HARMFUL 只有
  -- 痛/瘟疫/拥抱三个 DoT → 条数即三 DoT 的在位 bitmask 的弱判据：
  --   0 = 全缺（必补痛）；3 = 全在（打心爆）；1~2 = 部分（需区分哪个缺）
  -- 条数与 PAIN_COUNT_BIT 合用：配合每个 aura 的 auraInstanceID（明文）
  -- 可进一步用 GetAuraDuration 画条。这里先只落盘计数。
  local okC, cnt = pcall(function()
    local auras = C_UnitAuras.GetUnitAuras("target", "HARMFUL|PLAYER")
    if type(auras) ~= "table" then return -1 end
    local n = 0
    for _, _ in ipairs(auras) do n = n + 1 end
    return n
  end)
  _G.PBRHarmCount = (okC and type(cnt) == "number") and cnt or nil
  -- v9.3：曲线绑定重试。initializeFrame 里那次失败的话（例如 API 尚未就绪、
  -- 或当时按钮还没 populate），之后回调不再跑 → 必须靠这里兜底重试。
  -- tryBindCurve 内部幂等：已成功立即 return，故每拍调用零成本。
  pcall(tryBindCurve)
  -- v9.6（2026-11-16 实测定案）：alpha 判据也废弃。
  -- 实测：目标无痛（pbrtgtpain=False、skillmask=1 该补痛）时 GetAlpha 仍
  -- 返回 1 → 引擎靠 SetShown 控制显隐、从不改 alpha，恒为 1 无判别力。
  -- 至此插件侧所有读痛通道全部证伪：
  --   ① PBRPainBeat 心跳 —— 全文件零赋值，从未存在
  --   ② painProbe 青探针 —— forbidden object（GetWidth 直接抛错）+ 不绘制
  --   ③ painBtn IsShown/GetWidth/GetRect —— nil --[[ secret value ]]
  --   ④ painBtn GetAlpha —— 恒 1，无判别力
  -- 故 painSeen 恒为 nil（未知），第 28 格显示 "--"，决策退回 Python 侧
  -- 施法回执窗口（PAIN_WIN_PY=16s）。这不是待修 bug，是本客户端的能力边界。
  painSeen = nil
  painContErr = "nochannel"
  if not painBtn then
    painContErr = "nobtn"
  end
end

-- 痛在位判定 v7：原生容器旗标优先，未知/不可用退回 v5 回执窗口
local function painActive(now)
  if painCont and painSeen ~= nil then return painSeen end
  return now < painT
end



-- ═ CD 计时（2026-11-13 用户定案：GCD 完全不看）═══════════════════════
-- 不再用 GetSpellCooldown —— 它和 GCD/机密值搅在一起，是"还在判 GCD"的
-- 根源。CD 只由 CLEU SPELL_CAST_SUCCESS（命中确认）启动：sp.cdUntil =
-- now + sp.cd。提前按键被服务器施法容限排队，零风险。
local function cdLeftTxt(sp)
  local left = (sp.cdUntil or 0) - GetTime()
  if left <= 0 then return "无" end
  return string.format("%.1fs", left)
end

-- ═ 痛在位判定 v5（2026-11-13 现场采样后的定案）══════════════════════
-- build 70888（11月10日服务器更新）现场实证：本 build 上「在位」三路全灭
--   ① AuraSlot IsShown：容器/帧整体失效（本次采样 PixelBridge TGTDOT
--      恒 "--"，known==0；2026-11-11 的实证已随服务器更新过期）
--   ② CLEU spellId：战斗机密态 secret（PixelBridge 行397 注释自证）
--   ③ C_UnitAuras 直读：机密（/pbdiag tgtdot=3 实证）
-- 战斗中唯一可读通道 = UNIT_SPELLCAST_SUCCEEDED（spellID 明文，
-- stats.cast=45 佐证）。痛无真 CD → 施法回执记 16s 在位窗口
-- （痛实际持续 18s，16s 提前续挂不掉档）。
-- 换目标（PLAYER_TARGET_CHANGED，PixelBridge 同款实证事件）按目标恢复/
-- 记忆窗口（v5.1）：切回没掉档的目标不重补，新目标窗口为 0 立即补——
-- v2"切目标不补痛"（残留误判）与 v5"切回重补"（浪费一发）同时根治。
-- 代价（明确列出）：痛被驱散/抵抗时窗口虚挂最长 16s（回执不知道 miss）。

-- ═ 决策 v11（2026-11-16 用户定案：痛/瘟疫/心爆走 CD，灭走血量）═════════
-- CD 明文实证（SavedVariables mbCdRaw + C_Secrets.ShouldCooldownsBeSecret=false）：
--   startTime=0 duration=0 modRate=1 isActive=false isEnabled=true durIsSecret=false
-- v10 弃用 CD 的真因只是 GCD 混进 duration（README 事故五），故用
-- REAL_CD_MIN=3s 把 1.5s GCD 滤掉：duration<=3s 一律视为「无真 CD」。
-- 分工：瘟疫/拥抱 cd==持续时长（24/30s）→ CD 好≈到期，CD 即判据；
--       心爆本服无真 CD → 恒 ready（只受 GCD）；痛 CD=0 → CD 恒可放，
--       真值靠 dotState 回执账 + FAILED 清账（见 onCastEvent）。
local REAL_CD_MIN = 3.0

-- 剩余真 CD 秒数（0=可放）。读不到/无记录 → 0（宁可多按，施法容限排队）
local function spellCdLeft(ids)
  if type(C_Spell) ~= "table"
      or type(C_Spell.GetSpellCooldown) ~= "function" then
    return 0
  end
  for _, sid in ipairs(ids) do
    local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
    if ok and type(info) == "table" then
      local okS, st = pcall(function() return tonumber(info.startTime) end)
      local okD, du = pcall(function() return tonumber(info.duration) end)
      local okA, act = pcall(function() return info.isActive == true end)
      -- 2026-11-19 SV 实锤（last_err :569 attempt to compa）：tonumber(
      -- secret) 不抛错、原样返回 secret number，type() 也报 "number"——
      -- 两个检查都防不住，到比较才抛。比较本身也必须包 pcall。
      local okC, isReal = pcall(function()
        return type(st) == "number" and type(du) == "number"
            and du > REAL_CD_MIN
      end)
      if okS and okD and okA and act and okC and isReal then
        -- 2026-11-19：算术包 pcall（同 gcdActive，机密值合取即抛）
        local okL, left = pcall(function() return st + du - GetTime() end)
        if okL and type(left) == "number" and left > 0 then return left end
      end
    end
  end
  return 0
end

-- GCD 探测：痛(589)无真 CD，它的 CD 表项只反映 GCD——
-- isActive 且 duration<=REAL_CD_MIN 且未走完 → 正在 GCD。
-- 23:33:48 实战实证：1.5s 内连按 5/6/7/8，服务器一个 GCD 只消化一个，
-- 后三个全被吞（=「挂不上瘟疫/拥抱」）。故 GCD 期间冻结决策（导出 0），
-- 一拍一法术，全部落地。
local function gcdActive()
  -- v18：本地事件冻结（lastSelfCastT/busyUntil）与 API 判定取或。
  --   脱战/事件可达时 API 精确；战斗中 API 被机密值吞时事件兜底仍能防
  --   「GCD 里连按/冷却没好就切」。busyUntil 有 6s 上限，漏事件不冻死。
  --   v10.7：每个为真的原因都导出到 _G.PBRWhy，方便外部诊断“nxt=0 为什么”。
  local now = GetTime()
  if now - lastSelfCastT < SELFCAST_GCD_S then
    _G.PBRWhy = "selfcast-GCD"
    -- ★2026-12-12 03:3x：干净 GCD 剩余导出（dot_autopress 的 GCD 门换源——
    --   PixelBridge 的 PBGCD 依赖其被污染的 USCS handler，战斗中恒 000 假就绪）
    _G.PBRGCDLEFT = string.format("%03d", math.floor(
      math.min(SELFCAST_GCD_S, SELFCAST_GCD_S - (now - lastSelfCastT)) + 0.999))
    return true
  end
  if busyUntil > 0 and now < busyUntil and (now - busyFrom) < BUSY_MAX_S then
    -- ★2026-12-12 04:4x 病灶 A 修复：busy（引导）挡住最高优先级心爆 4s 实测
    --   （快照帧 51-54）——心爆 cdUntil 已过（瞬发可打断引导）→ 不挡，放行。
    local mbReady = ((MB.cdUntil or 0) + (MB.cdEps or 0)) <= now
    if mbReady then
      _G.PBRWhy = "busy- MB 抢占（引导打断放心爆）"
      return false
    end
    _G.PBRWhy = string.format("busy-%.1fs", busyUntil - now)
    _G.PBRGCDLEFT = "000"
    return true
  end
  if type(C_Spell) ~= "table"
      or type(C_Spell.GetSpellCooldown) ~= "function" then
    return false
  end
  local ok, info = pcall(C_Spell.GetSpellCooldown, 589)
  if ok and type(info) == "table" then
    -- 2026-11-19 夜战实证（last_err :563 attempt to compa）：字段合取后
    -- 直接算术，撞机密值把 decide 整个打断 → 决策卡死。逐字段 pcall，
    -- 哪个字段机密就只丢哪个，算术也包 pcall。
    local okA, act = pcall(function() return info.isActive == true end)
    if okA and act then
      local okS, st = pcall(function() return tonumber(info.startTime) end)
      local okD, du = pcall(function() return tonumber(info.duration) end)
      local okC2, isGcd = pcall(function()
        return type(st) == "number" and type(du) == "number"
            and du <= REAL_CD_MIN
      end)
      if okS and okD and okC2 and isGcd then
        local okU, left = pcall(function() return st + du - GetTime() end)
        if okU and type(left) == "number" and left > 0 then
          _G.PBRWhy = "API-GCD"
          return true
        end
      end
    end
  end
  _G.PBRGCDLEFT = "000"
  return false
end

-- CD 优先 + GCD 冻结：GCD 中 → nil（一拍一法术）；CD 没好 → 跳过该技能；
-- 三 DoT 都「CD 中或在位」→ 心爆；心爆真 CD 中 → nil。
local function decide(now)
  if gcdActive() then
    return nil
  end
  local dots = dotState.dots or {}
  -- ★2026-12-07 v15：CD 判据加「回执账」闸（cdUntil 是玩家全局、战斗中唯一活路）。
  --   旧版只看 spellCdLeft（C_Spell API）——战斗中它恒 secret/0 → 永远判「可放」
  --   → 三 DoT 全盘点名、心爆每 GCD 点名，dot_autopress 连按落空。
  --   现在：回执账还在 CD 里 → 直接跳过该技能（账比 API 可信）。
  --   两闸取「或」：账说在 CD 或 API 说在 CD，任一即视为不可放。
  local function onCd(sp)
    -- ★2026-12-08 v16：cdEps 释放余量（默认 0；心爆 0.4）。
    --   02:0x 三场实锤 3 次边界秒按压全落空（01:57:37 / 02:03:06 / 02:03:19
    --   都在倒数千分之一归零的那一秒内按下）：cdUntil 到期瞬间插件已视就绪，
    --   客户端实际 CD 还差零点几秒 → 按压被拒 → 无 SUCCEEDED → 2s 后再来。
    --   只影响 MB（cdUntil 本身由施法完成时刻起算，余量不叠加读条时间），
    --   DoT 24/30s 的 0.4s 无感知，故只给 MB 配 cdEps，其余不动。
    if ((sp.cdUntil or 0) + (sp.cdEps or 0) - now) > 0 then return true end
    return spellCdLeft(sp.ids) > 0
  end
  for _, sp in ipairs(DOTS) do
    if not onCd(sp) then
      local rec = dots[sp.ids[1]]
      if not rec or (rec.exp or 0) <= now then
        _G.PBRWhy = sp.label
        return sp
      end
    end
  end
  if onCd(MB) then
    _G.PBRWhy = "MB-CD"
    return nil        -- 心爆真 CD 中（回执账或 API 任一）：本拍不发
  end
  _G.PBRWhy = "MB"
  return MB
end

-- v10：HUD 从 dotState 读 DoT 剩余（旧 painT 通道退役，不再写 → 恒显示缺）
local function dotLeftTxt(base)
  local r = dotState.dots and dotState.dots[base]
  if not r then return "缺" end
  local left = (r.exp or 0) - GetTime()
  if left <= 0 then return "缺" end
  return string.format("%.0fs", left)
end
local function spellOnRealCd(ids)   -- v10 退役：保留定义（诊断/回滚用），决策不再调
  -- v9.9d（2026-11-16 实战抓虫）：战斗中 GetSpellCooldown 返回的 table 里
  -- startTime/duration 可能是机密值 —— 旧写法 tonumber(secret) 直接抛错，
  -- decide() 整个中断 → PBRNextSpellID 卡死在旧值（8092）→ 永远打心爆、
  -- DoT 永不决策。逐字段 pcall（PixelBridge pb_skill_cd_left 同款），
  -- 机密字段按"读不到"处理，绝不抛。
  local now = GetTime()
  for _, sid in ipairs(ids) do
    local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
    if ok and type(info) == "table" then
      local okS, st = pcall(function() return tonumber(info.startTime) end)
      local okD, du = pcall(function() return tonumber(info.duration) end)
      local okA, act = pcall(function() return info.isActive == true end)
      if okS and okD and okA and st ~= nil and du ~= nil then
        local left = 0
        if act and du > 0 and st > 0 then
          left = st + du - now
          if left < 0 then left = 0 end
        end
        if left > 2.0 then return true end   -- 真 CD：明确不可放
      end
    end
  end
  return false   -- 未知或只剩 GCD → 视为可放
end


-- ═ HUD（人看）════════════════════════════════════════════════════════
local hudFS = nil
local function updateHUD(inCombat)
  -- 2026-11-17 用户定案：HUD 关闭（界面绿字投诉）。
  -- ⚠ Lua 的 return 必须是块末语句 —— 后面不能跟死代码（630 行 'unexpected
  -- symbol near if' 事故），所以整段删干净，只留空函数体。
end

-- 痛判定 v5.1：施法回执 16s 在位窗口（painT）+ 按目标记忆（painMem，
-- 切回不重补）；瘟疫/拥抱 CD 是玩家全局（cdUntil）。

-- ═ 主循环 ═════════════════════════════════════════════════════════════
local lastEnsureRegsT = 0   -- 回执注册自愈节流（tickFunc 内 5s 一校验）
local function tickFunc()
  if not ENABLED then
    _G.PBRDotSecs = nil   -- 禁用不留陈旧秒数（消费端见 PixelBridge DOTSECS）
    _G.PBRWhy = "禁用"
    return
  end
  local now = GetTime()
  _G.PBRWhy = "-"   -- v10.7：每拍重置，防外部读到上一拍陈旧原因

  -- 回执注册自愈（2026-11-19 实证：reload 后 UNIT_SPELLCAST_SUCCEEDED
  -- 断注 → 施法回执不记账 → dotState 恒空、DS=000000）。原补挂点只有
  -- 登录与脱战（PLAYER_REGEN_ENABLED），regenEvents 自身也丢注册时
  -- 永不触发。改为 tickFunc 内 5s 一校验：ensureEventRegs 是全局函数
  -- （运行时调用无词法问题），IsEventRegistered 检查幂等。
  if now - lastEnsureRegsT >= 5 then
    lastEnsureRegsT = now
    pcall(function()
      if _G.ensureEventRegs then _G.ensureEventRegs() end
    end)
  end

  painContPoll()              -- v7：刷新原生容器痛旗标（painSeen）
  _G.PBRPainSeen = painSeen   -- 外显通道：PixelBridge 第 28 格读它
  -- v9.8（2026-11-16）：删除 nil→false 强转。原逻辑把「未知」伪装成「确认
  -- 无痛」→ Python 端 cpain 恒为 bool，v6 像素模板分支永远不可达。未知就
  -- 导 nil（28 格 "--"），Python 端自行兜底（回执窗口/像素模板/计数法）。

  if now - lastBeat >= 4 then
    lastBeat = now
    histN = histN + 1
    hist[histN] = histN .. ":心跳:" .. lastDecision .. ":" .. now
  end

  local inCombat = Ask(function() return UnitAffectingCombat("player") end) == true
  local hasTarget = Ask(function() return UnitExists("target") end) == true
  local targetDead = Ask(function() return UnitIsDead("target") end) == true

  -- ═ 一键宏导出（2026-11-12 单键半自动）：PBRNEXT 宏读 _G.PBRNextSpellID ═
  -- 无有效目标/未启用 → 0，宏按下不动作；有活目标 → 下一步技能的 id[1]。
  -- 2026-11-13：CD 全走回执自记（cdUntil），GetSpellCooldown 已删出决策
  -- 链；每拍照常决策导出，提前按键由服务器施法容限排队。
  if not ENABLED or not inCombat or not hasTarget or targetDead then
    _G.PBRNextSpellID = 0
  end

  if not inCombat then
    stats.nocom = stats.nocom + 1
    lastDecision = "脱战"
    _G.PBRWhy = "脱战"
  elseif not hasTarget then
    stats.notgt = stats.notgt + 1
    lastDecision = "无目标"
    _G.PBRWhy = "无目标"
  elseif targetDead then
    stats.dead = stats.dead + 1
    lastDecision = "目标已死"
    _G.PBRWhy = "目标已死"
  else
    -- v9.9d：decide 包 pcall。任何抛错 → 导出 0（不动作），绝不沿用
    -- 上一拍的旧值 —— 卡死在 8092 就是这轮「无脑心爆」的机制。
    local okD, sp = pcall(decide, now)
    if okD then
      _G.PBRNextSpellID = sp and sp.ids[1] or 0
      if sp then
        -- 决策归因记录（只记 DoT 族，MB 不记；SUCCEEDED 兜底用）
        for _, dsp in ipairs(DOTS) do
          if sp == dsp then
            lastDotDecision, lastDotT = dsp, now
            break
          end
        end
        lastDecision = sp.label .. "→宏"
        -- v10：决策变化才记 hist，防每拍刷；v11 起含「心爆 CD 待机」项
        if sp.label ~= lastHistLabel then
          histN = histN + 1
          hist[histN] = histN .. ":" .. sp.label .. ":决策:" .. now
          lastHistLabel = sp.label
        end
      else
        lastDecision = "-"          -- v11：心爆真 CD 中（decide 返回 nil）
        if lastHistLabel ~= "CD待机" then   -- 记一条，随后不再刷
          histN = histN + 1
          hist[histN] = histN .. ":CD待机:决策:" .. now
          lastHistLabel = "CD待机"
        end
      end
    else
      _G.PBRNextSpellID = 0
      lastErr = "decide:" .. tostring(sp):sub(1, 60)
      lastDecision = "E"
    end
  end

  -- v12（2026-11-19 用户定案）：DoT 剩余秒导出 → _G.PBRDotSecs，
  -- PixelBridge DOTSECS 格 SetText 透传，Python 按 8 位数字拆 4 段。
  -- 痛本服无真 CD（F_cd_589 dur=0 实证），GetSpellCooldown 对痛恒 0 ——
  -- 三个 DoT 的剩余全部取自 dotState 回执账（SUCCEEDED 记 exp，纯减法
  -- 零 API）。脱战 oocVerify 清账 → 自然归 0；无记录 = 00。
  do
    local nowD = GetTime()
    local dts = dotState and dotState.dots or {}
    local parts = {}
    -- ★2026-12-07 v14：瘟疫/拥抱段改玩家全局 CD 账（cdUntil，SUCCEEDED 上账），
    --   痛段保留 dotState（在位语义，痛无 CD）。
    --   根因（07:31 战斗实证）：旧取值走 dotState（按目标记账）——目标死亡/
    --   切换瞬间换空账 → PBRDotSecs 假就绪 → rotator 翻到冷却中的技能页
    --   → 按 R 无反应（"还是卡"根因）。CD 与目标无关，不该跟账走。
    local function dotLeft(base)
      local rec = dts[base]
      local left = 0
      if rec and (rec.exp or 0) > nowD then
        local okL, l = pcall(function() return math.floor(rec.exp - nowD) end)
        left = (okL and type(l) == "number") and l or 0
        if left > 99 then left = 99 end
        if left < 0 then left = 0 end
      end
      return left
    end
    local function cdLeft(sp)
      local left = (sp.cdUntil or 0) - nowD
      if left < 0 then left = 0 end
      if left > 99 then left = 99 end
      return math.floor(left)
    end
    parts[#parts + 1] = string.format("%02d", dotLeft(589))      -- 痛（在位）
    parts[#parts + 1] = string.format("%02d", cdLeft(DOTS[2]))   -- 瘟疫（CD 账）
    parts[#parts + 1] = string.format("%02d", cdLeft(DOTS[3]))   -- 拥抱（CD 账）
    -- v13 已回滚（2026-11-19 实证：灭段接入后 PBRDotSecs 冻结恒 888，
    -- 拥抱 8s 跨越战斗/脱战静止 20 分钟 —— spellCdLeft 对 1309595 的
    -- 调用进了关键路径即冻结 tickFunc 导出块）。灭 CD 改由 PixelBridge
    -- 格 fn 自己拼第 4 段（DOTSECS 仍是 8 位，前 6 位来自本导出）。
    _G.PBRDotSecs = table.concat(parts)
  end

  pcall(updateHUD, inCombat)
end

local function tickWrapped()
  local okT, errT = pcall(tickFunc)
  if not okT then
    tainted = true
    lastErr = tostring(errT):sub(1, 70)
    stats.err = stats.err + 1
  end
end

local castEvents = CreateFrame("Frame")
pcall(function()
  castEvents:RegisterEvent("UNIT_SPELLCAST_SUCCEEDED")
  -- v10：DoTimer 归因旁证链（SENT/START/STOP/FAILED/INTERRUPTED，见上）
  castEvents:RegisterEvent("UNIT_SPELLCAST_SENT")
  castEvents:RegisterEvent("UNIT_SPELLCAST_START")
  castEvents:RegisterEvent("UNIT_SPELLCAST_STOP")
  castEvents:RegisterEvent("UNIT_SPELLCAST_FAILED")
  castEvents:RegisterEvent("UNIT_SPELLCAST_INTERRUPTED")
  -- v18：引导独立通道；Mind Flay 等引导不走 UNIT_SPELLCAST_STOP。
  castEvents:RegisterEvent("UNIT_SPELLCAST_CHANNEL_START")
  castEvents:RegisterEvent("UNIT_SPELLCAST_CHANNEL_STOP")
end)
castEvents:SetScript("OnEvent", function(_, event, unit, a, b, c)
  local ok, err = pcall(onCastEvent, event, unit, a, b, c)
  if not ok then
    lastErr = tostring(err):sub(1, 70)
    stats.err = stats.err + 1
    -- ★2026-12-12 插桩：handler 异常导出（定案 USCS 断注/抛错分歧）
    _G.PBRERR = "evt=" .. tostring(event) .. " err=" .. tostring(err):sub(1, 60)
  end
end)

-- ═ CLEU 命中确认回执（纠错旁路）══════════════════════════════════════
-- UNIT_SPELLCAST_SUCCEEDED 在 miss 时也照发 → CD 可能早启动。
-- CLEU SPELL_MISSED/ABSORBED 时清零纠错。
-- ⚠ 战斗机密态 CLEU spellId 是 secret（PixelBridge 行397 实证注释：
-- 「位永远累积不起来」；旧会话 stats.ok=0/err=0 佐证）→ 本旁路在
-- 战斗中恒不匹配（无害），CD 主通道是 UNIT_SPELLCAST_SUCCEEDED
-- （战斗中实证可读，stats.cast=45 佐证）。脱战时 CLEU 可读，仍有效。
local function onCLEU()
  -- sourceGUID 可能是机密值（比较即抛），destGUID == 目标GUID pcall 比对。
  -- 参数位：2子事件 8destGUID 12spellId → pcall 后 3/9/13。
  local okE, _, sub, _, _, _, _, _, dg, _, _, _, spellId =
    pcall(CombatLogGetCurrentEventInfo)
  if not okE then return end
  if sub ~= "SPELL_CAST_SUCCESS" and sub ~= "SPELL_MISSED"
      and sub ~= "SPELL_ABSORBED" then
    return
  end
  local okT, tg = pcall(UnitGUID, "target")
  if not okT or tg == nil then return end
  local okC2, onTarget = pcall(function() return dg == tg end)
  if not okC2 or not onTarget then return end
  for _, sp in ipairs(DOTS) do
    for _, knownID in ipairs(sp.ids) do
      local okC, same = pcall(function() return spellId == knownID end)
      if okC and same then
        if sub == "SPELL_CAST_SUCCESS" then
          if sp.cd and sp.cd > 0 then sp.cdUntil = GetTime() + sp.cd end
          stats.ok = stats.ok + 1
        else
          sp.cdUntil = 0
          stats.miss = (stats.miss or 0) + 1
        end
        return
      end
    end
  end
end

local cleuEvents = CreateFrame("Frame")
cleuEvents:RegisterEvent("COMBAT_LOG_EVENT_UNFILTERED")
cleuEvents:SetScript("OnEvent", function()
  local ok, err = pcall(onCLEU)
  if not ok then
    lastErr = tostring(err):sub(1, 70)
    stats.err = stats.err + 1
  end
end)

-- ═ v9.9g 脱战 DoT 校正（DoTimer Forever 同款移植）══════════════════════
-- 来源：tmp_ref/dtsrc/DoTimerForever/DoTimerForever.lua:1174-1219
--   （AURA_FILTER="HARMFUL|PLAYER"，逐槽 GetAuraDataByIndex，读不到一律保守）。
-- 事实基础（双实测）：战斗中 C_UnitAuras 全被 Secret Values 封锁
-- （"Auras cannot be accessed when secret while tainted"）；**脱战后**敌方
-- debuff 明文可读（aurasBeSecret=false，本服 harmCount 探针证实）。
-- → 脱战拿真值校正回执状态机：缺的 DoT 清掉计时，读到的一律不动。
-- 沙箱纪律：本服裸调 C_UnitAuras 可能被拦 → **全部调用包 pcall**（Ask 同款）。
local OOC_AURA_FILTER = "HARMFUL|PLAYER"
local OOC_RECENT_CAST = 2.0  -- 同 DoTimer RECENT_CAST：脱战瞬间最后一发可能
                             -- 还在飞行中未落地，2s 内不判缺失（防误清）

-- rank id → base id（589/2944/15286）。ResolveBaseID 的本服简化版：
-- DOTS 已含三族全部 rank id，命中即归族；不命中的光环与本插件无关（不记）。
local DOT_ID_TO_BASE = {}
for _, sp in ipairs(DOTS) do
  for _, id in ipairs(sp.ids) do DOT_ID_TO_BASE[id] = sp.ids[1] end
end

-- 目标身上属于三族的 DoT base 集合 {baseID=true}；任何异常返回 nil（放弃）
local function ReadPlayerDebuffs(unit)
  if type(C_UnitAuras) ~= "table"
      or type(C_UnitAuras.GetAuraDataByIndex) ~= "function" then
    return nil
  end
  local present = {}
  for i = 1, 40 do
    local okA, aura = pcall(C_UnitAuras.GetAuraDataByIndex, unit, i, OOC_AURA_FILTER)
    if not okA then return nil end        -- API 抛错（taint/机密）→ 整体放弃
    if aura == nil then break end         -- 槽位耗尽
    local okS, sec = pcall(isSecret, aura.spellId)
    if not okS or sec then return nil end -- 机密 id → 放弃（不猜）
    local base = DOT_ID_TO_BASE[aura.spellId]
    if base then present[base] = true end
  end
  return present
end

-- 最近一次校正结果（/pbrpain 落盘展示）
local oocState = { runs = 0, n = 0, pain = "?", plague = "?", embrace = "?",
                   cleared = "-", err = "-" }

local function VerifyDotsOutOfCombat()
  -- 双闸：仅真脱战执行（战斗锁定 + 玩家战斗旗标）
  local okL, lock = pcall(InCombatLockdown)
  if not okL or lock then return end
  local okC, aff = pcall(UnitAffectingCombat, "player")
  if not okC or aff then return end
  local okT, has = pcall(UnitExists, "target")
  if not okT or not has then return end
  local okD, dead = pcall(UnitIsDead, "target")
  if okD and dead then return end   -- 尸体必掉 debuff，不据此清（同 DoTimer IsDeadUnit）

  local present = ReadPlayerDebuffs("target")
  if type(present) ~= "table" then
    oocState.err = "read-fail"      -- 读失败：什么都不改（绝不误清）
    return
  end
  oocState.err = "-"
  oocState.runs = oocState.runs + 1
  local n = 0
  for _ in pairs(present) do n = n + 1 end
  oocState.n = n
  oocState.pain = present[589] and "在" or "缺"
  oocState.plague = present[2944] and "在" or "缺"
  oocState.embrace = present[15286] and "在" or "缺"

  local now = GetTime()
  local cleared = {}
  -- 痛：589 系不在 → 清 16s 窗口 + 当前目标名的记忆项（2s 守卫见上）
  if not present[589] and painT > 0
      and now - (painT - PAIN_WINDOW) >= OOC_RECENT_CAST then
    painT = 0
    cleared[#cleared + 1] = "痛"
    pcall(function()
      local nm = UnitName("target")
      if nm ~= nil then painMem[nm] = nil end
    end)
  end
  -- 瘟疫/拥抱：cdUntil 已是玩家全局 CD 账（v14 起为导出源），目标身上在不在
  --   都不动它——被驱散 ≠ CD 重置，清了就是假就绪。oocVerify 只对 dotState
  --   在位账做校正（下方），CD 账到期自然归零。
  -- v10：脱战对账同步到 dotState —— 缺的 base 从状态机删掉（下一拍决策即补）。
  -- 回执时刻 = exp - duration，同 OOC_RECENT_CAST 守卫（最后一发在飞行中不误清）。
  local dotCleared = 0
  for base, rec in pairs(dotState.dots) do
    if not present[base] then
      local setAt = (rec.exp or 0) - (rec.duration or 0)
      if now - setAt >= OOC_RECENT_CAST then
        dotState.dots[base] = nil
        dotCleared = dotCleared + 1
      end
    end
  end
  oocState.dotCleared = dotCleared
  oocState.cleared = #cleared > 0 and table.concat(cleared, "+") or "无"
end

local function oocVerifyWrapped()
  local ok, err = pcall(VerifyDotsOutOfCombat)
  if not ok then
    lastErr = "ooc:" .. tostring(err):sub(1, 50)
    stats.err = stats.err + 1
  end
end


-- 换目标 → 恢复该目标的痛窗口（v5.1 按目标记忆）：
--   记忆命中且未掉档 → 不重补；新目标/窗口已过 → 0（下一拍立即补）。
-- 键 = UnitName（GUID 实测战斗中机密）。名字也机密（读/比较/索引抛错）
-- → 保守清零退化为 v5 单槽。同名怪共用槽：最多 16s 晚补（非漏补）。
-- PLAYER_TARGET_CHANGED 是 PixelBridge 实证事件（tgtSeq++/tgtDot=0）。
local tgtEvents = CreateFrame("Frame")
tgtEvents:RegisterEvent("PLAYER_TARGET_CHANGED")
tgtEvents:SetScript("OnEvent", function()
  tgtSeq = tgtSeq + 1
  -- v10：换目标 → dotState 换入换出（DoTimer activeTargets 按目标记忆同款）。
  -- 键 = 目标名（战斗中可读实证，v5.1 同款）→ 名字机密退化为 tgtSeq 序号。
  local okK, nk = pcall(function()
    if dotState.key ~= nil then dotStateBy[dotState.key] = dotState end
    local n = UnitName("target")
    if type(n) == "string" and n ~= "" then return "n:" .. n end
    return nil
  end)
  local newKey = (okK and type(nk) == "string") and nk or ("s:" .. tgtSeq)
  local saved = dotStateBy[newKey]
  dotState = saved or { key = newKey, dots = {} }
  dotState.key = newKey
  -- v5.1 痛窗口记忆（旧机制，保留兼容）
  local ok, err = pcall(function()
    local n = UnitName("target")
    if n ~= nil then
      painT = painMem[n] or 0
    else
      painT = 0
    end
  end)
  if not ok then
    painT = 0
    lastErr = "tgtmem:secrecy"
    stats.err = stats.err + 1
  end
  -- v7：换目标 → 容器重绑 + 旗标作废（原生容器跟踪真实光环实例，
  -- 不认名字，同名怪各自独立判定）。容器没建出来就这里补建。
  painContInit()
  painContRebind()
end)
-- 补注册器：战斗中 /reload 时 RegisterEvent 会被 ADDON_ACTION_FORBIDDEN
-- 静默拦掉（监听死亡、加载照常）——登录后和每次脱战都校验补挂。
local ensureEventRegs  -- 前向声明（regenEvents 的 OnEvent 要先引用）
local regenEvents = CreateFrame("Frame")
pcall(function() regenEvents:RegisterEvent("PLAYER_REGEN_ENABLED") end)
regenEvents:SetScript("OnEvent", function()
  pcall(function() painMem = {} end)     -- 脱战清记忆，防膨胀
  pcall(function() dotStateBy = {} end)  -- v10：脱战清目标态记忆（当前目标交 oocVerify 对账）
  oocVerifyWrapped()   -- v9.9g：脱战瞬间光环转明文 → 立即校正一次
  if ensureEventRegs then ensureEventRegs() end
  painContInit()   -- 脱战后补建容器（若此前创建失败）
end)
function ensureEventRegs()
  pcall(function()
    for _, fe in ipairs({
      { castEvents,  "UNIT_SPELLCAST_SUCCEEDED" },
      { castEvents,  "UNIT_SPELLCAST_SENT" },
      { castEvents,  "UNIT_SPELLCAST_START" },
      { castEvents,  "UNIT_SPELLCAST_STOP" },
      { castEvents,  "UNIT_SPELLCAST_FAILED" },
      { castEvents,  "UNIT_SPELLCAST_INTERRUPTED" },
      -- v18：引导独立通道；漏补会导致 Mind Flay 冻结整场静默失效。
      { castEvents,  "UNIT_SPELLCAST_CHANNEL_START" },
      { castEvents,  "UNIT_SPELLCAST_CHANNEL_STOP" },
      { tgtEvents,   "PLAYER_TARGET_CHANGED" },
      { cleuEvents,  "COMBAT_LOG_EVENT_UNFILTERED" },
      { regenEvents, "PLAYER_REGEN_ENABLED" },
    }) do
      if not fe[1]:IsEventRegistered(fe[2]) then
        fe[1]:RegisterEvent(fe[2])
      end
    end
  end)
end

-- ═ 自诊断 ═════════════════════════════════════════════════════════════
local function diagnostics()
  local okD, _ = pcall(function()
  print("=== PBRotate v11-gcd 自诊断 ===")
  -- 安全取值：pcall(func) 返回 (true, v) 或 (false, err)，只取 v
  local function safeV(func, alt)
    local ok, v = pcall(func)
    return ok and tostring(v) or ("ERR:" .. tostring(v):sub(1, 30))
  end
  print("  ENABLED = " .. tostring(ENABLED) .. "  tainted = " .. tostring(tainted))
  print("  宏体 = " .. MACRO_BODY)
  print("  痛在位(窗口) = " .. safeV(function() return GetTime() < painT end))
  print("  探针帧 = " .. tostring(painProbe ~= nil)
        .. "  探针错误 = " .. tostring(painProbeErr)
        .. "  容器 = " .. tostring(painCont ~= nil)
        .. "  按钮 = " .. tostring(painBtn ~= nil)
        .. "  旗标 = " .. tostring(painSeen)
        .. "  错误 = " .. tostring(painContErr))
  end)
  if not okD then print("  [diagnostics 抛错]") end
  -- v8.2：按钮显隐直接看探针帧（普通帧，可读），不碰 forbidden 按钮
  -- v8.3：探针帧读写都 forbidden → 改看心跳时间戳
  local beat = _G.PBRPainBeat
  local initAt = _G.PBRInitFrameAt
  print("  心跳 PBRPainBeat = " .. tostring(beat)
        .. "  (现在 " .. tostring(GetTime()) .. ")")
  print("  PBRInitFrameAt = " .. tostring(initAt)
        .. "  探针帧=" .. tostring(painProbe ~= nil)
        .. "  探针错误=" .. tostring(painProbeErr))
  for _, sp in ipairs(DOTS) do
    print("  " .. sp.label .. " CD剩 = " .. cdLeftTxt(sp))
  end
  print("  心爆 CD剩 = " .. cdLeftTxt(MB))
  print("  PBRNextSpellID = " .. tostring(_G.PBRNextSpellID))
  print("  lastDecision = " .. lastDecision .. "  lastDirect = " .. lastDirect)
  -- 身份通道探针（战斗中选个怪按 /pbrf）：~= nil 撞机密会抛 → ok=false
  -- = 该通道被服务器加密，按目标记忆不可用（退化单槽）。
  print("  名字可读 = " .. tostring(pcall(function() return UnitName("target") ~= nil end)))
  print("  GUID可读 = " .. tostring(pcall(function() return UnitGUID("target") ~= nil end)))
  -- 逐法术光环保密级 + 按ID直查目标光环（正式服 Secret Values 官方通道）
  -- 保密级 0=NeverSecret 1=AlwaysSecret 2=ContextuallySecret：
  --   级别 0 且 目标身上=在/无 → 直接读 dot 成立（真正解法）
  --   级别 1/2 → 该法术光环被加密，GetUnitAuraBySpellID 静默返回空
  local SU = (C_Secrets and C_Secrets.GetSpellAuraSecrecy)
    or (C_SecretUtil and C_SecretUtil.GetSpellAuraSecrecy)
  if SU then
    local _, sw = pcall(C_Secrets.ShouldAurasBeSecret or function() return "?" end)
    print("  光环整体加密 = " .. tostring(sw))
    for _, id in ipairs(DOTS[1].ids) do
      local _, lv = pcall(SU, id)
      local okA, aura = pcall(C_UnitAuras.GetUnitAuraBySpellID, "target", id)
      local okT, t = pcall(type, aura)
      local present = (okA and okT) and (t == "table" and "在" or "无") or "?"
      print("  痛ID" .. id .. " 保密级=" .. tostring(lv)
            .. " 目标身上=" .. present .. (okA and "" or "(查询抛错)"))
    end
  else
    print("  C_Secrets.GetSpellAuraSecrecy 不可用")
  end
  local okN, ids = pcall(C_UnitAuras.GetUnitAuraInstanceIDs, "target", "HARMFUL")
  -- 记忆状态：条目数 + 当前目标是否命中（名字战斗中可读，应能命中）
  local mN = 0
  pcall(function() for _ in pairs(painMem) do mN = mN + 1 end end)
  local hit = "无目标"
  pcall(function()
    local n = UnitName("target")
    if n ~= nil then hit = tostring(painMem[n] ~= nil) end
  end)
  print("  痛记忆条数 = " .. mN .. "  当前目标命中 = " .. hit)
  local desc = "查询抛错"
  if okN and type(ids) == "table" then desc = tostring(#ids) end
  print("  目标debuff槽数 = " .. desc)
  print("  issecretvalue = " .. type(_G.issecretvalue))
  -- 目标框 debuff 按钮（暴雪自渲染路径，11/10 更新后是否存活未知）
  for i = 1, 8 do
    local b = _G["TargetFrameDebuff" .. i]
    if b then
      local okS, sh = pcall(function() return b:IsShown() end)
      local okT, tx = pcall(function()
        return (b.icon and b.icon:GetTexture()) or b:GetTexture()
      end)
      print("  TargetFrameDebuff" .. i .. " shown="
            .. (okS and tostring(sh) or "err")
            .. " tex=" .. (okT and tostring(tx) or "机密"))
    end
  end
  local cur, mx = 0, 0
  pcall(function() cur, mx = UnitHealth("target") or 0, UnitHealthMax("target") or 0 end)
  print("  当前目标血量 = " .. tostring(cur) .. "/" .. tostring(mx)
        .. "  lastErr = " .. tostring(lastErr))
  print("  施放 " .. stats.cast .. " 成功 " .. stats.ok
        .. " 被拦 " .. stats.blocked .. "  hist = " .. histN)
end

-- ═ 启动 ═══════════════════════════════════════════════════════════════
local boot = CreateFrame("Frame")
boot:RegisterEvent("PLAYER_LOGIN")
boot:SetScript("OnEvent", function()
  if type(PBRotateDB) == "table" and PBRotateDB.macro_mode ~= nil then
    MACRO_MODE = PBRotateDB.macro_mode and true or false
  end
  print("|cff00ff00[PBRotate v11-gcd]|r 已加载（缺什么补什么：痛→瘟疫→拥抱→心爆，"
        .. "单键分发；DoT 真值=DoTimer 式确定性状态机 v10）")
  local okM, why = ensureMacro()
  print("[PBRotate] PBRNEXT 宏 = " .. tostring(okM) .. ":" .. tostring(why))
  local hu = CreateFrame("Frame", "PBRotateHUDF", UIParent)
  hu:SetFrameStrata("FULLSCREEN_DIALOG")
  hu:SetWidth(1); hu:SetHeight(1)
  hu:SetPoint("TOP", UIParent, "TOP", 0, -85)
  hudFS = hu:CreateFontString(nil, "OVERLAY", "GameFontNormal")
  hudFS:SetPoint("TOP", hu, "TOP", 0, 0)
  hudFS:SetTextColor(0, 1, 0.4, 1)
  hudFS:SetText("PBR v11-gcd ...")
  hu:Hide()   -- 2026-11-17 用户定案：HUD 关闭

  ensureEventRegs()   -- 战斗中 reload 被拦的监听在此补挂
  painContInit()      -- v7：登录即建原生痛容器（详见 painContInit 注释）

  if C_Timer.NewTicker then
    C_Timer.NewTicker(TICK, tickWrapped)
    C_Timer.NewTicker(5, oocVerifyWrapped)   -- v9.9g：5s 低频双保险
  else
    local uf = CreateFrame("Frame")
    local acc, accV = 0, 0
    uf:SetScript("OnUpdate", function(_, dt)
      acc = acc + dt
      if acc >= TICK then acc = 0 tickWrapped() end
      accV = accV + dt
      if accV >= 5 then accV = 0 oocVerifyWrapped() end   -- v9.9g 兜底
    end)
  end
  started = true
end)

-- 落盘
local sv = CreateFrame("Frame")
sv:RegisterEvent("PLAYER_LOGOUT")
sv:SetScript("OnEvent", function()
  -- 2026-11-16：painProbe 由 /pbrpain 即时写入，必须跨这次整表覆盖保留，
  -- 否则 /pbrpain 之后任何一次 /reload 都会把它冲掉（实测复现）。
  local keepProbe = PBRotateDB and PBRotateDB.painProbe
  PBRotateDB = {
    _t = time(),
    stats = stats, hist = hist, hist_total = histN,
    last_decision = lastDecision, last_err = lastErr,
    enabled = ENABLED, macro_mode = MACRO_MODE,
    started = started, tainted = tainted, last_direct = lastDirect,
    painProbe = keepProbe,
  }
end)

-- ═ painBtn 读通道摸底（/pbrpain）════════════════════════════
-- 背景：/pbrf 实证 painContPoll 里 pcall(painBtn.IsShown, painBtn)
-- 抛错（错误=poll:false/string，原文被丢弃）。本探针逐通道 pcall，
-- 抛错原文全保留，定位哪条读法活着（IsVisible/GetAlpha/位置…）。
SLASH_PBRPAIN1 = "/pbrpain"
SlashCmdList["PBRPAIN"] = function()
  print("=== painBtn 通道摸底 ===")
  -- 2026-11-16：结论同时落盘 PBRotateDB.painProbe —— 聊天框可能被隐藏/
  -- 被任务面板占满，截图转写已多次失败；SavedVariables 是纯文本可 grep。
  -- /pbrpain 后 /reload（或退出）即可在 WTF 目录读到。
  local out = { _t = time(), now = GetTime(), rows = {} }
  local function rec(label, ok, v)
    out.rows[#out.rows + 1] = {
      k = label, ok = ok,
      v = (function() local o, s = pcall(tostring, v)
                     return o and s or "?" end)(),
    }
  end
  if not painBtn then
    rec("painBtn", false, "nil")
    rec("painCont", true, tostring(painCont))
    rec("painContErr", true, tostring(painContErr))
    PBRotateDB = PBRotateDB or {}
    PBRotateDB.painProbe = out
    print("  按钮 = nil（容器=" .. tostring(painCont)
          .. " err=" .. tostring(painContErr) .. "）")
    print("  已写入 PBRotateDB.painProbe（/reload 后落盘）")
    return
  end
  local probes = {
    { "IsShown",       function() return painBtn:IsShown() end },
    { "IsVisible",     function() return painBtn:IsVisible() end },
    { "GetAlpha",      function() return painBtn:GetAlpha() end },
    { "GetLeft",       function() return painBtn:GetLeft() end },
    { "GetTop",        function() return painBtn:GetTop() end },
    { "GetWidth",      function() return painBtn:GetWidth() end },
    { "GetHeight",     function() return painBtn:GetHeight() end },
    { "GetRect",       function() return painBtn:GetRect() end },
    { "GetName",       function() return painBtn:GetName() end },
    { "GetObjectType", function() return painBtn:GetObjectType() end },
    { "IsProtected",   function() return painBtn:IsProtected() end },
    { "IsForbidden",   function() return painBtn:IsForbidden() end },
    { "GetParent",     function() return painBtn:GetParent() end },
    { "GetFrameLevel", function() return painBtn:GetFrameLevel() end },
  }
  for _, p in ipairs(probes) do
    local label, fn = p[1], p[2]
    local ok, v = pcall(fn)
    rec(label, ok, v)
    if ok then
      print("  " .. label .. " = " .. tostring(v))
    else
      print("  " .. label .. " 抛错: " .. tostring(v))
    end
  end
  -- 抛错调用栈（定性：安全环境拦 vs 机密值污染 vs 方法缺失）
  local okS, vS = pcall(function() return painBtn:IsShown() end)
  if not okS then
    print("  抛错原文: " .. tostring(vS))
    if debugstack then print("  栈: " .. tostring(debugstack(2, 4))) end
  end
  -- 容器自身可见性（按钮不可读时容器层也许可读）
  if painCont then
    local okC, cs = pcall(function() return painCont:IsShown() end)
    rec("contIsShown", okC, cs)
    print("  容器 IsShown = " .. (okC and tostring(cs)
          or ("抛错: " .. tostring(cs))))
    -- 2026-11-16：容器尺寸是青探针变 1x1 的头号嫌疑（按钮 GetWidth=1）。
    -- initializeFrame 可能在容器 SetSize 生效前就跑，SetAllPoints 锁死 0x0。
    local okW, cw = pcall(function() return painCont:GetWidth() end)
    local okH, chh = pcall(function() return painCont:GetHeight() end)
    rec("contWidth", okW, cw)
    rec("contHeight", okH, chh)
    print("  容器尺寸 = " .. tostring(okW and cw or "?")
          .. " x " .. tostring(okH and chh or "?"))
  end
  -- 青探针帧：存在性 + 实际尺寸 + 是否被父按钮压成 1x1
  rec("painProbeExists", true, tostring(painProbe ~= nil))
  rec("painProbeErr", true, tostring(painProbeErr))
  if painProbe then
    local okPW, pw = pcall(function() return painProbe:GetWidth() end)
    local okPH, ph = pcall(function() return painProbe:GetHeight() end)
    local okPR, pr = pcall(function() return painProbe:GetRect() end)
    rec("probeWidth", okPW, pw)
    rec("probeHeight", okPH, ph)
    rec("probeRect", okPR, pr)
    -- 2026-11-16：GetRect 只返回第一个值（left）。青块找不到时首先要排除
    -- 「画到别处去了」——UI scale、PixelBridgeHost 是否可见都会改坐标。
    local okL, pl = pcall(function() return painProbe:GetLeft() end)
    local okT, pt = pcall(function() return painProbe:GetTop() end)
    local okS, ss = pcall(function() return painProbe:GetEffectiveScale() end)
    local okSh, sh = pcall(function() return painProbe:IsShown() end)
    rec("probeLeft", okL, pl)
    rec("probeTop", okT, pt)
    rec("probeScale", okS, ss)
    rec("probeIsShown", okSh, sh)
    local okU, us = pcall(function() return UIParent:GetEffectiveScale() end)
    rec("uiScale", okU, us)
    local okH2, hvis = pcall(function()
      local h = _G["PixelBridgeHost"]
      return h and h:IsShown()
    end)
    rec("hostIsShown", okH2, hvis)
    print("  探针帧尺寸 = " .. tostring(okPW and pw or "?")
          .. " x " .. tostring(okPH and ph or "?")
          .. "  left = " .. tostring(okL and pl or "?")
          .. "  top = " .. tostring(okT and pt or "?")
          .. "  scale = " .. tostring(okS and ss or "?"))
  end
  rec("painSeen", true, tostring(painSeen))
  rec("PBRPainBeat", true, tostring(_G.PBRPainBeat))
  rec("PBRInitFrameAt", true, tostring(_G.PBRInitFrameAt))
  rec("PBRBuild", true, tostring(_G.PBRBuild))
  rec("PBRLoadAt", true, tostring(_G.PBRLoadAt))
  rec("PBRInitCount", true, tostring(_G.PBRInitCount))
  rec("PBRInitLog", true, table.concat(_G.PBRInitLog or {}, ","))
  rec("PBRCurveBound", true, tostring(_G.PBRCurveBound))
  rec("PBRCurveErr", true, tostring(_G.PBRCurveErr))
  rec("PBRPainSeen", true, tostring(_G.PBRPainSeen))
  -- v9.8：计数法即时采样（不等 tick，直接 here 读一次）+ 落盘
  local hcOk, hc = pcall(function()
    local auras = C_UnitAuras.GetUnitAuras("target", "HARMFUL|PLAYER")
    if type(auras) ~= "table" then return "notable" end
    local n = 0
    for _, _ in ipairs(auras) do n = n + 1 end
    return n
  end)
  rec("harmCount", hcOk, hc)
  local isOk, isS = pcall(function()
    return C_Secrets and C_Secrets.ShouldAurasBeSecret()
  end)
  rec("aurasBeSecret", isOk, isS)
  rec("PBRHarmCount", true, tostring(_G.PBRHarmCount))
  -- ═ v9.9b：C_AssistedCombat 探针 ══════════════════════════════════════
  -- 暴雪 12.x 内置「辅助循环」：引擎在可信侧读真实目标状态（含 DoT 在位）
  -- 算下一步建议，返回明文 spellID。暗牧缺痛时建议应含 589。
  -- 若可用 → 决策层多一个引擎代判的参考源，痛判定有引擎背书。
  local acOk, ac = pcall(function()
    local r = {}
    if not (C_AssistedCombat and C_AssistedCombat.IsAvailable) then
      r.avail = "noapi"
      return r
    end
    local a, reason = C_AssistedCombat.IsAvailable()
    r.avail = tostring(a) .. "/" .. tostring(reason)
    if a then
      local ok2, nxt = pcall(C_AssistedCombat.GetNextCastSpell, false)
      r.next = ok2 and tostring(nxt) or ("err:" .. tostring(nxt))
      local ok3, rot = pcall(C_AssistedCombat.GetRotationSpells)
      if ok3 and type(rot) == "table" then
        local parts = {}
        for _, sid in ipairs(rot) do parts[#parts + 1] = tostring(sid) end
        r.rotation = table.concat(parts, ",")
      end
    end
    return r
  end)
  if acOk and type(ac) == "table" then
    rec("acAvail", true, ac.avail or "?")
    rec("acNext", true, ac.next or "-")
    rec("acRotation", true, ac.rotation or "-")
  else
    rec("acAvail", acOk, ac)
  end
  -- v9.9e：心爆 CD 字段明文/机密一锤定音。四字段各自 pcall + tostring，
  -- 机密值会被 SavedVariables 序列化成 "nil --[[ secret value ]]" ——
  -- 一份 dump 直接定死，不再从按键行为反推。
  local mcOk, mc = pcall(function()
    local info = C_Spell.GetSpellCooldown(8092)
    if type(info) ~= "table" then return "notable" end
    local f = {}
    for _, k in ipairs({ "startTime", "duration", "modRate" }) do
      local okF, v = pcall(function() return tostring(info[k]) end)
      f[#f + 1] = k .. "=" .. (okF and v or "ERR")
    end
    local okA, a = pcall(function() return tostring(info.isActive) end)
    local okE, e = pcall(function() return tostring(info.isEnabled) end)
    f[#f + 1] = "isActive=" .. (okA and a or "ERR")
    f[#f + 1] = "isEnabled=" .. (okE and e or "ERR")
    local okSV, sv = pcall(function()
      return issecretvalue and issecretvalue(info.duration)
    end)
    f[#f + 1] = "durIsSecret=" .. (okSV and tostring(sv) or "ERR")
    return table.concat(f, " ")
  end)
  rec("mbCdRaw", mcOk, mc)
  -- ═ v9.9（2026-11-16）：暴雪内置 Cooldown Manager 探针 ════════════════
  -- forever 分支 toc 明确 AllowLoadGameType: standard, camelot —— 本服加载。
  -- CDM 的 TrackedBuff/TrackedBar 用可信代码跟踪目标 debuff（含 DoT 剩余
  -- 时间与 pandemic 窗口，见 13_Cooldown_Viewer_Guide §Aura Tracking），
  -- 且子帧非 forbidden（集成模式整章示例均直接读写 child.Icon/child.Bar）。
  -- 若 SW:P(589) 在类别集里，就找到了引擎代评的真值条目。
  local cvOk, cv = pcall(function()
    local r = {}
    local avail, reason
    if C_CooldownViewer and C_CooldownViewer.IsCooldownViewerAvailable then
      avail, reason = C_CooldownViewer.IsCooldownViewerAvailable()
    end
    r.avail = tostring(avail) .. "/" .. tostring(reason)
    r.found = {}
    if avail and C_CooldownViewer.GetCooldownViewerCategorySet then
      local cats = { "TrackedBuff", "TrackedBar", "Essential", "Utility" }
      local EnumCat = Enum and Enum.CooldownViewerCategory
      for _, cname in ipairs(cats) do
        local cat = EnumCat and EnumCat[cname]
        if cat then
          local ok2, ids = pcall(C_CooldownViewer.GetCooldownViewerCategorySet, cat, true)
          if ok2 and type(ids) == "table" then
            for _, cdID in ipairs(ids) do
              local ok3, info = pcall(C_CooldownViewer.GetCooldownViewerCooldownInfo, cdID)
              if ok3 and type(info) == "table" and info.spellID then
                -- 记录痛/瘟疫/拥抱的条目（589 系 / 2944 系 / 15286 系）
                for _, key in ipairs({ {589, "swp"}, {2944, "dp"}, {15286, "ve"}, {8092, "mb"} }) do
                  if info.spellID == key[1] or (info.linkedSpellIDs and type(info.linkedSpellIDs) == "table") then
                    local hit = info.spellID == key[1]
                    if not hit and info.linkedSpellIDs then
                      for _, lsid in ipairs(info.linkedSpellIDs) do
                        if lsid == key[1] then hit = true break end
                      end
                    end
                    if hit then
                      r.found[#r.found + 1] = key[2] .. "=" .. tostring(cdID)
                        .. "/cat=" .. cname
                        .. "/hasAura=" .. tostring(info.hasAura)
                        .. "/selfAura=" .. tostring(info.selfAura)
                      break
                    end
                  end
                end
              end
            end
          else
            r["err_" .. cname] = tostring(ok2) .. ":" .. tostring(ids)
          end
        else
          r["err_enum"] = "no enum"
        end
      end
    end
    return r
  end)
  if cvOk and type(cv) == "table" then
    rec("cdvAvail", true, cv.avail)
    rec("cdvFound", true, #cv.found > 0 and table.concat(cv.found, ";") or "none")
    for k, v in pairs(cv) do
      if k:sub(1, 4) == "err_" then rec(k, true, tostring(v)) end
    end
  else
    rec("cdvAvail", cvOk, cv)
  end
  -- v9.7（2026-11-16）：暴雪自己的目标框 debuff 按钮 —— 生态里 Musca/
  -- DandersFrames 能工作的共同前提是「观察暴雪帧」，这是最后一条没实测
  -- 的判据。若 shown/tex 是明文且随挂痛变化，痛判定换判据就有活路；
  -- 若也是 secret/forbidden，目标 aura 封死就此钉死。
  -- v9.7（2026-11-16）：暴雪自己的目标框 aura 容器。两个层次：
  -- ① 旧全局名 TargetFrameDebuff1..8 在 12.x 已不存在（按钮池在容器内，
  --    无全局名）——探到 nil 不等于"暴雪帧不可读"，只是名字没了。
  -- ② 真正的容器：TargetFrame.TargetFrameContent.TargetFrameContentContextual
  --    .Auras。枚举其 children 逐个探测。生态里 Musca/DandersFrames 能工作
  --    的共同前提是「观察暴雪帧」——若这些子按钮 IsShown/GetTexture 是明文
  --    且随挂痛变化，痛判定换判据就有活路；若 forbidden/secret 则钉死。
  local legacy = 0
  for i = 1, 8 do
    if _G["TargetFrameDebuff" .. i] then legacy = legacy + 1 end
  end
  rec("tfdLegacyGlobals", true, tostring(legacy))
  local tf = _G.TargetFrame
  local cont = nil
  if tf and tf.TargetFrameContent then
    local ctx = tf.TargetFrameContent.TargetFrameContentContextual
    if ctx then cont = ctx.Auras end
  end
  rec("tfcExists", true, tostring(cont ~= nil))
  if cont then
    local okN, nKids = pcall(function() return cont:GetNumChildren() end)
    rec("tfcNumChildren", okN, nKids)
    if okN and type(nKids) == "number" then
      local kids = {}
      pcall(function()
        for _, c in ipairs({ cont:GetChildren() }) do kids[#kids + 1] = c end
      end)
      rec("tfcEnumerated", true, tostring(#kids))
      -- 只探前 8 个，避免落盘过大
      for i, c in ipairs(kids) do
        if i > 8 then break end
        local okS, sh = pcall(function() return c:IsShown() end)
        local okT, tx = pcall(function()
          local icon = c.icon or c.Icon or c.Texture
          return icon and icon:GetTexture() or c:GetTexture()
        end)
        local okF, fo = pcall(function()
          return c.IsForbidden and c:IsForbidden()
        end)
        rec("tfc" .. i .. "shown", okS, sh)
        rec("tfc" .. i .. "tex", okT, tx)
        rec("tfc" .. i .. "forbidden", okF, fo)
      end
    end
  end
  -- v9.9g：脱战 DoT 校正状态落盘（触发次数 / 读到 base 数 / 三 DoT 在缺 / 清了啥）
  rec("oocVerify", true, "runs=" .. oocState.runs
        .. " nbase=" .. oocState.n
        .. " 痛=" .. oocState.pain
        .. " 瘟疫=" .. oocState.plague
        .. " 拥抱=" .. oocState.embrace
        .. " 清=" .. oocState.cleared
        .. " dot清=" .. tostring(oocState.dotCleared or 0)
        .. " err=" .. oocState.err)
  -- v10：dotState 状态落盘（三 DoT 各自 exp-now 剩余 + 当前目标 key）
  local nowDs = GetTime()
  local function dsLeft(base)
    local r = dotState.dots and dotState.dots[base]
    if not r then return "无" end
    local left = (r.exp or 0) - nowDs
    return string.format("%.1fs", left > 0 and left or 0)
  end
  rec("dotState", true, "key=" .. tostring(dotState.key)
        .. " 痛=" .. dsLeft(589) .. " 瘟疫=" .. dsLeft(2944)
        .. " 拥抱=" .. dsLeft(15286))
  PBRotateDB = PBRotateDB or {}
  PBRotateDB.painProbe = out
  print("  已写入 PBRotateDB.painProbe（/reload 后落盘，路径见 WTF/Account/*/SavedVariables/PBRotate.lua）")
end

SLASH_PBRFINAL1 = "/pbrf"
SlashCmdList["PBRFINAL"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "off" then
    ENABLED = false
    print("[PBRotate] 已停止")
  elseif msg == "on" then
    ENABLED = true tainted = false
    print("[PBRotate] 已开启")
  elseif msg == "mode macro" then
    MACRO_MODE = true
    print("[PBRotate] 宏模式：插件只导出 PBRNextSpellID，按宏键施法（/pbrf mode auto 还原）")
  elseif msg == "mode auto" then
    MACRO_MODE = false
    print("[PBRotate] 直施模式：插件自动施法（一键宏钩子仍在，可并行按键）")
  elseif msg == "data" then
    PBFinalDB2 = { _t = time(), stats = stats, hist = hist,
                   decision = lastDecision, tainted = tainted }
    print("[PBRotate] 数据已写入 PBFinalDB2")
  else
    local okDg, errDg = pcall(diagnostics)
    if not okDg then print("[PBRotate] 诊断抛错: " .. tostring(errDg)) end
  end
end

  -- v9.4（2026-11-16）：载入戳。此前多轮验证无法区分「插件是新版但没跑到
  -- initializeFrame」和「游戏里根本还是旧版」，浪费了整整几轮实机。
  -- 现在每次脚本重载都会刷新 _G.PBRLoadAt / _G.PBRBuild，/pbrpain 落盘可见。
  _G.PBRBuild = "v17-mblearn"
  _G.PBRLoadAt = GetTime()
  print("|cff00ff00[PBRotate " .. _G.PBRBuild .. "]|r 脚本已载入，等 PLAYER_LOGIN。")
