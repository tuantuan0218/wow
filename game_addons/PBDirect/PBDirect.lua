-- PBDirect v0.1 — 插件内直施闭环 PoC（2026-11-19 长程目标：零视觉一键宏）
--
-- 定位：opt-in 实验插件，**默认关闭**（/pbdirect on 才启用）。
--   不动 PBRotate.lua（契约测试 tests/test_one_key_macro.py 断言其源码
--   禁含 CastSpellByName）；不动「R 我自己按」定案（PoC 并行验证）。
--
-- 架构：PBRotate v11 decide() 每 0.25s 导出 _G.PBRNextSpellID
--   （dotState 回执账真源 + GCD 门，GCD 期间导 0）→ 本插件 0.25s ticker
--   读到非 0 → pcall 直施。零截屏、零按键模拟、零 Python。
--
-- 直施通道选型（账本实证）：
--   主路 CastSpellByName(名字) —— v10.6 实证 201 次零错误；按名施 = 最高阶。
--     ids[1] 是基础阶（589/2944/15286/8092），本服分阶 ID 独立（事故八），
--     by-ID 有打成 1 阶法术的风险 → CastSpellByID 仅作 fallback。
--     名字取自 pcall(GetSpellInfo, id) 缓存（名字为明文，实测可读）。
--   两通道分开计数（stats.byName/byID），PoC 数据说话。
--
-- 冻结看门狗：v11 decide 期间 PBRNextSpellID 必然在非零/0 间每 GCD 翻转；
--   同一非零值持续 >FREEZE_S(3s) = PBRotate tick 冻结（v9.9d 卡死 8092
--   无脑心爆同款前兆）→ 立即停施记错，解冻自动恢复。
--
-- 铁律沿用：OnUpdate/ticker 全体 pcall；错误只计数不外泄（ForeverHub
--   令牌桶）；判空一律 pcall(type)，不用 == nil。

local TICK = 0.25
local REPRESS_MIN, REPRESS_MAX = 0.25, 0.40   -- 同决策重按随机间隔（仿 auto）
local FREEZE_S = 3.0                          -- 同值持续超此即判冻结

local on = false                              -- 默认关，/pbdirect on 启用
local stats = { cast = 0, ok = 0, blocked = 0, byName = 0, byID = 0,
                err = 0, freeze = 0, noPBR = 0, deadStop = 0 }
local lastId = 0              -- 上次实际施放的 id（0 不回写，用于变化检测）
local lastPress = 0
local repressGap = REPRESS_MIN
local watchId, watchSince = 0, 0              -- 冻结看门狗
local lastErr = "-"
local lastAction = "init"
local nameCache = {}                          -- id → 法术名（明文缓存）
local hist, histN = {}, 0                     -- 最近 40 次施放环
local hudFS = nil

local function hrec(s)
  histN = histN + 1
  hist[histN % 40 + 1] = s                    -- 环形覆盖，索引 1..40
end

-- id → 名字（pcall 缓存；GetSpellInfo 老接口优先，C_Spell 表接口兜底）
local function nameOf(id)
  local c = nameCache[id]
  if c ~= nil then
    if c == false then return nil end
    return c
  end
  local nm = nil
  if type(GetSpellInfo) == "function" then
    local ok, n = pcall(GetSpellInfo, id)
    if ok and type(n) == "string" and n ~= "" then nm = n end
  end
  if nm == nil and type(C_Spell) == "table"
      and type(C_Spell.GetSpellInfo) == "function" then
    local ok, info = pcall(C_Spell.GetSpellInfo, id)
    if ok and type(info) == "table" then
      local okN, n = pcall(function() return info.name end)
      if okN and type(n) == "string" then nm = n end
    end
  end
  nameCache[id] = nm or false
  return nm
end

-- 直施：主路按名（最高阶），兜底按 ID；返回 ok, channel
local function tryCast(id)
  local nm = nameOf(id)
  if nm ~= nil and type(CastSpellByName) == "function" then
    local ok = pcall(CastSpellByName, nm)
    if ok then
      stats.byName = stats.byName + 1
      return true, "byName"
    end
  end
  if type(CastSpellByID) == "function" then
    local ok = pcall(CastSpellByID, id)
    if ok then
      stats.byID = stats.byID + 1
      return true, "byID"
    end
  end
  return false, "blocked"
end

local function tickInner()
  if not on then return end
  local now = GetTime()

  -- 玩家死亡即停（本轮不再施放，复活后自动恢复）
  local okD, dead = pcall(UnitIsDeadOrGhost, "player")
  if okD and dead == true then
    stats.deadStop = stats.deadStop + 1
    lastAction = "死亡停"
    return
  end

  local id = _G.PBRNextSpellID
  local okT, t = pcall(type, id)
  if not okT or t ~= "number" then
    stats.noPBR = stats.noPBR + 1
    lastAction = "无PBR导出"
    return
  end

  -- 冻结看门狗：同值非零持续 >3s → 停施（v9.9d 卡 8092 同款防护）
  if id ~= 0 then
    if id == watchId then
      if now - watchSince > FREEZE_S then
        if lastAction ~= "冻结停" then
          stats.freeze = stats.freeze + 1
          lastErr = "冻结:id=" .. id
          hrec("FROZEN:" .. id .. ":" .. now)
        end
        lastAction = "冻结停"
        return
      end
    else
      watchId, watchSince = id, now
    end
  else
    watchId, watchSince = 0, 0
    return                                    -- 0 = 待机/GCD，不动作
  end

  -- 节奏：决策变化立即按；同决策按随机间隔重按
  local due = (id ~= lastId) or (now - lastPress >= repressGap)
  if not due then return end

  stats.cast = stats.cast + 1
  local okC, ch = tryCast(id)
  lastPress = now
  lastId = id
  repressGap = REPRESS_MIN + math.random() * (REPRESS_MAX - REPRESS_MIN)
  if okC then
    stats.ok = stats.ok + 1
    lastAction = "OK:" .. id .. ":" .. ch
    hrec("OK:" .. id .. ":" .. ch .. ":" .. now)
  else
    stats.blocked = stats.blocked + 1
    lastAction = "拦:" .. id
    lastErr = ch
    hrec("BLOCK:" .. id .. ":" .. now)
  end
end

local function tickWrapped()
  local okT, errT = pcall(tickInner)
  if not okT then
    stats.err = stats.err + 1
    lastErr = tostring(errT):sub(1, 70)
  end
  -- HUD 刷新（也包 pcall，绝不外泄）
  pcall(function()
    if hudFS ~= nil then
      local s = string.format(
        "PBD %s id=%s %s|施%d OK%d 拦%d(N%d/I%d) 冻%d 错%d",
        on and "|cff00ff00ON|r" or "|cffff0000OFF|r",
        tostring(_G.PBRNextSpellID), lastAction,
        stats.cast, stats.ok, stats.blocked, stats.byName, stats.byID,
        stats.freeze, stats.err)
      if lastErr ~= "-" then
        s = s .. " |cffff0000E:" .. lastErr .. "|r"
      end
      hudFS:SetText(s)
    end
  end)
end

-- ═ 自诊断（/pbdirect 无参）═══════════════════════════════════════════
local function diag()
  print("=== PBDirect v0.1 自诊断 ===")
  print("  on=" .. tostring(on)
        .. "  PBRNextSpellID=" .. tostring(_G.PBRNextSpellID)
        .. "  type=" .. tostring(type(_G.PBRNextSpellID)))
  print("  CastSpellByName=" .. tostring(type(CastSpellByName))
        .. "  CastSpellByID=" .. tostring(type(CastSpellByID)))
  print("  lastAction=" .. lastAction .. "  lastErr=" .. lastErr)
  print(string.format(
    "  施放%d 成功%d 被拦%d | byName%d byID%d | 冻结%d noPBR%d err%d 死停%d",
    stats.cast, stats.ok, stats.blocked, stats.byName, stats.byID,
    stats.freeze, stats.noPBR, stats.err, stats.deadStop))
  local nm589 = nameOf(589)
  print("  nameOf(589)=" .. tostring(nm589))
end

SLASH_PBDIRECT1 = "/pbdirect"
SlashCmdList["PBDIRECT"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "on" then
    on = true
    lastId, lastPress, watchId, watchSince = 0, 0, 0, 0
    lastAction = "启动"
    print("|cff00ff00[PBDirect]|r 已开启（读 PBRNextSpellID 直施；/pbdirect off 停）")
  elseif msg == "off" then
    on = false
    lastAction = "手停"
    print("|cffff8800[PBDirect]|r 已停止")
  elseif msg == "reset" then
    stats = { cast = 0, ok = 0, blocked = 0, byName = 0, byID = 0,
              err = 0, freeze = 0, noPBR = 0, deadStop = 0 }
    hist, histN = {}, 0
    print("[PBDirect] 统计已清零")
  else
    diag()
  end
end

-- ═ 启动 ═══════════════════════════════════════════════════════════════
local boot = CreateFrame("Frame")
boot:RegisterEvent("PLAYER_LOGIN")
boot:SetScript("OnEvent", function()
  print("|cff00ff00[PBDirect v0.1]|r 已加载（默认关；/pbdirect on 开启直施 PoC）")
  local hu = CreateFrame("Frame", "PBDirectHUDF", UIParent)
  hu:SetFrameStrata("FULLSCREEN_DIALOG")
  hu:SetWidth(1); hu:SetHeight(1)
  hu:SetPoint("TOP", UIParent, "TOP", 0, -105)
  hudFS = hu:CreateFontString(nil, "OVERLAY", "GameFontNormal")
  hudFS:SetPoint("TOP", hu, "TOP", 0, 0)
  hudFS:SetTextColor(0.4, 0.9, 1, 1)
  hudFS:SetText("PBD OFF")
  hu:Show()
  if C_Timer and C_Timer.NewTicker then
    C_Timer.NewTicker(TICK, tickWrapped)
  else
    local uf = CreateFrame("Frame")
    local acc = 0
    uf:SetScript("OnUpdate", function(_, dt)
      acc = acc + dt
      if acc >= TICK then acc = 0 tickWrapped() end
    end)
  end
end)

-- ═ 落盘（/reload 或退出时由引擎写入 SavedVariables）═══════════════════
local sv = CreateFrame("Frame")
sv:RegisterEvent("PLAYER_LOGOUT")
sv:SetScript("OnEvent", function()
  PBDirectDB = {
    _t = time(), on = on, stats = stats, hist = hist,
    lastAction = lastAction, lastErr = lastErr,
    nameCacheN = (function() local n = 0 for _ in pairs(nameCache) do n = n + 1 end return n end)(),
  }
end)

print("|cff00ff00[PBDirect v0.1]|r 脚本已载入，等 PLAYER_LOGIN。")
