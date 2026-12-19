-- AHInteract.lua v0.1.0 — 拍卖师交互助手（按键→InteractUnit，自动绑键）
--
-- 用法（游戏内）：
--   绑定键（默认登录时自动挑空闲键，见 PLAYER_LOGIN）→ 选中拍卖师后按键，
--   名字匹配即 InteractUnit 打开拍卖行窗口；打不开就 TargetUnit 兜底再试。
--   /ahi          诊断：target 名/距离/CheckInteractDistance 1-4 探测/AH 窗口可见性/
--                 lastAttempt/boundKey
--   /ahi hint     打印当前绑定键
--
-- 设计要点：
--   · 契约聊天标记：AHI_OK / AHI_FAIL / AHI_OPEN（Python 侧 grep 这些标记判进退）
--   · lastAttempt 落 AHInteractDB（含 distYd = sqrt(UnitDistanceSquared)）
--   · 零购买：本插件只做「交互」，绝不触碰任何购买 API
--   · 所有 pcall 保护：任何报错进 AHInteractDB.errors，绝不炸 UI

local ADDON, NS = ...

-- 拍卖师名字（中文名精确/宽松 + 英文名回退；宽松 = 前缀包含）
local NAMES = {
    zh = { "拍卖师", "拍卖行" },
    en = { "Auctioneer", "Auction House", "Auction" },
}

local boundKey = nil    -- 本会话自动选中的绑定键（诊断输出用）

-- Bindings.xml 键位界面文案（全局，中文）
BINDING_HEADER_AHINTERACT = "拍卖师交互"
BINDING_DESC_AHI_INTERACT = "与目标拍卖师交互（选中后按键打开拍卖行）"

local function msg(s)
    if DEFAULT_CHAT_FRAME then
        DEFAULT_CHAT_FRAME:AddMessage("|cff66ccff[AHI]|r " .. tostring(s))
    end
end

local function db()
    AHInteractDB = AHInteractDB or {}
    return AHInteractDB
end

local function record(result, detail)
    local d = db()
    local distYd = nil
    if UnitDistanceSquared then
        local ok, v = pcall(UnitDistanceSquared, "target")
        if ok and type(v) == "number" then
            distYd = math.floor(math.sqrt(v) * 10) / 10
        end
    end
    d.lastAttempt = {
        at = time(), result = result, detail = detail,
        target = (UnitName and UnitName("target")) or nil,
        distYd = distYd,
        boundKey = boundKey,
    }
    return d.lastAttempt
end

-- 名字匹配：返回 nil / "exact" / "loose"
local function name_match(name, pattern)
    if type(name) ~= "string" or type(pattern) ~= "string" then return nil end
    if name == pattern then return "exact" end
    if name:find(pattern, 1, true) then return "loose" end
    return nil
end

local function target_matches(list)
    local ok, name = pcall(UnitName, "target")
    if not ok or type(name) ~= "string" or name == "" then return nil end
    for _, p in ipairs(list) do
        local m = name_match(name, p)
        if m then return name, m end
    end
    return nil
end

-- ── 绑定函数（Bindings.xml 调用）──────────────────────────────────────────
function AHInteract_OnBinding()
    local ok, err = pcall(function()
        -- 1) target 已是拍卖师（中/英精确或宽松）→ 直接交互
        local tname, m = target_matches(NAMES.zh) or target_matches(NAMES.en)
        if tname then
            if InteractUnit then pcall(InteractUnit, "target") end
            record("interact", ("名字匹配 %s（%s）"):format(tname, m))
            msg("AHI_OK 拍卖师在目标位，已交互")
            return
        end
        -- 2) 不是 → TargetUnit 中文名 → 失败退英文名 → 再失败报 notarget
        local tried = {}
        for _, list in ipairs({ NAMES.zh, NAMES.en }) do
            for _, p in ipairs(list) do
                tried[#tried + 1] = p
                if TargetUnit then pcall(TargetUnit, p) end
                local nm, mm = target_matches(list)
                if nm then
                    if InteractUnit then pcall(InteractUnit, "target") end
                    record("interact", ("TargetUnit(%s) 命中 %s（%s）"):format(p, nm, mm))
                    msg("AHI_OK TargetUnit 命中拍卖师，已交互")
                    return
                end
            end
        end
        record("notarget", "无 target 且 " .. table.concat(tried, "/") .. " 均未命中")
        msg("AHI_FAIL 找不到拍卖师（先走近选中一个）")
    end)
    if not ok then
        local d = db()
        d.errors = d.errors or {}
        d.errors[#d.errors + 1] = { at = time(), where = "OnBinding", err = tostring(err) }
        msg("AHI_FAIL 内部错误：" .. tostring(err))
    end
end

-- ── 登录自动绑键：只挑空闲键 ─────────────────────────────────────────────
-- 从 F8 一路向后试 SHIFT-F8 / CTRL-F8 / ALT-F8 …：GetBindingAction(key) 返回
-- 非空字符串说明已被占用，跳过。选中后 SetBinding + SaveBindings 落盘。
local CANDIDATE_KEYS = (function()
    local out = {}
    for i = 1, 12 do   -- F8..F19
        for _, mod in ipairs({ "", "SHIFT-", "CTRL-", "ALT-" }) do
            out[#out + 1] = mod .. "F" .. (7 + i)
        end
    end
    return out
end)()

local function auto_bind()
    if not (SetBinding and SaveBindings and GetCurrentBindingSet) then return nil, "绑定 API 缺失" end
    for _, key in ipairs(CANDIDATE_KEYS) do
        local ok, act = pcall(GetBindingAction, key)
        if ok and (act == nil or act == "") then
            if pcall(SetBinding, key, "AHI_INTERACT") then
                pcall(SaveBindings, GetCurrentBindingSet())
                return key, nil
            end
        end
    end
    return nil, "无空闲键可绑"
end

local f = CreateFrame("Frame")
f:RegisterEvent("PLAYER_LOGIN")
f:RegisterEvent("AUCTION_HOUSE_SHOW")
f:RegisterEvent("ADDON_ACTION_BLOCKED")

f:SetScript("OnEvent", function(_, event, arg1)
    if event == "PLAYER_LOGIN" then
        local ok, err = pcall(function()
            local key, why = auto_bind()
            if key then
                boundKey = key
                db().boundKey = key
                msg(("已自动绑定拍卖师交互键：%s（/ahi hint 查看）"):format(key))
            else
                msg("自动绑键失败：" .. tostring(why))
            end
        end)
        if not ok then
            local d = db()
            d.errors = d.errors or {}
            d.errors[#d.errors + 1] = { at = time(), where = "PLAYER_LOGIN", err = tostring(err) }
            -- 绑定失败也要能跑：不 return error，插件继续工作
        end
    elseif event == "AUCTION_HOUSE_SHOW" then
        pcall(function() msg("AHI_OPEN") end)
    elseif event == "ADDON_ACTION_BLOCKED" then
        pcall(function()
            local d = db()
            d.blocked = d.blocked or {}
            d.blocked[#d.blocked + 1] = { at = time(), addon = tostring(arg1 or "?") }
            msg("动作被拦截（ADDON_ACTION_BLOCKED）：by " .. tostring(arg1 or "?"))
        end)
    end
end)

-- ── 斜杠命令（诊断）──────────────────────────────────────────────────────
SLASH_AHINTERACT1 = "/ahi"
SLASH_AHINTERACT2 = "/ahinteract"
SlashCmdList["AHINTERACT"] = function(arg)
    arg = (arg or ""):lower()
    local d = db()
    if arg == "hint" then
        local shown = boundKey
        if GetBindingAction and shown then
            local oka, act = pcall(GetBindingAction, shown)
            shown = (oka and act) or shown
        end
        msg(("当前绑定键：%s（AHI_INTERACT）"):format(shown or "未绑定"))
        return
    end
    -- 诊断
    local okn, tname = pcall(UnitName, "target")
    msg(("target = %s"):format(okn and tostring(tname) or "nil"))
    if UnitDistanceSquared then
        local okd, v = pcall(UnitDistanceSquared, "target")
        if okd and type(v) == "number" then
            msg(("距离 = %.1f 码（UnitDistanceSquared=%.1f）"):format(math.sqrt(v), v))
        end
    end
    if CheckInteractDistance then
        for i = 1, 4 do
            local okc, res = pcall(CheckInteractDistance, "target", i)
            msg(("CheckInteractDistance(%d) = %s"):format(i, okc and tostring(res) or "err"))
        end
    end
    local vis = "?"
    if AuctionHouseFrame then
        local okv, r = pcall(AuctionHouseFrame.IsVisible, AuctionHouseFrame)
        vis = okv and tostring(r) or "err"
    end
    msg(("AuctionHouseFrame 可见 = %s"):format(vis))
    msg("lastAttempt = " .. (d.lastAttempt and
        ("%s @%s dist=%s key=%s"):format(d.lastAttempt.result or "?",
            date("%H:%M:%S", d.lastAttempt.at or 0),
            tostring(d.lastAttempt.distYd), tostring(d.lastAttempt.boundKey))
        or "无"))
    msg(("boundKey = %s"):format(tostring(boundKey)))
end

NS._private = {
    name_match = name_match,
    target_matches = target_matches,
    auto_bind = auto_bind,
    CANDIDATE_KEYS = CANDIDATE_KEYS,
}
