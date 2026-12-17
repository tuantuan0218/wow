-- FlashTapDriver v2.9：tap 哨兵 + 错误捕获
-- v2.8 教训（2026-11-25 GetGameTime 隔离实验）：
--   换柱 call 抛错（longjmp 路径）会永久杀死哨兵帧——抛错后 strfind 魔法帧归零，
--   闭包地址未变（非重建），驱动 OnUpdate 停摆原因未明（处理函数被摘 or 每 tick
--   静默错）。v2.9 捕获 pcall 错误 → db.last_err + 聊天框 [FTD-ERR] 打印
--   （外部截屏可读），下次抛错可直接定位原因。
-- 观察：/ftd 打印哨兵计数 + last_err。★修改后须 /reload。
local SENT = "PbTap5v4"

local db = FlashTapDriverDB or {}
FlashTapDriverDB = db
db.sent_ticks = 0
db.ver = "v2.9"
db.last_err = nil

local cnt = 0
local fs = CreateFrame("Frame")
fs:SetScript("OnUpdate", function()
  cnt = cnt + 1
  db.sent_ticks = cnt
  local ok, err = pcall(strfind, SENT, SENT)
  if not ok then
    db.last_err = tostring(err)
    print("|cffff0000[FTD-ERR]|r " .. db.last_err)
  end
end)

SLASH_FLASHTAPDRIVER1 = "/ftd"
SlashCmdList["FLASHTAPDRIVER"] = function()
  print(string.format("|cff00ff00[FlashTapDriver v2.9]|r sent_ticks=%d last_err=%s", cnt, tostring(db.last_err)))
end
