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
local function parse_replicate()
    local n = C_AuctionHouse.GetNumReplicateItems()
    local byItem = {}
    local names = {}
    for i = 1, n do
        local ok, name, _, stack, _, _, _, _, _, buyout, _, _, _, _, _, _, itemID =
            pcall(C_AuctionHouse.GetReplicateItemInfo, i)
        if ok and type(itemID) == "number" and itemID > 0
            and type(stack) == "number" and stack > 0
            and type(buyout) == "number" and buyout > 0 then
            local up = unit_price(buyout, stack)
            if up and up >= 0 then
                local e = byItem[itemID]
                if not e then
                    e = { lots = {}, name = name }
                    byItem[itemID] = e
                end
                e.lots[#e.lots + 1] = up
                if name and name ~= "" then e.name = name end
            end
        end
    end
    return byItem, n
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

-- ── 事件接线 ────────────────────────────────────────────────────────────────

local f = CreateFrame("Frame")
f:RegisterEvent("REPLICATE_ITEM_LIST_UPDATE")
f:RegisterEvent("AUCTION_HOUSE_CLOSED")
f:SetScript("OnEvent", function(_, event)
    if event == "REPLICATE_ITEM_LIST_UPDATE" and scan then
        local ok, err = pcall(function()
            local byItem, n = parse_replicate()
            local rows = evaluate(byItem)
            local db = dbg()
            db.lastScan = {
                at = time(), requestedAt = scan.requestedAt,
                replicateCount = n, items = byItem and 0 or 0,
                deals = rows, dealCount = #rows,
                elapsed = math.floor((GetTime() - scan.t0) * 1000),
                version = "0.1.0",
            }
            -- byItem 全量落盘体积大（几万挂单），第一版只落 deals；
            -- 需要全簿时改这里：db.lastScan.book = byItem
            msg(("扫描完成：%d 条挂单 → %d 个候选（%.1fs）")
                :format(n, #rows, GetTime() - scan.t0))
            for i = 1, math.min(8, #rows) do
                local r = rows[i]
                msg(("%d. %s 最低%.0f银/件 中位%.0f银 ROI=%d%% (%d单)")
                    :format(i, r.name or r.itemID, r.lowest / 100, r.median / 100,
                            math.floor(r.roi * 100), r.lots))
            end
            scan = nil
        end)
        if not ok then
            dbg().errors = dbg().errors or {}
            dbg().errors[#dbg().errors + 1] = { at = time(), where = "replicate_parse", err = tostring(err) }
            scan = nil
        end
    elseif event == "AUCTION_HOUSE_CLOSED" then
        if scan then
            dbg().errors = dbg().errors or {}
            dbg().errors[#dbg().errors + 1] = { at = time(), where = "scan_aborted", err = "AH 关闭，扫描作废" }
            scan = nil
        end
    end
end)

-- ── 斜杠命令 ────────────────────────────────────────────────────────────────

SLASH_AHDRIVER1 = "/ahd"
SlashCmdList["AHDRIVER"] = function(arg)
    arg = (arg or ""):lower()
    if arg == "scan" then
        if scan then msg("扫描进行中，等待 REPLICATE_ITEM_LIST_UPDATE") return end
        local s, err = begin_scan()
        if not s then
            msg("扫描失败：" .. tostring(err))
            dbg().errors = dbg().errors or {}
            dbg().errors[#dbg().errors + 1] = { at = time(), where = "begin_scan", err = tostring(err) }
        else
            scan = s
            msg("已请求全量扫描，等待数据返回（保持拍卖行打开）…")
        end
    elseif arg == "status" then
        local db = dbg()
        local ls = db.lastScan
        if not ls then msg("尚无扫描结果，/ahd scan 开始") return end
        msg(("上次扫描 @%s：%d 挂单，%d 候选，耗时 %dms")
            :format(date("%H:%M:%S", ls.at), ls.replicateCount or 0, ls.dealCount or 0, ls.elapsed or 0))
    elseif arg == "reset" then
        AHDriverDB = nil
        msg("已清空")
    else
        msg("用法：/ahd scan | status | reset")
    end
end

NS._private = { parse_replicate = parse_replicate, evaluate = evaluate, CFG = CFG }
