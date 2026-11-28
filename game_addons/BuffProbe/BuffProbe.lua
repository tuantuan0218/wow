-- BuffProbe v8: report real buff state (via C_UnitAuras / UnitAura), write to SavedVariables
-- 外部读取：SavedVariables/BuffProbe.lua（reload/logout 落盘）
-- 游戏内查看：/bprobe
BuffProbeDB = BuffProbeDB or { fire = 0, spirit = 0, fort = 0, seen = "", ts = 0, err = "", dead = false }
BuffProbeDB.marker = nil

local f = CreateFrame("Frame")
local acc = 0

local function nameKey(n)
  if not n then return nil end
  if n:find("心灵之火") then return "fire" end
  if n:find("神圣之灵") then return "spirit" end
  if n:find("真言术") then return "fort" end
  return nil
end

local function scan()
  local r = { fire = 0, spirit = 0, fort = 0, seen = "", ts = GetTime() or 0, err = "" }
  local got = false
  -- 优先 C_UnitAuras（11.x）
  if C_UnitAuras and C_UnitAuras.GetAuraDataByIndex then
    for i = 1, 40 do
      local ok, d = pcall(C_UnitAuras.GetAuraDataByIndex, "player", i)
      if ok and type(d) == "table" and d.name then
        got = true
        r.seen = r.seen .. d.name .. ";"
        local k = nameKey(d.name)
        if k then
          local left = 0
          if d.expirationTime and d.expirationTime > 0 then
            left = d.expirationTime - (GetTime() or 0)
            if left < 0 then left = 0 end
          end
          if left > (r[k] or 0) then r[k] = left end
        end
      end
    end
  end
  -- 兜底 UnitAura（旧版）
  if not got and UnitAura then
    for i = 1, 40 do
      local ok, n, _, _, _, _, e = pcall(UnitAura, "player", i)
      if ok and n then
        got = true
        r.seen = r.seen .. n .. ";"
        local k = nameKey(n)
        if k then
          local left = 0
          if e and e > 0 then
            left = e - (GetTime() or 0)
            if left < 0 then left = 0 end
          end
          if left > (r[k] or 0) then r[k] = left end
        end
      end
    end
  end
  r.err = got and "" or "noAPI"
  return r
end

f:SetScript("OnUpdate", function(_, dt)
  acc = acc + dt
  if acc < 0.5 then return end
  acc = 0
  local ok, res = pcall(scan)
  if ok then
    BuffProbeDB.fire = res.fire
    BuffProbeDB.spirit = res.spirit
    BuffProbeDB.fort = res.fort
    BuffProbeDB.seen = res.seen
    BuffProbeDB.ts = res.ts
    BuffProbeDB.err = res.err
  else
    BuffProbeDB.err = "ERR:" .. tostring(res):sub(1, 60)
  end
  -- ★死亡检测（2026-11-29）：死亡时 buff 全部消失且内存残留僵尸记录，
  --   外部 reader 无法从记录判断死活（剩余时间照常递减）。这里把游戏真值
  --   UnitIsDead("player") 写进全局，reader/keeper 读它做门禁——死了就不补。
  local okD, isDead = pcall(UnitIsDead, "player")
  BuffProbeDB.dead = (okD and isDead == true) or false
  -- ★外部可读的独立数字全局：pbread 的 read_number 只可靠读「数字型全局」，
  --   table/string 型（BuffProbeDB）外部走查失败（实测 node=None）。
  --   故把死亡状态单独写一个 number 全局 BPDead（1=死 / 0=活），供外部进程直读。
  _G.BPDead = (okD and isDead == true) and 1 or 0
end)

SLASH_BUFFPROBE1 = "/bprobe"
SlashCmdList["BUFFPROBE"] = function()
  local d = BuffProbeDB
  print(string.format("[BuffProbe] fire=%ds spirit=%ds fort=%ds dead=%s err=%s",
    math.floor(d.fire or 0), math.floor(d.spirit or 0), math.floor(d.fort or 0), tostring(d.dead), tostring(d.err or "")))
  print("seen: " .. tostring(d.seen or ""))
end
