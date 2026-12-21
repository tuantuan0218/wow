-- AHDriver.lua v0.5.0 — 拍卖行套利驱动器（扫描/复筛定价/双通道买入/成交事件确认/自动取信/逐笔卖出）
--
-- 用法（游戏内）：
--   /ahd scan     全量扫订单薄 → 评估差价 → 报告写 AHDriverDB + 聊天摘要
--   /ahd status   看上次结果摘要
--   /ahd reset    清报告
-- Python 侧在 /reload 后读 WTF/.../SavedVariables/AHDriver.lua。
--
-- 设计要点：
--   · 订单薄全量数据来自 C_AuctionHouse.ReplicateItems（服务端 15 分钟 CD，与 GUGU 共享）
--   · 差价评估只用订单薄自身：最低单价 vs 全簿中位/P25（第一版无外部历史）
--   · v0.2.1 购买探针：商品白名单（StartCommoditiesPurchase）+ 装备监视表
--     （PlaceBid 直拍 auctionID，GUGU ledger hook 实证通道）
--   · 所有 pcall 保护：任何报错进 AHDriverDB.errors，绝不炸 UI
--
-- ★ v0.4.0（2026-12-09）：全量解析分片化。v0.3.9 的单帧遍历全部挂单
--   （~40 万条 GetReplicateItemInfo）在 12-09 实测把客户端冻死 >1h
--   （Responding=False + 持续烧 1.2 核，进程被迫强杀）。现在 >CHUNK 条时按
--   CHUNK 条/帧分片（C_Timer.After(0) 驱动，独立 parseTimer，绝不复用
--   evalTimer——流式尾部事件会 cancel evalTimer 腰斩解析链）；≤CHUNK 条
--   保持单帧同步（行为与旧版一致）。PLAYER_LOGOUT 兜底加解析上限，
--   超限直接跳过（登出卡死比丢一份报告严重得多）。
--   另：db.events 加 200 条上限（原版无界增长）。
--
-- ★ v0.5.0（2026-12-20，Codex 架构咨询 P0 批次落地）：
--   ① SCAN_ROLE=observer（默认）：GUGU 独占 ReplicateItems 全量 CD，本插件只旁观
--     消费事件/缓存——修复两插件互抢 15 分钟 CD 致 GUGU 饿死 19 天（11-30 起
--     request_expired=2001）。/ahd role owner|observer|disabled 切换并持久化。
--   ② snapshotSeq/evaluationSeq 分离：只有新数据（own_request/observed）递增快照
--     代数；open_with_cache/manual_eval/logout 重评不再刷新 snapshotAt（防旧缓存
--     每次开窗都装成新扫描，污染新鲜度判断）。
--   ③ BUY.ENABLED 默认 false（研究模式：owner 裁「先工程后买卖」；买入需 owner
--     确认新 WATCH 有效后显式改回并 /reload）。
--   ④ WATCH_META 时效熔断：ahd_watch_sync.py 写入的 WATCH_META.expires_at 过期后，
--     WATCH 不再参与候选/卖出定价（数据断供期防旧价误导交易）。

local ADDON, NS = ...

local CFG = {
    SCAN_ROLE = "observer",  -- v0.5.0：owner=可发起全量扫描 / observer=只消费 GUGU 扫描 / disabled
    TRADE_MODE = "research", -- v0.5.0：research=WATCH 候选通道关闭 / live=恢复
    ROI_MIN = 0.35,          -- 最低单价 ≤ 中位*(1-ROI) 才算候选
    MIN_UNIT_VALUE_G = 1,    -- 单价低于 1G 的物品不评（噪声/一铜挂）
    MIN_BOOK_LOTS = 8,       -- 在售挂单少于 8 条不评（样本不足）
    MAX_REPORT_ROWS = 120,   -- 报告最多行数
    MAX_SPEND_G = 0,         -- 预留（购买版才用）
    CHUNK = 4000,            -- v0.4.0：分片解析每帧条数（超过则 C_Timer 分帧）
    LOGOUT_PARSE_MAX = 20000,-- v0.4.0：登出兜底同步解析上限（防登出卡死）
    MAX_EVENTS = 200,        -- v0.4.0：db.events 留存上限（原版无界）
}

local REP = { items = {}, n = 0 }

-- ── 全量扫描（复刻 GUGU 的 Replicate 流程，精简版）────────────────────────

local scan = nil  -- 当前扫描会话 state

local function msg(s)
    DEFAULT_CHAT_FRAME:AddMessage("|cff33ff88[AHD]|r " .. tostring(s))
end

local function dbg()
    AHDriverDB = AHDriverDB or {}
    return AHDriverDB
end

-- v0.5.0 扫描角色：db.scanRole（/ahd role 持久化）优先于 CFG.SCAN_ROLE。
-- 观察者模式 = GUGU 独占 ReplicateItems 全量 CD，本插件只靠事件/缓存消费（防 CD 互抢）。
local function effective_scan_role()
    local db = dbg()
    return (db and db.scanRole) or CFG.SCAN_ROLE or "observer"
end

local function begin_scan()
    if not C_AuctionHouse then return nil, "C_AuctionHouse 缺失" end
    if effective_scan_role() ~= "owner" then
        return nil, ("被动观察模式（role=%s）：全量扫描 CD 归 GUGU，本插件只消费")
            :format(tostring(effective_scan_role()))
    end
    local ok = pcall(C_AuctionHouse.ReplicateItems)
    if not ok then return nil, "ReplicateItems 调用失败" end
    return { t0 = GetTime(), requestedAt = time() }, nil
end

local function unit_price(buyout, stack)
    if type(buyout) ~= "number" or buyout <= 0 or type(stack) ~= "number" or stack <= 0 then
        return nil
    end
    return buyout / stack
end
-- 解析 replicate 缓存 → itemID 聚合的挂单单价表
--
-- ★ 字段位次以 GUGU 0.3.73 已验证签名为准（AuctionArbitrageScanner.lua readListing）：
--   GetReplicateItemInfo 返回 **18 个值**，顺序：
--     1 name, 2 texture, 3 stack, 4 quality, 5 usable, 6 level, 7 levelType,
--     8 minBid, 9 minIncrement, 10 buyout, 11 bid, 12 deposit, 13 ?, 
--     14 ownerName, 15 ownerFullName, 16 saleStatus, 17 itemID, 18 hasAllInfo
--   pcall 会把 ok 塞在第 1 位 → 真实返回值从第 2 位起。
--   2026-11-30 踩过的坑：只写了 5 个下划线夹在 stack 与 buyout 之间，
--   结果 buyout 拿到 minIncrement、itemID 拿到 saleStatus（字符串）→
--   type 判定恒假 → 每条挂单被静默丢弃，报告显示「0 候选」骗过自己。
--   所以下面**显式命名**每个字段，不靠数下划线。
local function parse_lot(st, i)
    local r = { pcall(C_AuctionHouse.GetReplicateItemInfo, i) }
    -- r[1]=ok, r[2]=name, r[4]=stack, r[11]=buyout, r[18]=itemID
    local ok, name, stack, buyout, itemID = r[1], r[2], r[4], r[11], r[18]
    if ok and type(itemID) == "number" and itemID > 0
        and type(stack) == "number" and stack > 0
        and type(buyout) == "number" and buyout > 0 then
        local up_unit = buyout / stack
        local e = st.byItem[itemID]
        if not e then
            e = { lots = {}, name = name }
            st.byItem[itemID] = e
        end
        e.lots[#e.lots + 1] = up_unit
        if name and name ~= "" then e.name = name end
        st.lots_ok = st.lots_ok + 1
    end
end

local function parse_replicate()
    local n = C_AuctionHouse.GetNumReplicateItems()
    local st = { byItem = {}, lots_ok = 0 }
    for i = 1, n do parse_lot(st, i) end
    return st.byItem, n, st.lots_ok
end
local function median(sorted)
    local m = #sorted
    if m == 0 then return nil end
    if m % 2 == 1 then return sorted[(m + 1) / 2] end
    return (sorted[m / 2] + sorted[m / 2 + 1]) / 2
end

local function p25(sorted)
    local m = #sorted
    if m == 0 then return nil end
    local idx = math.max(1, math.floor((m + 1) * 0.25))
    return sorted[idx]
end

-- 评估：单物品 → {lowest, p25, median, lots, ratio}
local function evaluate(byItem)
    local rows = {}
    for itemID, e in pairs(byItem) do
        local lots = e.lots
        if #lots >= CFG.MIN_BOOK_LOTS then
            table.sort(lots)
            local lowest = lots[1]
            local med = median(lots)
            local q25 = p25(lots)
            if lowest and med and lowest >= CFG.MIN_UNIT_VALUE_G * 10000 then
                local ratio = lowest / med
                if ratio <= (1 - CFG.ROI_MIN) then
                    rows[#rows + 1] = {
                        itemID = itemID, name = e.name,
                        lowest = math.floor(lowest),
                        p25 = math.floor(q25 or 0),
                        median = math.floor(med),
                        lots = #lots,
                        ratio = math.floor(ratio * 1000) / 1000,
                        roi = math.floor((1 - ratio) * 1000) / 1000,
                    }
                end
            end
        end
    end
    table.sort(rows, function(a, b) return a.roi > b.roi end)
    while #rows > CFG.MAX_REPORT_ROWS do table.remove(rows) end
    return rows
end

-- ── 事件接线（全自动 + 静止判定）──────────────────────────────────────────
--
-- 触发链（2026-11-30 定案：斜杠命令无法从 Python 侧发，插件必须自驱动）：
--   AUCTION_HOUSE_SHOW
--     ├─ 已有 replicate 缓存（GUGU 或上次扫描残留）→ 立即评估落盘，零请求
--     └─ 缓存为空 → 若距上次扫描 ≥ COOLDOWN_S 则自动请求全量扫描
--   REPLICATE_ITEM_LIST_UPDATE → 只更新时间戳，**绝不解析**（见下方静止判定）
--   静止判定（GUGU 同款，AuctionArbitrageScanner.lua:138）：
--     本客户端把全量返回**按挂单逐条流式推送**（39.9 万条 ≈ 31 秒，每条一个
--     REPLICATE_ITEM_LIST_UPDATE 事件）。若每条事件都全簿重扫 = 39.9万 × 39.9万
--     次遍历，客户端直接卡死。正确做法：收到事件只记 GetTime()，用
--     C_Timer.After 轮询，连续 QUIET_S 秒无新事件才 do_evaluate 一次。
--   PLAYER_LOGOUT → 仅当内存确认缓存非空时纯本地解析兜底（登出时 API 可能失效）

local COOLDOWN_S = 16 * 60          -- 服务端全量扫描 CD 15min，留 1min 余量
local QUIET_S = 8                   -- 事件静止 8 秒才判定「数据到齐」
local lastRequestAt = nil
local lastReplyAt = nil             -- 最后一次 REPLICATE_ITEM_LIST_UPDATE 的 GetTime()
local evalTimer = nil               -- C_Timer.After 句柄（★必须先于 do_evaluate 声明，
                                    --   否则 do_evaluate 里的赋值落到全局，upvalue 断链）
local onScanPersisted = nil         -- v0.2.1：购买探针在扫描落盘后接管（buy 段赋值）

local function replicateCount()
    if not (C_AuctionHouse and C_AuctionHouse.GetNumReplicateItems) then return 0 end
    local ok, n = pcall(C_AuctionHouse.GetNumReplicateItems)
    return (ok and type(n) == "number" and n > 0) and n or 0
end


-- 市场标记（思路抄 GUGU GuGuCore.DetectAuctionHouse）：
-- 拍卖师 NPC 的阵营就是当前 AH 的市场归属（联盟/部落/中立）。
-- 没有它，同会话内从联盟 AH 换到中立 AH 时，残留的 replicate 缓存会被
-- open_with_cache 当新报告落盘——联盟价格标签贴到中立市场上。
local function market_key()
    local realm = GetRealmName and GetRealmName() or "?"
    local npcSide = UnitFactionGroup and select(1, UnitFactionGroup("npc")) or nil
    local map = 0
    if C_Map and C_Map.GetBestMapForUnit then
        local ok, m = pcall(C_Map.GetBestMapForUnit, "player")
        if ok and type(m) == "number" then map = m end
    end
    local side
    if npcSide == "Alliance" or npcSide == "Horde" then
        side = npcSide
    elseif npcSide == "Neutral" then
        side = "Neutral"
    else
        side = UnitFactionGroup and select(1, UnitFactionGroup("player")) or "UNKNOWN"
    end
    return realm .. "|" .. tostring(side) .. "|" .. tostring(map)
end

local parseState = nil             -- v0.4.0 分片解析会话（★独立于 evalTimer）
local parseTimer = nil             -- 分片驱动句柄（★绝不能换成 evalTimer：流式尾部
--   事件会 schedule_quiet_eval → evalTimer:Cancel()，分片链会被腰斩，
--   lastScan 永远落不了盘——这正是旧设计会踩的坑）

local function add_event(db, rec)
    db.events = db.events or {}
    db.events[#db.events + 1] = rec
    if #db.events > CFG.MAX_EVENTS then table.remove(db.events, 1) end
end

-- 落盘 + 报告（解析完成后的公共尾段）。任何错误进 errors，绝不炸 UI。
local function do_evaluate_parsed(byItem, n, lots_ok, reason)
    local ok, err = pcall(function()
        local rows = evaluate(byItem)
        local db = dbg()
        local prev = db.lastScan
        -- 缓存为空时不覆盖历史报告
        if n <= 0 and prev then
            add_event(db, { at = time(), ev = reason, skipped = "缓存为空，保留上次报告" })
            return nil
        end
        -- ★ 静默失败自检：n>0 但一条都没解析出来 = 字段位次又错了，必须报错而不是静默
        if n > 0 and lots_ok == 0 then
            db.errors = db.errors or {}
            db.errors[#db.errors + 1] = { at = time(), where = "evaluate/" .. tostring(reason),
                err = ("n=%d 条挂单但 0 条解析成功——GetReplicateItemInfo 字段位次可能又错位了"):format(n) }
            msg(("警告：n=%d 条挂单 0 条解析成功（字段位次自检失败，见 errors）"):format(n))
            return nil
        end
        -- v0.5.0 快照代数/评估代数分离：只有「新数据」（own_request/observed）递增
        -- 快照代数；open_with_cache/manual_eval/logout 都是对既有缓存的重新评估，
        -- 绝不刷新 snapshotAt（防旧缓存每次开窗都装成新扫描污染新鲜度判断）。
        -- 探针 latch 仍绑 seq（=快照代数）——重评不重开探针，新数据才重开。
        local SNAP_REASONS = { own_request = true, observed = true }
        db.snapshotSeq = db.snapshotSeq or 0
        db.evaluationSeq = db.evaluationSeq or 0
        db.evaluationSeq = db.evaluationSeq + 1
        if SNAP_REASONS[reason] then db.snapshotSeq = db.snapshotSeq + 1 end
        local prevScan = db.lastScan
        db.lastScan = {
            at = time(), evaluatedAt = time(),
            snapshotAt = SNAP_REASONS[reason] and time()
                or (prevScan and prevScan.snapshotAt or time()),
            seq = db.snapshotSeq, evaluationSeq = db.evaluationSeq,
            reason = reason, market = market_key(),
            replicateCount = n, parsedCount = lots_ok, dealCount = #rows, deals = rows,
            version = "0.5.0",
        }
        msg(("扫描完成[%s]：%d 条挂单（解析 %d）→ %d 个候选"):format(reason, n, lots_ok, #rows))
        for i = 1, math.min(6, #rows) do
            local r = rows[i]
            msg(("%d. %s 最低%.0f银/件 中位%.0f银 ROI=%d%% (%d单)")
                :format(i, r.name or r.itemID, r.lowest / 100, r.median / 100,
                        math.floor(r.roi * 100), r.lots))
        end
        if onScanPersisted then onScanPersisted(rows) end
        return true
    end)
    if not ok then
        local db = dbg()
        db.errors = db.errors or {}
        db.errors[#db.errors + 1] = { at = time(), where = "evaluate/" .. tostring(reason), err = tostring(err) }
    end
    scan = nil
    evalTimer = nil
    parseState = nil
    parseTimer = nil
end

-- 同步全量解析：仅限 ≤CHUNK 的缓存（或登出兜底且 ≤LOGOUT_PARSE_MAX）。
-- ★ 大缓存绝不走这里（单帧 40 万条 = 客户端冻死，12-09 实测）。
local function do_evaluate(reason)
    local ok, err = pcall(function()
        local byItem, n, lots_ok = parse_replicate()
        do_evaluate_parsed(byItem, n, lots_ok, reason)
    end)
    if not ok then
        local db = dbg()
        db.errors = db.errors or {}
        db.errors[#db.errors + 1] = { at = time(), where = "evaluate/" .. tostring(reason), err = tostring(err) }
        scan = nil; parseState = nil; parseTimer = nil; evalTimer = nil
    end
end

-- v0.4.0 分片解析：每帧 CHUNK 条，C_Timer.After(0) 驱动，客户端逐帧渲染不冻结。
local function step_parse()
    parseTimer = nil
    local st = parseState
    if not st then return end
    local stop = math.min(st.i + CFG.CHUNK - 1, st.n)
    local ok, err = pcall(function()
        for i = st.i, stop do parse_lot(st, i) end
    end)
    if not ok then
        local db = dbg()
        db.errors = db.errors or {}
        db.errors[#db.errors + 1] = { at = time(), where = "parse_chunk/" .. tostring(st.reason), err = tostring(err) }
        parseState = nil
        scan = nil
        return
    end
    st.i = stop + 1
    if st.i <= st.n then
        parseTimer = C_Timer.After(0, step_parse)
        return
    end
    local byItem, n, lots_ok, reason = st.byItem, st.n, st.lots_ok, st.reason
    parseState = nil
    do_evaluate_parsed(byItem, n, lots_ok, reason)
end

local function start_parse(reason)
    if parseState then return end
    local n = replicateCount()
    if n <= 0 then return end
    if n <= CFG.CHUNK then do_evaluate(reason) return end
    parseState = { i = 1, n = n, byItem = {}, lots_ok = 0, reason = reason }
    parseTimer = C_Timer.After(0, step_parse)
end


local function schedule_quiet_eval(reason)
    -- 收到事件：只刷新时间戳，把已挂的定时器推后（幂等，绝不解析）
    lastReplyAt = GetTime()
    if evalTimer then evalTimer:Cancel() end
    evalTimer = C_Timer.After(QUIET_S, function()
        -- 定时器到点：若这 8 秒内没有新事件（时间戳没变），才真正解析
        if lastReplyAt and (GetTime() - lastReplyAt) >= QUIET_S - 0.05 then
            start_parse(reason)   -- v0.4.0：分片入口，大缓存不再单帧解析
        end
        -- 若期间又有新事件，新事件会重新 schedule（本定时器已被 cancel）
    end)
end

local f = CreateFrame("Frame")
f:RegisterEvent("AUCTION_HOUSE_SHOW")
f:RegisterEvent("REPLICATE_ITEM_LIST_UPDATE")
f:RegisterEvent("PLAYER_LOGOUT")


f:SetScript("OnEvent", function(_, event)
    if event == "AUCTION_HOUSE_SHOW" then
        local db = dbg()
        if parseState then return end   -- v0.4.0：分片解析中，等报告落盘，不开第二轮
        local mk = market_key()
        -- 缓存已在（GUGU 扫过 / 上次会话遗留）→ 先验市场再评估
        if replicateCount() > 0 then
            if db.lastScan and db.lastScan.market and db.lastScan.market ~= mk then
                -- 残留缓存属于另一个市场：作废报告，不落脏数据
                add_event(db, { at = time(), ev = "stale_cache_discarded",
                    detail = ("缓存市场 %s ≠ 当前市场 %s，报告保留但标记过期"):format(db.lastScan.market, mk) })
                db.lastScan.stale = true
                msg("检测到缓存属于另一个市场（" .. db.lastScan.market .. "），不作为本次报告")
                return
            end
            start_parse("open_with_cache")
            return
        end
        -- 缓存空：observer 绝不自动请求（全量 CD 归 GUGU，静默旁观流式数据）；
        -- owner 按 CD 自动请求。
        if effective_scan_role() ~= "owner" then return end
        local now = time()
        lastRequestAt = lastRequestAt or (db.lastRequestAt or 0)
        if now - lastRequestAt < COOLDOWN_S then
            msg(("缓存为空，但距上次请求仅 %d 分钟（CD %d 分钟），跳过自动扫描")
                :format(math.floor((now - lastRequestAt) / 60), COOLDOWN_S / 60))
            return
        end
        local s, err = begin_scan()
        if s then
            scan = s
            lastRequestAt = now
            db.lastRequestAt = now
            msg("已自动请求全量扫描，等待数据返回（保持拍卖行打开）…")
        else
            db.errors = db.errors or {}
            db.errors[#db.errors + 1] = { at = now, where = "auto_begin_scan", err = tostring(err) }
            msg("自动扫描请求失败：" .. tostring(err))
        end
    elseif event == "REPLICATE_ITEM_LIST_UPDATE" then
        -- ★ 只记时间戳 + schedule，绝不在这里解析（流式推送，见顶部注释）
        lastReplyAt = GetTime()
        if parseState then return end   -- v0.4.0：解析中只刷时间戳，绝不动 parseTimer
        schedule_quiet_eval(scan and "own_request" or "observed")
    elseif event == "PLAYER_LOGOUT" then
        -- 登出兜底：纯本地解析。v0.4.0：分片链在登出后无法继续（定时器不再泵），
        -- 未完成的解析直接记事件跳过；缓存 ≤ LOGOUT_PARSE_MAX 才同步解析，
        -- 超限跳过——登出卡死比丢一份报告严重得多（12-09 冻死教训）。
        if parseState then
            add_event(dbg(), { at = time(), ev = "logout", skipped = "分片解析未完成，跳过登出兜底" })
        elseif replicateCount() > 0 and not evalTimer then
            local n = replicateCount()
            if n <= CFG.LOGOUT_PARSE_MAX then
                do_evaluate("logout")
            else
                add_event(dbg(), { at = time(), ev = "logout",
                    skipped = ("挂单 %d 条超过登出解析上限 %d，跳过"):format(n, CFG.LOGOUT_PARSE_MAX) })
            end
        end
    end
end)

-- ── 斜杠命令（可选调试入口，正常工作**不需要**）────────────────────────────
-- 自动链已覆盖全部场景；斜杠命令仅在需要手动重扫时给人用。

SLASH_AHDRIVER1 = "/ahd"
SlashCmdList["AHDRIVER"] = function(arg)
    arg = (arg or ""):lower()
    local db = dbg()
    if arg == "scan" then
        if scan then msg("扫描进行中，等待 REPLICATE_ITEM_LIST_UPDATE") return end
        local now = time()
        lastRequestAt = lastRequestAt or (db.lastRequestAt or 0)
        if effective_scan_role() == "owner" and now - lastRequestAt < COOLDOWN_S then
            msg(("距上次请求仅 %d 分钟（CD %d 分钟），/ahd scan 拒绝")
                :format(math.floor((now - lastRequestAt) / 60), COOLDOWN_S / 60))
            return
        end
        local s, err = begin_scan()
        if not s then
            db.errors = db.errors or {}
            db.errors[#db.errors + 1] = { at = time(), where = "manual_begin_scan", err = tostring(err) }
            msg("扫描失败：" .. tostring(err))
        else
            scan = s
            lastRequestAt = time(); db.lastRequestAt = lastRequestAt
            msg("已请求全量扫描，等待数据返回（保持拍卖行打开）…")
        end
    elseif arg == "eval" then
        if replicateCount() > 0 then start_parse("manual_eval")
        else msg("replicate 缓存为空，无法评估（需先扫一次）") end
    elseif arg == "status" then
        local ls = db.lastScan
        if not ls then msg("尚无扫描结果；打开拍卖行即自动扫描") return end
        msg(("上次[%s] @%s：%d 挂单，%d 候选")
            :format(ls.reason or "?", date("%H:%M:%S", ls.at), ls.replicateCount or 0, ls.dealCount or 0))
        local bp = NS._private and NS._private.buy
        local wp = NS._private and NS._private.watch
        msg(("角色=%s 买入闸=%s WATCH=%s snapshotSeq=%d"):format(
            tostring(effective_scan_role()),
            (bp and bp.BUY) and tostring(bp.BUY.ENABLED) or "?",
            (wp and wp.expiry_note) and wp.expiry_note() or "?",
            db.snapshotSeq or 0))
    elseif arg == "role" or arg:match("^role%s+%S+") then
        local v = arg:match("^role%s+(%S+)$")
        if v == "owner" or v == "observer" or v == "disabled" then
            db.scanRole = v
            msg(("扫描角色 → %s（持久化，/reload 保留）"):format(v))
        else
            msg(("当前扫描角色 = %s（用法：/ahd role owner|observer|disabled；"
                .. "observer=GUGU 独占全量 CD）"):format(tostring(effective_scan_role())))
        end
    elseif arg == "probe" then
        -- 清本代 latch 重开探针（免 /reload）
        if db.buyProbe then db.buyProbe.done = false; db.buyProbe.doneSeq = nil end
        if not db.lastScan then msg("无扫描结果，先 /ahd eval 或 /ahd scan") return end
        NS._private.onScanPersisted(db.lastScan.deals)
    elseif arg == "reset" then
        AHDriverDB = nil
        msg("已清空")
    else
        msg("用法：/ahd scan | eval | status | role [owner|observer|disabled] | probe | reset")
    end
end

NS._private = { parse_replicate = parse_replicate, evaluate = evaluate, CFG = CFG,
                start_parse = start_parse, step_parse = step_parse,
                add_event = add_event, state = function() return parseState end }


-- ══ v0.2.1 购买探针（双通道，单次 latch，白名单+硬上限）════════════════════
--
-- 定位：探明本服购买 API 可用性（门2/ADDON_ACTION_FORBIDDEN 未知数），顺带完成
-- 第一笔真实套利买入。两条通道，按物品类型分流：
--   A. 商品（材料，可堆叠）：SendSearchQuery → GetNumCommoditySearchResults(itemID)
--      → StartCommoditiesPurchase(key, qty) → ConfirmCommoditiesPurchase(key, qty)
--   B. 装备（BoE，2026-12-01 扫描的候选全是此类）：GUGU GuGuLedger.lua:404/410 实证
--      本客户端走 C_AuctionHouse.PlaceBid(auctionID, amount) 直拍——
--      搜索结果行 r = GetItemSearchResultInfo(key, i)，r.buyoutAmount 在
--      interface≥16000 是**单件价**（GuGuMarketDesk.lua:52-58 实证）。
--      装备 itemLevel 未知时直搜 key{itemLevel=0} 可能空结果，故先
--      SendBrowseQuery(名字) 收集真实 itemKey，再逐 key 搜索。
-- 设计约束：
--   · 每次 /reload 生命周期内最多成交 MAX_BUYS 笔，未成交即停在该步，绝不循环买
--   · 白名单 = 2026-11-30 从本地 GUGU itemCatalog 解码的高流通材料
--     （注意：本服 ID 有偏移，黑莲花=13468；7078=火焰精华）
--   · 监视表 WATCH = 2026-12-01 06:51 联盟全量扫描 × GUGU 旧会话中位 复筛所得
--   · 单笔上限 PROBE_CAP_G=20G；被限流退避 THROTTLE_BACKOFF_S 秒后重试
--   · 全程 pcall + 分步落盘 AHDriverDB.buyProbe.steps，失败也留证据

local BUY = {
    ENABLED = false,        -- ★v0.5.0 研究模式（owner 裁「先工程后买卖」+Codex P0-1：
                            -- 数据断供期禁止自动买入）。恢复买入：owner 确认新 WATCH
                            -- （expires_at 未过期）后改回 true 并 /reload。
    PROBE_CAP_G = 20,       -- 单笔花费上限（G）
    ROI_MIN_BUY = 0.5,      -- 商品通道的买入 ROI 门槛（装备通道走 WATCH 表）
    ITEM_MAX_RATIO = 0.4,   -- 装备通道：买价 ≤ 公平价 × 40% 才出手
    MAX_BUYS = 2,           -- 每次 /reload 生命周期最多成交笔数
    MAX_UNITS = 5,          -- 商品单次最多吃 5 件
    NAME_LOAD_RETRIES = 5,  -- 物品名未缓存时 RequestLoadItemDataByID 重试次数（0.7s/次）
    LEASE_S = 120,          -- 单步租期（服务端无响应 → 强制收摊）
    THROTTLE_BACKOFF_S = 3, -- 被限流后等待多久重试该目标
    WHITELIST = {
        [13468]=true,  -- 黑莲花
        [12360]=true,  -- 奥金锭
        [12363]=true,  -- 奥术水晶
        [14047]=true,  -- 符文布
        [14344]=true,  -- 大块魔光碎片
        [7076]=true,   -- 大地精华
        [7080]=true,   -- 水之精华
        [7082]=true,   -- 空气精华
        [7078]=true,   -- 火焰精华
        [12808]=true,  -- 死灵精华
        [16203]=true,  -- 强效不灭精华
        [12359]=true,  -- 瑟银锭
        [14342]=true,  -- 月布
        [13463]=true,  -- 梦叶草
        [13465]=true,  -- 山鼠草
    },
    -- 装备通道监视表：id → 参考公平价（铜/件，GUGU 旧会话中位）
    -- ★ 来源：tools/ahd_rescreen.py（扫描 × GUGU 历史中位，ratio 0.4/lots≥15/≤20G）
    -- ★ 刷新方法：python tools/ahd_watch_sync.py（读 tools/ahd_candidates.json 自动改写）
    -- WATCH:BEGIN（机器改写边界，勿手工编辑表内容）
    WATCH = {
        [16735] = { fair = 77333, note = "" },
        [10252] = { fair = 85450, note = "" },
        [15986] = { fair = 50000, note = "" },
        [10388] = { fair = 89900, note = "" },
        [14928] = { fair = 53800, note = "" },
        [12027] = { fair = 64499, note = "" },
        -- 12-19 首单精选（owner 验收=完成一次交易；公平价=ah_price_history 3 scan 跨scan中位，
        -- 低价证据=12-19 02:01 本插件实测扫描：lowest 20000 / p25 24000 / lots 26）
        [15988] = { fair = 90000, note = "野猪之光辉宝珠" },
        [15942] = { fair = 330000, note = "孤狼之大师魔杖" },
    },
    -- WATCH:END
}

-- ── v0.5.0 WATCH 时效熔断（WATCH_META 由 tools/ahd_watch_sync.py 写入边界内）──
-- 无 WATCH_META = 旧格式（不熔断，保持旧行为）；有 META 且 expires_at 过期 →
-- WATCH 不参与候选/卖出定价（数据断供期防旧价误导）。
local watchMetaWarned = false
local function watch_expired()
    local m = BUY.WATCH_META
    if not (m and m.expires_at and m.expires_at > 0) then return false end
    if time() > m.expires_at then
        if not watchMetaWarned then
            msg(("WATCH 已过期（expires_at=%s，model=%s）——候选/卖出定价停用，"
                .. "等新扫描 + ahd_watch_sync --apply"):format(
                    date("%Y-%m-%d %H:%M", m.expires_at), tostring(m.model_version)))
            watchMetaWarned = true
        end
        return true
    end
    return false
end
local function watch_expiry_note()
    local m = BUY.WATCH_META
    if not (m and m.expires_at and m.expires_at > 0) then return "无META(旧)" end
    return (time() > m.expires_at) and "EXPIRED"
        or ("OK→" .. date("%m-%d %H:%M", m.expires_at))
end

local buyState = nil   -- nil=idle; {phase=..., itemID=..., ...}
local buysDone = 0
local queue = nil      -- 待买队列（candidate_targets 的结果）
local schedule_next    -- 前向声明：成交/失败后推进队列

local function blog(step, fields)
    local db = dbg()
    db.buyProbe = db.buyProbe or { steps = {} }
    local rec = { at = time(), step = step }
    for k, v in pairs(fields or {}) do rec[k] = v end
    local st = db.buyProbe.steps
    st[#st + 1] = rec
    if #st > 60 then table.remove(st, 1) end
    msg("购买探针[" .. step .. "] " .. (fields and fields.detail or ""))
end

-- 成交记录：数组 + 自增 seq（不用 time()——1 秒分辨率，同秒两笔会互撞；
-- 也不能用单个标量——第二次买入会覆盖第一笔，第一件货永不重挂）。
-- 卖出探针按 seq 逐条推进，每条各自 latch。
local function record_purchase(itemID, channel, unit, qty)
    local db = dbg()
    db.purchases = db.purchases or {}
    db.purchaseSeq = (db.purchaseSeq or 0) + 1
    local rec = { seq = db.purchaseSeq, at = time(), itemID = itemID,
                  channel = channel, unit = unit, qty = qty }
    local p = db.purchases
    p[#p + 1] = rec
    if #p > 20 then table.remove(p, 1) end   -- 只保留近 20 笔，防 SavedVariables 膨胀
    return rec
end

local function bottle(why)
    -- 中止当前探针（拍卖行关闭/租期超时走这里），不写 done，等下一轮信号
    if buyState then
        blog("aborted", { itemID = buyState.itemID, phase = buyState.phase, detail = tostring(why) })
    end
    buyState = nil
    currentTarget = nil
end

-- GUGU 通道让路：核价忙/仲裁锁定时不能抢搜索通道（GUGU 会串线）
local function gugu_busy()
    local g = GuGuTrade
    return g and (g.queryBusy or (g.AuctionWorkBlocked and g.AuctionWorkBlocked())) or false
end

local function ah_open()
    -- GUGU 同款双检（GuGuCore.lua:338/1118/1639）：现代 UI 是 AuctionHouseFrame，
    -- 旧 UI 是 AuctionFrame。只检其一会在另一种 UI 下恒 true，AH 关闭也发搜索。
    for _, af in ipairs({ AuctionHouseFrame, AuctionFrame }) do
        if af and af.IsShown then
            local ok, shown = pcall(af.IsShown, af)
            if ok then return shown end
        end
    end
    return true   -- 判定不了就不挡（租期守卫兜底）
end

-- ── 通道 A：商品 ────────────────────────────────────────────────────────
local currentTarget = nil   -- 当前在跑的目标（限流回队用）

local function buy_begin(itemID, unitCapCopper)
    if not (C_AuctionHouse and C_AuctionHouse.SendSearchQuery) then
        blog("skip", { itemID = itemID, detail = "C_AuctionHouse.SendSearchQuery 缺失" })
        return false
    end
    if gugu_busy() then
        blog("yield", { itemID = itemID, detail = "GUGU 通道忙，0.7s 后重试" })
        C_Timer.After(0.7, function()
            if not buyState then buy_begin(itemID, unitCapCopper) end
        end)
        return "retry"
    end
    local key = { itemID = itemID, itemLevel = 0, itemSuffix = 0, battlePetSpeciesID = 0 }
    local ok, err = pcall(C_AuctionHouse.SendSearchQuery, key, {}, true)
    blog("search_sent", { itemID = itemID, channel = "commodity", ok = ok,
        detail = err and tostring(err) or ("cap=" .. math.floor(unitCapCopper / 10000) .. "G") })
    if not ok then return false end
    buyState = { phase = "commodity_results", channel = "commodity", itemID = itemID, key = key,
                 unitCap = unitCapCopper, sentAt = GetTime(), target = currentTarget }
    return true
end

local function buy_on_commodity_results()
    if not buyState or buyState.phase ~= "commodity_results" then return end
    local st = buyState
    -- ★ GUGU 权威签名（GuGuMarket.lua:130-131）：两个接口都要 itemID 首参
    local n = 0
    local okn, cnt = pcall(C_AuctionHouse.GetNumCommoditySearchResults, st.itemID)
    if okn and type(cnt) == "number" then n = cnt end
    if n == 0 then
        blog("no_results", { itemID = st.itemID, channel = "commodity",
            detail = "商品搜索 0 结果（可能非商品类物品）" })
        buyState = nil
        schedule_next()
        return
    end
    local bestUnit, bestQty = math.huge, 0
    for i = 1, n do
        local ok, info = pcall(C_AuctionHouse.GetCommoditySearchResultInfo, st.itemID, i)
        if ok and type(info) == "table" and info.unitPrice and info.unitPrice > 0
            and info.unitPrice < bestUnit then
            bestUnit, bestQty = info.unitPrice, (info.quantity or 0)
        end
    end
    if bestUnit == math.huge then
        blog("parse_fail", { itemID = st.itemID, channel = "commodity", detail = "结果解析失败" })
        buyState = nil
        schedule_next()
        return
    end
    blog("results", { itemID = st.itemID, channel = "commodity",
        unit = math.floor(bestUnit), qty = bestQty,
        detail = ("最低单价 %.2fG（上限 %.2fG）"):format(bestUnit / 10000, st.unitCap / 10000) })
    if bestUnit > st.unitCap then
        blog("skip", { itemID = st.itemID, channel = "commodity",
            detail = "最低单价超探针上限，不买" })
        buyState = nil
        schedule_next()
        return
    end
    local qty = math.min(bestQty, BUY.MAX_UNITS)
    blog("purchase_attempt", { itemID = st.itemID, channel = "commodity", qty = qty,
        detail = "StartCommoditiesPurchase" })
    local okP, errP = pcall(C_AuctionHouse.StartCommoditiesPurchase, st.key, qty)
    if not okP then
        blog("purchase_error", { itemID = st.itemID, channel = "commodity",
            detail = "StartCommoditiesPurchase 抛错: " .. tostring(errP) })
        buyState = nil
        schedule_next()
        return
    end
    buyState = { phase = "commodity_confirm", channel = "commodity", itemID = st.itemID,
                 key = st.key, qty = qty, unit = bestUnit, sentAt = GetTime() }
    C_Timer.After(0.6, function()
        if not buyState or buyState.phase ~= "commodity_confirm" then return end
        local okC, errC = pcall(C_AuctionHouse.ConfirmCommoditiesPurchase, buyState.key, buyState.qty)
        -- ★ Confirm 返回 ok ≠ 成交：等 COMMODITY_PURCHASE_SUCCEEDED 才记账
        -- （GUGU GuGuLedger.lua:496 L.Purchased 同款）。Confirm 抛错则推进。
        if not okC then
            blog("purchase_error", { itemID = buyState.itemID, channel = "commodity",
                detail = "Confirm 抛错: " .. tostring(errC) })
            buyState = nil
            schedule_next()
            return
        end
        blog("purchase_sent", { itemID = buyState.itemID, channel = "commodity",
            qty = buyState.qty, detail = "Confirm 已发，等 COMMODITY_PURCHASE_SUCCEEDED" })
        buyState.phase = "commodity_pending"
    end)
end

-- ── 通道 B：装备（PlaceBid 直拍 auctionID）────────────────────────────────
local function item_search_key(key)
    if gugu_busy() then
        blog("yield", { itemID = key.itemID, detail = "GUGU 通道忙，0.7s 后重试" })
        C_Timer.After(0.7, function()
            if buyState and buyState.phase == "item_wait" then item_search_key(key) end
        end)
        return
    end
    local ok, err = pcall(C_AuctionHouse.SendSearchQuery, key, {}, true)
    blog("search_sent", { itemID = key.itemID, channel = "item", ok = ok,
        ilvl = key.itemLevel or 0,
        detail = err and tostring(err) or "SendSearchQuery(itemKey)" })
    if not ok then
        buyState = nil
        schedule_next()
    end
end

-- 名字解析（GUGU GuGuMarket.lua:75-81 同款）：
--   C_Item.GetItemNameByID 对未进客户端缓存的 itemID 返回 nil，
--   需 RequestLoadItemDataByID 异步加载后重试（每次 0.7s，上限 NAME_LOAD_RETRIES）。
--   拿到名字 → SendBrowseQuery(名字) 收真实 itemKey（GUGU 权威流）；
--   重试耗尽 → 退 itemLevel=0 直搜（可能空结果，留证据）。
local function item_name_of(itemID, attempt)
    if C_Item and C_Item.GetItemNameByID then
        local ok, nm = pcall(C_Item.GetItemNameByID, itemID)
        if ok and type(nm) == "string" and nm ~= "" then return nm end
    end
    if (attempt or 0) >= BUY.NAME_LOAD_RETRIES then return nil end
    if C_Item and C_Item.RequestLoadItemDataByID then
        pcall(C_Item.RequestLoadItemDataByID, itemID)
    end
    local n = (attempt or 0) + 1
    C_Timer.After(0.7, function()
        if not buyState or buyState.itemID ~= itemID then return end
        local nm = item_name_of(itemID, n)
        if nm and buyState.phase == "item_browse" and C_AuctionHouse.SendBrowseQuery then
            local okB = pcall(C_AuctionHouse.SendBrowseQuery,
                { searchString = nm, sorts = {}, filters = {} })
            blog("browse_sent", { itemID = itemID, channel = "item", ok = okB, name = nm,
                attempt = n, detail = ("SendBrowseQuery(%s) 第 %d 次加载后")
                    :format(nm, n) })
            if okB then
                buyState.name = nm
                return
            end
        end
        if not nm and buyState and buyState.phase == "item_browse" then
            -- 重试耗尽：退 itemLevel=0 直搜
            local key = { itemID = itemID, itemLevel = 0, itemSuffix = 0, battlePetSpeciesID = 0 }
            buyState.key = key
            buyState.phase = "item_wait"
            item_search_key(key)
        end
    end)
    return nil
end

local function buy_begin_item(itemID, fairUnit)
    if not (C_AuctionHouse and C_AuctionHouse.SendSearchQuery) then
        blog("skip", { itemID = itemID, detail = "C_AuctionHouse API 缺失" })
        return false
    end
    local cap = math.min(math.floor(fairUnit * BUY.ITEM_MAX_RATIO), BUY.PROBE_CAP_G * 10000)
    buyState = { phase = "item_browse", channel = "item", itemID = itemID,
                 fairUnit = fairUnit, unitCap = cap, keys = {}, sentAt = GetTime(),
                 target = currentTarget, note = currentTarget and currentTarget.note or "" }
    local name = item_name_of(itemID, 0)
    if name and C_AuctionHouse.SendBrowseQuery then
        local ok, err = pcall(C_AuctionHouse.SendBrowseQuery,
            { searchString = name, sorts = {}, filters = {} })
        blog("browse_sent", { itemID = itemID, channel = "item", ok = ok, name = name,
            detail = err and tostring(err) or "SendBrowseQuery(名字，缓存即得)" })
        if ok then
            buyState.name = name
            return true
        end
    end
    -- name 为 nil：重试定时器已挂（见 item_name_of），buyState.item_browse 等待中
    return true
end

local function item_pick_and_bid()
    local st = buyState
    local keys = (#st.keys > 0) and st.keys or { st.key }
    local best = nil
    for _, key in ipairs(keys) do
        if key then
            local n = 0
            local okn, cnt = pcall(C_AuctionHouse.GetNumItemSearchResults, key)
            if okn and type(cnt) == "number" then n = cnt end
            for i = 1, n do
                local ok, r = pcall(C_AuctionHouse.GetItemSearchResultInfo, key, i)
                if ok and type(r) == "table" and r.auctionID and r.auctionID > 0
                    and (not r.itemKey or (r.itemKey.itemSuffix or 0) == 0) then
                    local unit = r.unitPrice
                    if type(unit) ~= "number" or unit <= 0 then unit = r.buyoutAmount end
                    local qty = r.quantity or 1
                    -- ★ PlaceBid 的 amount 是整堆总额（GUGU GuGuLedger 记 total=amount；
                    --   legacy PlaceAuctionBid 同语义）——传单件价会变成锁定保证金的
                    --   竞标出价而不是买断。总额 = 单件价 × qty。
                    -- 另：单笔花费上限按总额算（「单笔 20G」不是单件 20G），
                    -- 整堆总额超上限的挂单直接跳过（整堆只能整个买）。
                    if type(unit) == "number" and unit > 0 and unit <= st.unitCap
                        and unit * qty <= BUY.PROBE_CAP_G * 10000
                        and (not best or unit < best.unit) then
                        local unitPrice = (type(r.buyoutAmount) == "number" and r.buyoutAmount > 0)
                                          and r.buyoutAmount or unit
                        best = { auctionID = r.auctionID, unit = unit,
                                 amount = unitPrice * qty,
                                 qty = qty }
                    end
                end
            end
        end
    end
    if not best then
        blog("skip", { itemID = st.itemID, channel = "item",
            detail = ("无挂单 ≤ 上限 %.2fG（公平价 %.2fG）"):format(
                st.unitCap / 10000, st.fairUnit / 10000) })
        buyState = nil
        schedule_next()
        return
    end
    blog("bid_attempt", { itemID = st.itemID, channel = "item", auctionID = best.auctionID,
        unit = math.floor(best.unit), qty = best.qty, amount = best.amount,
        detail = ("PlaceBid(%d, %.2fG)，公平价 %.2fG"):format(
            best.auctionID, best.amount / 10000, st.fairUnit / 10000) })
    local ok, err = pcall(C_AuctionHouse.PlaceBid, best.auctionID, best.amount)
    if not ok then
        blog("bid_error", { itemID = st.itemID, auctionID = best.auctionID,
            detail = "PlaceBid 抛错: " .. tostring(err) })
        buyState = nil
        schedule_next()
        return
    end
    -- ★ PlaceBid 返回 ok ≠ 成交：若此刻 buyout 被抬价，amount 低于实时买断价就
    -- 变成「竞标 bid」——钱锁保证金、拿不到货。必须等
    -- AUCTION_HOUSE_PURCHASE_COMPLETED(arg1=auctionID) 才记账
    -- （GUGU GuGuLedger.lua:493 同款，pendingBid 匹配 arg 才算 won）。
    -- 这里只发 bid_sent，成交由 bf 的 OnEvent 处理。
    buyState = { phase = "bid_pending", channel = "item", itemID = st.itemID,
                 auctionID = best.auctionID, unit = best.unit, qty = best.qty,
                 target = st.target, sentAt = GetTime() }
    blog("bid_sent", { itemID = st.itemID, auctionID = best.auctionID,
        unit = math.floor(best.unit), qty = best.qty, amount = best.amount,
        detail = "已下发，等 AUCTION_HOUSE_PURCHASE_COMPLETED 确认" })
end

-- ── 调度 ────────────────────────────────────────────────────────────────
local function candidate_targets(rows)
    local list = {}
    -- v0.5.0：研究模式或 WATCH 过期 → 装备（WATCH）通道整体关闭。
    -- BUY.ENABLED=false 时 onScanPersisted 本就不启动，这里是双保险。
    local watch_dead = watch_expired() or (CFG.TRADE_MODE ~= "live")
    if watch_dead then
        blog("watch_gate", { detail = ("WATCH 通道关闭（expired=%s, trade_mode=%s）")
            :format(tostring(watch_expired()), tostring(CFG.TRADE_MODE)) })
    end
    -- 装备监视表优先（今晚真候选），再商品白名单
    for _, d in ipairs(rows or {}) do
        if watch_dead then break end
        local w = BUY.WATCH[d.itemID]
        if w and d.lowest <= w.fair * BUY.ITEM_MAX_RATIO
            and d.lowest <= BUY.PROBE_CAP_G * 10000 then
            list[#list + 1] = { itemID = d.itemID, channel = "item",
                                fairUnit = w.fair, note = w.note ~= "" and w.note or tostring(d.itemID) }
        end
    end
    for _, d in ipairs(rows or {}) do
        if BUY.WHITELIST[d.itemID] and d.roi >= BUY.ROI_MIN_BUY
            and d.lowest <= BUY.PROBE_CAP_G * 10000 then
            list[#list + 1] = { itemID = d.itemID, channel = "commodity",
                                fairUnit = d.median, note = d.name ~= "" and d.name or tostring(d.itemID) }
        end
    end
    return list
end

-- latch 绑扫描代数 seq：只认「新数据」为一代。
-- 用 at 是错的——open_with_cache 每次重评都会刷新 at，反复开关拍卖行
-- 就会把探针一次次重开；用 done 布尔是另一个极端——某轮扫描恰好没命中
-- WATCH 就永久静默（342k 挂单里 5 个监视目标落空是大概率事件）。
local function latch(note)
    local db = dbg()
    db.buyProbe = db.buyProbe or { steps = {} }
    db.buyProbe.done = true
    db.buyProbe.doneSeq = db.lastScan and db.lastScan.seq or 0
    db.buyProbe.note = note
    queue = nil
end

local function latched_for_scan(seq)
    local db = dbg()
    local bp = db.buyProbe
    return bp and bp.done and bp.doneSeq == seq or false
end

schedule_next = function()
    if buyState then return end
    if buysDone >= BUY.MAX_BUYS then latch("已达 MAX_BUYS，本轮停止") return end
    if not queue or #queue == 0 then
        latch("本轮候选已处理完")
        return
    end
    local t = table.remove(queue, 1)
    currentTarget = t
    local cap = math.min(math.floor(t.fairUnit * BUY.ITEM_MAX_RATIO), BUY.PROBE_CAP_G * 10000)
    -- 资金预检：商品通道最多吃 MAX_UNITS 件，按最大可能花费算；不够就跳过该目标
    -- （不 latch 本轮——下一轮扫描时钱可能够了；但同一轮内不再重试）
    local needed = (t.channel == "commodity") and cap * BUY.MAX_UNITS or cap
    local money = nil
    if GetMoney then
        local ok, m = pcall(GetMoney)
        if ok and type(m) == "number" then money = m end
    end
    if money and money < needed then
        blog("skip_money", { itemID = t.itemID, channel = t.channel,
            detail = ("需要最多 %.2fG，只有 %.2fG，跳过该目标")
                :format(needed / 10000, money / 10000) })
        C_Timer.After(0.5, schedule_next)
        return
    end
    blog("start", { itemID = t.itemID, channel = t.channel,
        detail = ("%s 公平价 %.2fG 上限 %.2fG"):format(
            t.note, t.fairUnit / 10000, cap / 10000) })
    local ret = (t.channel == "item") and buy_begin_item(t.itemID, t.fairUnit)
                                     or buy_begin(t.itemID, cap)
    if ret == "retry" then
        table.insert(queue, 1, t)   -- 让路重试：放回队首，等下轮 ticker
    elseif ret == false then
        C_Timer.After(0.5, schedule_next)   -- 单目标失败不阻塞后续
    end
end

-- 扫描落盘后回调：开一轮探针（每次扫描只开一轮）
onScanPersisted = function(rows)
    if not BUY.ENABLED then return end
    if buysDone >= BUY.MAX_BUYS then return end
    local db = dbg()
    local seq = db.lastScan and db.lastScan.seq or 0
    if latched_for_scan(seq) then return end
    if buyState then return end
    if not ah_open() then
        blog("skip", { detail = "拍卖行未打开，探针不启动" })
        return
    end
    queue = candidate_targets(rows)
    local nItem = 0
    for _, t in ipairs(queue) do if t.channel == "item" then nItem = nItem + 1 end end
    db.buyProbe = db.buyProbe or { steps = {} }
    db.buyProbe.candidates = #queue
    db.buyProbe.startedAt = time()
    blog("queued", { detail = ("候选 %d 个（装备 %d + 商品 %d）"):format(#queue, nItem, #queue - nItem) })
    if #queue == 0 then latch("扫描结果中无可买目标") return end
    C_Timer.After(1.0, function() if queue and not buyState then schedule_next() end end)
end

-- 独立 frame 监听搜索结果（商品 + 装备）+ 邮箱事件，不复用主 OnEvent 链
local mail_take_try   -- 前向声明：邮箱事件 → 自动取信（v0.3.6，卖出段赋值）
local bf = CreateFrame("Frame")
for _, e in ipairs({
    "COMMODITY_SEARCH_RESULTS_UPDATED", "COMMODITY_SEARCH_RESULTS_ADDED",
    "ITEM_SEARCH_RESULTS_UPDATED", "ITEM_SEARCH_RESULTS_ADDED",
    "AUCTION_HOUSE_BROWSE_RESULTS_UPDATED", "AUCTION_HOUSE_BROWSE_RESULTS_ADDED",
    "AUCTION_HOUSE_PURCHASE_COMPLETED", "COMMODITY_PURCHASE_SUCCEEDED",
    "AUCTION_HOUSE_CLOSED", "AUCTION_HOUSE_THROTTLED_MESSAGE_DROPPED",
    "MAIL_SHOW", "MAIL_INBOX_UPDATE",
}) do bf:RegisterEvent(e) end

local function has_full(fn, arg)
    if not fn then return true end
    local ok, v = pcall(fn, arg)
    return ok and v or false
end

bf:SetScript("OnEvent", function(_, event, arg1)
    if event == "AUCTION_HOUSE_CLOSED" then
        bottle("拍卖行关闭")
        queue = nil
        return
    elseif event == "AUCTION_HOUSE_THROTTLED_MESSAGE_DROPPED" then
        -- 目标回队重试（queue 为空时新建；currentTarget 由 bottle 清）
        local retry = buyState and buyState.target
        bottle("请求被限流")
        if retry then
            queue = queue or {}
            table.insert(queue, 1, retry)
            C_Timer.After(BUY.THROTTLE_BACKOFF_S, function()
                if queue and #queue > 0 and not buyState then schedule_next() end
            end)
        end
        return
    end
    if event == "MAIL_SHOW" or event == "MAIL_INBOX_UPDATE" then
        if mail_take_try then mail_take_try() end
        return
    end
    -- 成交事件 → 记账（GUGU 同款：API 成功 ≠ 成交，等事件才 record_purchase）
    if event == "AUCTION_HOUSE_PURCHASE_COMPLETED" then
        if buyState and buyState.phase == "bid_pending" and arg1 == buyState.auctionID then
            buysDone = buysDone + 1
            record_purchase(buyState.itemID, "item", buyState.unit, buyState.qty)
            blog("bid_confirmed", { itemID = buyState.itemID, auctionID = arg1,
                unit = buyState.unit, qty = buyState.qty,
                detail = "成交（AUCTION_HOUSE_PURCHASE_COMPLETED）" })
            buyState = nil
            schedule_next()
        end
        return
    end
    if event == "COMMODITY_PURCHASE_SUCCEEDED" then
        if buyState and buyState.phase == "commodity_pending" then
            buysDone = buysDone + 1
            record_purchase(buyState.itemID, "commodity", buyState.unit, buyState.qty)
            blog("purchase_confirmed", { itemID = buyState.itemID, channel = "commodity",
                qty = buyState.qty, detail = "成交（COMMODITY_PURCHASE_SUCCEEDED）" })
            buyState = nil
            schedule_next()
        end
        return
    end
    local st = buyState
    if not st then return end
    if event == "COMMODITY_SEARCH_RESULTS_UPDATED" or event == "COMMODITY_SEARCH_RESULTS_ADDED" then
        buy_on_commodity_results()
    elseif event == "AUCTION_HOUSE_BROWSE_RESULTS_UPDATED"
        or event == "AUCTION_HOUSE_BROWSE_RESULTS_ADDED" then
        if st.phase ~= "item_browse" then return end
        if not has_full(C_AuctionHouse.HasFullBrowseResults) then
            if C_AuctionHouse.RequestMoreBrowseResults then
                pcall(C_AuctionHouse.RequestMoreBrowseResults)
            end
            return
        end
        local okr, results = pcall(C_AuctionHouse.GetBrowseResults)
        local keys, seen = {}, {}
        if okr and type(results) == "table" then
            for _, r in ipairs(results) do
                local k = r.itemKey
                if k and k.itemID == st.itemID and (k.battlePetSpeciesID or 0) == 0 then
                    local tag = tostring(k.itemLevel or 0) .. ":" .. tostring(k.itemSuffix or 0)
                    if not seen[tag] and #keys < 8 then
                        seen[tag] = true
                        keys[#keys + 1] = k
                    end
                end
            end
        end
        blog("browse_keys", { itemID = st.itemID, channel = "item", keys = #keys,
            detail = ("浏览结果命中 %d 个 itemKey 变体"):format(#keys) })
        if #keys == 0 then
            st.key = { itemID = st.itemID, itemLevel = 0, itemSuffix = 0, battlePetSpeciesID = 0 }
            st.phase = "item_wait"
            item_search_key(st.key)
            return
        end
        st.keys = keys
        st.key = keys[1]
        st.phase = "item_wait"
        item_search_key(st.key)
    elseif event == "ITEM_SEARCH_RESULTS_UPDATED" or event == "ITEM_SEARCH_RESULTS_ADDED" then
        if st.phase ~= "item_wait" then return end
        local key = (type(arg1) == "table" and arg1) or st.key
        if key and key.itemID and key.itemID ~= st.itemID then return end
        if not has_full(C_AuctionHouse.HasFullItemSearchResults, key) then
            if C_AuctionHouse.RequestMoreItemSearchResults then
                pcall(C_AuctionHouse.RequestMoreItemSearchResults, key)
            end
            return
        end
        item_pick_and_bid()
    end
end)

-- 租期守卫：探针长期停在某 phase（服务端无响应/静默丢包）→ 收摊并推进。
-- 成交 pending 状态（bid_pending / commodity_pending）不消耗额度——
-- 服务器可能压根没成交（竞标被抬价），但额度不该被吞。
C_Timer.NewTicker(5, function()
    if buyState and buyState.sentAt and (GetTime() - buyState.sentAt) > BUY.LEASE_S then
        local pending = (buyState.phase == "bid_pending" or buyState.phase == "commodity_pending")
        blog("lease_expired", { phase = buyState.phase, itemID = buyState.itemID,
            detail = "租期超时收摊（pending 不消耗额度）" })
        buyState = nil
        if not pending then
            bottle("租期 " .. BUY.LEASE_S .. "s 超时")
        end
        schedule_next()
    end
end, 0)   -- 永久驻留：扫描可能发生在任何时刻，探针必须能接住

-- ══ v0.3 卖出探针（强门控：只卖本会话买入且已进包的物品）══════════════════
--
-- 买入成交后物品经邮箱进包（本服投递时机未知）。探针每 SELL_TICK_S 秒查一次：
-- AH 打开 && 有未 latch 的 db.purchases 条目 && 包里有该 itemID → 挂出：
--   · 价格 = clamp(公平价×0.9, 下限=买入价×1.5, 上限=公平价)；下限>上限 → 放弃（会亏）
--   · 公平价（★v0.3.2 修正）：装备通道优先 BUY.WATCH[itemID].fair（=GUGU 旧会话中位，
--     已复筛过的权威价）；商品通道才退 lastScan 的 d.median。绝不能只用自评中位——
--     全簿中位被「一铜挂单+天价挂单」污染（实测 12027 自评 13.88G vs 公平 6.45G，
--     2.15×），按污染价挂单 = 永不出手 + 吃 12h 押金 + 仓位卡死。
--   · 商品通道走 PostCommodity(location,duration,quantity,unit)，装备走
--     PostItem(location,duration,quantity,bid,buyout)——签名以 GUGU
--     GuGuLedger.lua:398-401 的 hook 形参为准
--   · 不调 ConfirmPostItem/ConfirmPostCommodity（避免重复上架；若本服
--     要求确认，探针日志会显示包里物品未减少，下一版再接）
--   · 逐笔推进：db.purchases 数组按 seq 遍历，每条各自 latch（sellLatched[seq]）

local SELL = {
    TICK_S = 10,          -- 查包周期
    RATIO = 0.9,          -- 挂价 = 公平价 × 0.9
    PROFIT_FLOOR = 1.5,   -- 挂价下限 = 买入单价 × 1.5
    MAX_POSTS = 1,        -- 每笔买入最多挂几次
    MAX_RETRIES = 5,      -- 非终态（定价不可算/Post 抛错）每会话重试上限，跨 /rl 重置
    DURATION = 1,         -- 1=12h（短挂省押金，探针定位）
}
local postsDone = 0
local sellGivenUp = {}   -- seq → 本会话已放弃（不写持久，跨 /rl 重新获得机会）
-- latch 持久化在 AHDriverDB.sellDone[seq]（跨 /rl 生存）。
-- 用内存表会在每次 /rl 后让全部 purchases 重新成为候选——若本服
-- 要求 ConfirmPost* 才真正执行（物品留包），就会每个 /rl 重挂一张。
-- 挂出成功后物品离包，bag_find 找不到 → 天然跳过；取消拍卖回包后
-- 允许重挂是期望行为（重挂），latch 只防"同一笔未处理完被反复触发"。

local function bag_find(itemID)
    -- 返回 {bag=, slot=, count=, isBound=} 或 nil（C_Container 权威，legacy 回退）
    if not (C_Container and C_Container.GetContainerNumSlots) then return nil end
    for bag = 0, 4 do
        local okn, n = pcall(C_Container.GetContainerNumSlots, bag)
        if okn and type(n) == "number" then
            for slot = 1, n do
                local ok, info = pcall(C_Container.GetContainerItemInfo, bag, slot)
                if ok and type(info) == "table" and info.itemID == itemID then
                    return { bag = bag, slot = slot,
                             count = info.stackCount or 1,
                             isBound = info.isBound or info.isLocked }
                end
            end
        end
    end
    return nil
end

local function sell_price_for(itemID, channel, boughtUnit)
    -- 公平价：装备优先 WATCH（GUGU 旧会话中位）；商品退本会话 deal 中位
    local fair, src
    local w = (not watch_expired()) and BUY.WATCH[itemID] or nil   -- v0.5.0 过期停用
    if w and w.fair then
        fair, src = w.fair, "WATCH"
    else
        local db = dbg()
        if not db.lastScan or not db.lastScan.deals then return nil, "无扫描报告" end
        for _, d in ipairs(db.lastScan.deals) do
            if d.itemID == itemID then fair = d.median src = "scan_median" break end
        end
        if not fair then return nil, "无该物品公平价（既不在 WATCH 也无扫描中位）" end
    end
    local low = math.floor(boughtUnit * SELL.PROFIT_FLOOR)
    local high = math.floor(fair)
    if low > high then
        return nil, ("下限 %.2fG > 上限 %.2fG（按公平价 %s，会亏，放弃）")
            :format(low / 10000, high / 10000, src)
    end
    return math.min(math.max(math.floor(fair * SELL.RATIO), low), high), nil, src
end

-- 单笔挂出。返回 "done"（终态，写持久 latch）或 "retry"（瞬态，会话内有限重试）。
-- ★ 终态只有两种：挂出成功；魂绑（永远不能挂）。其余一律 retry——
--   定价不可算可能因公平价数据更新而恢复（新扫描/WATCH 刷新），
--   Post 抛错可能是限流/瞬态。把 retry 也持久化的后果：买入后公平价
--   下移 → 永久跳过 → 货永远卡包里（资金锁定），比不持久化更差。
local function sell_one(lp, loc, attempt)
    -- GUGU 仲裁忙时不抢上架通道（与买入侧同一让路纪律；上架也是 AH 写操作）
    if gugu_busy() then
        blog("sell_yield", { itemID = lp.itemID, seq = lp.seq, attempt = attempt,
            detail = "GUGU 通道忙，等下轮 ticker 再试" })
        return "retry"
    end
    if loc.isBound then
        blog("sell_skip_bound", { itemID = lp.itemID, seq = lp.seq,
            detail = "包内该物品魂绑/锁定，不能挂" })
        return "done"
    end
    local price, why, src = sell_price_for(lp.itemID, lp.channel, lp.unit)
    if not price then
        blog("sell_skip_price", { itemID = lp.itemID, seq = lp.seq, attempt = attempt,
            detail = why .. ("（第 %d/%d 次）"):format(attempt, SELL.MAX_RETRIES) })
        return "retry"
    end
    if not (ItemLocation and ItemLocation.CreateFromBagAndSlot) then
        blog("sell_skip_api", { itemID = lp.itemID, seq = lp.seq, attempt = attempt,
            detail = "ItemLocation 不可用（legacy 客户端）" })
        return "retry"
    end
    local okL, location = pcall(ItemLocation.CreateFromBagAndSlot, loc.bag, loc.slot)
    if not okL or not location then
        blog("sell_skip_api", { itemID = lp.itemID, seq = lp.seq, attempt = attempt,
            detail = "CreateFromBagAndSlot 抛错" })
        return "retry"
    end
    local qty = math.min(loc.count, lp.channel == "commodity" and BUY.MAX_UNITS or 1)
    local okP, errP
    if lp.channel == "commodity" then
        blog("post_attempt", { itemID = lp.itemID, seq = lp.seq, channel = "commodity", qty = qty,
            unit = price, detail = ("PostCommodity %d 件 @ %.2fG/件（公平价源 %s）")
                :format(qty, price / 10000, src) })
        okP, errP = pcall(C_AuctionHouse.PostCommodity, location, SELL.DURATION, qty, price)
    else
        blog("post_attempt", { itemID = lp.itemID, seq = lp.seq, channel = "item", qty = qty,
            unit = price, detail = ("PostItem %d 件 @ %.2fG（公平价源 %s）")
                :format(qty, price * qty / 10000, src) })
        -- PostItem 的 bid/buyout 都是总额：bid=buyout（直买价）
        okP, errP = pcall(C_AuctionHouse.PostItem, location, SELL.DURATION, qty, price * qty, price * qty)
    end
    if not okP then
        blog("post_error", { itemID = lp.itemID, seq = lp.seq, attempt = attempt,
            detail = "Post 抛错: " .. tostring(errP) })
        return "retry"
    end
    postsDone = postsDone + 1
    blog("post_sent", { itemID = lp.itemID, seq = lp.seq, channel = lp.channel,
        qty = qty, unit = price,
        detail = "挂单已下发（确认以包内数量减少/OWNED 更新为准）" })
    return "done"
end

local sellAttempts = {}   -- seq → 会话内已试次数（不持久化：跨 /rl 重新获得机会）

local function sell_try()
    if postsDone >= SELL.MAX_POSTS * BUY.MAX_BUYS then return end
    local db = dbg()
    local list = db.purchases
    if not list or #list == 0 then return end
    if buyState then return end                       -- 买入探针在跑，不抢
    if not ah_open() then return end
    -- 按 seq 升序推进；每条未终态的都要试（一笔挂单不阻塞其他笔）
    local done = db.sellDone or {}
    for _, lp in ipairs(list) do
        local key = lp.seq or lp.at
        if not done[key] then
            if sellGivenUp[key] then
                -- 本会话已放弃（不写持久）：公平价/瞬态错误可能下个 /rl 已恢复
            elseif (sellAttempts[key] or 0) >= SELL.MAX_RETRIES then
                sellGivenUp[key] = true
                blog("sell_give_up", { itemID = lp.itemID, seq = key,
                    detail = ("本会话重试 %d 次未果，等待下次 /rl 再试"):format(SELL.MAX_RETRIES) })
            else
                local n = (sellAttempts[key] or 0) + 1
                local loc = bag_find(lp.itemID)
                if loc then                           -- 没进包就跳过，留着下次
                    sellAttempts[key] = n
                    local verdict = sell_one(lp, loc, n)
                    if verdict == "done" then
                        db.sellDone = db.sellDone or {}
                        db.sellDone[key] = true       -- 终态持久化：跨 /rl 不重复处理
                    elseif verdict == "yield" then
                        sellAttempts[key] = n - 1     -- 让路不计次：GUGU 忙是外部瞬态
                    end
                end
            end
        end
    end
end

C_Timer.NewTicker(SELL.TICK_S, sell_try, 0)   -- 永久驻留：邮件进包时机未知

-- ══ v0.3.6 自动取信（买入→卖出闭环的断点）════════════════════════════
-- 买入成交后物品先落邮箱（不直接进包），卖出 ticker 永远等不到。本段在
-- MAIL_SHOW / MAIL_INBOX_UPDATE 时只取「本会话买入」的物品附件：
--   · 扫 inbox 前 100 封（GUGU 同款上界），非 COD（cod==0）、发票 subject
--     判 won、附件 GetInboxItem(i,j) 的 itemID ∈ purchases 集合 → TakeInboxItem
--   · 每次只取一个匹配附件即返回（服务端取件后重排 j 索引），靠事件驱动
--   · 全局 API 形参以 GUGU GuGuMarketDeskLive.lua:54-59 实证为准
local MAIL = {
    MAX_SCAN = 100,        -- inbox 扫描上界（GUGU 同款）
}
local function purchased_itemIDs()
    local db = dbg()
    local out = {}
    for _, lp in ipairs(db.purchases or {}) do
        out[lp.itemID] = true
    end
    return out
end

mail_take_try = function()
    if not (GetInboxNumItems and GetInboxHeaderInfo and GetInboxItem
            and TakeInboxItem) then
        blog("mail_skip_api", { detail = "邮箱 API 缺失（GetInboxNumItems/GetInboxItem/TakeInboxItem）" })
        return
    end
    local db = dbg()
    local list = db.purchases
    if not list or #list == 0 then return end
    local want = purchased_itemIDs()
    local okc, count, total = pcall(GetInboxNumItems)
    if not okc or type(count) ~= "number" or count <= 0 then return end
    -- ★ 每次只取一个匹配附件即返回：服务端每取走一个附件就重排 j 索引并
    -- 重发 MAIL_INBOX_UPDATE，用旧索引继续连取会丢附件/取错。取走一个后
    -- 本函数 return，靠下一次 MAIL_INBOX_UPDATE 再推进（事件天然驱动）。
    for i = 1, math.min(count, MAIL.MAX_SCAN) do
        -- GUGU GuGuMarketDeskLive.lua:54 是 8 返回值：_,_,_,subject,money,cod,_,attachments
        -- pcall 把 ok 塞第 1 位 → 需要 9 个槽。错位会让 subject 拿到 sender 名、
        -- cod 拿到 money，附件判定全部落空（本轮已踩，selftest 场景 R 守护）
        local okh, _, _, _, subject, _, cod, _, attachments = pcall(GetInboxHeaderInfo, i)
        if okh and type(attachments) == "number" and attachments > 0 and (cod or 0) == 0 then
            local won = false
            if GetInboxInvoiceInfo then
                local oki, inv = pcall(GetInboxInvoiceInfo, i)
                won = oki and inv == "buyer"
            end
            if subject == "won" or won then
                for j = 1, 12 do
                    local oki2, _, itemID, _, n = pcall(GetInboxItem, i, j)
                    if oki2 and type(itemID) == "number" and want[itemID]
                        and type(n) == "number" and n > 0 then
                        local okk, err = pcall(TakeInboxItem, i, j)
                        blog("mail_take_attempt", { itemID = itemID, qty = n, ok = okk,
                            detail = okk and ("取了 %d 件（信箱 %d 附件 %d）"):format(n, i, j)
                                     or ("TakeInboxItem 抛错: " .. tostring(err)) })
                        if okk then
                            blog("mail_taken", { itemID = itemID,
                                detail = ("取 1 件（信箱 %d 附件 %d），等下一次 MAIL_INBOX_UPDATE"):format(i, j) })
                            return   -- 单件即返，防索引重排丢附件
                        end
                    end
                end
            end
        end
    end
end


NS._private.buy = {
    schedule_next = schedule_next,
    candidate_targets = candidate_targets,
    buy_begin_item = buy_begin_item,
    buy_begin = buy_begin,
    item_pick_and_bid = item_pick_and_bid,
    on_commodity_results = buy_on_commodity_results,
    mail_take_try = mail_take_try,
    MAIL = MAIL,
    bag_find = bag_find,
    SELL = SELL,
    BUY = BUY,
    state = function() return buyState end,
}

NS._private.watch = {
    watch_meta = function() return BUY.WATCH_META end,
    watch_expired = watch_expired,
    expiry_note = watch_expiry_note,
}

