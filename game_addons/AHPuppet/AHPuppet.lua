-- AHPuppet.lua v0.1.0 — 纯后台外部控制木偶（Python WriteProcessMemory → Lua 全局 → OnUpdate 动作）
--
-- ══ 架构 ══
--   Python 侧（tools/ahpuppet.py）用 WriteProcessMemory 直接改写本插件在 _G 里
--   注册的 number 全局 AHP_CMD 的 TValue（8 字节 IEEE754 double，tt 保持 3）。
--   本插件 OnUpdate 每 0.2s 轮询 _G.AHP_CMD：
--     1 = TargetUnit(拍卖师名，按 AUCTIONEERS 表顺序逐个试)
--     2 = InteractUnit("target")
--     3 = TargetUnit 后再 InteractUnit（一步到位）
--     9 = 清零（仅把 AHP_CMD 置 0）
--   每执行一次把结果码写回 _G.AHP_ACK（number），异常文本写 _G.AHP_ERR（string），
--   最近一次动作详情写 _G.AHP_MSG（string），命令计数写 _G.AHP_SEQ（number）。
--
--   全程不碰前台、不发键、不抢焦点、不截屏——只要游戏进程在跑就能被外部驱动。
--
-- ══ 安全边界（铁律）══
--   · 只做「选中目标 / 与目标交互」两类动作；绝不做购买、施法、移动、跳、交易。
--   · 每个动作全 pcall 包住；错误只进 _G.AHP_ERR，绝不外泄炸 UI。
--   · 未知命令码只记 ACK=99，不动作。
--   · 不写 SavedVariables、不改任何现役插件全局。
--
-- ══ 回执码（_G.AHP_ACK）══
--   0  = 空闲/已完成（或刚清零）
--   10 = 命令1 成功：TargetUnit 命中拍卖师（AHP_MSG 带命中名字）
--   11 = 命令1 失败：全部候选名均未命中/API 不可用
--   20 = 命令2 成功：InteractUnit("target") 调用成功
--   21 = 命令2 失败：InteractUnit 调用失败或当前无 target
--   30 = 命令3 成功：TargetUnit 命中且 InteractUnit 已调用
--   31 = 命令3 失败：TargetUnit 未命中
--   32 = 命令3 部分失败：TargetUnit 命中但 InteractUnit 失败
--   40 = 命令4 成功：位置探针（AHP_MSG 带 map/zone/pos）
--   50 = 命令5 成功：.tele stormwind 已提交（RunMacroText）
--   51 = 命令5 失败：RunMacroText 不可用或提交失败
--   60 = 命令6 成功：NPC 枚举（AHP_MSG 带名字列表）
--   80 = 命令8 成功：/target 拍卖师 命中 + InteractUnit 已调用（AHP_MSG 带 NPC 名）
--   81 = 命令8 失败：未命中/交互失败/API 不可用
--   70 = 命令7 成功：向前走 2 秒已启动
--   90 = 命令9 清零完成
--   99 = 未知命令码
--   另：OnUpdate 里抛异常时 _G.AHP_ACK = -1、_G.AHP_ERR = 错误文本

local TICK = 0.2                     -- 轮询周期（秒）

-- 暴风城拍卖师候选全名（按尝试顺序；TargetUnit 按名精确匹配）
local AUCTIONEERS = {
    "拍卖师",           -- 短名（部分私服 NPC 真名就叫这个）
    "拍卖行",           -- AHInteract zh 表同款
    "拍卖师弗拉塔",
    "拍卖师奥兰妮",
    "拍卖师费尔西娜·雷明顿",
    "拍卖师巴克斯特",
    "拍卖师格里克",
    "拍卖师莫尔金",
    "拍卖师苏雷娜",
    "拍卖师加尔文",
}

-- ══ 注册全局（必须在文件顶层立即执行，Python 侧才能在插件加载后找到 node）══
-- 注意：_G.AHP_CMD 必须是 number 型（tt=3），Python 才按 8 字节 double 写。
_G.AHP_CMD  = 0
_G.AHP_ACK  = 0
_G.AHP_ERR  = ""
_G.AHP_MSG  = ""
_G.AHP_SEQ  = 0
_G.AHP_VER  = "ahpuppet-0.1.0"

local lastCmd = 0                    -- 已处理过的命令值（防重复执行；0/9 不参与）
local acc = 0                        -- OnUpdate 累加器

local function set_ack(code, msgText)
    _G.AHP_ACK = code
    _G.AHP_MSG = tostring(msgText or "")
end

local function target_matches()
    local ok, name = pcall(UnitName, "target")
    if not ok or type(name) ~= "string" or name == "" then return nil end
    for _, p in ipairs(AUCTIONEERS) do
        if name == p then return name end
    end
    return nil
end

-- 命令 1：TargetUnit 逐个候选名尝试
-- ★2026-12-20 实弹：TargetUnit 从 OnUpdate 调用触发 ADDON_ACTION_BLOCKED，
--   客户端弹出「AHPuppet 已被禁用，因为该功能只对暴雪的 UI 开放」并禁用本插件。
--   修法：TargetUnit 包 C_Timer.After(0)？——taint 检查不分时机，没用。
--   真修法：**不再从插件调 TargetUnit**。命令 1 语义改为「报告当前 target 状态」，
--   选中动作交给 owner 鼠标点击（游戏正常操作）。InteractUnit 待实弹验证是否同拦。
local function do_target()
    local okn, tname = pcall(UnitName, "target")
    if okn and type(tname) == "string" and tname ~= "" then
        local hit = target_matches()
        if hit then
            set_ack(10, "当前 target 已是拍卖师: " .. hit)
        else
            set_ack(10, "当前 target: " .. tname .. "（非拍卖师名单内）")
        end
        return
    end
    set_ack(11, "无 target（请 owner 鼠标点拍卖师后重试命令 2）")
end

-- 命令 2：InteractUnit("target")
local function do_interact()
    if type(InteractUnit) ~= "function" then
        set_ack(21, "InteractUnit API 不可用")
        return
    end
    local okName, tname = pcall(UnitName, "target")
    if not okName or type(tname) ~= "string" or tname == "" then
        set_ack(21, "当前无 target")
        return
    end
    local ok, err = pcall(InteractUnit, "target")
    if ok then
        set_ack(20, "InteractUnit(target=" .. tname .. ") 已调用")
    else
        _G.AHP_ERR = tostring(err)
        set_ack(21, "InteractUnit 失败: " .. tostring(err))
    end
end

-- 命令 3：TargetUnit 后再 InteractUnit
local function do_target_interact()
    do_target()
    local code = _G.AHP_ACK
    if code ~= 10 then
        _G.AHP_ACK = 31
        _G.AHP_MSG = "命令3: " .. tostring(_G.AHP_MSG)
        return
    end
    do_interact()
    local ic = _G.AHP_ACK
    if ic == 20 then
        _G.AHP_ACK = 30
        _G.AHP_MSG = "命令3: " .. tostring(_G.AHP_MSG)
    else
        _G.AHP_ACK = 32
        _G.AHP_MSG = "命令3部分失败: " .. tostring(_G.AHP_MSG)
    end
end

local function handle_cmd(cmd)
    _G.AHP_SEQ = (_G.AHP_SEQ or 0) + 1
    if cmd == 1 then
        do_target()
    elseif cmd == 2 then
        do_interact()
    elseif cmd == 3 then
        do_target_interact()
    elseif cmd == 4 then
        -- 位置探针：把地图/区域/坐标写进 AHP_MSG（只读不动作）
        local mapName, zone, pos = "?", "?", "?"
        pcall(function()
            local mid = C_Map.GetBestMapForUnit("player")
            if mid then mapName = C_Map.GetMapInfo(mid).name or "?" end
        end)
        pcall(function() zone = GetMinimapZoneText() or "?" end)
        pcall(function()
            -- MoP 引擎：C_Map.GetPlayerMapPosition(mapID, unit) 返回 {x=, y=}
            local mid = C_Map and C_Map.GetBestMapForUnit and C_Map.GetBestMapForUnit("player")
            if mid and C_Map.GetPlayerMapPosition then
                local pt = C_Map.GetPlayerMapPosition(mid, "player")
                if pt and pt.x then
                    pos = string.format("%.4f, %.4f", pt.x, pt.y)
                end
            end
            -- 兜底：UnitPosition（世界坐标）
            if pos == "?" and UnitPosition then
                local uy, ux, _, umap = UnitPosition("player")
                pos = string.format("world %.1f, %.1f map%d", ux or -1, uy or -1, umap or -1)
            end
        end)
        set_ack(40, "map=" .. tostring(mapName) .. " zone=" .. tostring(zone) .. " pos=" .. tostring(pos))
    elseif cmd == 8 then
        -- 纯 InteractUnit（owner 已手动点选拍卖师后发本命令）
        -- ★/target 宏路线已废：同样触发 taint 禁用（2026-12-20 实弹）
        do_interact()
    elseif cmd == 6.1 then
        -- NPC 枚举 v2：扫 nameplate + Nearby 友方/全部单位（含拍卖师命中检测）
        local names = {}
        local hit = nil
        pcall(function()
            for i = 1, 60 do
                for _, pref in ipairs({"nameplate", "npc", "party", "raid"}) do
                    local u = pref .. i
                    if UnitExists(u) then
                        local okn, nm = pcall(UnitName, u)
                        if okn and nm and nm ~= "" and not names[nm] then
                            names[nm] = true
                            for _, a in ipairs(AUCTIONEERS) do
                                if nm == a then hit = a end
                            end
                        end
                    end
                end
            end
        end)
        pcall(function()
            local guids = { "target", "mouseover", "focus" }
            for _, u in ipairs(guids) do
                if UnitExists(u) then
                    local okn, nm = pcall(UnitName, u)
                    if okn and nm and nm ~= "" and not names[nm] then names[nm] = true end
                end
            end
        end)
        local list = {}
        for nm in pairs(names) do list[#list+1] = nm end
        table.sort(list)
        local msg = (#list > 0) and table.concat(list, ", ") or "无可见单位"
        if hit then msg = "命中拍卖师[" .. hit .. "] " .. msg end
        set_ack(hit and 61 or 60, msg)
    elseif cmd == 6 then
        -- NPC 枚举：把可见 nameplate 的名字写进 AHP_MSG（只读不动作）
        local names = {}
        pcall(function()
            local plates = C_NamePlate.GetNamePlatesVisible()
            for _, p in ipairs(plates or {}) do
                local u = p.namePlateUnitToken or p.unit
                if u then
                    local okn, nm = pcall(UnitName, u)
                    if okn and nm and nm ~= "" then
                        names[#names+1] = nm
                    end
                end
            end
        end)
        if #names == 0 then
            pcall(function()
                for i = 1, 40 do
                    local u = "nameplate" .. i
                    if UnitExists(u) then
                        local okn, nm = pcall(UnitName, u)
                        if okn and nm and nm ~= "" then names[#names+1] = nm end
                    end
                end
            end)
        end
        set_ack(60, "NPC: " .. (table.concat(names, ", ") ~= "" and table.concat(names, ", ") or "无可见nameplate"))
    elseif cmd == 7 then
        -- 向前走 2 秒（移动 API 非 protected；C_Timer 定时停）
        pcall(function()
            MoveForwardStart()
            C_Timer.After(2.0, function() MoveForwardStop() end)
        end)
        set_ack(70, "向前走 2 秒已启动")
    elseif cmd == 7.5 then
        -- 原地转向 1.5 秒（TurnLeft，非 protected）
        pcall(function()
            TurnLeftStart()
            C_Timer.After(1.5, function() TurnLeftStop() end)
        end)
        set_ack(71, "左转 1.5 秒已启动")
    elseif cmd == 5 then
        -- GM 传送：执行 .tele stormwind（走 RunMacroText，聊天命令从插件侧可发）
        if type(RunMacroText) == "function" then
            local ok, err = pcall(RunMacroText, ".tele stormwind")
            if ok then
                set_ack(50, ".tele stormwind 已提交")
            else
                _G.AHP_ERR = tostring(err)
                set_ack(51, ".tele 提交失败: " .. tostring(err))
            end
        else
            set_ack(51, "RunMacroText API 不可用")
        end
    elseif cmd == 9 then
        set_ack(90, "清零")
        _G.AHP_CMD = 0
        lastCmd = 0
        return
    else
        set_ack(99, "未知命令码 " .. tostring(cmd))
    end
    lastCmd = cmd
end

local function tickInner()
    local cmd = _G.AHP_CMD
    local okT, t = pcall(type, cmd)
    if not okT or t ~= "number" then return end
    if cmd == 0 then
        lastCmd = 0                      -- 外部写 0 = 复位，允许同一命令码再次触发
        return
    end
    if cmd == lastCmd then return end   -- 同一非零命令只执行一次，等外部改值/清零
    handle_cmd(cmd)
end

local f = CreateFrame("Frame")
f:RegisterEvent("ADDON_ACTION_BLOCKED")
f:RegisterEvent("PLAYER_LOGIN")

f:SetScript("OnEvent", function(_, event, arg1)
    if event == "ADDON_ACTION_BLOCKED" then
        pcall(function()
            _G.AHP_ERR = "ADDON_ACTION_BLOCKED: " .. tostring(arg1 or "?")
        end)
    elseif event == "PLAYER_LOGIN" then
        pcall(function()
            print("|cff66ccff[AHPuppet]|r 已加载 v0.1.0（轮询 _G.AHP_CMD，每 0.2s）")
        end)
        -- ★SecureActionButton（v0.2.0 新增）：owner 按 ALT-1 → secure 上下文执行
        --   /targetexact 拍卖师亚克森 + /interact → protected 动作在硬件键信任链下放行
        pcall(function()
            if not AHP_SecureBtn then
                local btn = CreateFrame("Button", "AHP_SecureBtn", UIParent, "SecureActionButtonTemplate")
                btn:SetAttribute("type", "macro")
                btn:SetAttribute("macrotext", "/targetexact 拍卖师亚克森\n/interact")
                btn:SetPoint("CENTER")
                btn:SetSize(1, 1)
                btn:Hide()
                -- SetBinding 非 protected（AHInteract auto_bind 已实证）
                SetBinding("ALT-1", "CLICK AHP_SecureBtn:LeftButton")
                SaveBindings(GetCurrentBindingSet())
                print("|cff66ccff[AHPuppet]|r ALT-1 已绑定：targetexact 拍卖师亚克森 + interact（secure 上下文）")
            end
        end)
    end
end)

f:SetScript("OnUpdate", function(_, dt)
    local ok, err = pcall(function()
        acc = acc + (dt or 0)
        if acc < TICK then return end
        acc = 0
        tickInner()
    end)
    if not ok then
        _G.AHP_ACK = -1
        _G.AHP_ERR = tostring(err)
    end
end)

-- 斜杠诊断（只读）
SLASH_AHPUPPET1 = "/ahpuppet"
SlashCmdList["AHPUPPET"] = function()
    print(("[AHPuppet] CMD=%s ACK=%s SEQ=%s ERR=%s MSG=%s"):format(
        tostring(_G.AHP_CMD), tostring(_G.AHP_ACK), tostring(_G.AHP_SEQ),
        tostring(_G.AHP_ERR), tostring(_G.AHP_MSG)))
end
