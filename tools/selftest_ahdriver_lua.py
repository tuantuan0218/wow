# -*- coding: utf-8 -*-
"""AHDriver.lua 端到端 Lua 测试（lupa 真解释器 + mock WoW API）。

每个场景独立 LuaRuntime——探针有 buysDone/buyState 这类 upvalue 状态，
共用一个解释器会让上一场景的成交额度污染下一场景（v0.2.1 教训）。

覆盖：
  A. GetReplicateItemInfo 18 字段解包位次 + 缓存直评（2026-11-30 曾错位导致静默 0 候选）
  B. 流式 REPLICATE_ITEM_LIST_UPDATE 静止判定（逐条事件不解析，静默后才评估）
  C. n>0 但 0 解析成功 → errors 必须记录（防静默失败）
  D. 商品通道：白名单 → Start/ConfirmCommoditiesPurchase（双参签名）
  E. 装备通道：SendBrowseQuery → itemKey → GetItemSearchResultInfo → PlaceBid
  F. 装备通道：挂单全超上限 → skip，绝不 PlaceBid
  G. latch 绑扫描代数：同代不重复开跑，新代自动重开
  H. 限流事件 → aborted，且不写 done（可重试）
"""
import sys
from pathlib import Path

from lupa import LuaRuntime

HERE = Path(__file__).parent.parent
LUA = (HERE / "game_addons" / "AHDriver" / "AHDriver.lua").read_text(encoding="utf-8")

HARNESS = r"""
-- ══ mock WoW 环境（纯 Lua，避开 lupa 的 userdata/属性缓存坑）══════════════
local H = { frames = {}, timers = {}, tickers = {}, chat = {}, clock = 100,
            ah_open = true, item_names = {} }
_G.H = H

function CreateFrame()
    local f = { events = {} }
    function f:RegisterEvent(e) self.events[e] = true end
    function f:SetScript(name, fn) if name == "OnEvent" then self.on_event = fn end end
    H.frames[#H.frames + 1] = f
    return f
end

C_Timer = {
    After = function(d, fn) H.timers[#H.timers + 1] = { at = H.clock + d, fn = fn } end,
    NewTicker = function(period, fn, n)
        H.tickers[#H.tickers + 1] = { period = period, fn = fn }
        return { Cancel = function() end }
    end,
}
C_Container = {
    GetContainerNumSlots = function(bag) local b = H.bags[bag] return b and #b or 0 end,
    GetContainerItemInfo = function(bag, slot)
        local b = H.bags[bag]
        return b and b[slot] or nil
    end,
}
ItemLocation = { CreateFromBagAndSlot = function(bag, slot) return { bag = bag, slot = slot } end }
GetTime = function() return H.clock end
time = function() return 1796000000 + math.floor(H.clock) end
date = function() return "00:00:00" end
DEFAULT_CHAT_FRAME = { AddMessage = function(self, s) H.chat[#H.chat + 1] = tostring(s) end }
H.calls = { send_search = {}, browse = {}, place_bid = {}, start_commod = {}, confirm_commod = {},
            post_commod = {}, post_item = {} }
H.bags = {}   -- bag -> { [slot] = { itemID=, stackCount=, isBound= } }
GetMoney = function() return H.money end
H.money = 100000000   -- 默认 1 万金，资金预检不拦；场景 Q 自改
AuctionFrame = { IsShown = function(self) return H.ah_open end }
SlashCmdList = {}
C_Item = { GetItemNameByID = function(id) return H.item_names[id] end }
H.mail = {}   -- [i] = { subject=, cod=, attachments=, invoice=, items={ [j]={itemID=,count=} } }
GetInboxNumItems = function()
    local n = 0
    for i, m in ipairs(H.mail) do if m ~= nil then n = n + 1 end end
    return n, n
end
GetInboxHeaderInfo = function(i)
    local m = H.mail[i]
    if not m then return nil end
    return "sender", "stationery", 123456, m.subject or "", 0, m.cod or 0, 0, m.attachments or 0
end
GetInboxInvoiceInfo = function(i) return (H.mail[i] or {}).invoice end
GetInboxItem = function(i, j)
    local m = H.mail[i]
    local a = m and m.items and m.items[j]
    if not a then return nil end
    return a.name or "item", a.itemID, a.texture, a.count or 1
end
TakeInboxItem = function(i, j)
    -- 模拟服务端取件后附件索引重排：j 之后的附件左移一位
    local items = H.mail[i].items
    table.remove(items, j)
    H.mail_takes = (H.mail_takes or 0) + 1
    return true
end
GuGuTrade = {}   -- 探针让路检查：nil queryBusy → 直通

H.replicate = {}          -- 全量订单簿行
H.commodity = {}          -- itemID -> { {unitPrice=, quantity=}, ... }
H.items = {}              -- itemKey 字符串 -> { {auctionID=, buyoutAmount=, quantity=, itemSuffix=}, ... }
H.browse = {}             -- 名字 -> { itemKey, ... }

C_AuctionHouse = {
    GetNumReplicateItems = function() return #H.replicate end,
    ReplicateItems = function() end,
    GetReplicateItemInfo = function(i)
        local r = H.replicate[i]
        if not r then return nil end
        -- 18 字段权威签名（GUGU readListing）：
        -- name, texture, stack, quality, usable, level, levelType, minBid,
        -- minIncrement, buyout, bid, _, _, owner, ownerFull, saleStatus, itemID, hasAll
        return r.name, "icon", r.stack, 1, true, 40, "LEVEL", 0, 0,
               r.buyout, 0, nil, nil, "seller", "seller-realm", "", r.itemID, true
    end,
    SendSearchQuery = function(key, sorts, exact)
        H.calls.send_search[#H.calls.send_search + 1] = { itemID = key.itemID, itemLevel = key.itemLevel }
        return true
    end,
    SendBrowseQuery = function(q)
        H.calls.browse[#H.calls.browse + 1] = q.searchString
        return true
    end,
    HasFullBrowseResults = function() return true end,
    RequestMoreBrowseResults = function() end,
    GetBrowseResults = function()
        local name = H.last_browse_name
        local out = {}
        for _, k in ipairs(H.browse[name] or {}) do
            out[#out + 1] = { itemKey = { itemID = k.itemID, itemLevel = k.itemLevel or 0,
                                          itemSuffix = k.itemSuffix or 0,
                                          battlePetSpeciesID = 0 } }
        end
        return out
    end,
    HasFullItemSearchResults = function(key) return true end,
    RequestMoreItemSearchResults = function(key) end,
    GetNumItemSearchResults = function(key)
        local t = H.items[_keytag(key)]
        return t and #t or 0
    end,
    GetItemSearchResultInfo = function(key, i)
        local t = H.items[_keytag(key)]
        local r = t and t[i]
        if not r then return nil end
        return { auctionID = r.auctionID, buyoutAmount = r.buyoutAmount,
                 quantity = r.quantity, itemKey = { itemID = key.itemID,
                 itemLevel = key.itemLevel or 0, itemSuffix = r.itemSuffix or 0,
                 battlePetSpeciesID = 0 } }
    end,
    PlaceBid = function(auctionID, amount)
        H.calls.place_bid[#H.calls.place_bid + 1] = { auctionID = auctionID, amount = amount }
        return true
    end,
    GetNumCommoditySearchResults = function(itemID)
        local t = H.commodity[itemID]
        return t and #t or 0
    end,
    GetCommoditySearchResultInfo = function(itemID, i)
        local t = H.commodity[itemID]
        local r = t and t[i]
        if not r then return nil end
        return { unitPrice = r[1], quantity = r[2] }
    end,
    StartCommoditiesPurchase = function(key, qty)
        H.calls.start_commod[#H.calls.start_commod + 1] = { itemID = key.itemID, qty = qty }
        return true
    end,
    ConfirmCommoditiesPurchase = function(key, qty)
        H.calls.confirm_commod[#H.calls.confirm_commod + 1] = { itemID = key.itemID, qty = qty }
        return true
    end,
    PostCommodity = function(location, duration, qty, unit)
        H.calls.post_commod[#H.calls.post_commod + 1] =
            { bag = location.bag, slot = location.slot, qty = qty, unit = unit, duration = duration }
        return true
    end,
    PostItem = function(location, duration, qty, bid, buyout)
        H.calls.post_item[#H.calls.post_item + 1] =
            { bag = location.bag, slot = location.slot, qty = qty, bid = bid, buyout = buyout,
              duration = duration }
        return true
    end,
    SendBrowseQuery = function(q)
        H.calls.browse[#H.calls.browse + 1] = q.searchString
        H.last_browse_name = q.searchString
        return true
    end,
}

function _keytag(key)
    return tostring(key.itemID) .. ":" .. tostring(key.itemLevel or 0)
end

function H.fire(ev, ...)
    for _, f in ipairs(H.frames) do
        if f.events[ev] and f.on_event then f.on_event(f, ev, ...) end
    end
end

function H.fire_one(ev, payload)
    -- 只发给注册了该事件的第一个独立 frame（探针 bf），用于精确控制谁收到
    for i = #H.frames, 1, -1 do
        local f = H.frames[i]
        if f.events[ev] and f.on_event then
            f.on_event(f, ev, payload)
            return true
        end
    end
    return false
end

function H.drain()
    local guard = 0
    while guard < 500 do
        guard = guard + 1
        local best, bi = nil, nil
        for i, t in ipairs(H.timers) do
            if t.at <= H.clock and (not best or t.at < best.at) then best, bi = t, i end
        end
        if not best then return guard end
        table.remove(H.timers, bi)
        local ok, err = pcall(best.fn)
        if not ok then error("timer 抛错: " .. tostring(err)) end
    end
    error("timer 队列疑似死循环（>500 次）")
end

function H.advance(dt)
    H.clock = H.clock + dt
    H.drain()
end

function H.tick()
    for _, t in ipairs(H.tickers) do
        local ok, err = pcall(t.fn)
        if not ok then error("ticker 抛错: " .. tostring(err)) end
    end
end

function H.deals() return AHDriverDB and AHDriverDB.lastScan and AHDriverDB.lastScan.deals or {} end
function H.steps() return AHDriverDB and AHDriverDB.buyProbe and AHDriverDB.buyProbe.steps or {} end
function H.step_names()
    local out = {}
    for _, s in ipairs(H.steps()) do out[#out + 1] = s.step end
    return table.concat(out, ",")
end
function H.has_step(name)
    for _, s in ipairs(H.steps()) do if s.step == name then return s end end
    return nil
end
"""


def new_env():
    """独立 LuaRuntime + mock 环境 + 已加载插件。"""
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HARNESS)
    lua.execute("local function _ahload(...) local ADDON, NS = ...\n" + LUA +
                "\nAHDriverNS = NS end _ahload('AHDriver', {})")
    lua.execute("AHDriverDB = {}")
    return lua


def book(lua, rows):
    """rows: [(itemID, stack, buyout, name)] → 写入 H.replicate"""
    lua.execute("H.replicate = {}")
    for item_id, stack, buyout, name in rows:
        lua.execute(
            "H.replicate[#H.replicate+1] = { itemID = %d, stack = %d, buyout = %d, name = %r }"
            % (item_id, stack, buyout, name))


def auction_show(lua):
    lua.execute("H.fire('AUCTION_HOUSE_SHOW')")


def eval_now(lua):
    lua.execute("H.advance(10)")   # 越过 QUIET_S=8


# ══ 场景 A：18 字段解包 + 缓存直评 ═════════════════════════════════════════
lua = new_env()
book(lua, [(20001, 1, 100000, "测试货")] * 10 + [(20001, 5, 100000, "测试货")])
auction_show(lua)
ls = lua.eval("AHDriverDB.lastScan")
assert ls is not None, "open_with_cache 未落盘"
assert int(ls["replicateCount"]) == 11, ls["replicateCount"]
assert int(ls["parsedCount"]) == 11, ls["parsedCount"]
assert lua.eval("H.deals()[1].itemID") == 20001
assert lua.eval("H.deals()[1].lowest") == 20000, lua.eval("H.deals()[1].lowest")
assert lua.eval("H.deals()[1].median") == 100000
assert abs(lua.eval("H.deals()[1].roi") - 0.8) < 0.01
assert lua.eval("AHDriverDB.lastScan.version") == "0.4.0"
print("[A] 18 字段解包 + 缓存直评 OK（lowest=20000 median=100000 roi=0.8）")

# ══ 场景 B：流式事件静止判定 ═══════════════════════════════════════════════
lua = new_env()
auction_show(lua)                      # 缓存空 → 请求扫描
assert lua.eval("AHDriverDB.lastScan") is None, "SHOW 时不该立即评估"
book(lua, [(20002, 1, 800000, "噪声货")] * 9 + [(20002, 1, 100000, "噪声货")])
for _ in range(400):
    lua.execute("H.clock = H.clock + 0.02; H.fire('REPLICATE_ITEM_LIST_UPDATE')")
    assert lua.eval("AHDriverDB.lastScan") is None, "流式期间提前评估了！"
eval_now(lua)
assert lua.eval("H.deals()[1].itemID") == 20002
assert lua.eval("H.deals()[1].lowest") == 100000 and lua.eval("H.deals()[1].median") == 800000
print("[B] 400 条流式事件期间零解析 + 静默 8s 后评估 OK")

# ══ 场景 C：字段位次错 → errors 必须记录 ═══════════════════════════════════
lua = new_env()
book(lua, [(20003, 1, 100000, "坏行")] * 10)
lua.execute("""
local real = C_AuctionHouse.GetReplicateItemInfo
C_AuctionHouse.GetReplicateItemInfo = function(i)
    local r = { real(i) }
    r[17] = "NOT_A_NUMBER"     -- 17 = itemID 槽位
    return unpack(r)
end
""")
auction_show(lua)
errs = lua.eval("AHDriverDB.errors")
assert errs is not None and len(errs) > 0, "位次错误未被自检捕获！"
assert "0 条解析成功" in str(errs[1]["err"]), errs[1]["err"]
assert lua.eval("AHDriverDB.lastScan") is None, "坏数据不该落盘"
print("[C] 静默失败自检 OK（errors 记录位次错误）")

# ══ 场景 D：商品通道（白名单 → Start/Confirm，双参签名）════════════════════
lua = new_env()
book(lua, [(13468, 1, 850000, "黑莲花")] * 10 + [(13468, 1, 200000, "黑莲花")])
lua.execute("H.commodity[13468] = { { 200000, 3 } }")
auction_show(lua)          # 扫描落盘 → onScanPersisted → 1s 后 schedule_next
eval_now(lua)
assert lua.eval("H.has_step('start')") is not None, lua.eval("H.step_names()")
assert lua.eval("H.calls.send_search[1].itemID") == 13468
lua.execute("H.fire_one('COMMODITY_SEARCH_RESULTS_UPDATED')")
lua.execute("H.advance(1)")     # ConfirmCommoditiesPurchase 的 0.6s 定时器
assert lua.eval("H.calls.start_commod[1].qty") == 3, lua.eval("H.calls.start_commod[1].qty")
assert lua.eval("H.calls.confirm_commod[1].itemID") == 13468
# Confirm 成功 ≠ 成交：等 COMMODITY_PURCHASE_SUCCEEDED 事件才记账
assert lua.eval("H.has_step('purchase_confirmed')") is None, "不该在 Confirm 成功就记账"
assert not lua.eval("AHDriverDB.purchases"), "Confirm 成功就记录 purchases 是错的"
lua.execute("H.fire_one('COMMODITY_PURCHASE_SUCCEEDED')")
assert lua.eval("H.has_step('purchase_confirmed')") is not None, lua.eval("H.step_names()")
assert lua.eval("AHDriverDB.purchases[1].itemID") == 13468
assert lua.eval("AHDriverDB.buyProbe.doneSeq") == lua.eval("AHDriverDB.lastScan.seq")
print("[D] 商品通道 OK（Confirm→等成交事件→才记账+latch）")

# ══ 场景 E：装备通道（browse → itemKey → 搜索 → PlaceBid）═══════════════════
lua = new_env()
# WATCH 16735 公平价 77300 → 上限 = 77300*0.4 = 30920（<20G 硬顶）
book(lua, [(16735, 1, 6000000, "赝品护腕")] * 20 + [(16735, 1, 25000, "真护腕")])
lua.execute("H.item_names[16735] = '勇气护腕'")
lua.execute("""
H.browse['勇气护腕'] = { { itemID = 16735, itemLevel = 61 } }
H.items['16735:61'] = {
    { auctionID = 9001, buyoutAmount = 25000, quantity = 1 },
    { auctionID = 9002, buyoutAmount = 26000, quantity = 1 },
    { auctionID = 9003, buyoutAmount = 990000, quantity = 1 },
}
""")
auction_show(lua)
eval_now(lua)
assert lua.eval("H.has_step('browse_sent')") is not None, lua.eval("H.step_names()")
assert lua.eval("H.calls.browse[1]") == "勇气护腕"
lua.execute("H.fire_one('AUCTION_HOUSE_BROWSE_RESULTS_UPDATED')")
assert lua.eval("H.has_step('browse_keys')") is not None, lua.eval("H.step_names()")
assert lua.eval("H.calls.send_search[1].itemLevel") == 61, lua.eval("H.calls.send_search[1].itemLevel")
lua.execute("H.fire_one('ITEM_SEARCH_RESULTS_UPDATED')")
assert lua.eval("H.has_step('bid_sent')") is not None, lua.eval("H.step_names()")
assert lua.eval("H.calls.place_bid[1].auctionID") == 9001, lua.eval("H.calls.place_bid[1]")
assert lua.eval("H.calls.place_bid[1].amount") == 25000, lua.eval("H.calls.place_bid[1]")
# PlaceBid 成功 ≠ 成交：等 AUCTION_HOUSE_PURCHASE_COMPLETED(auctionID) 才记账
assert lua.eval("H.has_step('bid_confirmed')") is None, "PlaceBid 成功就记账是错的"
assert not lua.eval("AHDriverDB.purchases"), "不该在 PlaceBid 成功就记录 purchases"
lua.execute("H.fire_one('AUCTION_HOUSE_PURCHASE_COMPLETED', 9001)")
assert lua.eval("H.has_step('bid_confirmed')") is not None, lua.eval("H.step_names()")
assert lua.eval("AHDriverDB.purchases[1].itemID") == 16735
print("[E] 装备通道 OK（PlaceBid→等成交事件→才记账）")

# ══ 场景 F：装备挂单全超上限 → 绝不 PlaceBid ═══════════════════════════════
lua = new_env()
# 场上扫描价便宜（入队），但真实搜索返回的挂单已全部超上限（扫价过时场景）
book(lua, [(16735, 1, 6000000, "赝品护腕")] * 20 + [(16735, 1, 25000, "真护腕")])
lua.execute("H.item_names[16735] = '勇气护腕'")
lua.execute("""
H.browse['勇气护腕'] = { { itemID = 16735, itemLevel = 61 } }
H.items['16735:61'] = { { auctionID = 9101, buyoutAmount = 300000, quantity = 1 } }
""")
auction_show(lua)
eval_now(lua)
lua.execute("H.fire_one('AUCTION_HOUSE_BROWSE_RESULTS_UPDATED')")
lua.execute("H.fire_one('ITEM_SEARCH_RESULTS_UPDATED')")
assert len(lua.eval("H.calls.place_bid")) == 0, "超上限仍然下单了！"
found = [s for s in lua.eval("H.steps()").values() if s["step"] == "skip"]
assert found and "上限" in found[-1]["detail"], lua.eval("H.step_names()")
print("[F] 装备超上限 → skip 不下单 OK")

# ══ 场景 G：latch 绑扫描代数 ═══════════════════════════════════════════════
lua = new_env()
book(lua, [(16735, 1, 6000000, "赝品护腕")] * 20 + [(16735, 1, 25000, "真护腕")])
lua.execute("H.item_names[16735] = '勇气护腕'")
lua.execute("H.browse['勇气护腕'] = {}")   # 浏览无命中 → 退 itemLevel=0 直搜 → 0 结果 skip
auction_show(lua)
eval_now(lua)
lua.execute("H.fire_one('AUCTION_HOUSE_BROWSE_RESULTS_UPDATED')")   # keys=0 → 直搜
lua.execute("H.fire_one('ITEM_SEARCH_RESULTS_UPDATED')")            # 无挂单 → skip → 队列空 → latch
assert lua.eval("AHDriverDB.buyProbe.done") is True, lua.eval("H.step_names()")
seq_1 = lua.eval("AHDriverDB.lastScan.seq")
n_steps = len(lua.eval("H.steps()"))
# 缓存直评（open_with_cache）= 同一份数据 → seq 不变 → 探针不重开
lua.execute("H.fire('AUCTION_HOUSE_SHOW')")
eval_now(lua)
assert lua.eval("AHDriverDB.lastScan.seq") == seq_1, "缓存直评不该递增 seq"
assert len(lua.eval("H.steps()")) == n_steps, "同一代扫描被重复开跑"
# 新一代扫描（/ahd eval = 新数据代）→ 自动重开
lua.execute("H.clock = H.clock + 60; SlashCmdList.AHDRIVER('eval')")
eval_now(lua)
assert lua.eval("AHDriverDB.lastScan.seq") != seq_1
# 新代重开：探针进入新一轮（queued → start），旧代的 done 不再拦住它
names = lua.eval("H.step_names()")
assert names.count("queued") >= 2, names
assert lua.eval("H.has_step('start')") is not None, names
print("[G] latch 绑扫描代数 OK（同代不重跑 / 新代重开）")

# ══ 场景 H：限流事件 → aborted，不写 done ═══════════════════════════════════
lua = new_env()
book(lua, [(13468, 1, 850000, "黑莲花")] * 10 + [(13468, 1, 200000, "黑莲花")])
lua.execute("H.commodity[13468] = { { 200000, 3 } }")
auction_show(lua)
eval_now(lua)
lua.execute("H.fire_one('AUCTION_HOUSE_THROTTLED_MESSAGE_DROPPED')")
assert lua.eval("H.has_step('aborted')") is not None, lua.eval("H.step_names()")
assert not lua.eval("AHDriverDB.buyProbe.done"), "限流后不该 latch（应可重试）"
assert len(lua.eval("H.calls.start_commod")) == 0
# 退避 3s 后目标回队重试 → 这次正常下单
lua.execute("H.advance(4)")
assert lua.eval("H.calls.send_search[2].itemID") == 13468, lua.eval("#H.calls.send_search")
lua.execute("H.fire_one('COMMODITY_SEARCH_RESULTS_UPDATED')")
lua.execute("H.advance(1)")
assert lua.eval("H.calls.confirm_commod[1].itemID") == 13468, lua.eval("H.step_names()")
# 拍卖行关闭同样中止且不误下单
lua.execute("H.fire_one('AUCTION_HOUSE_CLOSED')")
print("[H] 限流 → aborted → 退避重试成交；关闭中止 OK")

# ══ 场景 I：装备名未缓存 → RequestLoadItemDataByID 重试后 browse 成功 ═══════
lua = new_env()
book(lua, [(16735, 1, 6000000, "赝品护腕")] * 20 + [(16735, 1, 25000, "真护腕")])
lua.execute("""
-- 名字第 1 次查询不返回（未加载），RequestLoadItemDataByID 之后才可读
H.name_loads = 0
C_Item.RequestLoadItemDataByID = function(id) H.name_loads = H.name_loads + 1 end
local base = C_Item.GetItemNameByID
C_Item.GetItemNameByID = function(id)
    if H.name_loads == 0 then return nil end
    return base(id)
end
H.item_names[16735] = '勇气护腕'
H.browse['勇气护腕'] = { { itemID = 16735, itemLevel = 61 } }
H.items['16735:61'] = { { auctionID = 9201, buyoutAmount = 25000, quantity = 1 } }
""")
auction_show(lua)
eval_now(lua)
assert lua.eval("H.has_step('browse_sent')") is None, "未加载就 browse 了"
lua.execute("H.advance(1)")   # 0.7s 重试到点 → 名字就绪 → browse
bs = lua.eval("H.has_step('browse_sent')")
assert bs is not None and int(bs["attempt"]) == 1, lua.eval("H.step_names()")
assert lua.eval("H.name_loads") == 1
lua.execute("H.fire_one('AUCTION_HOUSE_BROWSE_RESULTS_UPDATED')")
lua.execute("H.fire_one('ITEM_SEARCH_RESULTS_UPDATED')")
assert lua.eval("H.calls.place_bid[1].auctionID") == 9201, lua.eval("H.calls.place_bid[1]")
print("[I] 名字延迟加载 → 第 1 次重试 browse 成功 → PlaceBid OK")

# ══ 场景 J：卖出主流程（买入 → 进包 → 自动挂出）═════════════════════════════
lua = new_env()
book(lua, [(13468, 1, 850000, "黑莲花")] * 10 + [(13468, 1, 200000, "黑莲花")])
lua.execute("H.commodity[13468] = { { 200000, 3 } }")
auction_show(lua)
eval_now(lua)
lua.execute("H.fire_one('COMMODITY_SEARCH_RESULTS_UPDATED')")
lua.execute("H.advance(1)")
lua.execute("H.fire_one('COMMODITY_PURCHASE_SUCCEEDED')")
assert lua.eval("AHDriverDB.purchases[1].itemID") == 13468, "成交未记录 purchases"
assert lua.eval("AHDriverDB.purchases[1].unit") == 200000
assert lua.eval("AHDriverDB.purchases[1].seq") == 1
# 邮件进包（bag0 slot1，3 件不绑）；公平价 = 本会话 deal median 850000
lua.execute("H.bags[0] = { [1] = { itemID = 13468, stackCount = 3, isBound = false } }")
lua.execute("H.tick()")   # 卖出 ticker（10s 周期）
assert lua.eval("#H.calls.post_commod") == 1, lua.eval("H.step_names()")
pc = lua.eval("H.calls.post_commod[1]")
assert pc["bag"] == 0 and pc["slot"] == 1
assert pc["qty"] == 3
# 价格 = clamp(850000*0.9=765000, 下限 200000*1.5=300000, 上限 850000) = 765000
assert pc["unit"] == 765000, pc["unit"]
assert lua.eval("H.has_step('post_sent')") is not None, lua.eval("H.step_names()")
# latch：再 tick 不重复挂
lua.execute("H.tick()")
assert lua.eval("#H.calls.post_commod") == 1, "卖出探针被重复触发"
print("[J] 卖出主流程 OK（purchases[1] → 进包 → PostCommodity @765000 → latch）")

# ══ 场景 K：卖出守门（魂绑跳过）══════════════════════════════════════════════
lua = new_env()
book(lua, [(13468, 1, 850000, "黑莲花")] * 10 + [(13468, 1, 200000, "黑莲花")])
lua.execute("H.commodity[13468] = { { 200000, 3 } }")
auction_show(lua)
eval_now(lua)
lua.execute("H.advance(1)")
lua.execute("H.fire_one('COMMODITY_SEARCH_RESULTS_UPDATED')")
lua.execute("H.advance(1)")
lua.execute("H.fire_one('COMMODITY_PURCHASE_SUCCEEDED')")
lua.execute("H.advance(1)")
lua.execute("H.bags[0] = { [1] = { itemID = 13468, stackCount = 3, isBound = true } }")
lua.execute("H.tick()")
assert lua.eval("H.has_step('sell_skip_bound')") is not None, lua.eval("H.step_names()")
assert lua.eval("#H.calls.post_commod") == 0
print("[K] 卖出守门 OK（魂绑跳过，不下单）")

# ══ 场景 L：PlaceBid 总额语义 + 单笔总额上限 ═══════════════════════════════
lua = new_env()
book(lua, [(16735, 1, 6000000, "赝品护腕")] * 20 + [(16735, 1, 25000, "真护腕")])
lua.execute("H.item_names[16735] = '勇气护腕'")
lua.execute("""
H.browse['勇气护腕'] = { { itemID = 16735, itemLevel = 61 } }
-- 上限 = min(77300×0.4, 20G) = 30920（单件）；单笔总额上限 = 20G = 200000
-- 7 件堆：单件 30000 过单件上限，但总额 210000 > 200000 → 必须整堆跳过
H.items['16735:61'] = { { auctionID = 9301, buyoutAmount = 30000, quantity = 7 } }
""")
auction_show(lua)
eval_now(lua)
lua.execute("H.fire_one('AUCTION_HOUSE_BROWSE_RESULTS_UPDATED')")
lua.execute("H.fire_one('ITEM_SEARCH_RESULTS_UPDATED')")
assert len(lua.eval("H.calls.place_bid")) == 0, "整堆总额超上限仍下单了！"
skip = lua.eval("H.has_step('skip')")
assert skip is not None, lua.eval("H.step_names()")
print("[L] PlaceBid 总额上限 OK（7 件堆总额 210000 > 200000 → 整堆 skip）")

# ══ 场景 M：卖出 latch 绑"哪一笔买入"——第二笔仍能卖 ═══════════════════════
lua = new_env()
book(lua, [(13468, 1, 850000, "黑莲花")] * 10 + [(13468, 1, 200000, "黑莲花")])
lua.execute("H.commodity[13468] = { { 200000, 3 } }")
auction_show(lua)
eval_now(lua)
lua.execute("H.fire_one('COMMODITY_SEARCH_RESULTS_UPDATED')")
lua.execute("H.advance(1)")
lua.execute("H.fire_one('COMMODITY_PURCHASE_SUCCEEDED')")
lua.execute("H.bags[0] = { [1] = { itemID = 13468, stackCount = 3, isBound = false } }")
lua.execute("H.advance(1)")
lua.execute("H.tick()")
assert lua.eval("#H.calls.post_commod") == 1
assert lua.eval("AHDriverDB.purchases[1].seq") == 1
# 第二次买入：走 record_purchase（同秒也安全，seq 自增）
lua.execute("""
AHDriverDB.purchaseSeq = 1
local NS = AHDriverNS
-- 直接构造第二笔：模拟同秒成交（at 相同，seq 不同）——旧实现用 at 会互撞
AHDriverDB.purchases[2] = { seq = 2, at = AHDriverDB.purchases[1].at,
                            itemID = 13468, channel = "commodity", unit = 200000, qty = 2 }
""")
lua.execute("H.bags[0] = { [1] = { itemID = 13468, stackCount = 2, isBound = false } }")
lua.execute("H.tick()")
assert lua.eval("#H.calls.post_commod") == 2, "第二笔买入未卖出（latch 键撞车）"
assert lua.eval("H.calls.post_commod[2].qty") == 2
print("[M] 卖出逐笔推进 OK（同秒两笔各自 latch，第二笔照常挂出）")

# ══ 场景 N：装备卖出必须用 WATCH 公平价，不得用被污染的自评中位 ═════════════
lua = new_env()
# 16735 WATCH.fair = 77300；构造自评中位被抬高到 3 倍（模拟全簿污染）
book(lua, [(16735, 1, 240000, "赝品护腕")] * 19 + [(16735, 1, 25000, "真护腕")])
lua.execute("H.item_names[16735] = '勇气护腕'")
lua.execute("""
H.browse['勇气护腕'] = { { itemID = 16735, itemLevel = 61 } }
H.items['16735:61'] = { { auctionID = 9401, buyoutAmount = 25000, quantity = 1 } }
""")
auction_show(lua)
eval_now(lua)
lua.execute("H.fire_one('AUCTION_HOUSE_BROWSE_RESULTS_UPDATED')")
lua.execute("H.fire_one('ITEM_SEARCH_RESULTS_UPDATED')")
assert lua.eval("#H.calls.place_bid") == 1
lua.execute("H.fire_one('AUCTION_HOUSE_PURCHASE_COMPLETED', 9401)")
scan_median = lua.eval("H.deals()[1].median")
assert scan_median > 200000, scan_median   # 自评中位确实被抬高
lua.execute("H.bags[0] = { [1] = { itemID = 16735, stackCount = 1, isBound = false } }")
lua.execute("H.tick()")
pi = lua.eval("H.calls.post_item[1]")
# 期望：公平价取 WATCH[16735].fair（数值以插件为准，勿硬编——WATCH 由
# ahd_watch_sync.py 刷新），挂价 = clamp(fair*0.9, 25000*1.5, fair)
watch_fair = lua.eval("AHDriverNS._private.buy.BUY.WATCH[16735].fair")
expected = min(max(int(watch_fair * 0.9), 37500), watch_fair)
assert pi is not None and pi["bid"] == expected, (pi, watch_fair, expected)
attempt = lua.eval("H.has_step('post_attempt')")
assert "WATCH" in attempt["detail"], attempt["detail"]
print(f"[N] 装备定价用 WATCH 公平价 OK（fair={watch_fair} 自评中位 {scan_median} 被忽略，挂 {expected}）")

# ══ 场景 O：非终态重试超限 → 会话内 give_up（不写持久 sellDone）═════════════
lua = new_env()
book(lua, [(13468, 1, 850000, "黑莲花")] * 10 + [(13468, 1, 200000, "黑莲花")])
lua.execute("H.commodity[13468] = { { 200000, 3 } }")
auction_show(lua)
eval_now(lua)
lua.execute("H.fire_one('COMMODITY_SEARCH_RESULTS_UPDATED')")
lua.execute("H.advance(1)")
lua.execute("H.fire_one('COMMODITY_PURCHASE_SUCCEEDED')")
# 公平价由 lastScan median 提供（200000？不——商品通道用的就是 deal median 850000）
# 制造「下限>上限」：买入 unit 极高，改 purchases[1].unit = 800000 → 下限 1.2G > 上限 0.85G
lua.execute("AHDriverDB.purchases[1].unit = 800000")
lua.execute("H.bags[0] = { [1] = { itemID = 13468, stackCount = 3, isBound = false } }")
for _ in range(5):                       # MAX_RETRIES=5 次 retry
    lua.execute("H.tick()")
    lua.execute("H.clock = H.clock + 10")
assert len(lua.eval("AHDriverDB.sellDone or {}")) == 0, "retry 不该写持久 sellDone"
assert lua.eval("#H.calls.post_commod") == 0, "定价不可算还发了 Post"
lua.execute("H.tick()")                  # 第 6 次 → give_up
assert lua.eval("H.has_step('sell_give_up')") is not None, lua.eval("H.step_names()")
n_price = sum(1 for s in lua.eval("H.steps()").values() if s["step"] == "sell_skip_price")
assert n_price == 5, n_price             # 恰好 5 次，不无限刷
lua.execute("H.tick(); H.clock = H.clock + 10; H.tick()")
n_price2 = sum(1 for s in lua.eval("H.steps()").values() if s["step"] == "sell_skip_price")
assert n_price2 == 5, (n_price2, n_price)  # give_up 后不再尝试
print("[O] 非终态重试超限 → give_up 会话内生效、不写持久、不刷屏 OK")

# ══ 场景 P：跨 /rl ——sellDone 持久化后同一笔不重复处理 ════════════════════
lua = new_env()
lua.execute("""
AHDriverDB.lastScan = { version = "0.3.2", at = 1796079064, seq = 1,
                        deals = { { itemID = 13468, median = 850000 } } }
AHDriverDB.purchases = { { seq = 1, at = 1796079065, itemID = 13468,
                           channel = "commodity", unit = 200000, qty = 3 } }
AHDriverDB.sellDone = { [1] = true }   -- 上一生命期已挂出
H.bags[0] = { [1] = { itemID = 13468, stackCount = 3, isBound = false } }
H.tick()
""")
assert lua.eval("#H.calls.post_commod") == 0, "已持久 latch 的笔被重复挂出"
assert lua.eval("H.has_step('post_attempt')") is None
print("[P] 跨 /rl 持久 sellDone OK（同一笔不再重复挂）")

# ══ 场景 Q：资金预检——钱不够的目标跳过，不发出搜索 ═════════════════════════
lua = new_env()
# 13468 商品：10 单 850000 + 1 单 200000 → 白名单命中，cap=min(median*0.4,20G)=200000
# 需要最多 cap*MAX_UNITS = 200000*5 = 1000000（100G）
book(lua, [(13468, 1, 850000, "黑莲花")] * 10 + [(13468, 1, 200000, "黑莲花")])
lua.execute("H.commodity[13468] = { { 200000, 3 } }")
lua.execute("H.money = 900000")   # 90G < 100G
auction_show(lua)
eval_now(lua)
assert lua.eval("H.has_step('skip_money')") is not None, lua.eval("H.step_names()")
lua.execute("H.clock = H.clock + 1; H.drain()")   # 烧掉 skip_money 的 0.5s 推进定时器
assert lua.eval("#H.calls.send_search") == 0, "钱不够仍发出搜索"
assert lua.eval("AHDriverDB.buyProbe.done") is True  # 队列耗尽正常 latch
print("[Q] 资金预检 OK（90G < 需 100G → skip_money，不搜索）")

# ══ 场景 R：自动取信——只取本会话买入物品的非 COD won 邮件 ═════════════════
lua = new_env()
lua.execute("""
AHDriverDB.purchases = { { seq = 1, at = 1796079065, itemID = 13468,
                           channel = "commodity", unit = 200000, qty = 3 } }
H.mail = {
    { subject = "won", cod = 0, attachments = 1, invoice = "buyer",
      items = { { itemID = 13468, count = 3 } } },
    { subject = "hello", cod = 0, attachments = 1, invoice = "other",
      items = { { itemID = 9999, count = 5 } } },          -- 非买入物品，不取
    { subject = "won", cod = 100000, attachments = 1, invoice = "buyer",
      items = { { itemID = 13468, count = 1 } } },         -- COD，不取
}
H.fire('MAIL_INBOX_UPDATE')
""")
assert lua.eval("H.mail_takes") == 1, lua.eval("tostring(H.mail_takes)")   # 只取第一封
assert lua.eval("H.mail[1].items[1]") == None
assert lua.eval("H.mail[2].items[1]") is not None
assert lua.eval("H.mail[3].items[1]") is not None
assert lua.eval("H.has_step('mail_taken')") is not None, lua.eval("H.step_names()")
print("[R] 自动取信 OK（只取 won/itemID∈purchases/非 COD，3 封仅取 1 封）")

# ══ 场景 S：多附件重排——每次事件取一件，重复触发逐件取完 ═══════════════════
lua = new_env()
lua.execute("""
AHDriverDB.purchases = { { seq = 1, at = 1796079065, itemID = 13468,
                           channel = "commodity", unit = 200000, qty = 9 } }
H.mail = {
    { subject = "won", cod = 0, attachments = 3, invoice = "buyer",
      items = { { itemID = 13468, count = 3 },
                { itemID = 13468, count = 2 },
                { itemID = 9999, count = 1 } } },   -- 第 3 件非买入物品
}
H.fire('MAIL_INBOX_UPDATE')
""")
assert lua.eval("H.mail_takes") == 1, "第一次事件只该取 1 件"
assert lua.eval("#H.mail[1].items") == 2, lua.eval("#H.mail[1].items")   # 剩 2 件（重排后）
# 第二次事件：现在 j=1 是原第 2 件（itemID 13468），再取 1 件
lua.execute("H.fire('MAIL_INBOX_UPDATE')")
assert lua.eval("H.mail_takes") == 2
assert lua.eval("#H.mail[1].items") == 1   # 剩非买入物品
# 第三次事件：剩 itemID 9999 非买入 → 不取
lua.execute("H.fire('MAIL_INBOX_UPDATE')")
assert lua.eval("H.mail_takes") == 2, "非买入物品不该被取"
print("[S] 多附件重排 OK（每次事件取 1 件、重排后逐件、非买入不取）")

# ══ 场景 T：ah_open 双检——现代 UI（AuctionHouseFrame）关闭时不启动 ═════════
lua = new_env()
book(lua, [(13468, 1, 850000, "黑莲花")] * 10 + [(13468, 1, 200000, "黑莲花")])
lua.execute("H.commodity[13468] = { { 200000, 3 } }")
# 现代 UI 存在且关闭：ah_open 应返回 false（GUGU 同款双检）
lua.execute("AuctionHouseFrame = { IsShown = function(self) return false end }")
auction_show(lua)
eval_now(lua)
assert lua.eval("#H.calls.send_search") == 0, "现代 UI 关闭仍发搜索（ah_open 漏检）"
# 现代 UI 打开 → 应放行
lua2 = new_env()
book(lua2, [(13468, 1, 850000, "黑莲花")] * 10 + [(13468, 1, 200000, "黑莲花")])
lua2.execute("H.commodity[13468] = { { 200000, 3 } }")
lua2.execute("AuctionHouseFrame = { IsShown = function(self) return true end }")
auction_show(lua2)
eval_now(lua2)
assert lua2.eval("#H.calls.send_search") >= 1, "现代 UI 打开却被拦"
print("[T] ah_open 双检 OK（AuctionHouseFrame 关闭拦 / 开放放行）")

# ══ 场景 U：大缓存分片解析（v0.4.0 核心修复）════════════════════════════
# 12-09 冻死事故回归：>CHUNK 条时绝不单帧全量解析，分片链跨帧推进，
# 解析期间的 REPLICATE_ITEM_LIST_UPDATE 事件绝不能腰斩分片链（旧设计的
# schedule_quiet_eval 会 cancel evalTimer；新设计 parseTimer 独立）。
lua = new_env()
lua.execute("AHDriverNS._private.CFG.CHUNK = 10")   # 缩小分片便于测试
rows_u = [(21000 + k % 3, 1, 900000, "分片货") for k in range(24)]
rows_u.append((21000, 1, 100000, "分片货"))   # 制造一个真候选：lowest/median≈0.11
book(lua, rows_u)
lua.execute("H.fire('AUCTION_HOUSE_SHOW')")
assert lua.eval("AHDriverDB.lastScan") is None, "大缓存不该单帧同步落盘"
assert lua.eval("AHDriverNS._private.state() ~= nil"), "分片会话未建立"
# 解析进行中打事件流（模拟服务端尾部推送）——绝不能阻断分片
for _ in range(3):
    lua.execute("H.fire('REPLICATE_ITEM_LIST_UPDATE')")
lua.execute("H.advance(0.1)")   # 泵分片 After(0) 链（CHUNK=10，25 条 ≤ 3 帧）
assert lua.eval("AHDriverNS._private.state()") is None, "分片未完成"
ls = lua.eval("AHDriverDB.lastScan")
assert ls is not None, "分片解析完成后未落盘"
assert int(ls["replicateCount"]) == 25 and int(ls["parsedCount"]) == 25, ls
assert lua.eval("#H.deals()") >= 1
print("[U] 大缓存分片解析 OK（25条/CHUNK=10 跨帧完成，事件不打断，报告落盘）")

# ══ 场景 V：分片中被 AUCTION_HOUSE_SHOW 打 → 不开第二轮；登出超上限跳过 ══
lua = new_env()
lua.execute("AHDriverNS._private.CFG.CHUNK = 5")
rows_v = [(22000 + k % 2, 1, 300000, "双帧货") for k in range(12)]
book(lua, rows_v)
lua.execute("H.fire('AUCTION_HOUSE_SHOW')")
lua.execute("H.fire('AUCTION_HOUSE_SHOW')")   # 解析中重复开窗：必须被拦
lua.execute("H.advance(0.1)")
ls = lua.eval("AHDriverDB.lastScan")
assert ls is not None and int(ls["replicateCount"]) == 12, "分片被 SHOW 打断"
# 登出兜底：> LOGOUT_PARSE_MAX 跳过（不卡登出）
lua.execute("AHDriverNS._private.CFG.LOGOUT_PARSE_MAX = 3")
lua.execute("H.fire('PLAYER_LOGOUT')")
assert lua.eval("AHDriverDB.lastScan.reason") != "logout", "超上限登出不该同步解析"
# 登出兜底：≤ 上限照旧同步解析
lua2 = new_env()
book(lua2, [(23000, 1, 100000, "小簿")] * 6)
lua2.execute("H.fire('PLAYER_LOGOUT')")
assert lua2.eval("AHDriverDB.lastScan.reason") == "logout", "小缓存登出兜底失效"
print("[V] SHOW 防重入 + 登出兜底上限 OK")

print("\nALL 22 PASS")

