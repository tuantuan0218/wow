-- FlashTapDriver v2.7：闪修 tap 触发器（哨兵独立 frame + 施法低频 timer）
-- v2.6 死因：CastSpellByID 在插件上下文每次触发 ADDON_ACTION_FORBIDDEN
--   （ForeverHub errorLog 实锤 3597 次），taint 异常打断 tick() → 同一 tick
--   里排在后面的 pcall(strfind) 永远执行不到 → tap 通道零帧可用。
-- v2.7 解耦：
--   ① 哨兵：独立 frame 的 OnUpdate（约每帧），只做 pcall(strfind, SENT, SENT)。
--     它自己永不触发 taint，异常窗口只丢自己那一帧。
--   ② 施法：第二个 frame 2Hz pcall(CastSpellByID(1006))。即使每拍都被 taint
--     打断，也与哨兵 frame 互不影响。
-- 观察：/ftd 打印实时计数。★修改后须 /reload。
local SENT = "PbTap5v4"
local CAST_ID = 1006

local db = FlashTapDriverDB or {}
FlashTapDriverDB = db
db.cast_attempts = 0
db.last_err = nil
db.cd_start = -1
db.cd_dur = -1
db.sent_ticks = 0
db.ver = "v2.7"

-- ① 哨兵 frame：tap 通道唯一合法偷帧来源，最高频、零 taint
local sent_cnt = 0
local fs = CreateFrame("Frame")
fs:SetScript("OnUpdate", function()
  sent_cnt = sent_cnt + 1
  db.sent_ticks = sent_cnt
  pcall(strfind, SENT, SENT)
end)

-- ② 施法 frame：低频硬编码换发（bare global 读 CastSpellByID）
local cast_cnt = 0
local err_last = nil
local acc = 0
local POLL = 0.5
local fc = CreateFrame("Frame")
fc:SetScript("OnUpdate", function(_, dt)
  acc = acc + dt
  if acc < POLL then return end
  acc = 0
  cast_cnt = cast_cnt + 1
  local fn = CastSpellByID
  if fn then
    local ok, a = pcall(fn, CAST_ID)
    db.cast_attempts = db.cast_attempts + 1
    if not ok then
      err_last = tostring(a)
      db.last_err = err_last
    end
    local s, d = GetSpellCooldown(CAST_ID)
    db.cd_start = s or -1
    db.cd_dur = d or -1
  end
end)

SLASH_FLASHTAPDRIVER1 = "/ftd"
SlashCmdList["FLASHTAPDRIVER"] = function()
  print(string.format(
    "|cff00ff00[FlashTapDriver v2.7]|r sent=%d casts=%d attempts=%d err=%s cd=%s/%s",
    sent_cnt, cast_cnt, db.cast_attempts, tostring(db.last_err), tostring(db.cd_start), tostring(db.cd_dur)))
end
