# -*- coding: utf-8 -*-
"""AHDriver.lua 端到端 Lua 测试（lupa 真解释器 + mock WoW API）。

覆盖：
  1. GetReplicateItemInfo 18 字段解包位次（2026-11-30 曾错位导致静默 0 候选）
  2. AUCTION_HOUSE_SHOW 缓存直评路径
  3. 流式 REPLICATE_ITEM_LIST_UPDATE 静止判定（逐条事件不解析，静默后才评估）
  4. n>0 但 0 解析成功 → errors 必须有记录（防静默失败）
"""
import sys
import time as pytime
from pathlib import Path

from lupa import LuaRuntime

HERE = Path(__file__).parent.parent
LUA = (HERE / "game_addons" / "AHDriver" / "AHDriver.lua").read_text(encoding="utf-8")

# ── mock WoW API ────────────────────────────────────────────────────────────

# 18 字段权威签名（GUGU readListing）
def replicate_item(i):
    # name, texture, stack, quality, usable, level, levelType, minBid,
    # minIncrement, buyout, bid, _, _, owner, ownerFull, saleStatus, itemID, hasAll
    lots = REPLICATE_CACHE[i - 1]
    return (lots["name"], "icon", lots["stack"], 1, True, 40, "LEVEL", 0, 0,
            lots["buyout"], 0, None, None, "seller", "seller-r", "",
            lots["itemID"], True)

REPLICATE_CACHE = []


class Frame:
    def __init__(self):
        self.events = {}
        self.on_event = None

    def RegisterEvent(self, ev):
        self.events[ev] = True

    def SetScript(self, name, fn):
        assert name == "OnEvent"
        self.on_event = fn

    def fire(self, ev):
        self.on_event(None, ev)


lua = LuaRuntime(unpack_returned_tuples=True)
lua.globals()["python_fire"] = None  # placeholder

state = {"frames": [], "timers": [], "chat": [], "clock": 100.0}


def create_frame(*args):
    f = Frame()
    state["frames"].append(f)
    return f


def timer_after(delay, fn):
    state["timers"].append((state["clock"] + delay, fn))


def chat_add(*args):
    # Lua 侧 obj:AddMessage(s) 会把对象本身也传进来 → 取最后一个字符串参数
    state["chat"].append(str(args[-1]))


def lua_gettime():
    return state["clock"]


def lua_time():
    return 1796000000 + int(state["clock"])


def new_ticker(period, fn, times=None):
    state.setdefault("tickers", []).append((period, fn, times))
    return {}


# ── 注入 mock 全局（★全部用 lua.table，保证 Lua 侧点号访问不炸）────────────
g = lua.globals()
g.CreateFrame = create_frame
g.C_Timer = lua.table(After=timer_after, NewTicker=new_ticker)
g.GetTime = lua_gettime
g.time = lua_time
g.date = lambda *a: "00:00:00"
g.SLASH_AHDRIVER1 = None
g.SlashCmdList = lua.table()


class Chat:
    AddMessage = staticmethod(chat_add)


g.DEFAULT_CHAT_FRAME = Chat
g.C_AuctionHouse = lua.table(
    GetNumReplicateItems=lambda: len(REPLICATE_CACHE),
    GetReplicateItemInfo=replicate_item,
    ReplicateItems=lambda: None,
)
# v0.2 购买探针 mock（场景 D 重写其行为，这里先给可调用占位）
g.C_AuctionHouse["GetNumCommoditySearchResults"] = lambda itemID: 0
g.C_AuctionHouse["GetCommoditySearchResultInfo"] = lambda itemID, i: None
g.C_AuctionHouse["StartCommoditiesPurchase"] = lambda key, qty: True
g.C_AuctionHouse["ConfirmCommoditiesPurchase"] = lambda key, qty: True
g.C_AuctionHouse["SendSearchQuery"] = lambda key, sorts, exact: True
g.GuGuTrade = lua.table()   # 探针让路检查：nil queryBusy → 直通
g.math = lua.eval("math")
g.string = lua.eval("string")
g.table = lua.eval("table")
lua.execute("local function _ahload(...) local ADDON, NS = ... \n" + LUA + "\n AHDriverNS = NS end _ahload('AHDriver', {})")

frame = state["frames"][0]
assert frame.events.get("AUCTION_HOUSE_SHOW")
assert frame.events.get("REPLICATE_ITEM_LIST_UPDATE")
assert frame.events.get("PLAYER_LOGOUT")
print("[1/5] 事件注册齐全 OK")

db = lua.globals()
lua.execute("AHDriverDB = AHDriverDB or {}")

# ── 场景 A：缓存直评（10 单中位 100g + 1 单最低 20g → ROI 80% 候选）──────────
REPLICATE_CACHE.clear()
for _ in range(10):
    REPLICATE_CACHE.append({"name": "奥金锭", "stack": 1, "buyout": 100000, "itemID": 12360})
REPLICATE_CACHE.append({"name": "奥金锭", "stack": 5, "buyout": 100000, "itemID": 12360})  # 单价 20000
REPLICATE_CACHE.append({"name": "噪声物品", "stack": 1, "buyout": 500000, "itemID": 999})  # 2 单，低于 MIN_BOOK_LOTS

frame.fire("AUCTION_HOUSE_SHOW")

ls = lua.eval("AHDriverDB.lastScan")
assert ls is not None, "open_with_cache 未落盘"
assert int(ls["replicateCount"]) == 12
assert int(ls["parsedCount"]) == 12, f"解析数不对: {ls['parsedCount']}"
deals = ls["deals"]
assert len(deals) == 1, f"候选数应为 1，得 {len(deals)}"
d = deals[1]
assert int(d["itemID"]) == 12360
assert int(d["lowest"]) == 20000, f"lowest 应 20000（单价），得 {d['lowest']}"
assert int(d["median"]) == 100000, f"median 应 100000，得 {d['median']}"
assert abs(float(d["roi"]) - 0.8) < 0.01
print("[2/5] 缓存直评 + 18字段解包位次 OK（lowest=20000 median=100000 roi=0.8）")

# ── 场景 B：流式事件静止判定 ────────────────────────────────────────────────
lua.execute("AHDriverDB.lastScan = nil")
REPLICATE_CACHE.clear()
frame.fire("AUCTION_HOUSE_SHOW")   # 缓存空 → 自动请求全量扫描（lastRequestAt 未设 → 放行）
assert lua.eval("AHDriverDB.lastScan") is None, "SHOW 时不应立即评估（缓存空）"
# 服务器异步交付：先到货再逐条推事件
for _ in range(9):
    REPLICATE_CACHE.append({"name": "黑莲花", "stack": 1, "buyout": 800000, "itemID": 7078})
REPLICATE_CACHE.append({"name": "黑莲花", "stack": 1, "buyout": 100000, "itemID": 7078})  # ROI 87.5%
# 上一步 db 里没有 lastRequestAt → 现在会真正请求扫描。模拟流式 400 条事件
ev_count = 0
state["clock"] += 1
for _ in range(400):
    frame.fire("REPLICATE_ITEM_LIST_UPDATE")
    ev_count += 1
    state["clock"] += 0.02          # 每条间隔 20ms（模拟 31s 交付 40 万条）
    # 中途不应有任何评估
    assert lua.eval("AHDriverDB.lastScan") is None, "流式期间提前评估了！"
print(f"[3/5] {ev_count} 条流式事件期间零解析 OK")

# 静默 8 秒 → 定时器到点 → 评估
state["clock"] += 10
fired = False
for due, fn in list(state["timers"]):
    if state["clock"] >= due and not fired:
        fn()
        fired = True
assert fired, "静止定时器未触发"
ls = lua.eval("AHDriverDB.lastScan")
assert ls is not None and int(ls["dealCount"]) == 1
d = ls["deals"][1]
assert int(d["itemID"]) == 7078 and int(d["lowest"]) == 100000 and int(d["median"]) == 800000
print("[4/5] 静默 8s 后评估 OK（黑莲花 lowest=1g median=80g）")

# ── 场景 C：字段位次全错 → errors 必须记录（防静默失败）────────────────────
lua.execute("AHDriverDB.lastScan = nil; AHDriverDB.errors = {}")
# 模拟位次错误：itemID 槽位是字符串
_orig = replicate_item


def bad_replicate(*args):
    # lupa 属性缓存怪癖：场景 C 之后 Lua 侧 DEFAULT_CHAT_FRAME:AddMessage 可能
    # 解析到本函数（真游戏无此问题）。自适应：1 个 int 参=正常的坏解析器行为；
    # 其他形态（如 (self, msg)）透传给 chat_add，保住测试框架。
    if len(args) == 1 and isinstance(args[0], int):
        r = list(_orig(args[0]))
        r[16] = "NOT_A_NUMBER"        # Python 0-based：return17 = itemID 槽（r[16]）
        return tuple(r)
    return chat_add(*args)

g.C_AuctionHouse["GetReplicateItemInfo"] = bad_replicate
state["clock"] += 10
frame.fire("AUCTION_HOUSE_SHOW")
errs = lua.eval("AHDriverDB.errors")
assert errs and len(errs) > 0, "位次错误未被自检捕获！"
assert "0 条解析成功" in str(errs[1]["err"])
print("[5/5] 静默失败自检 OK（errors 记录了位次错误）")

# ── 场景 D：v0.2 购买探针全流程 ──────────────────────────────────────
g.C_AuctionHouse["GetReplicateItemInfo"] = replicate_item   # 场景 C 挂了坏版本，先恢复
lua.execute("AHDriverDB = nil")
REPLICATE_CACHE.clear()
for _ in range(10):
    REPLICATE_CACHE.append({"name": "黑莲花", "stack": 1, "buyout": 850000, "itemID": 13468})
REPLICATE_CACHE.append({"name": "黑莲花", "stack": 1, "buyout": 200000, "itemID": 13468})
COMMOD = {"rows": [(200000, 3)], "started": [], "confirmed": [], "args": []}

def num_commodity(itemID):
    COMMOD["args"].append(("num", itemID))
    return 1

def get_commodity(itemID, i):
    COMMOD["args"].append(("get", itemID, i))
    u, q = COMMOD["rows"][i - 1]
    return lua.table(unitPrice=u, quantity=q)   # ★lupa 里 dict 是 userdata，必须 lua.table

g.C_AuctionHouse["GetNumCommoditySearchResults"] = num_commodity
g.C_AuctionHouse["GetCommoditySearchResultInfo"] = get_commodity
g.C_AuctionHouse["StartCommoditiesPurchase"] = lambda key, qty: (COMMOD["started"].append((key["itemID"], qty)) or True)
g.C_AuctionHouse["ConfirmCommoditiesPurchase"] = lambda key, qty: (COMMOD["confirmed"].append((key["itemID"], qty)) or True)

n_before = len(state["timers"])
frame.fire("AUCTION_HOUSE_SHOW")
ls = lua.eval("AHDriverDB.lastScan")
assert ls is not None and int(ls["dealCount"]) == 1, ls
bp = lua.eval("AHDriverNS._private.buy.buy_try_start")
bp(ls["deals"])
assert lua.eval("AHDriverDB.buyProbe.steps[2].step") == "search_sent", "探针未发出搜索"
state["frames"][1].fire("COMMODITY_SEARCH_RESULTS_UPDATED")   # bf：探针独立 frame
state["clock"] += 1
for due, fn in list(state["timers"])[n_before:]:
    if state["clock"] >= due:
        fn()
assert COMMOD["confirmed"] and COMMOD["confirmed"][0] == (13468, 3), COMMOD["confirmed"]
# 双参签名断言（GUGU 权威用法 GuGuMarket.lua:129-130）
assert ("num", 13468) in COMMOD["args"], COMMOD["args"]
assert ("get", 13468, 1) in COMMOD["args"], COMMOD["args"]
print("[6/6] v0.2 购买探针全流程 OK（双参签名/买入确认）")

print("\nALL 6 PASS")
