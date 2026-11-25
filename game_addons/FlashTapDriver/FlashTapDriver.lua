-- FlashTapDriver v2.8：tap 哨兵（纯哨兵版）
-- v2.6→v2.7 教训：
--   v2.6：cast+哨兵同 tick，CastSpellByID taint(ADDON_ACTION_FORBIDDEN) 打断整 tick
--         → 哨兵永远跑不到（会话五 3597 次实锤）
--   v2.7：解耦两 frame，但 cast frame 的 GetSpellCooldown 在本服 globals 不存在
--         （实测无此 API，亦无 GetTime/UnitAura——反外挂裁剪），每 0.5s 在 pcall
--         外抛 nil 调用错；运行 ~1.5h 后哨兵帧整体失活（原因未明，疑错误洪流抑制）
-- v2.8 定案：驱动只做一件事——哨兵。施法全部走外部 flash_tap call 通道
--         （v4 偷梁换柱，会话六已证 20ms 干净完成）。零 taint 面，零错误源。
-- 观察：/ftd 打印哨兵计数。★修改后须 /reload。
local SENT = "PbTap5v4"

local db = FlashTapDriverDB or {}
FlashTapDriverDB = db
db.sent_ticks = 0
db.ver = "v2.8"

local cnt = 0
local fs = CreateFrame("Frame")
fs:SetScript("OnUpdate", function()
  cnt = cnt + 1
  db.sent_ticks = cnt
  pcall(strfind, SENT, SENT)
end)

SLASH_FLASHTAPDRIVER1 = "/ftd"
SlashCmdList["FLASHTAPDRIVER"] = function()
  print(string.format("|cff00ff00[FlashTapDriver v2.8]|r sent_ticks=%d", cnt))
end
