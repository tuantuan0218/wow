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
  local tfilter = "0"    -- ★代号（避免 "HARMFUL|PLAYER" 里的 "|" 打散 BPState）
                        --   1=HARMFUL|PLAYER 可读  2=裸 HARMFUL 可读
                        --   0=两种都读不到（未试/全失败）
  local tgtdots = ""      -- 命中 DoT 三族的（痛/瘟疫/拥抱）→ "589=1;2944=1;15286=1"
  if UnitExists and UnitExists("target") then
    local DOT_ALIAS = {
      ["暗言术：痛"] = 589, ["噬灵瘟疫"] = 2944, ["吸血鬼拥抱"] = 15286,
    }
    local found = {}
    if C_UnitAuras and C_UnitAuras.GetAuraDataByIndex then
      -- ★2026-12-01 对照修正：filter 必须带 |PLAYER（见 PBRotate.lua:923
      -- OOC_AURA_FILTER="HARMFUL|PLAYER"）。裸 "HARMFUL" 在本服会被拒→
      -- pcall not ok → break → 表现为「0 条」，与「真无 debuff」无法区分。
      -- 回退：若带 |PLAYER 仍 0 条，再试裸 HARMFUL（写入 tsrc 供诊断）。
      local FILTERS = { { "HARMFUL|PLAYER", "1" }, { "HARMFUL", "2" } }
      for _, fc in ipairs(FILTERS) do
        local filt, code = fc[1], fc[2]
        local ctx = ""
        for i = 1, 40 do
          local ok, d = pcall(C_UnitAuras.GetAuraDataByIndex,
                              "target", i, filt)
          if not ok then
            -- ★2026-12-04：截断 40→200。战斗中目标光环只会报
            -- "Auras cannot be accessed when secret while tainted by 'X'"，
            -- 截在 40 字符会把决定性限定词（when secret / tainted by 谁）
            -- 全切掉，导致无法定位根因。全量错误串是定位这类问题的唯一线索。
            ctx = ctx .. "[ERR:" .. tostring(d):sub(1, 200) .. "]"
            break
          end
          if type(d) ~= "table" then break end
          local nm = d.name
          if type(nm) ~= "string" then break end
          ctx = ctx .. nm .. ";"
          local base = DOT_ALIAS[nm]
          if base then found[base] = true end
        end
        if ctx ~= "" then
          tseen = ctx
          tfilter = code
          break
        end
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
  -- ★2026-12-01 无目标时也要写满三位（否则下游 parse_tgtdots('')=None，
  -- 会误报「v9 插件未生效」——明明 v10 已生效，只是没目标）。
  if tgtdots == "" then
    tgtdots = "589=0;2944=0;15286=0;"
  end
  -- ★目标存在标志：无目标时 tseen 也用 "^" 前缀标记，
  -- 否则空串无法区分「没目标」与「有目标但身上无 debuff」。
  local hasTarget = (UnitExists and UnitExists("target")) and "1" or "0"
  -- ★2026-12-03 v11：敌对旗标两段（第 18/19 段 atk/enm）。
  --   atk = UnitCanAttack("player","target")，enm = UnitIsEnemy("player","target")
  --   语义："1"=是 / "0"=否 / "?"=pcall 失败或值不可比（secret） / "-"=无目标
  --   秘密值铁律：pcall 内包住调用+比较，secret 抛错 → ok=false → "?"
  -- ★v12：第 20 段 frd = UnitIsFriend("player","target")。
  --   用户定案（2026-12-03）：「除了友善都需要判断」——决策门判据不是 enm==1，
  --   而是 frd~=1（友善=队友/NPC/绿名 → 跳过；其余全部判断，包括中立黄名/
  --   可攻击非敌对/敌对）。避免 enm 在脱战后掉 0 导致误判为「友善」而漏补 DoT。
  local function _askFlag(fn)
    local ok, v = pcall(function()
      local x = fn()
      if x == true then return "1" elseif x == false then return "0" end
      return "?"
    end)
    return (ok and type(v) == "string") and v or "?"
  end
  local atk, enm, frd = "-", "-", "-"
  if hasTarget == "1" then
    atk = _askFlag(function() return UnitCanAttack("player", "target") end)
    enm = _askFlag(function() return UnitIsEnemy("player", "target") end)
    frd = _askFlag(function() return UnitIsFriend("player", "target") end)
  end
  -- ★BPState v9：一个字符串全局，pbread.read_string 直读，解析见 parse_bpstate
  -- ★2026-12-01 v10：追加 |tseen|tgtdots 两段（v9 前 13 段不变，向后兼容）
  -- ★2026-12-03 v11：再追加 |atk|enm 两段（v10 17 段不变，向后兼容）
  -- ★2026-12-03 v12：再追加 |frd 一段（“除了友善都需要判断”的门判据）
  _G.BPState = string.format(
    "v12|%.1f|%.1f|%.1f|%.1f|%.1f|%d|%d|%d|%d|%d|%d|%s|%s|%s|%s|%s|%s|%s|%s",
    res.ts or 0, res.fire or 0, res.spirit or 0, res.fort or 0, res.shadow or 0,
    res.mana or 0, res.manamax or 0, res.hp or 0, res.hpmax or 0,
    res.dead or 0, res.combat or 0, res.seen or "", tseen, tgtdots, hasTarget,
    tfilter, atk, enm, frd)
end)

SLASH_BUFFPROBE1 = "/bprobe"
SlashCmdList["BUFFPROBE"] = function()
  local d = BuffProbeDB
  print(string.format("[BuffProbe v12] fire=%ds spirit=%ds fort=%ds err=%s",
    math.floor(d.fire or 0), math.floor(d.spirit or 0), math.floor(d.fort or 0), tostring(d.err or "")))
  print("seen: " .. tostring(d.seen or ""))
  print("BPState: " .. tostring(_G.BPState or "<nil>"))
  -- ★2026-12-01 加载与目标通道自证（零歧义）：
  print("[BuffProbe] LOADED_VERSION=v10 (若看到 v9 则是旧代码没被重读)")
  local hasT = UnitExists and UnitExists("target")
  print("[BuffProbe] target exists = " .. tostring(hasT))
  if hasT then
    local n = 0
    if C_UnitAuras and C_UnitAuras.GetAuraDataByIndex then
      for i = 1, 40 do
        local ok, dd = pcall(C_UnitAuras.GetAuraDataByIndex, "target", i, "HARMFUL|PLAYER")
        if not ok then
          print("  [ERR] " .. tostring(dd):sub(1, 80))
          break
        end
        if type(dd) ~= "table" then break end
        if type(dd.name) ~= "string" then break end
        n = n + 1
        if n <= 8 then print("  target debuff: " .. dd.name) end
      end
    end
    print("[BuffProbe] target HARMFUL 可读条数 = " .. n)
    if n == 0 then
      print("  ⚠ 0 条：可能目标真无 debuff，或战斗中 name 读不到（待验）")
    end
  end
end

-- ==== 2026-12-15 SST 一次性补丁：开启 ForeverHub 自带「物品和法术ID」提示 ====
-- ForeverHub 默认 tooltip.ids=false；这里置 true 并用 BuffProbeDB 做幂等标记，
-- 之后用户在 Hub 选项里随时可关（本补丁只跑一次，不会顶回来）。
do
  local f = CreateFrame("Frame")
  f:RegisterEvent("PLAYER_ENTERING_WORLD")
  f:SetScript("OnEvent", function()
    f:UnregisterAllEvents()
    local ok, err = pcall(function()
      BuffProbeDB = BuffProbeDB or {}
      if BuffProbeDB.sstHubIdsDone then
        SSTHubIDs = "skipped"
        return
      end
      local hub = ForeverHub
      if hub and hub.db and hub.db.tooltip then
        hub.db.tooltip.ids = true
        BuffProbeDB.sstHubIdsDone = true
        SSTHubIDs = tostring(hub.db.tooltip.ids)
        print("|cff00ccff[SST]|r ForeverHub 物品/法术ID 提示已开启（Hub选项-提示 里可关）")
      else
        SSTHubIDs = "hub-not-ready"
      end
      SSTTDP = tostring(TooltipDataProcessor ~= nil and TooltipDataProcessor.AddTooltipPostCall ~= nil)
    end)
    if not ok then SSTHubIDs = "err:" .. tostring(err) end
  end)
end
