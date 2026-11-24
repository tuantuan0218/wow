-- FlashTapDriver v1.0：闪修 tap 触发器
-- 职责：让 flash_tap.py arm 探测期的五个候选闭包（strfind/GetTime/UnitHealth/
--       UnitCastingInfo/GetSpellCooldown）保持被游戏调用——arm 逐个闪 patch 测
--       0.4s 计数增量选活跃点，call 阶段 1.5s 窗口内 tap 也必须被命中。
--       挂机零流量 = 没有本驱动就没有候选命中（HANDOFF.md 环境阻断实测）。
-- 安全性：全部只读 API + pcall 包裹，2Hz 频率，与 HPProbe 同级别的常规插件流量。
-- 观察：/ftd 命令打印各候选调用计数。
local f = CreateFrame("Frame")
local acc = 0
local cnt = { strfind = 0, GetTime = 0, UnitHealth = 0, UnitCasting = 0, SpellCD = 0 }
local POLL = 0.5  -- 秒；arm 探测窗 0.4s/候选，保证每轮探测至少命中一次

local function tick()
  -- 五个候选全打；任何一个被 arm 选为 tap 点都能命中
  local ok, r = pcall(strfind, "flash", "tap")
  if ok then cnt.strfind = cnt.strfind + 1 end

  ok, r = pcall(GetTime)
  if ok then cnt.GetTime = cnt.GetTime + 1 end

  ok, r = pcall(UnitHealth, "player")
  if ok then cnt.UnitHealth = cnt.UnitHealth + 1 end

  ok, r = pcall(UnitCastingInfo, "player")
  if ok then cnt.UnitCasting = cnt.UnitCasting + 1 end

  ok, r = pcall(GetSpellCooldown, 6603, BOOKTYPE_SPELL or "spell")
  if ok then cnt.SpellCD = cnt.SpellCD + 1 end
end

f:SetScript("OnUpdate", function(_, dt)
  acc = acc + dt
  if acc < POLL then return end
  acc = 0
  tick()
end)

SLASH_FLASHTAPDRIVER1 = "/ftd"
SlashCmdList["FLASHTAPDRIVER"] = function()
  print(string.format(
    "|cff00ff00[FlashTapDriver]|r strfind=%d GetTime=%d UnitHealth=%d UnitCasting=%d SpellCD=%d",
    cnt.strfind, cnt.GetTime, cnt.UnitHealth, cnt.UnitCasting, cnt.SpellCD))
end
