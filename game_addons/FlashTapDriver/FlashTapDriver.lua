-- FlashTapDriver v2.6：闪修 tap 触发器（哨兵 + 硬编码换发 + 取证落盘）
-- 职责：①哨兵 strfind 驱动（tap 通道唯一合法偷帧来源）
--       ②硬编码换发：bare global 读 CastSpellByID（沙箱 __index 穿真 l_gt），
--         10Hz pcall(CastSpellByID(1006))——闭包身份/返回地址全链合法
--       ③取证：施法尝试数/最后报错/GCD 冷却 → SavedVariables（reload 落盘）
--         GetSpellCooldown 读 GCD：施法成功=GCD 常亮；被静默拦截=start/dur=0
-- 观察：/ftd 打印实时计数。★修改后须 /reload。
local f = CreateFrame("Frame")
local acc = 0
local cnt = 0
local err_last = nil
local POLL = 0.1
local SENT = "PbTap5v4"
local CAST_ID = 1006

local db = FlashTapDriverDB or {}
FlashTapDriverDB = db
db.cast_attempts = 0
db.last_err = nil
db.cd_start = -1
db.cd_dur = -1
db.ver = "v2.6"

local function tick()
  cnt = cnt + 1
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
  local ok2 = pcall(strfind, SENT, SENT)
  if not ok2 and not db.last_err then
    db.last_err = "strfind path error"
  end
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
    "|cff00ff00[FlashTapDriver v2.6]|r ticks=%d attempts=%d err=%s cd=%s/%s",
    cnt, db.cast_attempts, tostring(db.last_err), tostring(db.cd_start), tostring(db.cd_dur)))
end
