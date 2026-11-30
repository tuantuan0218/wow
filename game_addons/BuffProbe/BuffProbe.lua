-- BuffProbe v9: report real buff state (via C_UnitAuras / UnitAura)
-- ★2026-11-30 v9：新增 _G.BPState 打包字符串（版本门 v9|，pbread 一读即得，
--   免走查表）+ 防护暗影剩余 + mana/manamax/hp/hpmax/dead/combat。
--   v8 的 BuffProbeDB 表字段保留（外部兼容），dead 字段不再写入（历史脏数据恒 True）。
-- 外部读取：tools/buffprobe_live.py（pbread 内存只读，免 /reload）
-- 激活：本文件改动需 /reload 或游戏重启生效
BuffProbeDB = BuffProbeDB or { fire = 0, spirit = 0, fort = 0, seen = "", ts = 0, err = "" }

local f = CreateFrame("Frame")
local acc = 0

local function nameKey(n)
  if not n then return nil end
  if n:find("心灵之火") then return "fire" end
  if n:find("神圣之灵") then return "spirit" end
  if n:find("真言术") then return "fort" end
  if n:find("防护暗影") or n:find("暗影防护") then return "shadow" end
  return nil
end

local function scan()
  local r = { fire = 0, spirit = 0, fort = 0, shadow = 0,
              mana = 0, manamax = 0, hp = 0, hpmax = 0,
              dead = 0, combat = 0,
              seen = "", ts = GetTime() or 0, err = "" }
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
  -- 玩家状态（全部 pcall 包裹，任何 API 缺失都不影响 buff 扫描）
  local okM, mana, manaMax = pcall(function() return UnitPower("player"), UnitPowerMax("player") end)
  if okM then r.mana, r.manamax = mana or 0, manaMax or 0 end
  local okH, hp, hpMax = pcall(function() return UnitHealth("player"), UnitHealthMax("player") end)
  if okH then r.hp, r.hpmax = hp or 0, hpMax or 0 end
  local okD, dead = pcall(UnitIsDead, "player")
  if okD and dead then r.dead = 1 end
  local okD2, ghost = pcall(UnitIsDeadOrGhost, "player")
  if okD2 and ghost then r.dead = 1 end
  local okC, combat = pcall(UnitAffectingCombat, "player")
  if okC and combat then r.combat = 1 end
  return r
end

f:SetScript("OnUpdate", function(_, dt)
  acc = acc + dt
  if acc < 0.5 then return end
  acc = 0
  local ok, res = pcall(scan)
  if not ok then
    BuffProbeDB.err = "ERR:" .. tostring(res):sub(1, 60)
    return
  end
  -- BuffProbeDB（v8 兼容字段；dead 不再写——历史脏数据恒 True，外部只认 BPState）
  BuffProbeDB.fire = res.fire
  BuffProbeDB.spirit = res.spirit
  BuffProbeDB.fort = res.fort
  BuffProbeDB.seen = res.seen
  BuffProbeDB.ts = res.ts
  BuffProbeDB.err = res.err
  -- ★2026-12-01 目标 DoT 在场判定（绕开 PBRotate 回执账）：
  -- 回执账会与目标实际状态脱节（FAILED 清账/归因兜底重写/换目标账空），
  -- 这里直接问游戏：「目标身上有哪些光环」→ 只拼 **name** 进 tseen。
  -- 铁律一：只做存在性判断（type(d.name)=="string"），绝不比较/算术；
  -- ★故意不碰 d.expirationTime（可能 secret number，>0 比较会抛错）——
  --   剩余秒由 Python 侧按「第一次出现时间→消失时间」推算，不在此处算。
  local tseen = ""
  local tgtdots = ""      -- 命中 DoT 三族的（痛/瘟疫/拥抱）→ "589=1;2944=1;15286=1"
  if UnitExists and UnitExists("target") then
    local DOT_ALIAS = {
      ["暗言术：痛"] = 589, ["噬灵瘟疫"] = 2944, ["吸血鬼拥抱"] = 15286,
    }
    local found = {}
    if C_UnitAuras and C_UnitAuras.GetAuraDataByIndex then
      for i = 1, 40 do
        local ok, d = pcall(C_UnitAuras.GetAuraDataByIndex,
                            "target", i, "HARMFUL")
        if not ok then break end
        if type(d) ~= "table" then break end
        local nm = d.name
        if type(nm) ~= "string" then break end
        tseen = tseen .. nm .. ";"
        local base = DOT_ALIAS[nm]
        if base then found[base] = true end
      end
    elseif UnitAura then
      for i = 1, 40 do
        local ok, nm = pcall(UnitAura, "target", i, "HARMFUL")
        if not ok or type(nm) ~= "string" then break end
        tseen = tseen .. nm .. ";"
        local base = DOT_ALIAS[nm]
        if base then found[base] = true end
      end
    end
    for _, base in ipairs({ 589, 2944, 15286 }) do
      tgtdots = tgtdots .. base .. "=" .. (found[base] and "1" or "0") .. ";"
    end
  end
  -- ★BPState v9：一个字符串全局，pbread.read_string 直读，解析见 parse_bpstate
  -- ★2026-12-01 v10：追加 |tseen|tgtdots 两段（v9 前 13 段不变，向后兼容）
  _G.BPState = string.format(
    "v10|%.1f|%.1f|%.1f|%.1f|%.1f|%d|%d|%d|%d|%d|%d|%s|%s|%s",
    res.ts or 0, res.fire or 0, res.spirit or 0, res.fort or 0, res.shadow or 0,
    res.mana or 0, res.manamax or 0, res.hp or 0, res.hpmax or 0,
    res.dead or 0, res.combat or 0, res.seen or "", tseen, tgtdots)
end)

SLASH_BUFFPROBE1 = "/bprobe"
SlashCmdList["BUFFPROBE"] = function()
  local d = BuffProbeDB
  print(string.format("[BuffProbe v9] fire=%ds spirit=%ds fort=%ds err=%s",
    math.floor(d.fire or 0), math.floor(d.spirit or 0), math.floor(d.fort or 0), tostring(d.err or "")))
  print("seen: " .. tostring(d.seen or ""))
  print("BPState: " .. tostring(_G.BPState or "<nil>"))
end
