-- AGPos v0.1 — 位置探测插件（用户裁决 2026-12-29：先解决「我在哪」）
--
-- 目标：不依赖聊天通道（CmdV 现状不通），把位置 API 家族的
--   存在性 type() 与返回值直接渲染到自建 SMF 大字行（照抄 AutoGrind60
--   v0.6 实证可渲染的通道），识图可读。
--
-- 探测面：
--   A. 老世界 API：GetPlayerMapPosition / GetCorpseMapPosition /
--      SetMapToCurrentZone / GetCurrentMapZone / GetZoneText / GetSubZoneText
--   B. 新 API 表：C_Map（GetPlayerMapPosition/GetMapInfo）、
--      C_Map.CanUserUseMap 等（逐键 type）
--   C. 朝向/原始位：GetPlayerFacing、UnitPosition("player")
--   D. 幽灵位：GetCorpseMapPosition（跑尸关键）
--
-- 渲染：两行 SMF（GameFontNormalLarge），每 2s 刷新（C_Timer.NewTicker
--   实证可用——AutoGrind60 v0.8 / PBRotate v0.8 同款）。
-- 输出同时写 _G.AGPosLine1/2（供 pbread 内存读兜底）。

local TICK = 2.0

local smf = CreateFrame("ScrollingMessageFrame", "AGPosSMF", UIParent)
smf:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, -80)
smf:SetWidth(900)
smf:SetHeight(80)
pcall(smf.SetInsertMode, smf, "TOP")
pcall(smf.SetJustifyH, smf, "LEFT")
pcall(smf.SetMaxLines, smf, 4)
pcall(smf.SetFading, smf, false)
pcall(smf.SetFontObject, smf, "GameFontNormalLarge")
pcall(smf.SetTextColor, smf, 0.3, 1, 0.5)
smf:Show()

local function fmt2(v)
  if type(v) == "number" then return string.format("%.2f", v) end
  return tostring(v)
end

-- 单 API 探测：返回 "名字=类型(值)"，pcall 包死
local function probeName(n)
  local t = type(_G[n])
  if t == "nil" then return n .. "=nil" end
  if t ~= "function" then return n .. "=" .. t end
  local ok, a, b = pcall(_G[n], "player")
  if not ok then return n .. "=ERR:" .. tostring(a):sub(1, 20) end
  if type(a) == "number" then
    return n .. "=" .. fmt2(a) .. "," .. fmt2(b)
  end
  return n .. "=" .. tostring(a):sub(1, 24)
end

local function probeTbl(tn)
  local T = _G[tn]
  local t = type(T)
  if t ~= "table" then return tn .. "=" .. t end
  local keys = {}
  for k in pairs(T) do keys[#keys + 1] = tostring(k) end
  table.sort(keys)
  return tn .. "{" .. table.concat(keys, ",", 1, math.min(#keys, 8)) .. "}"
end

local function probe()
  local l1, l2 = {}, {}

  -- 第一行：核心位置 API（带 "player" 参与不带参各试一次）
  for _, n in ipairs{ "GetPlayerMapPosition", "GetCorpseMapPosition",
                      "GetPlayerFacing", "UnitPosition" } do
    l1[#l1 + 1] = probeName(n)
  end
  -- 不带参老签名兜底
  local t = type(_G.GetPlayerMapPosition)
  if t == "function" then
    local ok, a, b = pcall(_G.GetPlayerMapPosition)
    l1[#l1 + 1] = "GMP0=" .. (ok and (fmt2(a) .. "," .. fmt2(b)) or "ERR")
  end

  -- 第二行：地图上下文 + C_Map 表
  for _, n in ipairs{ "GetZoneText", "GetSubZoneText", "GetCurrentMapZone",
                      "SetMapToCurrentZone" } do
    local tt = type(_G[n])
    if tt == "function" then
      local ok, r = pcall(_G[n])
      l2[#l2 + 1] = n .. "=" .. tostring(r):sub(1, 12)
    else
      l2[#l2 + 1] = n .. "=" .. tt
    end
  end
  l2[#l2 + 1] = probeTbl("C_Map")

  local s1 = table.concat(l1, " ")
  local s2 = table.concat(l2, " ")
  _G.AGPosLine1 = s1
  _G.AGPosLine2 = s2
  pcall(smf.AddMessage, smf, s1, 0.3, 1, 0.5)
  pcall(smf.AddMessage, smf, s2, 0.5, 0.8, 1)
end

-- 启动即探一次 + 每 2s 刷新
probe()
if C_Timer and C_Timer.NewTicker then
  C_Timer.NewTicker(TICK, probe)
end

-- slash 手动刷新（不用也行，识图走自动刷新）
SLASH_AGPOS1 = "/agpos"
SlashCmdList["AGPOS"] = function()
  probe()
  print("[AGPos] " .. tostring(_G.AGPosLine1))
  print("[AGPos] " .. tostring(_G.AGPosLine2))
end
