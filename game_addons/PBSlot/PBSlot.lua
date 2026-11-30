-- PBSlot — 动作条槽位状态探针（外部核验宏是否已放置到按键绑定槽位）
-- 用法：/pbslot now → 立即采样
-- 登录后自动采样一次。
-- SavedVariables 落盘后外部读取 PBSlot.lua 核验。

local SLOTS = { 78 }   -- MULTIACTIONBAR6BUTTON6 → 槽位编号 78（12*6+6）

local DB = {}

local function safe(fn)
  local ok, v = pcall(fn)
  if not ok then return nil end
  local ok2, tval = pcall(type, v)
  if ok2 and tval == "string" then
    local okS, s = pcall(tostring, v)
    if okS then return s end
  elseif ok2 and tval == "number" then
    local okF, f = pcall(math.floor, v)
    if okF then return f end
  elseif ok2 and tval == "boolean" then
    return v and "1" or "0"
  end
  return nil
end

local function sample()
  DB.slots = {}
  DB._t = time()
  for _, slot in ipairs(SLOTS) do
    local row = {}
    if type(GetActionInfo) == "function" then
      local ok, at, aid = pcall(GetActionInfo, slot)
      if ok then
        row.actionType = safe(function() return at end)
        row.arg1 = safe(function() return aid end)
        if at == "macro" and type(aid) == "number" and type(GetMacroInfo) == "function" then
          local okM, mn, mi = pcall(GetMacroInfo, aid)
          if okM then
            row.macroName = safe(function() return mn end)
            row.macroIcon = safe(function() return mi end)
          end
        end
      else
        row.raw = safe(function() return tostring(at) end)
      end
    end
    -- PBRNEXT 宏是否还在全局宏池里
    if type(GetMacroIndexByName) == "function" then
      local okI, idx = pcall(GetMacroIndexByName, "PBRNEXT")
      row.pbrnext_index = okI and idx or nil
    end
    -- 该槽位的按键绑定
    if type(GetBindingKey) == "function" then
      local okB, bk = pcall(GetBindingKey, "MULTIACTIONBAR6BUTTON6")
      row.binding = okB and bk or nil
    end
    DB.slots[#DB.slots + 1] = row
  end
  -- 写进 SavedVariables 声明的全局变量
  PBSlotDB = DB
end

local f = CreateFrame("Frame")
f:RegisterEvent("PLAYER_LOGIN")
f:SetScript("OnEvent", function()
  C_Timer.After(2, function() pcall(sample) end)
end)

SLASH_PBSLOT1 = "/pbslot"
SlashCmdList["PBSLOT"] = function(msg)
  msg = (msg or ""):lower()
  if msg == "now" then
    pcall(sample)
    print("[PBSlot] 已采样")
  else
    print("[PBSlot] 用法: /pbslot now | 槽位 " .. table.concat(SLOTS, ","))
  end
end