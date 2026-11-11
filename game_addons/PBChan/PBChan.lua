-- PBChan — 测试「插件 → 外部文件」的实时输出通道
--
-- 背景：注入按键被本客户端屏蔽（keybd_event / SendInput 都无效），
--       所以不能靠 /reload 触发 SavedVariables 落盘。
--       必须找到插件能直接写的外部文件通道。
--
-- 候选（来自 API 清单搜索）：
--   1) C_Log.LogMessage / LogWarningMessage / LogErrorMessage
--        → 若写入 Logs/*.log，就是实时通道
--   2) LoggingChat(true) + SendChatMessage
--        → 聊天内容实时写入 Logs/WoWChatLog.txt
--   3) C_ChatInfo.SendAddonMessageLogged
--        → 插件消息带日志
--   4) ConsoleExec("...")  → 执行控制台命令
--
-- 本插件把三条通道都试一遍，并把结果写进 SavedVariables 做对照。

local out = {}
local function rec(s) out[#out + 1] = s end

local function P(label, fn)
  local ok, v = pcall(fn)
  if not ok then
    rec(label .. "|THROW|" .. tostring(v):sub(1, 90))
    return nil
  end
  local t = type(v)
  local okS, s = pcall(tostring, v)
  rec(label .. "|" .. t .. "|" .. (okS and s or "SECRET"):sub(1, 80))
  return v
end

local function run()
  out = {}
  rec("_t|" .. time() .. "|")
  local stamp = "T" .. time()

  -- ── 通道 1：C_Log ─────────────────────────────────────────────────
  rec("--- 通道1 C_Log ---|--|")
  if type(C_Log) == "table" then
    rec("C_Log|EXISTS|")
    P("C_Log.LogMessage", function()
      return C_Log.LogMessage("PBCHAN1|" .. stamp .. "|hello|") end)
    P("C_Log.LogWarningMessage", function()
      return C_Log.LogWarningMessage("PBCHAN1W|" .. stamp .. "|warn|") end)
    P("C_Log.LogErrorMessage", function()
      return C_Log.LogErrorMessage("PBCHAN1E|" .. stamp .. "|err|") end)
    P("C_Log.LogMessageWithPriority", function()
      return C_Log.LogMessageWithPriority("PBCHAN1P|" .. stamp .. "|", 1) end)
    -- 打印 C_Log 全部成员，便于确认签名
    local ks = {}
    for k, v in pairs(C_Log) do
      ks[#ks + 1] = k .. ":" .. type(v)
    end
    table.sort(ks)
    rec("C_Log_members|" .. table.concat(ks, ",") .. "|")
  else
    rec("C_Log|MISSING|")
  end

  -- ── 通道 2：聊天日志 ──────────────────────────────────────────────
  rec("--- 通道2 聊天日志 ---|--|")
  P("IsLoggingChat_before", function()
    if type(C_ChatInfo) == "table"
        and type(C_ChatInfo.IsLoggingChat) == "function" then
      return C_ChatInfo.IsLoggingChat()
    end
    if type(LoggingChat) == "function" then
      return "func:" .. tostring(LoggingChat())
    end
    return "noapi"
  end)
  -- 尝试开启
  P("LoggingChat(true)", function()
    if type(LoggingChat) == "function" then
      return LoggingChat(true)
    end
    return "noapi"
  end)
  P("SetCVar LoggingChat", function()
    if type(SetCVar) == "function" then
      return SetCVar("LoggingChat", "1")
    end
    return "noapi"
  end)
  P("IsLoggingChat_after", function()
    if type(C_ChatInfo) == "table"
        and type(C_ChatInfo.IsLoggingChat) == "function" then
      return C_ChatInfo.IsLoggingChat()
    end
    return "noapi"
  end)
  -- 发一条聊天消息（走 说 频道，会被日志捕获）
  P("SendChatMessage SAY", function()
    if type(C_ChatInfo) == "table"
        and type(C_ChatInfo.SendChatMessage) == "function" then
      return C_ChatInfo.SendChatMessage("PBCHAN2|" .. stamp, "SAY", nil, nil)
    end
    if type(SendChatMessage) == "function" then
      return SendChatMessage("PBCHAN2|" .. stamp, "SAY", nil, nil)
    end
    return "noapi"
  end)
  -- 插件消息（带日志）
  P("RegisterAddonMessagePrefix", function()
    if type(C_ChatInfo) ~= "table" then return "noapi" end
    return C_ChatInfo.RegisterAddonMessagePrefix("PBCHAN")
  end)
  P("SendAddonMessageLogged", function()
    if type(C_ChatInfo) ~= "table"
        or type(C_ChatInfo.SendAddonMessageLogged) ~= "function" then
      return "noapi"
    end
    return C_ChatInfo.SendAddonMessageLogged("PBCHAN",
      "PBCHAN3|" .. stamp, "WHISPER", "本地词元每天")
  end)
  P("AreOutgoingAddonMessagesRestricted", function()
    if type(C_ChatInfo) ~= "table" then return "noapi" end
    return C_ChatInfo.AreOutgoingAddonChatMessagesRestricted()
  end)
  P("InChatMessagingLockdown", function()
    if type(C_ChatInfo) ~= "table" then return "noapi" end
    return C_ChatInfo.InChatMessagingLockdown()
  end)

  -- ── 通道 3：控制台 ────────────────────────────────────────────────
  rec("--- 通道3 控制台 ---|--|")
  P("ConsoleExec_type", function() return type(ConsoleExec) end)
  P("ConsoleExec(loggingChat 1)", function()
    if type(ConsoleExec) ~= "function" then return "noapi" end
    return ConsoleExec("loggingChat 1")
  end)
  P("ConsoleExec(scriptLog)", function()
    if type(ConsoleExec) ~= "function" then return "noapi" end
    return ConsoleExec("scriptLog")
  end)

  -- ── 参考：CVar 查询 ──────────────────────────────────────────────
  rec("--- CVar ---|--|")
  for _, cv in ipairs({ "LoggingChat", "LoggingCombat", "scriptLog",
                        "scriptErrors", "taintLog" }) do
    P("GetCVar(" .. cv .. ")", function()
      if type(GetCVar) ~= "function" then return "noapi" end
      return GetCVar(cv)
    end)
  end

  rec("_stamp|" .. stamp .. "|")
  rec("_done|" .. #out .. "|")

  local chunks, cur = {}, {}
  for _, s in ipairs(out) do
    cur[#cur + 1] = s
    if #cur >= 200 then chunks[#chunks + 1] = cur cur = {} end
  end
  if #cur > 0 then chunks[#chunks + 1] = cur end
  PBChanDB = { _t = time(), stamp = stamp, total = #out, chunks = chunks }
  print("|cff00ff00[PBChan]|r 通道测试完成 stamp=" .. stamp)
end

local f = CreateFrame("Frame")
f:RegisterEvent("PLAYER_LOGIN")
f:SetScript("OnEvent", function()
  C_Timer.After(3, function()
    local ok, err = pcall(run)
    if not ok then
      PBChanDB = { _t = time(), error = tostring(err) }
      print("[PBChan] 出错: " .. tostring(err):sub(1, 120))
    end
  end)
end)

SLASH_PBCHAN1 = "/pbchan"
SlashCmdList["PBCHAN"] = function()
  local ok = pcall(run)
  print(ok and "[PBChan] 完成" or "[PBChan] 出错")
end
