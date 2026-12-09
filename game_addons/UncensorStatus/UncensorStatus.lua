-- UncensorStatus — 反和谐状态指示器（只读监控，不改任何内存）
--
-- 为什么只能是"指示器"而不是"反和谐本体"（2026-12-09 实测定案）：
--   overrideArchive 在国服客户端是被区域强制保护的 CVar：
--   · /console overrideArchive 1 实测对内存零效果（写保护，游戏拒收）；
--   · 登录时客户端会按区域把它强设回 1（LoadGameCVars，重登必触发）；
--   · 插件 Lua 层根本拿不到写权限 —— 这正是 CNWoW_Patcher(144★) 这类
--     外部补丁器存在的理由（本机由 tools/pin.exe 常驻写环承担）。
--   所以插件能做的最有价值的事 = 把"反和谐还开着没"变成玩家肉眼可见。
--
-- 状态来源：GetCVar("overrideArchive")（只读通常允许；若被隐藏则如实报告）。
-- 判定口径与 tools/_uncensor_check.py 一致：0=生效 / 1=掉了。

local f = CreateFrame("Frame")
local lastState = nil          -- 上次播报的状态，只在变化时刷屏
local ready = false            -- PLAYER_LOGIN 之前不报

local function getVal()
    local get = (C_CVar and C_CVar.GetCVar) or GetCVar
    if not get then return nil, "no api" end
    local ok, v = pcall(get, "overrideArchive")
    if not ok then return nil, "pcall fail" end
    -- ★2026-12-10：写入普通全局供外部只读探针（pbread）诊断，不改任何内存；
    --   在 report() 里赋值，ENTERING_WORLD+5s / 5min ticker / /uncensor 都会跑。
    UncensorStatusLast = v
    UncensorStatusReadAt = GetTime()
    return v, nil
end

local function report(force)
    if not ready then return end
    local v, why = getVal()
    local state, msg
    if v == "0" then
        state, msg = "ok", "|cff00ff00[反和谐]|r 生效 |cff00ff00✓|r （overrideArchive=0）"
    elseif v == "1" then
        state, msg = "bad", "|cffff0000[反和谐]|r 已掉 |cffff0000✗|r （overrideArchive=1）"
            .. "→ 画面可能和谐；写环会自动覆盖，|cffffff00重登一次|r 即恢复"
    else
        state, msg = "unknown", "|cffff9900[反和谐]|r 客户端不公开该状态"
            .. (why and ("（" .. why .. "）") or "")
            .. "，以 prod_status / 画面为准"
    end
    if force or state ~= lastState then
        lastState = state
        print(msg)
    end
end

f:RegisterEvent("PLAYER_LOGIN")
f:RegisterEvent("PLAYER_ENTERING_WORLD")
f:SetScript("OnEvent", function(_, event)
    if event == "PLAYER_LOGIN" then
        ready = true
        C_Timer.After(8, function() report(true) end)   -- 等登录重设尘埃落定再报
    elseif event == "PLAYER_ENTERING_WORLD" then
        C_Timer.After(5, function() report(true) end)
    end
end)

-- 每 5 分钟轮询一次，状态翻转（掉了/恢复）才播报，不刷屏
local ticker = CreateFrame("Frame")
ticker.elapsed, ticker.ready = 0, false
ticker:SetScript("OnUpdate", function(self, e)
    if not ready then return end
    self.elapsed = self.elapsed + e
    if self.elapsed >= 300 then
        self.elapsed = 0
        report(false)
    end
end)

SLASH_UNCENSORSTATUS1 = "/uncensor"
SlashCmdList["UNCENSORSTATUS"] = function() report(true) end
