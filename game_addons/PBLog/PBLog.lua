-- PBLog — 用 Lua 错误日志向外输出数据（零 UI 遮挡）
--
-- 原理（已实证）：
--   Logs\FrameXML.log 会实时记录插件产生的 Lua 错误，
--   格式：11/11 02:37:44.948  Interface/AddOns/X/X.lua:1 <错误文本>
--   见 Logs\FrameXML.log 里 PixelBridge 的记录。
--
-- 做法：
--   用 error("PBL <数据>") 抛出一个我们自己能识别的错误，
--   外部 Python 用 tail -f 方式增量读 FrameXML.log，
--   匹配 "PBL " 前缀的条目，就能拿到实时数据。
--
-- 优势：
--   1) 完全不需要任何 UI 元素（零遮挡）
--   2) 实时（日志是即时写的）
--   3) 不受"机密值不能比较"限制 —— 因为我们只用 == 判断布尔，结果转成字符串
--
-- 注意：抛错会触发 ForeverHub 的错误捕获，所以频率必须低（这里 3 秒一次），
--       并且文本必须唯一可识别，避免和真实错误混淆。

local INTERVAL = 3.0

local f = CreateFrame("Frame")
local acc = 0
local seq = 0

local function safeRead(fn)
  local ok, v = pcall(fn)
  if not ok then return "?" end
  local okT, t = pcall(type, v)
  if not okT then return "?" end
  if t == "boolean" then return v and "1" or "0" end
  if t == "number" then return tostring(math.floor(v)) end
  if t == "string" then return v end
  return "?"
end

f:SetScript("OnUpdate", function(_, dt)
  acc = acc + dt
  if acc < INTERVAL then return end
  acc = 0
  seq = seq + 1

  local combat = safeRead(function() return UnitAffectingCombat("player") end)
  local tgt = safeRead(function() return UnitExists("target") end)
  local hostile = "0"
  if tgt == "1" then
    hostile = safeRead(function() return UnitCanAttack("player", "target") end)
  end
  local dead = "0"
  if tgt == "1" then
    dead = safeRead(function() return UnitIsDead("target") end)
  end

  -- 抛错 → 写进 FrameXML.log
  error("PBL|" .. seq .. "|c" .. combat .. "|t" .. tgt
        .. "|h" .. hostile .. "|d" .. dead .. "|", 0)
end)

SLASH_PBLOG1 = "/pblog"
SlashCmdList["PBLOG"] = function()
  print("[PBLog] 每 3 秒向 FrameXML.log 写一条 PBL 记录")
  print("[PBLog] combat=" .. safeRead(function() return UnitAffectingCombat("player") end))
end

local boot = CreateFrame("Frame")
boot:RegisterEvent("PLAYER_LOGIN")
boot:SetScript("OnEvent", function()
  print("|cff00ff00[PBLog]|r 已加载（日志输出模式，无 UI）")
end)
