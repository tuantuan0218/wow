-- PBProbe2 — 针对三个突破点做带参深度探测
--
-- 突破 1：C_Spell.SetSpellAutoCastEnabled / GetSpellAutoCast
--   若能让 DoT 进入自动施放，游戏会自己补 DoT —— 一条全新路线。
--
-- 突破 2：C_CooldownViewer.GetCooldownViewerCategorySet(cat)
--   返回 table，里面是"冷却管理器正在跟踪的法术"。
--   如果能读到每个法术的剩余时间，就等于用 API 替代截图读 DoT 状态。
--
-- 突破 3：C_Secrets.ShouldSpellCooldownBeSecret(sid) 等带参开关
--   精确查出"哪个法术的冷却是否机密"，从而确定哪些能读。

local out = {}
local function rec(s) out[#out + 1] = s end

local function P(label, fn)
  local ok, v = pcall(fn)
  if not ok then
    local e = tostring(v)
    local tag = "THROW"
    if e:find("secret") then tag = "SECRET"
    elseif e:find("[Pp]rotected") then tag = "PROTECTED"
    elseif e:find("Usage") then tag = "BADARG"
    end
    rec(label .. "|" .. tag .. "|" .. e:sub(1, 110))
    return nil
  end
  local t = type(v)
  if t == "table" then
    -- 表：统计大小 + 取前几个键值
    local n, ks = 0, {}
    pcall(function()
      for k, vv in pairs(v) do
        n = n + 1
        if #ks < 8 then
          ks[#ks + 1] = tostring(k) .. "=" .. tostring(vv):sub(1, 30)
        end
      end
    end)
    rec(label .. "|table(" .. n .. ")|" .. table.concat(ks, "; "):sub(1, 200))
    return v
  end
  local okS, s = pcall(tostring, v)
  rec(label .. "|" .. t .. "|" .. (okS and s or "SECRET"):sub(1, 100))
  return v
end

local SIDS = {
  { 589,   "痛" },
  { 2944,  "噬灵瘟疫" },
  { 15286, "吸血鬼拥抱" },
  { 8092,  "心灵震爆" },
  { 15407, "精神鞭笞" },
  { 1243,  "真言术韧" },
  { 17,    "真言术盾" },
}

-- ══ 突破 1：自动施放 ═════════════════════════════════════════════════
local function t1_autocast()
  rec("=== 突破1 autocast ===|--|")
  if type(C_Spell) ~= "table" then rec("C_Spell|MISSING|") return end

  -- 列出所有 autocast 相关成员
  local ms = {}
  for k, v in pairs(C_Spell) do
    if type(k) == "string" and k:lower():find("autocast") then
      ms[#ms + 1] = k .. ":" .. type(v)
    end
  end
  table.sort(ms)
  rec("C_Spell.autocast成员|" .. table.concat(ms, ",") .. "|")

  -- 读每个法术的自动施放状态
  for _, t in ipairs(SIDS) do
    local sid, nm = t[1], t[2]
    if type(C_Spell.GetSpellAutoCast) == "function" then
      P("AC[" .. nm .. "].Get", function()
        return C_Spell.GetSpellAutoCast(sid) end)
    end
  end
  -- 尝试开启第一个 DoT 的自动施放（只试痛，避免误操作）
  if type(C_Spell.SetSpellAutoCastEnabled) == "function" then
    P("AC[痛].SetEnabled(true)", function()
      return C_Spell.SetSpellAutoCastEnabled(589, true) end)
    P("AC[痛].Get_after", function()
      return C_Spell.GetSpellAutoCast(589) end)
  end
end

-- ══ 突破 2：冷却管理器内容 ══════════════════════════════════════════
local function t2_cdv()
  rec("=== 突破2 冷却管理器 ===|--|")
  if type(C_CooldownViewer) ~= "table" then
    rec("C_CooldownViewer|MISSING|") return
  end
  -- 逐类别展开
  for cat = 0, 6 do
    local v = P("CDV.cat(" .. cat .. ")", function()
      return C_CooldownViewer.GetCooldownViewerCategorySet(cat) end)
    -- 若返回表，试读其中的法术 ID
    if type(v) == "table" then
      local ids = {}
      pcall(function()
        for k, vv in pairs(v) do
          if type(vv) == "number" then
            ids[#ids + 1] = tostring(k) .. "=" .. vv
          elseif type(vv) == "table" then
            local sub = {}
            for k2, v2 in pairs(vv) do
              sub[#sub + 1] = tostring(k2) .. ":" .. tostring(v2):sub(1, 20)
              if #sub >= 5 then break end
            end
            ids[#ids + 1] = tostring(k) .. "={" .. table.concat(sub, ",") .. "}"
          end
          if #ids >= 10 then return end
        end
      end)
      rec("CDV.cat(" .. cat .. ").内容|" .. table.concat(ids, " ; "):sub(1, 300) .. "|")
    end
  end
  -- GetCooldownViewerCooldownInfo 需要两个参数，试几种组合
  for _, t in ipairs({ { 0, 1 }, { 1, 1 }, { 0, 0 } }) do
    P("CDV.Info(" .. t[1] .. "," .. t[2] .. ")", function()
      return C_CooldownViewer.GetCooldownViewerCooldownInfo(t[1], t[2]) end)
  end
  -- GetLayoutData 返回什么
  P("CDV.GetLayoutData()", function()
    return C_CooldownViewer.GetLayoutData() end)
end

-- ══ 突破 3：机密开关带参查询 ════════════════════════════════════════
local function t3_secrets()
  rec("=== 突破3 机密开关（带参）===|--|")
  if type(C_Secrets) ~= "table" then rec("C_Secrets|MISSING|") return end

  for _, t in ipairs(SIDS) do
    local sid, nm = t[1], t[2]
    if type(C_Secrets.ShouldSpellCooldownBeSecret) == "function" then
      P("SEC.ShouldSpellCooldownBeSecret(" .. nm .. ")", function()
        return C_Secrets.ShouldSpellCooldownBeSecret(sid) end)
    end
  end
  for _, u in ipairs({ "player", "target", "focus" }) do
    if type(C_Secrets.ShouldUnitHealthMaxBeSecret) == "function" then
      P("SEC.HealthMax(" .. u .. ")", function()
        return C_Secrets.ShouldUnitHealthMaxBeSecret(u) end)
    end
    if type(C_Secrets.ShouldUnitPowerBeSecret) == "function" then
      P("SEC.Power(" .. u .. ")", function()
        return C_Secrets.ShouldUnitPowerBeSecret(u) end)
    end
    if type(C_Secrets.ShouldUnitIdentityBeSecret) == "function" then
      P("SEC.Identity(" .. u .. ")", function()
        return C_Secrets.ShouldUnitIdentityBeSecret(u) end)
    end
  end
  -- 全局开关（无参）
  for _, k in ipairs({ "HasSecretRestrictions", "ShouldAurasBeSecret",
                       "ShouldCooldownsBeSecret",
                       "ShouldUnitStatsBeSecret" }) do
    if type(C_Secrets[k]) == "function" then
      P("SEC." .. k, C_Secrets[k])
    end
  end
end

-- ══ 突破 4：动作条自动施放 + 施法入口再确认 ═════════════════════════
local function t4_actionbar()
  rec("=== 突破4 动作条 autocast ===|--|")
  if type(C_ActionBar) == "table" then
    local ms = {}
    for k, v in pairs(C_ActionBar) do
      if type(k) == "string"
          and (k:lower():find("autocast") or k:lower():find("usable")
               or k:lower():find("range")) then
        ms[#ms + 1] = k .. ":" .. type(v)
      end
    end
    table.sort(ms)
    rec("C_ActionBar相关|" .. table.concat(ms, ",") .. "|")
    for i = 1, 12 do
      P("C_ActionBar.GetActionAutocast(" .. i .. ")", function()
        return C_ActionBar.GetActionAutocast(i) end)
    end
  end
  -- 动作条真实按钮名（用户用翻页宏，键 5-9 → MULTIACTIONBAR6BUTTON1-5）
  for _, nm in ipairs({ "MultiActionBar6Button1", "MULTIACTIONBAR6BUTTON1",
                        "MultiBar5Button1", "ActionButton1" }) do
    rec("BTN." .. nm .. "|" .. tostring(_G[nm] ~= nil) .. "|")
  end
  local cnt = 0
  for k, v in pairs(_G) do
    if type(k) == "string" and k:find("Button%d+$") and type(v) == "table" then
      cnt = cnt + 1
    end
  end
  rec("含Button的全局表|" .. cnt .. "|")
end

local function run()
  out = {}
  rec("_t|" .. time() .. "|")
  pcall(t1_autocast)
  pcall(t2_cdv)
  pcall(t3_secrets)
  pcall(t4_actionbar)
  rec("_done|" .. #out .. "|")

  local chunks, cur = {}, {}
  for _, s in ipairs(out) do
    cur[#cur + 1] = s
    if #cur >= 200 then chunks[#chunks + 1] = cur cur = {} end
  end
  if #cur > 0 then chunks[#chunks + 1] = cur end
  PBProbe2DB = { _t = time(), total = #out, chunks = chunks }
  print("|cff00ff00[PBProbe2]|r 完成 " .. #out .. " 条")
end

local f = CreateFrame("Frame")
f:RegisterEvent("PLAYER_LOGIN")
f:SetScript("OnEvent", function()
  C_Timer.After(6, function()
    local ok, err = pcall(run)
    if not ok then
      PBProbe2DB = { _t = time(), error = tostring(err) }
      print("[PBProbe2] 出错: " .. tostring(err):sub(1, 120))
    end
  end)
end)

SLASH_PBP2_1 = "/pbprobe2"
SlashCmdList["PBPROBE2"] = function() pcall(run) end
