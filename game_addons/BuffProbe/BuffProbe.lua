-- BuffProbe v1: 三 buff 真状态上报（用户裁决「按状态算」的正解）
-- 每 0.5s 用正牌 API 扫玩家 buff → 剩余秒写 _G.BuffProbeState（外部内存直读）
-- 识别按「状态」：名字匹配（心灵之火/神圣之灵/真言术：韧/群体韧），不猜 spellId
-- 须 /reload 生效。/bprobe 打印当前状态。
local f = CreateFrame("Frame")
local acc = 0

-- 状态表：_G.BuffProbeState = { fire=剩秒|0, spirit=剩秒|0, fort=剩秒|0, ts=GetTime() }
_G.BuffProbeState = { fire = 0, spirit = 0, fort = 0, ts = 0 }

local function matchName(name)
  if not name then return nil end
  if string.find(name, "心灵之火") then return "fire" end
  if string.find(name, "神圣之灵") then return "spirit" end
  if string.find(name, "真言术：韧") or string.find(name, "真言术:韧") then return "fort" end
  return nil
end

local function scanBuffs()
  local st = { fire = 0, spirit = 0, fort = 0 }
  for i = 1, 40 do
    local name, _, _, _, _, _, exp = UnitBuff("player", i)
    local key = matchName(name)
    if key then
      local left = 0
      if exp then
        left = exp - GetTime()
        if left < 0 then left = 0 end
      end
      st[key] = math.max(st[key], left)
    end
  end
  st.ts = GetTime()
  _G.BuffProbeState = st
end

f:SetScript("OnUpdate", function(_, dt)
  acc = acc + dt
  if acc < 0.5 then return end
  acc = 0
  scanBuffs()
end)

SLASH_BUFFPROBE1 = "/bprobe"
SlashCmdList["BUFFPROBE"] = function()
  local s = _G.BuffProbeState
  print(string.format("[BuffProbe] 心火=%ds 神圣之灵=%ds 韧=%ds (ts=%.1f)",
    math.floor(s.fire or 0), math.floor(s.spirit or 0), math.floor(s.fort or 0), s.ts or 0))
end

print("|cff00ff00[BuffProbe v1]|r 已加载（0.5s 上报 _G.BuffProbeState）。/bprobe 查看当前状态。")
