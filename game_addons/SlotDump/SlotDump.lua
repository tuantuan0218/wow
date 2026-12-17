-- SlotDump v3 — 动作条键位真相取证（2026-12-04 CD 判断问题）
--
-- v1 教训：按假设映射 72+BUTTONn 读 bar6，读出 5-9 全 EMPTY——但映射本身
-- 未经证实（11-19 时代灭在槽 55，本服槽位编排不可想当然）。
-- v2 教训：全 120 槽枚举 + frame 探针才定案 bar6=157-168——但枚举止步 120，
-- 键位区 157-162 仍未读。v3 = 全 192 槽 + 权威映射 + 绑定反查，一次拿全。
--   A) 全 1..120 槽枚举：非空槽 → type:id[:name]（GetActionInfo/GetSpellInfo 明文）
--   B) 权威按钮→槽映射：按钮 frame.action（MultiBar6ButtonN 等）+ 逐槽
--      HasAction 反查；C_ActionBar API 存在则也探
--   C) 键位绑定反查：GetBindingAction("5".."0") 确认命令名
--
-- 输出（每 1s 刷，全 pcall，机密名自然缺失不抛）：
--   _G.SLOTDUMP = "73=spell:1309595:灭|74=spell:2944:噬灵瘟疫|..."（非空槽全列）
--   _G.SLOTBARS = "btn=MultiBar6Button1:73,binding=5->MULTIACTIONBAR6BUTTON1;..."
-- 消费方：pbread 直读（tools/cd_watch 诊断用）；本文件纯诊断：不施法、不改决策、
-- 不碰 CELLS 协议。

local BUTTONS = {
    { key = "5", btn = "MULTIACTIONBAR6BUTTON1" },
    { key = "6", btn = "MULTIACTIONBAR6BUTTON2" },
    { key = "7", btn = "MULTIACTIONBAR6BUTTON3" },
    { key = "8", btn = "MULTIACTIONBAR6BUTTON4" },
    { key = "9", btn = "MULTIACTIONBAR6BUTTON5" },
    { key = "0", btn = "MULTIACTIONBAR6BUTTON6" },
}

-- 槽位上的技能名（v1 同款：明文才返回，secret 时 pcall 失败留空）
local function spell_name(aid)
    if type(C_Spell) == "table" and type(C_Spell.GetSpellInfo) == "function" then
        local ok, info = pcall(C_Spell.GetSpellInfo, aid)
        if ok and type(info) == "table" then return info.name end
        if ok and type(info) == "string" then return info end
    end
    if type(GetSpellInfo) == "function" then
        local ok, n1 = pcall(GetSpellInfo, aid)
        if ok then return n1 end
    end
    return nil
end

-- A) 全 192 槽枚举（2026-12-04 v3：SLOTBARS frame 探针实证本服 MultiBar5/6/7
--    映射槽位 145-180——v2 的 1..120 永远扫不到键位区 157-162）
local function dump_slots()
    local parts = {}
    for slot = 1, 192 do
        local ok, atype, aid = pcall(GetActionInfo, slot)
        if ok and atype ~= nil then
            local seg = slot .. "=" .. tostring(atype) .. ":" .. tostring(aid)
            if atype == "spell" and type(aid) == "number" then
                local nm = spell_name(aid)
                if type(nm) == "string" then seg = seg .. ":" .. nm end
            elseif atype == "macro" and type(aid) == "number" then
                local okM, mname = pcall(GetMacroInfo, aid)
                if okM and type(mname) == "string" then
                    seg = seg .. ":" .. mname
                end
            end
            parts[#parts + 1] = seg
        end
    end
    if #parts == 0 then return "ALL192EMPTY" end
    return table.concat(parts, "|")
end

-- B) 按钮 frame → action 槽（现代客户端 MultiBarNButtonN；缺则记 miss）
local FRAME_FAMILIES = {
    "ActionButton", "MultiBarBottomLeftButton", "MultiBarBottomRightButton",
    "MultiBarRightButton", "MultiBarLeftButton",
    "MultiBar5Button", "MultiBar6Button", "MultiBar7Button", "MultiBar8Button",
    "StanceButton", "PetActionButton",
}

local function dump_bars()
    local parts = {}
    for _, fam in ipairs(FRAME_FAMILIES) do
        for n = 1, 12 do
            local fr = _G[fam .. n]
            if fr then
                local ok, act
                if type(C_ActionBar) == "table"
                        and type(C_ActionBar.GetActionSlot) == "function" then
                    ok, act = pcall(C_ActionBar.GetActionSlot, fr)
                end
                if not ok or act == nil then
                    ok, act = pcall(function() return fr.action end)
                end
                if ok and type(act) == "number" and act > 0 then
                    parts[#parts + 1] = fam .. n .. "->" .. act
                end
            end
        end
    end
    -- 绑定命令反查（确认 5-0 到底绑哪个命令）
    for _, b in ipairs(BUTTONS) do
        local okCmd, cmd = pcall(GetBindingAction, b.key)
        parts[#parts + 1] = "bind" .. b.key .. "=" .. tostring(okCmd and cmd or "?")
    end
    return table.concat(parts, ";")
end

local f = CreateFrame("Frame")
local acc = 0

local function dump()
    pcall(function() _G.SLOTDUMP = dump_slots() end)
    pcall(function() _G.SLOTBARS = dump_bars() end)
end

f:SetScript("OnUpdate", function(_, dt)
    acc = acc + dt
    if acc < 1.0 then return end
    acc = 0
    dump()
end)

-- 登录/换装/换页后立即刷一次
f:RegisterEvent("PLAYER_ENTERING_WORLD")
f:RegisterEvent("ACTIONBAR_SLOT_CHANGED")
f:RegisterEvent("PLAYER_TALENT_UPDATE")
f:SetScript("OnEvent", function() dump() end)

SLASH_SLOTDUMP1 = "/slotdump"
SlashCmdList["SLOTDUMP"] = function()
    dump()
    print("[SlotDump] " .. tostring(_G.SLOTDUMP))
    print("[SlotBars] " .. tostring(_G.SLOTBARS))
end
