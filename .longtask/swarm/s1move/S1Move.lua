-- S1Move v0.1 — 聊天命令驱动移动（S1 2026-12-26）
-- /s1m <sec>  前进 N 秒   /s1b <sec> 后退   /s1t <sec> 左转   /s1y <sec> 右转
-- /s1stop     全停        /s1j              跳跃
-- 全部 pcall 包裹；打印结果供 OCR 验收
local function P(f, ...) local ok, e = pcall(f, ...) return ok, e end
local function run(sec, startFn, stopFn, tag)
  sec = tonumber(sec) or 2
  if sec > 8 then sec = 8 end
  local ok1 = P(startFn)
  print(string.format("|cff00ff00S1Move: %s start ok=%s %.1fs|r", tag, tostring(ok1), sec))
  C_Timer.After(sec, function()
    local ok2 = P(stopFn)
    print(string.format("|cff00ff00S1Move: %s stop ok=%s|r", tag, tostring(ok2)))
  end)
end
SLASH_S1MOVE1 = "/s1m"
SLASH_S1MOVE2 = "/s1b"
SLASH_S1MOVE3 = "/s1t"
SLASH_S1MOVE4 = "/s1y"
SLASH_S1MOVE5 = "/s1stop"
SLASH_S1MOVE6 = "/s1j"
SlashCmdList["S1MOVE"] = function(msg)
  local cmd, sec = msg:match("^(%S*)%s*(%S*)")
  if cmd == "" or cmd == "/s1m" or cmd == "m" then run(sec, MoveForwardStart, MoveForwardStop, "FWD")
  elseif cmd == "/s1b" or cmd == "b" then run(sec, MoveBackwardStart, MoveBackwardStop, "BACK")
  elseif cmd == "/s1t" or cmd == "t" then run(sec, TurnLeftStart, TurnLeftStop, "TURNL")
  elseif cmd == "/s1y" or cmd == "y" then run(sec, TurnRightStart, TurnRightStop, "TURNR")
  elseif cmd == "/s1stop" or cmd == "stop" then
    P(MoveForwardStop); P(MoveBackwardStop); P(TurnLeftStop); P(TurnRightStop)
    print("|cff00ff00S1Move: ALL STOP|r")
  elseif cmd == "/s1j" or cmd == "j" then P(JumpOrAscendStart); C_Timer.After(0.3, function() P(JumpOrAscendStop) end)
  else print("|cffff0000S1Move: ? " .. tostring(msg) .. "|r") end
end
print("|cff00ff00S1Move v0.1 loaded: /s1m <sec> /s1b /s1t /s1y /s1stop /s1j|r")
