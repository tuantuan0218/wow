-- FlashTapDriver v2.5：闪修 tap 触发器（哨兵 + 硬编码换发）
-- 职责：①用魔法串（SENT，与 flash_tap.py SENTINEL 一致）高频调 strfind，
--         为 tap 通道提供唯一合法偷帧来源（shellcode 校验 arg1 前 8 字节）。
--       ②硬编码换发：直接 bare global 读 CastSpellByID（沙箱 __index 穿真
--         l_gt，strfind 已证可行），每 tick 用游戏自己的 precallC 分发
--         CastSpellByID(1006)——闭包身份/返回地址全链合法，无需 Python 写槽。
-- 安全性：只读 API + pcall 包裹，10Hz。
-- 观察：/ftd 打印 tick 计数。报错 → 聊天框 [FTD-ERR]。
-- ★修改本文件后必须 /reload 才生效。
local f = CreateFrame("Frame")
local acc = 0
local cnt = 0
local err_last = nil
local POLL = 0.1  -- 秒；call 命令 1.5s 窗口内必命中，arm 探测 0.4s 增量 ~4
local SENT = "PbTap5v4"
local CAST_ID = 1006  -- 心灵之火；测试用硬编码（通道验证后改回读配置）

local function tick()
  cnt = cnt + 1
  -- 换发：bare global 读（沙箱 __index 穿 l_gt）
  local fn = CastSpellByID
  if fn then
    local ok, a = pcall(fn, CAST_ID)
    if not ok and err_last ~= tostring(a) then
      err_last = tostring(a)
      print("[FTD-ERR]", err_last)
    end
  end
  -- 哨兵串做 needle 与 pattern，2 参调用（top=base+2）：偷梁换柱只重写
  -- arg1/arg2，多出的尾随参数会被 0x6965e0 包装器复制转发给真身——勿加参
  local ok2 = pcall(strfind, SENT, SENT)
  if not ok2 then
    if err_last ~= SENT then
      err_last = SENT
      print("[FTD-ERR-STRF]", "strfind path error")
    end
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
  print(string.format("|cff00ff00[FlashTapDriver v2.5]|r ticks=%d cast=%d", cnt, CAST_ID))
end
