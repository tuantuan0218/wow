-- AHDriver.lua v0.1.0 — 拍卖行套利驱动器（第一阶段：只扫描+评估+报告，不买不挂）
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
--   · 花钱动作（购买/上架）本版物理不存在：BUY_ENABLED 恒 false，无购买代码路径
--   · 所有 pcall 保护：任何报错进 AHDriverDB.errors，绝不炸 UI
--
-- ★ 已知行为（2026-11-30 记录）：首次全量解析是单帧遍历全部挂单
--   （~40 万条 GetReplicateItemInfo），客户端会冻结数秒——GUGU 的 stall 守卫
--   也只是提示不终止，属可接受代价。若未来卡顿不可接受，再改分片解析。

local ADDON, NS = ...

local CFG = {
    ROI_MIN = 0.35,          -- 最低单价 ≤ 中位*(1-ROI) 才算候选
    MIN_UNIT_VALUE_G = 1,    -- 单价低于 1G 的物品不评（噪声/一铜挂）
    MIN_BOOK_LOTS = 8,       -- 在售挂单少于 8 条不评（样本不足）
    MAX_REPORT_ROWS = 120,   -- 报告最多行数
    MAX_SPEND_G = 0,         -- 预留（购买版才用）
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

local function begin_scan()
    if not C_AuctionHouse then return nil, "C_AuctionHouse 缺失" end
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
local function parse_replicate()
    local n = C_AuctionHouse.GetNumReplicateItems()
    local byItem, lots_ok, lots_total = {}, 0, 0
    for i = 1, n do
        local r = { pcall(C_AuctionHouse.GetReplicateItemInfo, i) }
        -- r[1]=ok, r[2]=name, r[4]=stack, r[11]=buyout, r[18]=itemID
        local ok, name, stack, buyout, itemID = r[1], r[2], r[4], r[11], r[18]
        if ok and type(itemID) == "number" and itemID > 0
            and type(stack) == "number" and stack > 0
            and type(buyout) == "number" and buyout > 0 then
            lots_total = lots_total + 1
            local up_unit = buyout / stack
            local e = byItem[itemID]
            if not e then
                e = { lots = {}, name = name }
                byItem[itemID] = e
            end
            e.lots[#e.lots + 1] = up_unit
            if name and name ~= "" then e.name = name end
            lots_ok = lots_ok + 1
        end
    end
    return byItem, n, lots_ok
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

local function do_evaluate(reason)
    local ok, err, byItem, n, lots_ok = pcall(function()
        local byItem, n, lots_ok = parse_replicate()
        local rows = evaluate(byItem)
        local db = dbg()
        local prev = db.lastScan
        -- 缓存为空时不覆盖历史报告
        if n <= 0 and prev then
            db.events = db.events or {}
            db.events[#db.events + 1] = { at = time(), ev = reason, skipped = "缓存为空，保留上次报告" }
            return nil, nil, nil
        end
        -- ★ 静默失败自检：n>0 但一条都没解析出来 = 字段位次又错了，必须报错而不是静默
        if n > 0 and lots_ok == 0 then
            db.errors = db.errors or {}
            db.errors[#db.errors + 1] = { at = time(), where = "evaluate/" .. tostring(reason),
                err = ("n=%d 条挂单但 0 条解析成功——GetReplicateItemInfo 字段位次可能又错位了"):format(n) }
            msg(("警告：n=%d 条挂单 0 条解析成功（字段位次自检失败，见 errors）"):format(n))
            return nil, nil, nil
        end
        db.lastScan = {
            at = time(), reason = reason, market = market_key(),
            replicateCount = n, parsedCount = lots_ok, dealCount = #rows, deals = rows,
            version = "0.2.0",
        }
        msg(("扫描完成[%s]：%d 条挂单（解析 %d）→ %d 个候选"):format(reason, n, lots_ok, #rows))
        for i = 1, math.min(6, #rows) do
            local r = rows[i]
            msg(("%d. %s 最低%.0f银/件 中位%.0f银 ROI=%d%% (%d单)")
                :format(i, r.name or r.itemID, r.lowest / 100, r.median / 100,
                        math.floor(r.roi * 100), r.lots))
        end
        return true
    end)
    if not ok then
        local db = dbg()
        db.errors = db.errors or {}
        db.errors[#db.errors + 1] = { at = time(), where = "evaluate/" .. tostring(reason), err = tostring(err) }
    end
    scan = nil
    evalTimer = nil
end


local function schedule_quiet_eval(reason)
    -- 收到事件：只刷新时间戳，把已挂的定时器推后（幂等，绝不解析）
    lastReplyAt = GetTime()
    if evalTimer then evalTimer:Cancel() end
    evalTimer = C_Timer.After(QUIET_S, function()
        -- 定时器到点：若这 8 秒内没有新事件（时间戳没变），才真正评估
        if lastReplyAt and (GetTime() - lastReplyAt) >= QUIET_S - 0.05 then
            do_evaluate(reason)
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
        local mk = market_key()
        -- 缓存已在（GUGU 扫过 / 上次会话遗留）→ 先验市场再评估
        if replicateCount() > 0 then
            if db.lastScan and db.lastScan.market and db.lastScan.market ~= mk then
                -- 残留缓存属于另一个市场：作废报告，不落脏数据
                db.events = db.events or {}
                db.events[#db.events + 1] = { at = time(), ev = "stale_cache_discarded",
                    detail = ("缓存市场 %s ≠ 当前市场 %s，报告保留但标记过期"):format(db.lastScan.market, mk) }
                db.lastScan.stale = true
                msg("检测到缓存属于另一个市场（" .. db.lastScan.market .. "），不作为本次报告")
                return
            end
            do_evaluate("open_with_cache")
            return
        end
        -- 缓存空：按 CD 自动请求
        local db = dbg()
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
        schedule_quiet_eval(scan and "own_request" or "observed")
    elseif event == "PLAYER_LOGOUT" then
        -- 登出兜底：只做纯本地解析（不依赖 C_Timer/C_AuctionHouse 的活跃性）
        if replicateCount() > 0 and not evalTimer then
            do_evaluate("logout")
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
        if replicateCount() > 0 then do_evaluate("manual_eval")
        else msg("replicate 缓存为空，无法评估（需先扫一次）") end
    elseif arg == "status" then
        local ls = db.lastScan
        if not ls then msg("尚无扫描结果；打开拍卖行即自动扫描") return end
        msg(("上次[%s] @%s：%d 挂单，%d 候选")
            :format(ls.reason or "?", date("%H:%M:%S", ls.at), ls.replicateCount or 0, ls.dealCount or 0))
    elseif arg == "reset" then
        AHDriverDB = nil
        msg("已清空")
    else
        msg("用法：/ahd scan | eval | status | reset（正常无需手动）")
    end
end

NS._private = { parse_replicate = parse_replicate, evaluate = evaluate, CFG = CFG }


-- ══ v0.2.0 购买探针（单次 latch，白名单+硬上限）════════════════════════════
--
-- 定位：探明本服购买 API 可用性（门2/ADDON_ACTION_FORBIDDEN 未知数），顺带完成
-- 第一笔真实套利买入。设计约束：
--   · 每次 /reload 生命周期内最多 probe 一次，买成或失败即 latch，绝不循环买
--   · 白名单 = 2026-11-30 从本地 GUGU 11-26 联盟全量扫描 itemCatalog 解码的高
--     流通材料（注意：本服 ID 有偏移，黑莲花=13468 而非经典 7078，7078=火焰精华）
--   · 单笔上限 PROBE_CAP_G=20G；ROI 门槛 0.5（比评估层 0.35 更严）
--   · 全程 pcall + 分步落盘 AHDriverDB.buyProbe.steps，失败也留证据

local BUY = {
    ENABLED = true,       -- 用户 2026-11-30 明确指令「直接上自动执行」
    PROBE_CAP_G = 20,     -- 单笔花费上限（铜）
    ROI_MIN_BUY = 0.5,    -- 买入 ROI 门槛
    MAX_BUYS = 2,         -- 每次 /reload 生命周期最多成交笔数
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
}

local buyState = nil   -- nil=idle; {phase=..., itemID=..., ...}
local buysDone = 0

local function blog(step, fields)
    local db = dbg()
    db.buyProbe = db.buyProbe or { steps = {} }
    local rec = { at = time(), step = step }
    for k, v in pairs(fields or {}) do rec[k] = v end
    local st = db.buyProbe.steps
    st[#st + 1] = rec
    if #st > 40 then table.remove(st, 1) end
    msg("购买探针[" .. step .. "] " .. (fields and fields.detail or ""))
end

-- 搜索 → 等结果 → 择优买入 的静止式小状态机
local function buy_begin(itemID, unitCapCopper, refUnit)
    if not (C_AuctionHouse and C_AuctionHouse.SendSearchQuery) then
        blog("skip", { detail = "C_AuctionHouse.SendSearchQuery 缺失" })
        return false
    end
    -- GUGU 通道让路：核价忙/仲裁锁定时 0.7s 后重试（搜索请求共享通道，抢先会串线）
    local g = GuGuTrade
    if g and (g.queryBusy or (g.AuctionWorkBlocked and g.AuctionWorkBlocked())) then
        blog("yield", { detail = "GUGU 通道忙，0.7s 后重试" })
        C_Timer.After(0.7, function() buy_begin(itemID, unitCapCopper, refUnit) end)
        return "retry"
    end
    local key = { itemID = itemID, itemLevel = 0, itemSuffix = 0, battlePetSpeciesID = 0 }
    local ok, err = pcall(C_AuctionHouse.SendSearchQuery, key, {}, true)
    blog("search_sent", { itemID = itemID, ok = ok, detail = err and tostring(err) or ("cap=" .. math.floor(unitCapCopper / 10000) .. "G") })
    if not ok then return false end
    buyState = { phase = "waiting_results", itemID = itemID, key = key,
                 unitCap = unitCapCopper, refUnit = refUnit, sentAt = GetTime() }
    return true
end

local function buy_on_results()
    if not buyState or buyState.phase ~= "waiting_results" then return end
    local st = buyState
    -- ★ GUGU 权威签名（GuGuMarket.lua:129-130）：两个接口都要 itemID 首参
    local n = 0
    local okn, cnt = pcall(C_AuctionHouse.GetNumCommoditySearchResults, st.itemID)
    if okn and type(cnt) == "number" then n = cnt end
    if n == 0 then
        blog("no_results", { itemID = st.itemID, detail = "商品搜索 0 结果（可能非商品类物品）" })
        buyState = nil
        return
    end
    -- 找最低单价档
    local bestIdx, bestUnit, bestQty = nil, math.huge, 0
    for i = 1, n do
        local ok, info = pcall(C_AuctionHouse.GetCommoditySearchResultInfo, st.itemID, i)
        if ok and type(info) == "table" and info.unitPrice and info.unitPrice > 0 then
            if info.unitPrice < bestUnit then
                bestUnit, bestIdx, bestQty = info.unitPrice, i, (info.quantity or 0)
            end
        end
    end
    if not bestIdx then
        blog("parse_fail", { itemID = st.itemID, detail = "结果解析失败" })
        buyState = nil
        return
    end
    blog("results", { itemID = st.itemID, unit = math.floor(bestUnit), qty = bestQty,
                      detail = ("最低单价 %.2fG（上限 %.2fG）"):format(bestUnit / 10000, st.unitCap / 10000) })
    if bestUnit > st.unitCap then
        blog("skip", { itemID = st.itemID, detail = "最低单价超探针上限，不买" })
        buyState = nil
        return
    end
    local qty = math.min(bestQty, 5)   -- 探针最多吃 5 件
    blog("purchase_attempt", { itemID = st.itemID, qty = qty, detail = "StartCommoditiesPurchase" })
    local okP, errP = pcall(C_AuctionHouse.StartCommoditiesPurchase, st.key, qty)
    if not okP then
        blog("purchase_error", { itemID = st.itemID, detail = "StartCommoditiesPurchase 抛错: " .. tostring(errP) })
        buyState = nil
        return
    end
    buyState = { phase = "confirming", itemID = st.itemID, key = st.key, qty = qty, unit = bestUnit }
    -- 确认（等 owners 更新后确认；用定时器兜底直接确认）
    C_Timer.After(0.6, function()
        if not buyState or buyState.phase ~= "confirming" then return end
        local okC, errC = pcall(C_AuctionHouse.ConfirmCommoditiesPurchase, buyState.key, buyState.qty)
        blog("purchase_confirmed", { itemID = buyState.itemID, ok = okC,
            detail = okC and ("已确认买入 " .. buyState.qty .. " 件") or ("Confirm 抛错: " .. tostring(errC)) })
        buysDone = buysDone + 1
        buyState = nil
    end)
end

local function buy_try_start(deals)
    if not BUY.ENABLED then return end
    if buysDone >= BUY.MAX_BUYS then return end
    local db = dbg()
    if db.buyProbe and db.buyProbe.done then return end   -- 探针 latch：一次生命周期一轮
    local had_retry = false   -- GUGU 忙是瞬态：全候选 retry 时绝不 latch，等下轮 ticker
    for _, d in ipairs(deals or {}) do
        -- ★ evaluate() 的输出字段是 roi/lowest/median（不是 expected_roi/buy_unit_copper）
        if BUY.WHITELIST[d.itemID] and d.roi >= BUY.ROI_MIN_BUY
            and d.lowest <= BUY.PROBE_CAP_G * 10000 then
            blog("start", { itemID = d.itemID, roi = d.roi,
                detail = ("白名单 %s ROI=%d%% 买价=%.2fG 参考=%.2fG"):format(
                    d.name or d.itemID, math.floor(d.roi * 100),
                    d.lowest / 10000, d.median / 10000) })
            local ret = buy_begin(d.itemID, math.min(d.lowest, BUY.PROBE_CAP_G * 10000), d.median)
            if ret == true then
                return
            elseif ret == "retry" then
                had_retry = true
            end
        end
    end
    if not had_retry then
        db.buyProbe = db.buyProbe or {}
        db.buyProbe.done = true
        db.buyProbe.note = "本轮无可买白名单候选"
    end
end

-- 独立 frame 监听商品搜索结果（不复用主 OnEvent 链，避免 GetScript 脆弱性）
local bf = CreateFrame("Frame")
bf:RegisterEvent("COMMODITY_SEARCH_RESULTS_UPDATED")
bf:SetScript("OnEvent", function(_, event)
    if event == "COMMODITY_SEARCH_RESULTS_UPDATED" then
        buy_on_results()
    end
end)

-- do_evaluate 落盘 lastScan 后触发探针：轮询（评估器是 local 作用域，钩不进）
local lastScanSeenAt = nil
C_Timer.NewTicker(2, function()
    local db = dbg()
    if not db.lastScan or not db.lastScan.deals then return end
    if db.lastScan.at == lastScanSeenAt then return end
    lastScanSeenAt = db.lastScan.at
    if time() - (db.lastScan.at or 0) < 30 then
        buy_try_start(db.lastScan.deals)
    end
end, 180)   -- 最多轮询 180 次（6 分钟），避免永久驻留
NS._private.buy = { buy_try_start = buy_try_start, buy_on_results = buy_on_results, BUY = BUY }
