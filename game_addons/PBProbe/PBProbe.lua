-- PBProbe v2 — 用最暴力的方式验证 SetWindowTitle 是否存在
-- 如果存在：标题会变成 "TI=function"
-- 如果不存在：标题不变

local f = CreateFrame("Frame")

local function try_all()
  -- 1) 直接查 API
  local t1 = type(_G["SetWindowTitle"])

  -- 2) 暴力尝试各种拼写
  local names = {
    "SetWindowTitle", "SetTitle", "SetGameTitle",
    "SetWindowText", "SetMainWindowTitle",
  }
  for _, nm in ipairs(names) do
    local fn = _G[nm]
    if type(fn) == "function" then
      pcall(fn, "TI=" .. nm .. " " .. t1)
    end
  end

  -- 3) 把结果打聊天框（用户能看到）
  print("|cff00ff00[PBProbe2]|r SetWindowTitle=" .. t1
        .. " SetClipboard=" .. type(_G["SetClipboard"])
        .. " combat=" .. tostring(UnitAffectingCombat("player")))
end

f:RegisterEvent("PLAYER_LOGIN")
f:SetScript("OnEvent", function(_, ev)
  if ev == "PLAYER_LOGIN" then try_all() end
end)

-- 持续尝试改标题
local acc = 0
f:SetScript("OnUpdate", function(_, dt)
  acc = acc + dt
  if acc < 0.3 then return end
  acc = 0
  local fn = _G["SetWindowTitle"]
  if type(fn) == "function" then
    local ok1, c = pcall(UnitAffectingCombat, "player")
    local cc = (ok1 and c) and "1" or "0"
    local ok2, t = pcall(UnitExists, "target")
    local tt = (ok2 and t) and "1" or "0"
    pcall(fn, "PBP " .. cc .. tt)
  end
  -- 剪贴板也试
  local sb = _G["SetClipboard"]
  if type(sb) == "function" then
    local ok1, c = pcall(UnitAffectingCombat, "player")
    pcall(sb, "PBP " .. ((ok1 and c) and "1" or "0"))
  end
end)

SLASH_PBP2_1 = "/pbp2"
SlashCmdList["PBP2"] = function() try_all() end
