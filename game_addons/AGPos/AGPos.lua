-- AGPos v0.2 — 位置插件（用户裁决 2026-12-29：先解决「我在哪」）
-- 行1：UnitPosition 世界坐标 + GetPlayerFacing 朝向 + 幽灵态
-- 行2：C_Map.GetBestMapForUnit + C_Map.GetPlayerMapPosition 百分比坐标
-- 两行固定刷 SMF（Clear 后 AddMessage），识图/Read 直读。
local TICK = 2.0

local smf = CreateFrame("ScrollingMessageFrame", "AGPosSMF", UIParent)
smf:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, -80)
smf:SetWidth(1100)
smf:SetHeight(60)
pcall(smf.SetInsertMode, smf, "TOP")
pcall(smf.SetJustifyH, smf, "LEFT")
pcall(smf.SetMaxLines, smf, 2)
pcall(smf.SetFading, smf, false)
pcall(smf.SetFontObject, smf, "GameFontNormalLarge")
pcall(smf.SetTextColor, smf, 0.3, 1, 0.5)
smf:Show()

local function probe()
  local okU, ux, uy, uz = pcall(UnitPosition, "player")
  local world = "UERR"
  if okU and type(ux) == "number" then
    world = string.format("%.1f,%.1f,%.0f", ux, uy or 0, uz or 0)
  end
  local okF, fx = pcall(GetPlayerFacing)
  local facing = (okF and type(fx) == "number") and string.format("%.2f", fx) or "?"
  local okG, g = pcall(UnitIsGhost, "player")
  local ghost = okG and (g and "GHOST" or "alive") or "?"
  local okD, dead = pcall(UnitIsDead, "player")
  local deadS = okD and (dead and "D" or "-") or "?"

  local mapID, pct = "?", "-"
  local CMap = _G.C_Map
  if type(CMap) == "table" and type(CMap.GetBestMapForUnit) == "function" then
    local okM, mid = pcall(CMap.GetBestMapForUnit, "player")
    if okM and mid then
      mapID = tostring(mid)
      if type(CMap.GetPlayerMapPosition) == "function" then
        local okP, pos = pcall(CMap.GetPlayerMapPosition, mid, "player")
        if okP and type(pos) == "table" then
          local px, py
          if type(pos.GetXY) == "function" then
            local okXY, x2, y2 = pcall(pos.GetXY, pos)
            if okXY then px, py = x2, y2 end
          else
            px, py = pos.x, pos.y
          end
          if type(px) == "number" and type(py) == "number" then
            pct = string.format("%.1f,%.1f", px * 100, py * 100)
          end
        elseif okP then
          pct = tostring(pos):sub(1, 16)
        end
      end
    else
      mapID = "ERR"
    end
  end

  local s1 = "POS " .. world .. " f" .. facing .. " " .. ghost .. " " .. deadS .. " m" .. mapID .. " c" .. pct
  local okZ, z = pcall(GetSubZoneText)
  local s2 = "AGPOS v0.2 zone=" .. tostring(okZ and z or "?")
  _G.AGPosLine1 = s1
  _G.AGPosLine2 = s2
  pcall(smf.Clear, smf)
  pcall(smf.AddMessage, smf, s1, 0.3, 1, 0.5)
  pcall(smf.AddMessage, smf, s2, 0.5, 0.8, 1)
end

probe()
if C_Timer and C_Timer.NewTicker then
  C_Timer.NewTicker(TICK, function() pcall(probe) end)
end

SLASH_AGPOS1 = "/agpos"
SlashCmdList["AGPOS"] = function() pcall(probe) end
