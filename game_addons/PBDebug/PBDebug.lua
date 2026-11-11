-- PBDebug — 用 debug.getinfo 抽取「源码级」API 清单
--
-- 为什么这是深度版的核心：
--   之前是用 pairs(_G) 拿"名字 + Lua 类型"，那是运行期自述，只有名字。
--   debug.getinfo 能拿到客户端自己保留的**调试元数据**：
--     source        = "@Interface/FrameXML/UIParent.lua"  ← 源文件路径（溯源）
--     linedefined   = 123                                  ← 定义行号
--     lastlinedefined = 180                                ← 结束行号
--     nparams       = 2                                    ← 参数个数（签名）
--     isvararg      = false                                ← 是否变参
--     what          = "Lua" | "C"                          ← 定义侧
--
--   由此得到三样一级产物：
--     ① 【二进制侧 API】what=="C" 的函数 → 客户端二进制注册的 API（权威分母）
--     ② 【Lua 侧清单】what=="Lua" 的函数 → 按源文件分组的定义
--     ③ 【源文件清单】所有出现过的 source → 客户端 UI 源码文件全表
--
--   并计算一个稳定 hash 用于复现性校验（同客户端重跑应得同一 hash）。

local out = {}          -- 明细行
local srcFiles = {}     -- 源文件 -> {count, minLine, maxLine}
local function E(s) out[#out + 1] = s end

-- 记录一个函数
local function probeFn(path, fn)
  local ok, info = pcall(debug.getinfo, fn, "Su")
  if not ok or type(info) ~= "table" then
    E("F|" .. path .. "|GETINFO_FAIL|||0|0|0||")
    return
  end
  local function g(k)
    local okK, v = pcall(function() return info[k] end)
    if not okK then return nil end
    return v
  end
  local what = g("what") or "?"
  local src = g("source") or "?"
  local ld = tonumber(g("linedefined")) or 0
  local lld = tonumber(g("lastlinedefined")) or 0
  local np = tonumber(g("nparams")) or 0
  local va = g("isvararg") and "1" or "0"

  E("F|" .. path .. "|" .. what .. "|" .. src .. "|" .. ld .. "|" .. lld
    .. "|" .. np .. "|" .. va .. "|")

  -- 统计源文件
  if src ~= "?" and src ~= "=[C]" then
    local s = srcFiles[src]
    if s == nil then
      srcFiles[src] = { n = 1, min = ld, max = lld }
    else
      s.n = s.n + 1
      if ld > 0 and (s.min == 0 or ld < s.min) then s.min = ld end
      if lld > s.max then s.max = lld end
    end
  end
end

-- 是否值得递归进去的表（排除 UIl 帧对象，它们会拖慢/触发保护）
local function isPlainTable(t)
  if type(t) ~= "table" then return false end
  -- 有 GetObjectType 的通常是 Frame（UI 对象），跳过
  local ok, ot = pcall(function() return t.GetObjectType end)
  if ok and ot ~= nil then return false end
  return true
end

-- 遍历
local function walk(path, tbl, depth, maxDepth, seen)
  if seen[tbl] then return 0 end
  seen[tbl] = true
  local n = 0
  local ks = {}
  pcall(function()
    for k in pairs(tbl) do
      if type(k) == "string" then ks[#ks + 1] = k end
    end
  end)
  table.sort(ks)
  for _, k in ipairs(ks) do
    local ok, v = pcall(function() return tbl[k] end)
    if ok then
      local t = type(v)
      if t == "function" then
        n = n + 1
        probeFn(path .. "." .. k, v)
      elseif t == "table" and depth < maxDepth and isPlainTable(v) then
        n = n + walk(path .. "." .. k, v, depth + 1, maxDepth, seen)
      end
    end
  end
  return n
end

local function run(maxDepth)
  out = {}
  srcFiles = {}
  local seen = {}
  E("_t|" .. time() .. "||||||")
  local total = walk("_G", _G, 0, maxDepth or 1, seen)
  E("_totalfn|" .. total .. "||||||")

  -- hash：把所有明细行的长度拼起来做一个简单校验和
  local h = 5381
  for _, s in ipairs(out) do
    for i = 1, #s do
      h = (h * 33 + s:byte(i)) % 4294967296
    end
  end
  E("_hash|" .. h .. "||||||")

  -- 分块
  local chunks, cur = {}, {}
  for _, s in ipairs(out) do
    cur[#cur + 1] = s
    if #cur >= 250 then chunks[#chunks + 1] = cur cur = {} end
  end
  if #cur > 0 then chunks[#chunks + 1] = cur end

  -- 源文件清单
  local fileList = {}
  for f, d in pairs(srcFiles) do
    fileList[#fileList + 1] = f .. "|" .. d.n .. "|" .. d.min .. "|" .. d.max
  end
  table.sort(fileList)

  PBDebugDB = {
    _t = time(),
    depth = maxDepth or 1,
    totalfn = total,
    hash = h,
    chunks = chunks,
    files = fileList,
  }
  print("|cff00ff00[PBDebug]|r 抽取完成：函数 " .. total
    .. " 个，源文件 " .. #fileList
    .. " 个，输出 " .. #chunks .. " 块，hash=" .. h)
end

local f = CreateFrame("Frame")
f:RegisterEvent("PLAYER_LOGIN")
f:SetScript("OnEvent", function()
  C_Timer.After(3, function()
    local ok, err = pcall(run, 1)
    if not ok then
      PBDebugDB = { _t = time(), error = tostring(err) }
      print("[PBDebug] 出错: " .. tostring(err):sub(1, 130))
    end
  end)
end)

SLASH_PBD1 = "/pbdebug"
SlashCmdList["PBDEBUG"] = function(msg)
  local d = tonumber(msg)
  local ok, err = pcall(run, d or 1)
  print(ok and "[PBDebug] 完成" or ("[PBDebug] 出错: " .. tostring(err)))
end
