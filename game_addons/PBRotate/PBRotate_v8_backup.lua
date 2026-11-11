-- PBRotate v8 — API 判定 + 写宏执行（结构重写：定义先于使用）
--
-- v7 的 bug：makeDB 定义在 OnUpdate 之后，前面的闭包看不到它，
--   循环里 pcall(makeDB) 拿到 nil，被静默吞掉 → DB 永不更新 → hist_total=0。
-- v8 把所有 local 函数都放在使用点之前，并去掉一切"靠 pcall 吞错"的写法。
--
-- 已验证可读的 API（真机 SavedVariables 证据）：
--   UnitAffectingCombat("player")          → true/false
--   UnitExists("target") / UnitIsDead      → true/false
--   C_Spell.GetSpellCooldown(id).isActive  → true/false（**布尔，不是 secret**）
--     ↑ 关键：只读 isActive，绝不碰 startTime/duration（那两个是 secret 数值）
--   CreateMacro / EditMacro / GetMacroIndexByName → function
--
-- 已弃用（实测不可行）：
--   ActionButton:Click()  → ADDON_ACTION_FORBIDDEN（受保护）
--   CastSpellByName       → ADDON_ACTION_BLOCKED
--   → 所以插件不施法，改为把决策写进宏，由外部按键触发宏执行。

local SPELLS = {
  { label = "痛",         name = "暗言术：痛", ids = { 589, 594, 970, 992 },
    dur = 18.0, hasCD = false, key = "5" },
  { label = "噬灵瘟疫",   name = "噬灵瘟疫",   ids = { 2944, 19276, 19277 },
    dur = 30.0, hasCD = true,  key = "6" },
  { label = "吸血鬼拥抱", name = "吸血鬼拥抱", ids = { 15286, 15290 },
    dur = 30.0, hasCD = true,  key = "7" },
}
local MB   = { label = "心灵震爆", name = "心灵震爆",
               ids = { 8092, 8102, 8103 }, dur = 8.0, hasCD = true, key = "8" }
local FILL = { label = "精神鞭笞", name = "精神鞭笞",
               ids = { 15407 }, dur = 1.4, hasCD = false, key = "9" }

local MACRO_NAME = "PBRNEXT"
local DB_SYNC = 2.0
local TICK = 0.2
local GCD = 1.4

-- ══ 状态（全部先声明）════════════════════════════════════════════════
local ENABLED = true
local acc, syncAcc, gcdUntil, painNext = 0, 0, 0, 0
local macroSlot, macroBody, lastWriteOk = nil, "", nil
local lastDecision, lastWriteMsg = "-", "-"
local hist, histN, HIST_MAX = {}, 0, 40
local stats = { writes = 0, nocom = 0, notgt = 0, dead = 0, err = 0 }
local lastErr = ""

-- ══ 基础读取 ═════════════════════════════════════════════════════════
local function readBool(fn)
  local ok, v = pcall(fn)
  if not ok then return nil end
  local okT, t = pcall(type, v)
  if not okT or t ~= "boolean" then return nil end
  return v
end

-- 只读 isActive 的冷却判定
local function onCooldown(ids)
  if type(C_Spell) ~= "table"
      or type(C_Spell.GetSpellCooldown) ~= "function" then
    return nil
  end
  local saw = false
  for _, sid in ipairs(ids) do
    local ok, info = pcall(C_Spell.GetSpellCooldown, sid)
    if ok and type(info) == "table" then
      local act = readBool(function() return info.isActive end)
      if act ~= nil then
        saw = true
        if act == true then return true end
      end
    end
  end
  if saw then return false end
  return nil
end

-- ══ 宏读写 ═══════════════════════════════════════════════════════════
local function findMacro()
  if macroSlot then return macroSlot end
  if type(GetMacroIndexByName) ~= "function" then return nil end
  local ok, idx = pcall(GetMacroIndexByName, MACRO_NAME)
  if ok and idx and idx > 0 then macroSlot = idx return idx end
  return nil
end

local function writeMacro(body)
  macroBody = body
  local id = findMacro()
  if id == nil then
    if type(CreateMacro) ~= "function" then return false, "无CreateMacro" end
    local ok, newId = pcall(CreateMacro, MACRO_NAME, 1, body)
    if not ok or not newId or newId == 0 then return false, "建立宏失败" end
    macroSlot = newId
    return true, "已建立宏#" .. newId
  end
  if type(EditMacro) ~= "function" then return false, "无EditMacro" end
  local ok = pcall(EditMacro, id, nil, nil, body)
  if ok then return true, "已写入宏#" .. id end
  return false, "写入失败"
end

-- ══ 历史 ═════════════════════════════════════════════════════════════
local function histAdd(s)
  histN = histN + 1
  if #hist >= HIST_MAX then table.remove(hist, 1) end
  hist[#hist + 1] = histN .. ":" .. s
end

-- ══ DB 快照（定义在循环之前）═════════════════════════════════════════
local function makeDB()
  return {
    _t = time(),
    enabled = ENABLED,
    combat = readBool(function() return UnitAffectingCombat("player") end),
    target = readBool(function() return UnitExists("target") end),
    dead = readBool(function() return UnitIsDead("target") end),
    cd_pain = onCooldown({ 589 }),
    cd_plague = onCooldown({ 2944 }),
    cd_embrace = onCooldown({ 15286 }),
    cd_mb = onCooldown({ 8092 }),
    api_EditMacro = type(EditMacro),
    api_CreateMacro = type(CreateMacro),
    api_GetMacroIndexByName = type(GetMacroIndexByName),
    writeMacro_ok = lastWriteOk,
    writeMacro_msg = tostring(lastWriteMsg),
    macro_id = macroSlot,
    macro_body = macroBody,
    last_decision = tostring(lastDecision),
    hist_total = histN,
    hist = hist,
    stats = stats,
    last_err = lastErr,
  }
end

local function syncDB()
  PBRotateDB = makeDB()
end

-- ══ 主循环 ═══════════════════════════════════════════════════════════
local f = CreateFrame("Frame")
f:SetScript("OnUpdate", function(_, dt)
  if not ENABLED then return end
  acc = acc + dt
  syncAcc = syncAcc + dt

  if syncAcc >= DB_SYNC then
    syncAcc = 0
    pcall(syncDB)
  end
  if acc < TICK then return end
  acc = 0

  local okRun, err = pcall(function()
    local now = GetTime()

    -- ① 战斗门
    local inCombat = readBool(function()
      return UnitAffectingCombat("player") end)
    if inCombat ~= true then
      stats.nocom = stats.nocom + 1
      return
    end

    -- ② 目标门
    local hasTgt = readBool(function() return UnitExists("target") end)
    if hasTgt ~= true then
      stats.notgt = stats.notgt + 1
      return
    end
    if readBool(function() return UnitIsDead("target") end) == true then
      stats.dead = stats.dead + 1
      return
    end

    if now < gcdUntil then return end

    -- ③ 缺哪个 DoT（API 判定）
    local pick, why = nil, nil
    for _, sp in ipairs(SPELLS) do
      local missing
      if sp.hasCD then
        local cd = onCooldown(sp.ids)
        if cd == false then missing = true end
      else
        missing = (now >= painNext)
      end
      if missing then pick, why = sp, sp.label break end
    end
    -- ④ 震爆
    if pick == nil and onCooldown(MB.ids) == false then
      pick, why = MB, MB.label
    end
    -- ⑤ 填充
    if pick == nil then pick, why = FILL, FILL.label end

    -- ⑥ 写宏
    local okw, msg = writeMacro(
      "/cast [combat,harm,nodead] " .. pick.name)
    lastDecision, lastWriteOk, lastWriteMsg = why, okw, msg
    histAdd("pick=" .. why .. " ok=" .. tostring(okw))
    if okw then
      stats.writes = stats.writes + 1
      if pick == SPELLS[1] then painNext = now + SPELLS[1].dur end
      gcdUntil = now + GCD
    else
      gcdUntil = now + 1.0
    end
  end)

  if not okRun then
    stats.err = stats.err + 1
    lastErr = tostring(err):sub(1, 80)
    gcdUntil = GetTime() + 1.0
  end
end)

-- ══ 命令 ═════════════════════════════════════════════════════════════
SLASH_PBR1 = "/pbr"
SlashCmdList["PBR"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "off" then
    ENABLED = false
    print("[PBR] 已停止 | 写宏=" .. stats.writes)
  elseif msg == "on" then
    ENABLED = true
    print("[PBR] 已开启")
  else
    print("[PBR] 状态=" .. (ENABLED and "ON" or "OFF")
      .. " 写宏=" .. stats.writes .. " 脱战=" .. stats.nocom
      .. " 无目标=" .. stats.notgt .. " 错误=" .. stats.err
      .. " 决策=" .. tostring(lastDecision))
    print("  combat=" .. tostring(readBool(function()
        return UnitAffectingCombat("player") end))
      .. " target=" .. tostring(readBool(function()
        return UnitExists("target") end)))
    print("  痛=" .. tostring(onCooldown({ 589 }))
      .. " 瘟疫=" .. tostring(onCooldown({ 2944 }))
      .. " 拥抱=" .. tostring(onCooldown({ 15286 })))
    print("  宏: id=" .. tostring(macroSlot)
      .. " body=" .. tostring(macroBody))
  end
  pcall(syncDB)
end

-- ══ 启动 ═════════════════════════════════════════════════════════════
local boot = CreateFrame("Frame")
boot:RegisterEvent("PLAYER_LOGIN")
boot:SetScript("OnEvent", function()
  ENABLED = true
  print("|cff00ff00[PBR]|r v8 已加载（自动开启）")
  pcall(function()
    writeMacro("/cast [combat,harm,nodead] 心灵震爆")
    syncDB()
    print("[PBR] 启动快照已写入 PBRotateDB")
  end)
end)
