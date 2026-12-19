# -*- coding: utf-8 -*-
"""AHInteract.lua 端到端 Lua 测试（lupa 真解释器 + mock WoW API）。

每个场景独立 LuaRuntime——AHInteractDB 与 H.calls 状态不能跨场景泄漏。
覆盖：
  a. 中文名精确/宽松匹配
  b. target 已是拍卖师 → 直接 InteractUnit 且 TargetUnit 未被调
  c. target 不是拍卖师 → TargetUnit(中文名) 路径
  d. 中文名失败 → 英文名回退
  e. 无 target 且两名字都失败 → AHI_FAIL + lastAttempt.result=notarget
  f. 登录自动绑定只选空闲键（F8 被占 → 落 SHIFT-F8）
  g. 源码扫描无购买 API 标识符
  h. AUCTION_HOUSE_SHOW → AHI_OPEN
  i. Bindings.xml 绑定体内联实弹逻辑：从 XML 抽出绑定体在 lupa 执行
     （直调 InteractUnit / TargetUnit 回退 / AHI_OK、AHI_FAIL / lastAttempt 落库）
"""
import re
import sys
from pathlib import Path

from lupa import LuaRuntime

HERE = Path(__file__).parent.parent
LUA = (HERE / "game_addons" / "AHInteract" / "AHInteract.lua").read_text(encoding="utf-8")

HARNESS = r"""
-- ══ mock WoW 环境（纯 Lua，避开 lupa 的 userdata/属性缓存坑）══════════════
local H = { frames = {}, timers = {}, chat = {}, clock = 100 }
_G.H = H

function CreateFrame()
    local f = { events = {} }
    function f:RegisterEvent(e) self.events[e] = true end
    function f:SetScript(name, fn) if name == "OnEvent" then self.on_event = fn end end
    H.frames[#H.frames + 1] = f
    return f
end

C_Timer = { After = function() end, NewTicker = function() return { Cancel = function() end } end }
GetTime = function() return H.clock end
time = function() return 1796000000 + math.floor(H.clock) end
date = function() return "00:00:00" end
DEFAULT_CHAT_FRAME = { AddMessage = function(self, s) H.chat[#H.chat + 1] = tostring(s) end }
SlashCmdList = {}

H.calls = { interact = {}, target_unit = {}, set_binding = {}, save_bindings = {} }

-- target 状态：H.unit_name / H.target_name（TargetUnit 改写）
H.unit_name = nil
H.target_name = nil

UnitName = function(unit)
    if unit == "target" then return H.unit_name end
    return "玩家"
end
UnitDistanceSquared = function(unit)
    if unit ~= "target" or not H.unit_name then return nil end
    return H.dist2 or 100
end
InteractUnit = function(unit)
    H.calls.interact[#H.calls.interact + 1] = unit
    -- 交互成功 = 打开 AH 窗口
    H.ah_visible = true
    return true
end
TargetUnit = function(name)
    H.calls.target_unit[#H.calls.target_unit + 1] = tostring(name)
    -- 模拟世界交互：只有名字精确等于拍卖师真名才选中成功
    if H.world and H.world[name] then
        H.unit_name = H.world[name]
        return true
    end
    H.unit_name = nil
    return false
end
CheckInteractDistance = function(unit, i)
    return (H.dist2 or 100) <= 1000
end

-- 绑定 mock：H.occupied = { ["F8"]=true, ... }
GetBindingAction = function(key)
    return (H.occupied and H.occupied[key]) and "OTHER_ACTION" or ""
end
SetBinding = function(key, action)
    H.calls.set_binding[#H.calls.set_binding + 1] = { key = key, action = action }
    return true
end
GetCurrentBindingSet = function() return 1 end
SaveBindings = function(n)
    H.calls.save_bindings[#H.calls.save_bindings + 1] = n
    return true
end

AuctionHouseFrame = { IsVisible = function(self) return H.ah_visible end }

function H.fire(ev, ...)
    for _, f in ipairs(H.frames) do
        if f.events[ev] and f.on_event then f.on_event(f, ev, ...) end
    end
end

function H.chats() return table.concat(H.chat, "\n") end
function H.has(s) return H.chats():find(s, 1, true) ~= nil end
"""


def new_env():
    """独立 LuaRuntime + mock 环境 + 已加载插件。"""
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HARNESS)
    lua.execute("local function _aiload(...) local ADDON, NS = ...\n" + LUA +
                "\nAHInteractNS = NS end _aiload('AHInteract', {})")
    lua.execute("AHInteractDB = {}")
    return lua


# ══ 场景 a+b：中文名精确/宽松匹配；已选中 → 直接 InteractUnit，绝不 TargetUnit ══
for tname, tag in (("拍卖师莉娜", "精确"), ("扎瑞斯姆中尉的拍卖行助手", "宽松")):
    lua = new_env()
    lua.execute(f"H.unit_name = {tname!r}; H.dist2 = 25")
    lua.execute("AHInteract_OnBinding()")
    assert int(lua.eval("#H.calls.interact")) == 1, lua.eval("H.chats()")
    assert int(lua.eval("#H.calls.target_unit")) == 0, f"{tag}匹配不该 TargetUnit"
    assert lua.eval("AHInteractDB.lastAttempt.result") == "interact"
    assert lua.eval("AHInteractDB.lastAttempt.distYd") == 5.0, \
        lua.eval("AHInteractDB.lastAttempt.distYd")
    assert lua.eval("H.has('AHI_OK')"), lua.eval("H.chats()")
    print(f"[a/b] 中文名{tag}匹配 → 直接 InteractUnit，distYd=5.0 OK")

# 英文名同理应命中（场景 a 的英文侧）
lua = new_env()
lua.execute("H.unit_name = 'Auctioneer Bari'; H.dist2 = 64")
lua.execute("AHInteract_OnBinding()")
assert int(lua.eval("#H.calls.interact")) == 1
assert lua.eval("H.has('AHI_OK')")
print("[a] 英文名匹配 → InteractUnit OK")

# ══ 场景 c：target 不是拍卖师 → TargetUnit(中文名) 命中 ═════════════════════
lua = new_env()
lua.execute("H.unit_name = '守卫摩根'; H.world = { ['拍卖师'] = '拍卖师莉娜' }; H.dist2 = 100")
lua.execute("AHInteract_OnBinding()")
tus = lua.eval('table.concat(H.calls.target_unit, ",")')
assert tus.startswith("拍卖师"), tus
assert int(lua.eval("#H.calls.interact")) == 1
assert lua.eval("H.unit_name") == "拍卖师莉娜"
assert "TargetUnit" in lua.eval("AHInteractDB.lastAttempt.detail")
print("[c] TargetUnit(中文名) 路径 OK（TargetUnit 顺序 = 拍卖师,拍卖行）")

# ══ 场景 d：中文名失败 → 英文名回退 ═════════════════════════════════════════
lua = new_env()
lua.execute("H.world = { ['Auction'] = 'Auction House Clerk' }")
lua.execute("AHInteract_OnBinding()")
tus = lua.eval('table.concat(H.calls.target_unit, ",")')
assert tus.startswith("拍卖师,拍卖行,"), tus
assert "Auctioneer" in tus and tus.endswith("Auction"), tus
assert int(lua.eval("#H.calls.interact")) == 1
assert lua.eval("AHInteractDB.lastAttempt.result") == "interact"
print("[d] 中文名失败 → 英文名回退 OK")

# ══ 场景 e：全失败 → AHI_FAIL + notarget ═══════════════════════════════════
lua = new_env()
lua.execute("AHInteract_OnBinding()")
assert int(lua.eval("#H.calls.interact")) == 0
assert lua.eval("H.has('AHI_FAIL')"), lua.eval("H.chats()")
assert lua.eval("AHInteractDB.lastAttempt.result") == "notarget"
assert lua.eval("AHInteractDB.lastAttempt.target") is None
# 有 target 但名字不匹配也应 notarget
lua.execute("H.unit_name = '路人甲'")
lua.execute("AHInteract_OnBinding()")
assert lua.eval("AHInteractDB.lastAttempt.result") == "notarget"
print("[e] 全失败 → AHI_FAIL + lastAttempt.result=notarget OK")

# ══ 场景 f：登录自动绑定只挑空闲键（F8 被占 → SHIFT-F8）════════════════════
lua = new_env()
lua.execute("H.occupied = { F8 = true }")
lua.execute("H.fire('PLAYER_LOGIN')")
assert lua.eval('H.calls.set_binding[1].key') == "SHIFT-F8", \
    lua.eval('H.calls.set_binding[1].key')
assert lua.eval('H.calls.set_binding[1].action') == "AHI_INTERACT"
assert int(lua.eval("#H.calls.save_bindings")) == 1
assert lua.eval("AHInteractDB.boundKey") == "SHIFT-F8"
assert lua.eval("H.has('SHIFT%-F8')") or lua.eval("H.has('SHIFT-F8')"), lua.eval("H.chats()")
print("[f] F8 被占 → 自动绑 SHIFT-F8 + SaveBindings OK")

# f2：绑定 API 报错也不能炸（pcall 保护，插件继续可跑）
lua = new_env()
lua.execute("""GetBindingAction = function() error('api boom') end
H.fire('PLAYER_LOGIN')
AHInteract_OnBinding()""")
assert lua.eval("AHInteractDB.lastAttempt.result") == "notarget"
assert lua.eval("H.has('自动绑键失败')"), lua.eval("H.chats()")  # pcall 吞错不炸 UI
print("[f2] 绑定 API 抛错 → pcall 保护，插件继续工作 OK")

# ══ 场景 g：源码扫描无购买 API 标识符 ═══════════════════════════════════════
BANNED = ["PlaceBid", "StartCommoditiesPurchase", "ConfirmCommoditiesPurchase",
          "PostCommodity", "PostItem", "PlaceAuctionBid", "ConfirmPostItem",
          "ConfirmPostCommodity", "GetItemSearchResultInfo", "SendSearchQuery",
          "ReplicateItems", "GetReplicateItemInfo"]
for tok in BANNED:
    assert tok not in LUA, f"AHInteract.lua 不得出现购买/扫描 API：{tok}"
# Bindings.xml 也不该有
bxml = (HERE / "game_addons" / "AHInteract" / "Bindings.xml").read_text(encoding="utf-8")
assert "PlaceBid" not in bxml and "Purchase" not in bxml
print("[g] 源码零购买 API 标识符 OK")

# ══ 场景 h：AUCTION_HOUSE_SHOW → AHI_OPEN ══════════════════════════════════
lua = new_env()
lua.execute("H.fire('AUCTION_HOUSE_SHOW')")
assert lua.eval("H.has('AHI_OPEN')"), lua.eval("H.chats()")
# 斜杠命令诊断注册（/ahi + /ahinteract 别名）
assert lua.eval("SLASH_AHINTERACT1") == "/ahi"
assert lua.eval("SLASH_AHINTERACT2") == "/ahinteract"
# hint 输出绑定键
lua.execute("H.fire('PLAYER_LOGIN')")
lua.execute("SlashCmdList.AHINTERACT('hint')")
assert lua.eval("H.has('AHI_INTERACT')"), lua.eval("H.chats()")
# 诊断输出包含 lastAttempt 与 CheckInteractDistance 探测
lua.execute("SlashCmdList.AHINTERACT('')")
ch = lua.eval("H.chats()")
for frag in ("target =", "CheckInteractDistance(1)", "CheckInteractDistance(4)",
             "AuctionHouseFrame", "lastAttempt", "boundKey"):
    assert frag in ch, frag
print("[h] AUCTION_HOUSE_SHOW→AHI_OPEN + /ahi、/ahi hint 诊断 OK")

# Bindings.xml 结构校验：单 Binding，header/category/调用齐全
m = re.search(r'<Binding\s+name="AHI_INTERACT"', bxml)
assert m, "Bindings.xml 缺 AHI_INTERACT"
assert bxml.count("<Binding ") == 1, "只允许一个 Binding"
assert 'header="BINDING_HEADER_AHINTERACT"' in bxml
assert 'category="BINDING_HEADER_AHINTERACT"' in bxml
assert "InteractUnit" in bxml and "TargetUnit" in bxml, "绑定体必须内联实弹逻辑"
assert "AHI_OK" in bxml and "AHI_FAIL" in bxml
assert "AHInteractDB.lastAttempt" in bxml
assert "BINDING_HEADER_AHINTERACT" in LUA
assert "BINDING_DESC_AHI_INTERACT" in LUA
assert "拍卖师交互" in LUA   # 中文文案
print("[xml] Bindings.xml 单绑定结构 OK")

# ══ 场景 i：从 Bindings.xml 抽出绑定体，在 lupa 直接执行（脱离 AHInteract.lua）════
binding_body = re.search(
    r'<Binding\s+name="AHI_INTERACT"[^>]*>(.*?)</Binding>', bxml, re.S)
assert binding_body, "Bindings.xml 缺 AHI_INTERACT 绑定体"
BODY = binding_body.group(1)

def run_body(setup):
    """独立环境 + mock + 直接执行 XML 绑定体。"""
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HARNESS)
    if setup:
        lua.execute(setup)
    lua.execute("AHInteractDB = AHInteractDB or {}")
    lua.execute(BODY)
    return lua

# i-a：target 已是拍卖师 → 直调 InteractUnit，不 TargetUnit，AHI_OK + lastAttempt
lua = run_body("H.unit_name = '拍卖师莉娜'; H.dist2 = 25")
assert int(lua.eval("#H.calls.interact")) == 1
assert int(lua.eval("#H.calls.target_unit")) == 0
assert lua.eval("AHInteractDB.lastAttempt.result") == "interact"
assert lua.eval("AHInteractDB.lastAttempt.distYd") == 5.0
assert lua.eval("H.has('AHI_OK')")
print("[i-a] XML 绑定体：直调 InteractUnit + AHI_OK + lastAttempt OK")

# i-b：target 不是拍卖师 → TargetUnit 中文名回退命中
lua = run_body(
    "H.unit_name = '守卫摩根'; H.world = { ['拍卖师'] = '拍卖师莉娜' }; H.dist2 = 100")
assert lua.eval('table.concat(H.calls.target_unit, ",")').startswith("拍卖师")
assert int(lua.eval("#H.calls.interact")) == 1
assert lua.eval("AHInteractDB.lastAttempt.result") == "interact"
assert "TargetUnit" in lua.eval("AHInteractDB.lastAttempt.detail")
assert lua.eval("H.has('AHI_OK')")
print("[i-b] XML 绑定体：TargetUnit 中文名回退命中 OK")

# i-c：全失败 → AHI_FAIL + lastAttempt.result=notarget
lua = run_body(None)
assert int(lua.eval("#H.calls.interact")) == 0
assert lua.eval("H.has('AHI_FAIL')")
assert lua.eval("AHInteractDB.lastAttempt.result") == "notarget"
print("[i-c] XML 绑定体：全失败 → AHI_FAIL + notarget OK")

# i-d：绑定体内部报错 → pcall 吞掉进 AHInteractDB.errors，不炸
lua = run_body("""
ipairs = function() error('ipairs boom') end          -- 绑定体内用 ipairs 遍历名字
H.clock_calls = 0
time = function()                                      -- 外层错误处理也调 time，只允许炸一次
  H.clock_calls = H.clock_calls + 1
  if H.clock_calls >= 2 then error('clock boom') end
  return 1796000000
end""")
assert lua.eval("H.has('AHI_FAIL')")
assert lua.eval("AHInteractDB.errors[1].where") == "AHI_INTERACT"
assert "ipairs boom" in lua.eval("AHInteractDB.errors[1].err")
print("[i-d] XML 绑定体：内部错误 → 外层 pcall 保护 + errors 落库 OK")

# i-e：InteractUnit 被 protected 拦截（pcall 返回错误）→ 必须 AHI_FAIL，绝不假报 AHI_OK
lua = run_body("""
H.unit_name = '拍卖师莉娜'; H.dist2 = 25
InteractUnit = function(u) error('ADDON_ACTION_BLOCKED: InteractUnit') end""")
assert not lua.eval("H.has('AHI_OK')"), "InteractUnit 被拦后不得出现 AHI_OK"
assert lua.eval("H.has('AHI_FAIL')"), lua.eval("H.chats()")
assert lua.eval("AHInteractDB.lastAttempt.result") == "blocked"
assert "InteractUnit" in lua.eval("AHInteractDB.lastAttempt.detail")
print("[i-e] XML 绑定体：InteractUnit 被拦 → AHI_FAIL + blocked（无假 AHI_OK）OK")

print("\nselftest_ah_interact_lua: 全部通过")
