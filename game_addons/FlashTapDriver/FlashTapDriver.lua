-- FlashTapDriver v2.0：闪修 tap 触发器（哨兵版）
-- 职责：用魔法串（SENT，与 flash_tap.py SENTINEL 一致）高频调 strfind，
--       为 tap 通道提供唯一合法偷帧来源。shellcode 校验 arg1 前 8 字节，
--       只偷本驱动的帧——secure 路径（宏执行/UseAction 链）一律透传。
--       （v1 五候选混打模式已废弃：非哨兵帧不可偷，见 flash_tap.py 头注释）
-- 安全性：只读 API + pcall 包裹，10Hz，与 HPProbe 同级别的常规插件流量。
-- 观察：/ftd 命令打印驱动 tick 计数。
-- ★修改本文件后必须改 SENTINEL（flash_tap.py）同步并 /reload。
local f = CreateFrame("Frame")
local acc = 0
local cnt = 0
local POLL = 0.1  -- 秒；call 命令 1.5s 窗口内必命中，arm 探测 0.4s 增量 ~4
local SENT = "PbTap5v4"

local function tick()
  cnt = cnt + 1
  -- 哨兵串做 needle 与 pattern，2 参调用（top=base+2）：偷梁换柱只重写
  -- arg1/arg2，多出的尾随参数会被 0x6965e0 包装器复制转发给真身——勿加参
  local ok, a, b = pcall(strfind, SENT, SENT)
  if not ok then
    -- 每种错误只报一次（防刷屏）；哨兵串变了说明 strfind 被换成目标了
    if err_last ~= tostring(a) then
      err_last = tostring(a)
      print("[FTD-ERR]", err_last)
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
  print(string.format("|cff00ff00[FlashTapDriver v2]|r ticks=%d POLL=%gs SENT=%s", cnt, POLL, SENT))
end
