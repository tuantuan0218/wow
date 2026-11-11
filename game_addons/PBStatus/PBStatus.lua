-- PBStatus — 单个 4×4 状态块（极简版）
--
-- 只需要知道"是否在战斗中"这一个信息，所以只用一个色块：
--   战斗中 = 红色 (255, 0, 0)
--   脱战   = 黑色 (0, 0, 0)
--
-- 位置：屏幕右下角最边缘（-4, 4），4×4 像素，不遮挡任何 UI。
-- 外部 Python 只需检查该点是否为红色即可。

local PX = 4

local host = CreateFrame("Frame", "PBStatusHost", UIParent)
host:SetFrameStrata("TOOLTIP")
host:SetIgnoreParentScale(true)
host:ClearAllPoints()
host:SetPoint("BOTTOMRIGHT", UIParent, "BOTTOMRIGHT", -4, 4)
host:SetSize(PX, PX)

local tex = host:CreateTexture(nil, "BACKGROUND")
tex:SetAllPoints(host)
tex:SetColorTexture(0, 0, 0, 1)

local acc = 0
host:SetScript("OnUpdate", function(_, dt)
  acc = acc + dt
  if acc < 0.05 then return end       -- 20Hz
  acc = 0
  local ok, inCombat = pcall(UnitAffectingCombat, "player")
  if ok and inCombat == true then
    tex:SetColorTexture(1, 0, 0, 1)   -- 红 = 战斗中
  else
    tex:SetColorTexture(0, 0, 0, 1)   -- 黑 = 脱战
  end
end)

SLASH_PBSTATUS1 = "/pbstatus"
SlashCmdList["PBSTATUS"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "hide" then
    host:Hide()
    print("[PBStatus] 已隐藏")
  else
    host:Show()
    local c = UnitAffectingCombat("player") and "战斗中" or "脱战"
    print("[PBStatus] 显示中 | 当前=" .. c)
  end
end

local f = CreateFrame("Frame")
f:RegisterEvent("PLAYER_LOGIN")
f:SetScript("OnEvent", function()
  print("|cff00ff00[PBStatus]|r 已加载（右下角 4×4 战斗指示块）")
end)
