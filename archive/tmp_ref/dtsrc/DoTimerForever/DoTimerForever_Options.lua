-- =========================================================================
-- DoTimer Forever - Options Menu
-- =========================================================================

local _, ns = ...
local L = ns.L

-- Static texts registered here are re-applied when the language changes (/dt lang)
local localizedTexts = {}
local function Localize(region, key)
    localizedTexts[#localizedTexts + 1] = { region, key }
    region:SetText(L[key])
end

-- Dynamic texts register a function instead of { region, key }
local function LocalizeFunc(fn)
    localizedTexts[#localizedTexts + 1] = fn
end

-- Changes the locale key of a registered text (class-specific labels)
local function Relabel(region, key)
    for _, entry in ipairs(localizedTexts) do
        if type(entry) == "table" and entry[1] == region then entry[2] = key end
    end
    region:SetText(L[key])
end

function ns.RefreshLocalizedTexts()
    for _, entry in ipairs(localizedTexts) do
        if type(entry) == "function" then
            entry()
        else
            entry[1]:SetText(L[entry[2]])
        end
    end
end

local OptionsFrame = CreateFrame("Frame", "DoTimerForeverOptions", UIParent, "BackdropTemplate")
OptionsFrame:SetSize(470, 480)
OptionsFrame:SetPoint("CENTER")
OptionsFrame:SetMovable(true)
OptionsFrame:EnableMouse(true)
OptionsFrame:RegisterForDrag("LeftButton")
OptionsFrame:SetScript("OnDragStart", OptionsFrame.StartMoving)
OptionsFrame:SetScript("OnDragStop", OptionsFrame.StopMovingOrSizing)
OptionsFrame:Hide()

-- Register in UISpecialFrames so the Escape key closes the window
table.insert(UISpecialFrames, "DoTimerForeverOptions")

OptionsFrame:SetBackdrop({
    bgFile = "Interface\\DialogFrame\\UI-DialogBox-Background",
    edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
    tile = true, tileSize = 32, edgeSize = 24,
    insets = { left = 8, right = 8, top = 8, bottom = 8 }
})

-- Dark veil over the dialog background (inside the border, under all content):
-- darker and less see-through. Raise/lower the alpha to adjust.
local BACKGROUND_SHADE = 0.45
local bgShade = OptionsFrame:CreateTexture(nil, "BACKGROUND", nil, 7)
bgShade:SetPoint("TOPLEFT", OptionsFrame, "TOPLEFT", 8, -8)
bgShade:SetPoint("BOTTOMRIGHT", OptionsFrame, "BOTTOMRIGHT", -8, 8)
bgShade:SetColorTexture(0, 0, 0, BACKGROUND_SHADE)

-- Addon icon shown left of the title (anchored once the title exists)
local banner = OptionsFrame:CreateTexture(nil, "ARTWORK")
banner:SetSize(32, 32)
banner:SetTexture("Interface\\AddOns\\DoTimerForever\\media\\dt-logo.tga")

-- Header with dynamic version extraction
local addonVersion = (C_AddOns and C_AddOns.GetAddOnMetadata and C_AddOns.GetAddOnMetadata("DoTimerForever", "Version"))
    or (GetAddOnMetadata and GetAddOnMetadata("DoTimerForever", "Version"))
    or "0.9.4"

local titleFallback = OptionsFrame:CreateFontString(nil, "OVERLAY", "GameFontHighlightLarge")
titleFallback:SetPoint("TOP", OptionsFrame, "TOP", 0, -16)
titleFallback:SetText(string.format("|cff9482c9DoTimer|r |cff00aaffForever|r |cff888888v%s|r", addonVersion))
banner:SetPoint("RIGHT", titleFallback, "LEFT", -6, 0)

-- -------------------------------------------------------------------------
-- Tabs: one window, two pages. Page content keeps its historical coordinates:
-- the pages start 30 px lower than the window to make room for the tab row.
-- -------------------------------------------------------------------------
local PageGeneral = CreateFrame("Frame", nil, OptionsFrame)
PageGeneral:SetPoint("TOPLEFT", OptionsFrame, "TOPLEFT", 0, -30)
PageGeneral:SetPoint("BOTTOMRIGHT", OptionsFrame, "BOTTOMRIGHT", 0, 0)

local PageLayout = CreateFrame("Frame", nil, OptionsFrame)
PageLayout:SetPoint("TOPLEFT", OptionsFrame, "TOPLEFT", 0, -30)
PageLayout:SetPoint("BOTTOMRIGHT", OptionsFrame, "BOTTOMRIGHT", 0, 0)
PageLayout:Hide()

-- 0.9.0: settings of each display style get their own tab
local PageBars = CreateFrame("Frame", nil, OptionsFrame)
PageBars:SetPoint("TOPLEFT", OptionsFrame, "TOPLEFT", 0, -30)
PageBars:SetPoint("BOTTOMRIGHT", OptionsFrame, "BOTTOMRIGHT", 0, 0)
PageBars:Hide()

local PageIcons = CreateFrame("Frame", nil, OptionsFrame)
PageIcons:SetPoint("TOPLEFT", OptionsFrame, "TOPLEFT", 0, -30)
PageIcons:SetPoint("BOTTOMRIGHT", OptionsFrame, "BOTTOMRIGHT", 0, 0)
PageIcons:Hide()

local PageProfiles = CreateFrame("Frame", nil, OptionsFrame)
PageProfiles:SetPoint("TOPLEFT", OptionsFrame, "TOPLEFT", 0, -30)
PageProfiles:SetPoint("BOTTOMRIGHT", OptionsFrame, "BOTTOMRIGHT", 0, 0)
PageProfiles:Hide()

local tabs = {}
local function SelectTab(index)
    for i, tab in ipairs(tabs) do
        local selected = (i == index)
        tab.page:SetShown(selected)
        tab.bg:SetColorTexture(selected and 0.35 or 0.12, selected and 0.30 or 0.12, selected and 0.50 or 0.14, 0.95)
        local dim = tab.inactive and 0.45 or 0.7   -- tab of the display style not in use
        tab.label:SetTextColor(selected and 1 or dim, selected and 0.82 or dim, selected and 0 or dim)
        tab.underline:SetShown(selected)
    end
end

local function CreateTab(index, key, page)
    local tab = CreateFrame("Button", nil, OptionsFrame)
    tab:SetHeight(22)
    tab.bg = tab:CreateTexture(nil, "BACKGROUND")
    tab.bg:SetAllPoints(tab)
    tab.underline = tab:CreateTexture(nil, "ARTWORK")
    tab.underline:SetPoint("BOTTOMLEFT", tab, "BOTTOMLEFT", 0, 0)
    tab.underline:SetPoint("BOTTOMRIGHT", tab, "BOTTOMRIGHT", 0, 0)
    tab.underline:SetHeight(2)
    tab.underline:SetColorTexture(0.58, 0.51, 0.79, 1)   -- DoTimer purple
    tab.label = tab:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    tab.label:SetPoint("CENTER", tab, "CENTER", 0, 1)
    tab.page = page
    tab:SetScript("OnClick", function() SelectTab(index) end)
    tabs[index] = tab
    LocalizeFunc(function()
        tab.label:SetText(L[key])
        tab:SetWidth(math.max(68, (tab.label:GetStringWidth() or 0) + 18))
    end)
    tab.label:SetText(L[key])
    tab:SetWidth(math.max(68, (tab.label:GetStringWidth() or 0) + 18))
    return tab
end

local tabGeneral = CreateTab(1, "TAB_GENERAL", PageGeneral)
local tabLayout = CreateTab(2, "TAB_LAYOUT", PageLayout)
local tabBars = CreateTab(3, "TAB_BARS", PageBars)
local tabIcons = CreateTab(4, "TAB_ICONS", PageIcons)
local tabProfiles = CreateTab(5, "TAB_PROFILES", PageProfiles)
tabGeneral:SetPoint("TOPLEFT", OptionsFrame, "TOPLEFT", 20, -50)
tabLayout:SetPoint("LEFT", tabGeneral, "RIGHT", 4, 0)
tabBars:SetPoint("LEFT", tabLayout, "RIGHT", 4, 0)
tabIcons:SetPoint("LEFT", tabBars, "RIGHT", 4, 0)
tabProfiles:SetPoint("LEFT", tabIcons, "RIGHT", 4, 0)
local currentTab = 1
local baseSelectTab = SelectTab
SelectTab = function(index) currentTab = index; baseSelectTab(index) end
SelectTab(1)

-- Reminder at the top of the Bars / Icons tab when that style is not in use
local function CreateModeNote(page, key)
    local note = page:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
    note:SetPoint("TOPLEFT", page, "TOPLEFT", 26, -50)
    note:SetPoint("RIGHT", page, "RIGHT", -26, 0)
    note:SetJustifyH("LEFT")
    note:SetTextColor(1, 0.55, 0.25)
    Localize(note, key)
    note:Hide()
    return note
end
local noteBars = CreateModeNote(PageBars, "MODE_INACTIVE_BARS")
local noteIcons = CreateModeNote(PageIcons, "MODE_INACTIVE_ICONS")

-- Colors and other defaults come from DoTimerForever_Defaults.lua
local DEFAULT_COLORS = ns.DEFAULTS

-- Tenths of a second controls (Layout tab, 0.9.2): built after CreateNameDropdown
local RefreshTenths

-- -------------------------------------------------------------------------
-- UI Component Factories
-- -------------------------------------------------------------------------

local function TriggerRefresh()
    if DoTimerForever_RefreshUI then
        DoTimerForever_RefreshUI()
    end
end

-- Builds a tooltip from a format string and the client's localized spell names.
-- Evaluated on hover, so ns.*_IDS (set by DoTimerForever.lua) are available.
local function SpellListTooltip(fmtKey, idsKey)
    return function()
        local key = fmtKey
        if type(key) == "function" then key = key() end
        local names = {}
        local ids = ns[idsKey]
        if ids and ns.GetBaseSpellName then
            for id in pairs(ids) do
                local name = ns.GetBaseSpellName(id)
                if name then names[#names + 1] = name end
            end
        end
        table.sort(names)
        return string.format(L[key], table.concat(names, ", "))
    end
end

local function CreateCheckButton(parent, label, x, y, onClick, tooltipText)
    local cb = CreateFrame("CheckButton", nil, parent, "UICheckButtonTemplate")
    cb:SetSize(24, 24)
    cb:SetPoint("TOPLEFT", parent, "TOPLEFT", x, y)
    cb.text = cb:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    cb.text:SetPoint("LEFT", cb, "RIGHT", 4, 1)
    cb.text:SetJustifyH("LEFT")   -- two-line labels stay aligned on the box
    Localize(cb.text, label)   -- label / tooltipText are locale keys
    cb.labelKey = label        -- may be changed by Relabel (class-specific options)
    cb:SetScript("OnClick", function(self)
        onClick(self:GetChecked())
    end)

    if tooltipText then
        cb:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
            GameTooltip:SetText(L[self.labelKey], 1, 1, 1)
            local text = tooltipText
            if type(text) == "function" then text = text() else text = L[text] end
            GameTooltip:AddLine(text, nil, nil, nil, true)
            GameTooltip:Show()
        end)
        cb:SetScript("OnLeave", function()
            GameTooltip:Hide()
        end)
    end

    return cb
end

local function CreateSlider(parent, label, minVal, maxVal, step, x, y, onValueChanged, tooltipText)
    local slider = CreateFrame("Slider", nil, parent, "OptionsSliderTemplate")
    slider:SetPoint("TOPLEFT", parent, "TOPLEFT", x, y)
    slider:SetMinMaxValues(minVal, maxVal)
    slider:SetValueStep(step)
    slider:SetObeyStepOnDrag(true)
    slider:SetWidth(150)

    Localize(slider.Text, label)
    slider.Low:SetText(tostring(minVal))
    slider.High:SetText(tostring(maxVal))

    slider:SetScript("OnValueChanged", function(self, value)
        onValueChanged(value)
    end)

    if tooltipText then
        slider:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
            GameTooltip:SetText(L[label], 1, 1, 1)
            GameTooltip:AddLine(L[tooltipText], nil, nil, nil, true)
            GameTooltip:Show()
        end)
        slider:SetScript("OnLeave", function()
            GameTooltip:Hide()
        end)
    end

    return slider
end

local function CreateColorSwatch(parent, x, y, getRGB, setRGB, tooltipText)
    local swatch = CreateFrame("Button", nil, parent)
    swatch:SetSize(18, 18)
    swatch:SetPoint("TOPLEFT", parent, "TOPLEFT", x, y)

    local border = swatch:CreateTexture(nil, "BACKGROUND")
    border:SetSize(22, 22)
    border:SetPoint("CENTER")
    border:SetColorTexture(0.2, 0.2, 0.2, 1)

    local tex = swatch:CreateTexture(nil, "ARTWORK")
    tex:SetAllPoints(swatch)
    tex:SetColorTexture(1, 1, 1, 1)
    swatch.tex = tex

    local function UpdateSwatch(r, g, b)
        tex:SetColorTexture(r, g, b, 1)
    end

    swatch:SetScript("OnClick", function()
        local r, g, b = getRGB()
        local prevR, prevG, prevB = r, g, b

        local function OnColor(restore)
            local newR, newG, newB
            if restore then
                newR, newG, newB = prevR, prevG, prevB
            elseif ColorPickerFrame.GetColorRGB then
                newR, newG, newB = ColorPickerFrame:GetColorRGB()
            end
            if newR and newG and newB then
                UpdateSwatch(newR, newG, newB)
                setRGB(newR, newG, newB)
                TriggerRefresh()
            end
        end

        local info = {
            swatchFunc = function() OnColor(false) end,
            cancelFunc = function() OnColor(true) end,
            r = r, g = g, b = b,
            hasOpacity = false,
        }

        if ColorPickerFrame.SetupColorPickerAndShow then
            ColorPickerFrame:SetupColorPickerAndShow(info)
        else
            ColorPickerFrame.func = info.swatchFunc
            ColorPickerFrame.cancelFunc = info.cancelFunc
            ColorPickerFrame:SetColorRGB(r, g, b)
            ColorPickerFrame:Show()
        end
    end)

    if tooltipText then
        swatch:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
            GameTooltip:SetText(L.COLOR_PICKER, 1, 1, 1)
            GameTooltip:AddLine(L[tooltipText], nil, nil, nil, true)
            GameTooltip:Show()
        end)
        swatch:SetScript("OnLeave", function()
            GameTooltip:Hide()
        end)
    end

    swatch.UpdateSwatch = UpdateSwatch
    return swatch
end

-- -------------------------------------------------------------------------
-- Left Column: Toggles & Contextual Swatches
-- -------------------------------------------------------------------------

local cbLock = CreateCheckButton(
    PageGeneral, "OPT_LOCK", 24, -82,
    function(checked)
        DoTimerForeverDB.locked = checked
        if DoTimerForeverAnchor then
            if checked then
                DoTimerForeverAnchor.bg:Hide()
                DoTimerForeverAnchor.title:Hide()
                DoTimerForeverAnchor:EnableMouse(false)
            else
                DoTimerForeverAnchor.bg:Show()
                DoTimerForeverAnchor.title:Show()
                DoTimerForeverAnchor:EnableMouse(true)
            end
        end
        TriggerRefresh()
    end,
    "OPT_LOCK_TIP"
)

-- Target Names + Swatch
local cbNames = CreateCheckButton(
    PageGeneral, "OPT_NAMES", 24, -112,
    function(checked)
        DoTimerForeverDB.showNames = checked
        TriggerRefresh()
    end,
    "OPT_NAMES_TIP"
)
local swNames = CreateColorSwatch(
    PageGeneral, 190, -115, 
    function()
        local c = DoTimerForeverDB.nameColor or DEFAULT_COLORS.nameColor
        return c.r, c.g, c.b
    end,
    function(r, g, b)
        DoTimerForeverDB.nameColor = { r = r, g = g, b = b }
    end,
    "COLOR_NAME_TIP"
)

-- Health Bar + Swatch
local cbDamage, swDamage
local cbHealth = CreateCheckButton(
    PageGeneral, "OPT_HEALTH", 24, -142,
    function(checked)
        DoTimerForeverDB.showHealth = checked
        if checked then
            cbDamage:Enable()
            cbDamage.text:SetTextColor(1, 1, 1)
            swDamage:EnableMouse(true)
            swDamage:SetAlpha(1.0)
        else
            cbDamage:Disable()
            cbDamage.text:SetTextColor(0.5, 0.5, 0.5)
            swDamage:EnableMouse(false)
            swDamage:SetAlpha(0.35)
        end
        TriggerRefresh()
    end,
    "OPT_HEALTH_TIP"
)
local swHealth = CreateColorSwatch(
    PageGeneral, 190, -145, 
    function()
        local c = DoTimerForeverDB.healthColor or DEFAULT_COLORS.healthColor
        return c.r, c.g, c.b
    end,
    function(r, g, b)
        DoTimerForeverDB.healthColor = { r = r, g = g, b = b }
    end,
    "COLOR_HEALTH_TIP"
)

-- Damage Bar (Indented sub-option) + Swatch
cbDamage = CreateCheckButton(
    PageGeneral, "OPT_DAMAGE", 44, -170,
    function(checked)
        DoTimerForeverDB.showDamageBar = checked
        TriggerRefresh()
    end,
    "OPT_DAMAGE_TIP"
)
swDamage = CreateColorSwatch(
    PageGeneral, 190, -173, 
    function()
        local c = DoTimerForeverDB.damageColor or DEFAULT_COLORS.damageColor
        return c.r, c.g, c.b
    end,
    function(r, g, b)
        DoTimerForeverDB.damageColor = { r = r, g = g, b = b }
    end,
    "COLOR_DAMAGE_TIP"
)

-- Timer Text Toggle + Swatch
local swTimerText
local cbTimerText = CreateCheckButton(
    PageGeneral, "OPT_TIMER", 24, -200,
    function(checked)
        DoTimerForeverDB.showTimerText = checked
        if checked then
            swTimerText:EnableMouse(true)
            swTimerText:SetAlpha(1.0)
        else
            swTimerText:EnableMouse(false)
            swTimerText:SetAlpha(0.35)
        end
        RefreshTenths()
        TriggerRefresh()
    end,
    "OPT_TIMER_TIP"
)
swTimerText = CreateColorSwatch(
    PageGeneral, 190, -203,
    function()
        local c = DoTimerForeverDB.timerTextColor or DEFAULT_COLORS.timerTextColor
        return c.r, c.g, c.b
    end,
    function(r, g, b)
        DoTimerForeverDB.timerTextColor = { r = r, g = g, b = b }
    end,
    "COLOR_TIMER_TIP"
)

-- Spell Ticks + Swatch
local swTicks
local cbTicks = CreateCheckButton(
    PageBars, "OPT_TICKS", 24, -140,
    function(checked)
        DoTimerForeverDB.showTicks = checked
        if checked then
            swTicks:EnableMouse(true)
            swTicks:SetAlpha(1.0)
        else
            swTicks:EnableMouse(false)
            swTicks:SetAlpha(0.35)
        end
        TriggerRefresh()
    end,
    "OPT_TICKS_TIP"
)
swTicks = CreateColorSwatch(
    PageBars, 190, -143,
    function()
        local c = DoTimerForeverDB.tickColor or DEFAULT_COLORS.tickColor
        return c.r, c.g, c.b
    end,
    function(r, g, b)
        DoTimerForeverDB.tickColor = { r = r, g = g, b = b }
    end,
    "COLOR_TICKS_TIP"
)

-- Spell Icons
local cbSpellIcons = CreateCheckButton(
    PageBars, "OPT_ICONS", 24, -170,
    function(checked)
        DoTimerForeverDB.showIcons = checked
        TriggerRefresh()
    end,
    "OPT_ICONS_TIP"
)

-- Class-specific labels (set by the edition of the player's class, see
-- ns.ApplyClassToOptions below). Defaults = Warlock wording.
local classLabels = {
    channels = "OPT_DRAINS",  channelsTip = "OPT_DRAINS_TIP",
    utility  = "OPT_CURSES",  utilityTip  = "OPT_CURSES_TIP",
    markers  = "OPT_MARKERS", markersTip  = "OPT_MARKERS_TIP",
}

-- Track Drains (channeled spells of the class)
local cbDrains = CreateCheckButton(
    PageGeneral, "OPT_DRAINS", 24, -230,
    function(checked)
        DoTimerForeverDB[ns.ClassOptionKey("trackDrains")] = checked
        TriggerRefresh()
    end,
    SpellListTooltip(function() return classLabels.channelsTip end, "DRAIN_SPELL_IDS")
)

-- Track Curses (utility debuffs of the class)
local cbCurses = CreateCheckButton(
    PageGeneral, "OPT_CURSES", 24, -260,
    function(checked)
        DoTimerForeverDB[ns.ClassOptionKey("trackCurses")] = checked
        TriggerRefresh()
    end,
    SpellListTooltip(function() return classLabels.utilityTip end, "CURSE_BASE_IDS")
)

-- Pet & Focus markers (focus only for classes without a pet)
local cbMarkers = CreateCheckButton(
    PageGeneral, "OPT_MARKERS", 24, -290,
    function(checked)
        DoTimerForeverDB.showUnitMarkers = checked
        TriggerRefresh()
    end,
    function() return L[classLabels.markersTip] end
)

-- Raid target icons (skull, cross...) next to the enemy's name (0.9.2)
local cbRaidMarks = CreateCheckButton(
    PageGeneral, "OPT_RAID_MARKS", 24, -320,
    function(checked)
        DoTimerForeverDB.showRaidMarks = checked
        TriggerRefresh()
    end,
    "OPT_RAID_MARKS_TIP"
)

-- Shown instead of the class options when no edition matches the player's class
local dormantNote = PageGeneral:CreateFontString(nil, "OVERLAY", "GameFontDisableSmall")
dormantNote:SetPoint("TOPLEFT", PageGeneral, "TOPLEFT", 28, -236)
dormantNote:SetWidth(200)
dormantNote:SetJustifyH("LEFT")
Localize(dormantNote, "OPT_DORMANT")
dormantNote:Hide()

-- Called by the engine at PLAYER_LOGIN with the player's class definition (nil = dormant)
function ns.ApplyClassToOptions(def)
    if not def then
        cbDrains:Hide(); cbCurses:Hide(); cbMarkers:Hide(); cbRaidMarks:Hide()
        if ns.disabledEdition then
            LocalizeFunc(function()
                dormantNote:SetText(string.format(L.OPT_DORMANT_DISABLED, ns.disabledEdition))
            end)
            dormantNote:SetText(string.format(L.OPT_DORMANT_DISABLED, ns.disabledEdition))
            dormantNote:SetWidth(380)
        end
        dormantNote:Show()
        return
    end
    local labels = def.labels or {}
    classLabels.channels    = labels.channels or "OPT_DRAINS"
    classLabels.channelsTip = labels.channelsTip or "OPT_DRAINS_TIP"
    classLabels.utility     = labels.utility or "OPT_CURSES"
    classLabels.utilityTip  = labels.utilityTip or "OPT_CURSES_TIP"
    classLabels.markers     = def.hasPet and "OPT_MARKERS" or "OPT_MARKERS_FOCUS"
    classLabels.markersTip  = def.hasPet and "OPT_MARKERS_TIP" or "OPT_MARKERS_FOCUS_TIP"
    Relabel(cbDrains.text, classLabels.channels);  cbDrains.labelKey = classLabels.channels
    Relabel(cbCurses.text, classLabels.utility);   cbCurses.labelKey = classLabels.utility
    Relabel(cbMarkers.text, classLabels.markers);  cbMarkers.labelKey = classLabels.markers
    cbDrains:Show(); cbCurses:Show(); cbMarkers:Show(); cbRaidMarks:Show()
    dormantNote:Hide()
end

-- -------------------------------------------------------------------------
-- Right Column: Layout Dimensions & DoT Bar Appearance
-- -------------------------------------------------------------------------

local slLength = CreateSlider(
    PageLayout, "OPT_BAR_LENGTH", 60, 500, 1, 24, -82,
    function(val)
        DoTimerForeverDB.barLength = val
        TriggerRefresh()
    end,
    "OPT_BAR_LENGTH_TIP"
)

local slScale = CreateSlider(
    PageLayout, "OPT_SCALE", 0.5, 2, 0.05, 24, -137,
    function(val)
        DoTimerForeverDB.scale = val
        if DoTimerForeverAnchor then
            DoTimerForeverAnchor:SetScale(val)
        end
        TriggerRefresh()
    end,
    "OPT_SCALE_TIP"
)

-- -------------------------------------------------------------------------
-- Appearance & Layout page (0.7.0): exact values, bar height, texture, stacking
-- -------------------------------------------------------------------------

-- Number box next to a slider: type an exact value, Enter applies it
local function AttachExactBox(slider, minVal, maxVal, decimals)
    local box = CreateFrame("EditBox", nil, slider:GetParent(), "InputBoxTemplate")
    box:SetSize(46, 20)
    box:SetPoint("LEFT", slider, "RIGHT", 16, 0)
    box:SetAutoFocus(false)
    box:SetMaxLetters(5)
    box:SetJustifyH("CENTER")
    local fmt = decimals > 0 and ("%." .. decimals .. "f") or "%d"
    local function Show(v) box:SetText(string.format(fmt, v)) end
    box:SetScript("OnEnterPressed", function(self)
        local v = tonumber((string.gsub(self:GetText() or "", ",", ".")))
        if v then
            if v < minVal then v = minVal elseif v > maxVal then v = maxVal end
            local m = 10 ^ decimals
            v = math.floor(v * m + 0.5) / m
            slider:SetValue(v)
        end
        Show(slider:GetValue())
        self:ClearFocus()
    end)
    box:SetScript("OnEscapePressed", function(self) Show(slider:GetValue()); self:ClearFocus() end)
    box:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:ClearLines()
        GameTooltip:AddLine(L.OPT_EXACT_TIP, 1, 1, 1, true)
        GameTooltip:Show()
    end)
    box:SetScript("OnLeave", function() GameTooltip:Hide() end)
    slider:HookScript("OnValueChanged", function(_, v) if not box:HasFocus() then Show(v) end end)
    box.Show = Show
    return box
end

local slHeight = CreateSlider(
    PageBars, "OPT_BAR_HEIGHT", 6, 40, 1, 24, -82,
    function(val)
        DoTimerForeverDB.barHeight = val
        TriggerRefresh()
    end,
    "OPT_BAR_HEIGHT_TIP"
)

local boxLength = AttachExactBox(slLength, 60, 500, 0)
local boxHeight = AttachExactBox(slHeight, 6, 40, 0)
local boxScale  = AttachExactBox(slScale, 0.5, 2, 2)

-- Bar texture: DoTimer's own textures (media\\bar-*.tga, dev/make_textures.py), plus LibSharedMedia ones when
-- another addon provides the library (DoTimer embeds no library).
local BUILTIN_TEXTURES = {
    { key = "TEX_SMOOTH", path = "Interface\\AddOns\\DoTimerForever\\media\\bar-smooth" },
    { key = "TEX_GLOSS", path = "Interface\\AddOns\\DoTimerForever\\media\\bar-gloss" },
    { key = "TEX_ROUND", path = "Interface\\AddOns\\DoTimerForever\\media\\bar-round" },
    { key = "TEX_BEVEL", path = "Interface\\AddOns\\DoTimerForever\\media\\bar-bevel" },
    { key = "TEX_FLAT", path = "Interface\\AddOns\\DoTimerForever\\media\\bar-flat" },
    { key = "TEX_MINIMAL", path = "Interface\\AddOns\\DoTimerForever\\media\\bar-minimal" },
}

local function GetTextureChoices()
    local list = {}
    for _, t in ipairs(BUILTIN_TEXTURES) do
        list[#list + 1] = { name = L[t.key], path = t.path }
    end
    local LSM = ns.USE_LSM and LibStub and LibStub("LibSharedMedia-3.0", true)   -- off for now
    if LSM and LSM.List and LSM.Fetch then
        local seen = {}
        for _, t in ipairs(list) do seen[t.path] = true end
        for _, name in ipairs(LSM:List("statusbar") or {}) do
            local path = LSM:Fetch("statusbar", name, true)
            if path and not seen[path] then
                list[#list + 1] = { name = name, path = path }
                seen[path] = true
            end
        end
    end
    return list
end

local texLabel = PageBars:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
texLabel:SetPoint("TOPLEFT", PageBars, "TOPLEFT", 262, -70)
Localize(texLabel, "OPT_TEXTURE")

local texButton = CreateFrame("Button", nil, PageBars, "UIPanelButtonTemplate")
texButton:SetSize(170, 22)
texButton:SetPoint("TOPLEFT", PageBars, "TOPLEFT", 260, -87)
local texPreview = texButton:CreateTexture(nil, "ARTWORK")
texPreview:SetPoint("TOPLEFT", texButton, "TOPLEFT", 6, -5)
texPreview:SetPoint("BOTTOMRIGHT", texButton, "BOTTOMRIGHT", -22, 5)
texPreview:SetAlpha(0.55)

local texArrow = texButton:CreateTexture(nil, "OVERLAY")
texArrow:SetSize(16, 16)
texArrow:SetPoint("RIGHT", texButton, "RIGHT", -4, 0)
texArrow:SetTexture("Interface\\ChatFrame\\UI-ChatIcon-ScrollDown-Up")

local texMenu = CreateFrame("Frame", nil, texButton, "BackdropTemplate")
texMenu:SetFrameStrata("DIALOG")
texMenu:SetPoint("TOPLEFT", texButton, "BOTTOMLEFT", 0, -2)
texMenu:SetWidth(170)
texMenu:SetBackdrop({
    bgFile = "Interface\\Tooltips\\UI-Tooltip-Background",
    edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border",
    tile = true, tileSize = 16, edgeSize = 12,
    insets = { left = 3, right = 3, top = 3, bottom = 3 }
})
texMenu:SetBackdropColor(0, 0, 0, 0.95)
texMenu:Hide()
texMenu.rows = {}

local function CurrentTexture()
    return (DoTimerForeverDB and DoTimerForeverDB.barTexture) or ns.DEFAULTS.barTexture
end

local function UpdateTexButton()
    local current = CurrentTexture()
    local name = current
    for _, t in ipairs(GetTextureChoices()) do
        if t.path == current then name = t.name end
    end
    texButton:SetText(name)
    texPreview:SetTexture(current)
    local c = (DoTimerForeverDB and DoTimerForeverDB.dotColor) or ns.DEFAULTS.dotColor
    texPreview:SetVertexColor(c.r, c.g, c.b)
end
LocalizeFunc(UpdateTexButton)

local TEX_ROW_HEIGHT = 20
local function BuildTexMenu()
    local choices = GetTextureChoices()
    local c = (DoTimerForeverDB and DoTimerForeverDB.dotColor) or ns.DEFAULTS.dotColor
    for i, t in ipairs(choices) do
        local row = texMenu.rows[i]
        if not row then
            row = CreateFrame("Button", nil, texMenu)
            row:SetHeight(TEX_ROW_HEIGHT - 2)
            row:SetPoint("TOPLEFT", texMenu, "TOPLEFT", 6, -6 - (i - 1) * TEX_ROW_HEIGHT)
            row:SetPoint("RIGHT", texMenu, "RIGHT", -6, 0)
            row.bar = row:CreateTexture(nil, "ARTWORK")
            row.bar:SetAllPoints(row)
            row.label = row:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
            row.label:SetPoint("LEFT", row, "LEFT", 4, 0)
            row:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
            texMenu.rows[i] = row
        end
        row.bar:SetTexture(t.path)
        row.bar:SetVertexColor(c.r, c.g, c.b)
        row.label:SetText(t.name)
        row:SetScript("OnClick", function()
            DoTimerForeverDB.barTexture = t.path
            texMenu:Hide()
            UpdateTexButton()
            TriggerRefresh()
        end)
        row:Show()
    end
    for i = #choices + 1, #texMenu.rows do texMenu.rows[i]:Hide() end
    texMenu:SetHeight(#choices * TEX_ROW_HEIGHT + 10)
end

texButton:SetScript("OnClick", function()
    if texMenu:IsShown() then texMenu:Hide() else BuildTexMenu(); texMenu:Show() end
end)
texButton:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    GameTooltip:SetText(L.OPT_TEXTURE, 1, 1, 1)
    GameTooltip:AddLine(L.OPT_TEXTURE_TIP, nil, nil, nil, true)
    GameTooltip:Show()
end)
texButton:SetScript("OnLeave", function() GameTooltip:Hide() end)

-- Stacking direction (two mutually exclusive boxes)
local growLabel = PageLayout:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
growLabel:SetPoint("TOPLEFT", PageLayout, "TOPLEFT", 262, -127)
Localize(growLabel, "OPT_GROWTH")

local cbGrowDown, cbGrowUp
local function SetGrowUp(up)
    DoTimerForeverDB.growUp = up and true or false
    cbGrowDown:SetChecked(not up)
    cbGrowUp:SetChecked(up)
    TriggerRefresh()
end
cbGrowDown = CreateCheckButton(PageLayout, "OPT_GROWTH_DOWN", 258, -145, function() SetGrowUp(false) end, "OPT_GROWTH_TIP")
cbGrowUp   = CreateCheckButton(PageLayout, "OPT_GROWTH_UP", 258, -172, function() SetGrowUp(true) end, "OPT_GROWTH_TIP")

PageBars:SetScript("OnHide", function() texMenu:Hide() end)

-- DoT Bar Color
local dotColorLabel = PageBars:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
dotColorLabel:SetPoint("TOPLEFT", PageBars, "TOPLEFT", 262, -126)
Localize(dotColorLabel, "OPT_DOT_COLOR")

local swDots = CreateColorSwatch(
    PageBars, 412, -125,
    function()
        local c = DoTimerForeverDB.dotColor or DEFAULT_COLORS.dotColor
        return c.r, c.g, c.b
    end,
    function(r, g, b)
        DoTimerForeverDB.dotColor = { r = r, g = g, b = b }
        UpdateTexButton()   -- texture preview uses the DoT color
    end,
    "COLOR_DOT_TIP"
)

-- -------------------------------------------------------------------------
-- Icon Display: icons only (no progress bar), row or column growth
-- -------------------------------------------------------------------------
local cbBars, cbIcons, cbHorizontal, cbVertical, cbColRight, cbColLeft, cbSwipe
local slIconSize, slIconSpacing, boxIconSize, boxIconSpacing, slBlink, boxBlink, slColumn, boxColumn

local function SetCheckEnabled(cb, enabled)
    if enabled then cb:Enable() else cb:Disable() end
    local v = enabled and 1 or 0.5
    cb.text:SetTextColor(v, v, v)
end

local function SetSliderEnabled(slider, box, enabled)
    if enabled then slider:Enable() else slider:Disable() end
    slider:SetAlpha(enabled and 1.0 or 0.5)
    if box then
        box:SetEnabled(enabled)
        box:SetAlpha(enabled and 1.0 or 0.5)
    end
end

-- Greys out what does not apply to the current display style / growth
local function SetIconControlsEnabled()
    local icons = DoTimerForeverDB.displayMode == "icons"
    local vertical = DoTimerForeverDB.iconGrowth == "vertical"
    SetCheckEnabled(cbHorizontal, icons)
    SetCheckEnabled(cbVertical, icons)
    SetCheckEnabled(cbColRight, icons and vertical)
    SetCheckEnabled(cbColLeft, icons and vertical)
    SetCheckEnabled(cbSwipe, icons)
    SetSliderEnabled(slIconSize, boxIconSize, icons)
    SetSliderEnabled(slIconSpacing, boxIconSpacing, icons)
    SetSliderEnabled(slBlink, boxBlink, icons and DoTimerForeverDB.expiryWarning ~= false)
    SetSliderEnabled(slColumn, boxColumn, icons and vertical)
    -- Bar-only controls; Bar Length still sets the header width of icon rows
    SetSliderEnabled(slHeight, boxHeight, not icons)
    SetSliderEnabled(slLength, boxLength, not (icons and vertical))
    if icons then texButton:Disable() else texButton:Enable() end
    swDots:EnableMouse(not icons)
    swDots:SetAlpha(icons and 0.35 or 1.0)
    SetCheckEnabled(cbTicks, not icons)
    SetCheckEnabled(cbSpellIcons, not icons)
    swTicks:EnableMouse(not icons and DoTimerForeverDB.showTicks ~= false)
    swTicks:SetAlpha((not icons and DoTimerForeverDB.showTicks ~= false) and 1.0 or 0.35)
    noteBars:SetShown(icons)
    noteIcons:SetShown(not icons)
    tabBars.inactive, tabIcons.inactive = icons, not icons
    SelectTab(currentTab)   -- re-applies the tab colors
end

local displayLabel = PageLayout:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
displayLabel:SetPoint("TOPLEFT", PageLayout, "TOPLEFT", 262, -70)
Localize(displayLabel, "OPT_DISPLAY")

-- Mutually exclusive pairs (same pattern as Stack Direction)
local function SetChoice(key, value, cbOn, cbOff)
    DoTimerForeverDB[key] = value
    cbOn:SetChecked(true)
    cbOff:SetChecked(false)
    SetIconControlsEnabled()
    TriggerRefresh()
end

cbBars  = CreateCheckButton(PageLayout, "OPT_DISPLAY_BARS", 258, -87,
    function() SetChoice("displayMode", "bars", cbBars, cbIcons) end, "OPT_DISPLAY_TIP")
cbIcons = CreateCheckButton(PageLayout, "OPT_DISPLAY_ICONS", 350, -87,
    function() SetChoice("displayMode", "icons", cbIcons, cbBars) end, "OPT_DISPLAY_TIP")

local iconGrowthLabel = PageIcons:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
iconGrowthLabel:SetPoint("TOPLEFT", PageIcons, "TOPLEFT", 262, -70)
Localize(iconGrowthLabel, "OPT_ICON_GROWTH")

cbHorizontal = CreateCheckButton(PageIcons, "OPT_ICON_GROWTH_H", 258, -87,
    function() SetChoice("iconGrowth", "horizontal", cbHorizontal, cbVertical) end, "OPT_ICON_GROWTH_TIP")
cbVertical   = CreateCheckButton(PageIcons, "OPT_ICON_GROWTH_V", 350, -87,
    function() SetChoice("iconGrowth", "vertical", cbVertical, cbHorizontal) end, "OPT_ICON_GROWTH_TIP")

local columnLabel = PageIcons:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
columnLabel:SetPoint("TOPLEFT", PageIcons, "TOPLEFT", 262, -127)
Localize(columnLabel, "OPT_COLUMN_GROWTH")

cbColRight = CreateCheckButton(PageIcons, "OPT_COLUMN_RIGHT", 258, -145,
    function() SetChoice("columnGrowth", "right", cbColRight, cbColLeft) end, "OPT_COLUMN_GROWTH_TIP")
cbColLeft  = CreateCheckButton(PageIcons, "OPT_COLUMN_LEFT", 350, -145,
    function() SetChoice("columnGrowth", "left", cbColLeft, cbColRight) end, "OPT_COLUMN_GROWTH_TIP")

slIconSize = CreateSlider(
    PageIcons, "OPT_ICON_SIZE", 12, 64, 1, 24, -82,
    function(val)
        DoTimerForeverDB.iconSize = val
        TriggerRefresh()
    end,
    "OPT_ICON_SIZE_TIP"
)
slIconSpacing = CreateSlider(
    PageIcons, "OPT_ICON_SPACING", 0, 12, 1, 24, -137,
    function(val)
        DoTimerForeverDB.iconSpacing = val
        TriggerRefresh()
    end,
    "OPT_ICON_SPACING_TIP"
)
slBlink = CreateSlider(
    PageIcons, "OPT_ICON_BLINK", 0.4, 3, 0.1, 24, -192,
    function(val)
        DoTimerForeverDB.blinkPeriod = math.floor(val * 10 + 0.5) / 10   -- slider steps are not exact
        TriggerRefresh()
    end,
    "OPT_ICON_BLINK_TIP"
)
boxIconSize    = AttachExactBox(slIconSize, 12, 64, 0)
boxIconSpacing = AttachExactBox(slIconSpacing, 0, 12, 0)
boxBlink       = AttachExactBox(slBlink, 0.4, 3, 1)

-- Vertical icons: column width, so long enemy names stay readable
slColumn = CreateSlider(
    PageIcons, "OPT_COLUMN_WIDTH", 40, 300, 1, 24, -247,
    function(val)
        DoTimerForeverDB.columnWidth = val
        TriggerRefresh()
    end,
    "OPT_COLUMN_WIDTH_TIP"
)
boxColumn = AttachExactBox(slColumn, 40, 300, 0)

cbSwipe = CreateCheckButton(
    PageIcons, "OPT_ICON_SWIPE", 258, -185,
    function(checked)
        DoTimerForeverDB.showSwipe = checked
        TriggerRefresh()
    end,
    "OPT_ICON_SWIPE_TIP"
)

-- -------------------------------------------------------------------------
-- Language Selector
-- Lightweight custom dropdown: avoids UIDropDownMenu (global state, known
-- taint source) and works whatever the client's menu API version.
-- -------------------------------------------------------------------------

local langLabel = PageGeneral:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
langLabel:SetPoint("TOPLEFT", PageGeneral, "TOPLEFT", 252, -92)
Localize(langLabel, "OPT_LANGUAGE")

local langButton = CreateFrame("Button", nil, PageGeneral, "UIPanelButtonTemplate")
langButton:SetSize(150, 22)
langButton:SetPoint("TOPLEFT", PageGeneral, "TOPLEFT", 250, -109)

local langArrow = langButton:CreateTexture(nil, "OVERLAY")
langArrow:SetSize(16, 16)
langArrow:SetPoint("RIGHT", langButton, "RIGHT", -4, 0)
langArrow:SetTexture("Interface\\ChatFrame\\UI-ChatIcon-ScrollDown-Up")

local langMenu = CreateFrame("Frame", nil, langButton, "BackdropTemplate")
langMenu:SetFrameStrata("DIALOG")
langMenu:SetPoint("TOPLEFT", langButton, "BOTTOMLEFT", 0, -2)
langMenu:SetWidth(150)
langMenu:SetBackdrop({
    bgFile = "Interface\\Tooltips\\UI-Tooltip-Background",
    edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border",
    tile = true, tileSize = 16, edgeSize = 12,
    insets = { left = 3, right = 3, top = 3, bottom = 3 }
})
langMenu:SetBackdropColor(0, 0, 0, 0.95)
langMenu:Hide()
langMenu.rows = {}

local LANG_ROW_HEIGHT = 18

local function GetLocaleChoice()
    return DoTimerForeverDB and DoTimerForeverDB.locale   -- nil = Auto
end

-- Auto first, then one entry per locale table (aliases such as esMX skipped)
local function GetLanguageChoices()
    local codes = {}
    for code in pairs(ns.Locales) do codes[#codes + 1] = code end
    table.sort(codes)

    local list, seen = {}, {}
    for _, code in ipairs(codes) do
        local t = ns.Locales[code]
        if not seen[t] and ns.IsLocaleSelectable(code) then
            seen[t] = true
            list[#list + 1] = { code = code, name = t.LANGUAGE_NAME or code }
        end
    end
    table.sort(list, function(a, b) return a.name < b.name end)
    table.insert(list, 1, { code = nil })
    return list
end

local function GetChoiceLabel(code)
    local t = code and ns.Locales[code]
    if t then return t.LANGUAGE_NAME or code end
    local client = ns.Locales[GetLocale()]
    return string.format(L.OPT_LANG_AUTO, (client and client.LANGUAGE_NAME) or GetLocale())
end

local function IsCurrentChoice(code)
    local current = GetLocaleChoice()
    if not current or not code then return current == code end
    return ns.Locales[current] == ns.Locales[code]
end

local function UpdateLangButton()
    langButton:SetText(GetChoiceLabel(GetLocaleChoice()))
end
LocalizeFunc(UpdateLangButton)

local function BuildLangMenu()
    local choices = GetLanguageChoices()
    for i, choice in ipairs(choices) do
        local row = langMenu.rows[i]
        if not row then
            row = CreateFrame("Button", nil, langMenu)
            row:SetHeight(LANG_ROW_HEIGHT)
            row:SetPoint("TOPLEFT", langMenu, "TOPLEFT", 6, -6 - (i - 1) * LANG_ROW_HEIGHT)
            row:SetPoint("RIGHT", langMenu, "RIGHT", -6, 0)
            row:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")

            row.check = row:CreateTexture(nil, "ARTWORK")
            row.check:SetSize(14, 14)
            row.check:SetPoint("LEFT", row, "LEFT", 0, 0)
            row.check:SetTexture("Interface\\Buttons\\UI-CheckBox-Check")

            row.label = row:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
            row.label:SetPoint("LEFT", row.check, "RIGHT", 4, 0)

            row:SetScript("OnClick", function(self)
                langMenu:Hide()
                ns.ChooseLocale(self.code)
            end)
            langMenu.rows[i] = row
        end
        row.code = choice.code
        row.label:SetText(GetChoiceLabel(choice.code))
        row.check:SetShown(IsCurrentChoice(choice.code))
        row:Show()
    end
    for i = #choices + 1, #langMenu.rows do
        langMenu.rows[i]:Hide()
    end
    langMenu:SetHeight(12 + #choices * LANG_ROW_HEIGHT)
end

langButton:SetScript("OnClick", function()
    if langMenu:IsShown() then
        langMenu:Hide()
    else
        BuildLangMenu()
        langMenu:Show()
    end
end)

langButton:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    GameTooltip:SetText(L.OPT_LANGUAGE, 1, 1, 1)
    GameTooltip:AddLine(L.OPT_LANGUAGE_TIP, nil, nil, nil, true)
    GameTooltip:Show()
end)
langButton:SetScript("OnLeave", function()
    GameTooltip:Hide()
end)

OptionsFrame:HookScript("OnHide", function()
    langMenu:Hide()
end)

-- Preview with fake targets (both tabs; never saved, off in combat and on close)
local cbPreview = CreateCheckButton(OptionsFrame, "OPT_PREVIEW", 20, -410, function(checked)
    if checked then
        if not (ns.StartPreview and ns.StartPreview()) then
            cbPreview:SetChecked(ns.IsPreviewActive and ns.IsPreviewActive() or false)
        end
    elseif ns.StopPreview then
        ns.StopPreview()
    end
end, "OPT_PREVIEW_TIP")
function ns.OnPreviewStopped() cbPreview:SetChecked(false) end
OptionsFrame:HookScript("OnHide", function()
    if ns.StopPreview then ns.StopPreview() end
end)

-- Single entry point for the dropdown and /dt lang. code = nil -> Auto.
-- Returns the locale code actually in use.
function ns.ChooseLocale(code)
    if not DoTimerForeverDB then DoTimerForeverDB = {} end
    DoTimerForeverDB.locale = code
    local used = ns.SetLocale(code or GetLocale())
    ns.RefreshLocalizedTexts()
    return used
end

-- -------------------------------------------------------------------------
-- Expiry Warning (bar switches color and pulses during the last seconds)
-- -------------------------------------------------------------------------
local swWarn, slWarn

local function SetWarnControlsEnabled(enabled)
    swWarn:EnableMouse(enabled)
    swWarn:SetAlpha(enabled and 1.0 or 0.35)
    if enabled then slWarn:Enable() else slWarn:Disable() end
    slWarn:SetAlpha(enabled and 1.0 or 0.5)
end

local cbWarn = CreateCheckButton(
    PageGeneral, "OPT_WARN", 250, -147,
    function(checked)
        DoTimerForeverDB.expiryWarning = checked
        SetWarnControlsEnabled(checked)
        SetIconControlsEnabled()   -- Blink Interval follows the warning
        TriggerRefresh()
    end,
    "OPT_WARN_TIP"
)
swWarn = CreateColorSwatch(
    PageGeneral, 382, -150,
    function()
        local c = DoTimerForeverDB.warningColor or DEFAULT_COLORS.warningColor
        return c.r, c.g, c.b
    end,
    function(r, g, b)
        DoTimerForeverDB.warningColor = { r = r, g = g, b = b }
    end,
    "COLOR_WARN_TIP"
)
slWarn = CreateSlider(
    PageGeneral, "OPT_WARN_TIME", 1, 10, 1, 250, -197,
    function(val)
        DoTimerForeverDB.expiryThreshold = val
        TriggerRefresh()
    end,
    "OPT_WARN_TIME_TIP"
)

-- Experimental: instances hide enemies, follow them by nameplate (off by default)
local cbInstance = CreateCheckButton(PageGeneral, "OPT_INSTANCE_MODE", 250, -240, function(checked)
    DoTimerForeverDB.instanceMode = checked and true or false
    TriggerRefresh()
end, "OPT_INSTANCE_MODE_TIP")

-- -------------------------------------------------------------------------
-- Action Buttons
-- -------------------------------------------------------------------------

local btnResetPos = CreateFrame("Button", nil, OptionsFrame, "UIPanelButtonTemplate")
btnResetPos:SetSize(115, 22)
btnResetPos:SetPoint("BOTTOMLEFT", OptionsFrame, "BOTTOMLEFT", 20, 20)
Localize(btnResetPos, "BTN_RESET_POS")
btnResetPos:SetScript("OnClick", function()
    DoTimerForeverDB.point = "CENTER"
    DoTimerForeverDB.relPoint = "CENTER"
    DoTimerForeverDB.x = 0
    DoTimerForeverDB.y = 0
    DoTimerForeverDB.locked = false
    cbLock:SetChecked(false)
    if DoTimerForeverAnchor then
        DoTimerForeverAnchor:ClearAllPoints()
        DoTimerForeverAnchor:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
        DoTimerForeverAnchor.bg:Show()
        DoTimerForeverAnchor.title:Show()
        DoTimerForeverAnchor:EnableMouse(true)
    end
end)

local btnResetColors = CreateFrame("Button", nil, OptionsFrame, "UIPanelButtonTemplate")
btnResetColors:SetSize(115, 22)
btnResetColors:SetPoint("LEFT", btnResetPos, "RIGHT", 8, 0)
Localize(btnResetColors, "BTN_RESET_COLORS")
btnResetColors:SetScript("OnClick", function()
    for _, key in ipairs(ns.COLOR_KEYS) do
        DoTimerForeverDB[key] = ns.CopyDefault(key)
    end

    swNames.UpdateSwatch(DEFAULT_COLORS.nameColor.r, DEFAULT_COLORS.nameColor.g, DEFAULT_COLORS.nameColor.b)
    swHealth.UpdateSwatch(DEFAULT_COLORS.healthColor.r, DEFAULT_COLORS.healthColor.g, DEFAULT_COLORS.healthColor.b)
    swDamage.UpdateSwatch(DEFAULT_COLORS.damageColor.r, DEFAULT_COLORS.damageColor.g, DEFAULT_COLORS.damageColor.b)
    swTimerText.UpdateSwatch(DEFAULT_COLORS.timerTextColor.r, DEFAULT_COLORS.timerTextColor.g, DEFAULT_COLORS.timerTextColor.b)
    swDots.UpdateSwatch(DEFAULT_COLORS.dotColor.r, DEFAULT_COLORS.dotColor.g, DEFAULT_COLORS.dotColor.b)
    swTicks.UpdateSwatch(DEFAULT_COLORS.tickColor.r, DEFAULT_COLORS.tickColor.g, DEFAULT_COLORS.tickColor.b)
    swWarn.UpdateSwatch(DEFAULT_COLORS.warningColor.r, DEFAULT_COLORS.warningColor.g, DEFAULT_COLORS.warningColor.b)

    TriggerRefresh()
end)

local btnClose = CreateFrame("Button", nil, OptionsFrame, "UIPanelButtonTemplate")
btnClose:SetSize(85, 22)
btnClose:SetPoint("BOTTOMRIGHT", OptionsFrame, "BOTTOMRIGHT", -20, 20)
Localize(btnClose, "BTN_CLOSE")
btnClose:SetScript("OnClick", function()
    OptionsFrame:Hide()
end)

-- -------------------------------------------------------------------------
-- State Initialization on Show
-- -------------------------------------------------------------------------

OptionsFrame:SetScript("OnShow", function()
    UpdateLangButton()
    if not DoTimerForeverDB then return end
    cbLock:SetChecked(DoTimerForeverDB.locked or false)
    cbNames:SetChecked(DoTimerForeverDB.showNames ~= false)
    cbHealth:SetChecked(DoTimerForeverDB.showHealth ~= false)
    cbDamage:SetChecked(DoTimerForeverDB.showDamageBar ~= false)
    cbTimerText:SetChecked(DoTimerForeverDB.showTimerText ~= false)
    cbTicks:SetChecked(DoTimerForeverDB.showTicks ~= false)
    cbSpellIcons:SetChecked(DoTimerForeverDB.showIcons ~= false)
    cbDrains:SetChecked(DoTimerForeverDB[ns.ClassOptionKey("trackDrains")] ~= false)
    cbCurses:SetChecked(DoTimerForeverDB[ns.ClassOptionKey("trackCurses")] ~= false)
    cbMarkers:SetChecked(DoTimerForeverDB.showUnitMarkers ~= false)
    cbRaidMarks:SetChecked(DoTimerForeverDB.showRaidMarks ~= false)
    cbInstance:SetChecked(DoTimerForeverDB.instanceMode == true)
    slLength:SetValue(DoTimerForeverDB.barLength or 140)
    slScale:SetValue(DoTimerForeverDB.scale or 1.0)
    slHeight:SetValue(DoTimerForeverDB.barHeight or ns.DEFAULTS.barHeight)
    boxLength.Show(slLength:GetValue()); boxHeight.Show(slHeight:GetValue()); boxScale.Show(slScale:GetValue())
    cbGrowDown:SetChecked(not DoTimerForeverDB.growUp)
    cbGrowUp:SetChecked(DoTimerForeverDB.growUp == true)
    UpdateTexButton()

    local icons = DoTimerForeverDB.displayMode == "icons"
    local vertical = DoTimerForeverDB.iconGrowth == "vertical"
    local colLeft = DoTimerForeverDB.columnGrowth == "left"
    cbBars:SetChecked(not icons); cbIcons:SetChecked(icons)
    cbHorizontal:SetChecked(not vertical); cbVertical:SetChecked(vertical)
    cbColRight:SetChecked(not colLeft); cbColLeft:SetChecked(colLeft)
    cbSwipe:SetChecked(DoTimerForeverDB.showSwipe ~= false)
    slIconSize:SetValue(DoTimerForeverDB.iconSize or ns.DEFAULTS.iconSize)
    slIconSpacing:SetValue(DoTimerForeverDB.iconSpacing or ns.DEFAULTS.iconSpacing)
    slBlink:SetValue(DoTimerForeverDB.blinkPeriod or ns.DEFAULTS.blinkPeriod)
    slColumn:SetValue(DoTimerForeverDB.columnWidth or ns.DEFAULTS.columnWidth)
    boxColumn.Show(slColumn:GetValue())
    boxIconSize.Show(slIconSize:GetValue()); boxIconSpacing.Show(slIconSpacing:GetValue()); boxBlink.Show(slBlink:GetValue())
    SetIconControlsEnabled()

    local healthEnabled = DoTimerForeverDB.showHealth ~= false
    if healthEnabled then
        cbDamage:Enable()
        cbDamage.text:SetTextColor(1, 1, 1)
        swDamage:EnableMouse(true)
        swDamage:SetAlpha(1.0)
    else
        cbDamage:Disable()
        cbDamage.text:SetTextColor(0.5, 0.5, 0.5)
        swDamage:EnableMouse(false)
        swDamage:SetAlpha(0.35)
    end

    local timerTextEnabled = DoTimerForeverDB.showTimerText ~= false
    if timerTextEnabled then
        swTimerText:EnableMouse(true)
        swTimerText:SetAlpha(1.0)
    else
        swTimerText:EnableMouse(false)
        swTimerText:SetAlpha(0.35)
    end
    RefreshTenths()

    local ticksEnabled = DoTimerForeverDB.showTicks ~= false
    if ticksEnabled then
        swTicks:EnableMouse(true)
        swTicks:SetAlpha(1.0)
    else
        swTicks:EnableMouse(false)
        swTicks:SetAlpha(0.35)
    end

    local nc = DoTimerForeverDB.nameColor or DEFAULT_COLORS.nameColor
    swNames.UpdateSwatch(nc.r, nc.g, nc.b)

    local hc = DoTimerForeverDB.healthColor or DEFAULT_COLORS.healthColor
    swHealth.UpdateSwatch(hc.r, hc.g, hc.b)

    local dc = DoTimerForeverDB.damageColor or DEFAULT_COLORS.damageColor
    swDamage.UpdateSwatch(dc.r, dc.g, dc.b)

    local ttc = DoTimerForeverDB.timerTextColor or DEFAULT_COLORS.timerTextColor
    swTimerText.UpdateSwatch(ttc.r, ttc.g, ttc.b)

    local dotC = DoTimerForeverDB.dotColor or DEFAULT_COLORS.dotColor
    swDots.UpdateSwatch(dotC.r, dotC.g, dotC.b)

    local tc = DoTimerForeverDB.tickColor or DEFAULT_COLORS.tickColor
    swTicks.UpdateSwatch(tc.r, tc.g, tc.b)

    local warnEnabled = DoTimerForeverDB.expiryWarning ~= false
    cbWarn:SetChecked(warnEnabled)
    slWarn:SetValue(DoTimerForeverDB.expiryThreshold or DEFAULT_COLORS.expiryThreshold)
    SetWarnControlsEnabled(warnEnabled)
    local wc = DoTimerForeverDB.warningColor or DEFAULT_COLORS.warningColor
    swWarn.UpdateSwatch(wc.r, wc.g, wc.b)
end)

-- -------------------------------------------------------------------------
-- Profiles page (0.9.1): one profile per character, shareable and copyable
-- -------------------------------------------------------------------------
local PROF_ROW_HEIGHT = 18

-- Small dropdown: button + list of names (same look as the language menu)
local function CreateNameDropdown(parent, x, y, width, onPick)
    local button = CreateFrame("Button", nil, parent, "UIPanelButtonTemplate")
    button:SetSize(width, 22)
    button:SetPoint("TOPLEFT", parent, "TOPLEFT", x, y)
    local arrow = button:CreateTexture(nil, "OVERLAY")
    arrow:SetSize(16, 16)
    arrow:SetPoint("RIGHT", button, "RIGHT", -4, 0)
    arrow:SetTexture("Interface\\ChatFrame\\UI-ChatIcon-ScrollDown-Up")

    local menu = CreateFrame("Frame", nil, button, "BackdropTemplate")
    menu:SetFrameStrata("DIALOG")
    menu:SetPoint("TOPLEFT", button, "BOTTOMLEFT", 0, -2)
    menu:SetWidth(width)
    menu:SetBackdrop({
        bgFile = "Interface\\Tooltips\\UI-Tooltip-Background",
        edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border",
        tile = true, tileSize = 16, edgeSize = 12,
        insets = { left = 3, right = 3, top = 3, bottom = 3 }
    })
    menu:SetBackdropColor(0, 0, 0, 0.95)
    menu:Hide()
    menu.rows = {}

    button.Build = function(names, current)
        for i, name in ipairs(names) do
            local row = menu.rows[i]
            if not row then
                row = CreateFrame("Button", nil, menu)
                row:SetHeight(PROF_ROW_HEIGHT)
                row:SetPoint("TOPLEFT", menu, "TOPLEFT", 6, -6 - (i - 1) * PROF_ROW_HEIGHT)
                row:SetPoint("RIGHT", menu, "RIGHT", -6, 0)
                row:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
                row.check = row:CreateTexture(nil, "ARTWORK")
                row.check:SetSize(14, 14)
                row.check:SetPoint("LEFT", row, "LEFT", 0, 0)
                row.check:SetTexture("Interface\\Buttons\\UI-CheckBox-Check")
                row.label = row:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
                row.label:SetPoint("LEFT", row.check, "RIGHT", 4, 0)
                row.label:SetPoint("RIGHT", row, "RIGHT", 0, 0)
                row.label:SetJustifyH("LEFT")
                row.label:SetWordWrap(false)
                row:SetScript("OnClick", function(self)
                    menu:Hide()
                    onPick(self.name)
                end)
                menu.rows[i] = row
            end
            row.name = name
            row.label:SetText(name)
            row.check:SetShown(name == current)
            row:Show()
        end
        for i = #names + 1, #menu.rows do menu.rows[i]:Hide() end
        menu:SetHeight(12 + math.max(#names, 1) * PROF_ROW_HEIGHT)
    end
    -- Long names are cut instead of running out of the button
    local fs = button:GetFontString()
    if fs then
        fs:SetWidth(width - 30)
        fs:SetWordWrap(false)
        fs:SetJustifyH("LEFT")
        fs:ClearAllPoints()
        fs:SetPoint("LEFT", button, "LEFT", 8, 0)
    end
    button.menu = menu
    return button
end

-- -------------------------------------------------------------------------
-- Tenths of a second (Layout tab, 0.9.2): always / below a threshold / never
-- -------------------------------------------------------------------------
do
    local CHOICES = {
        { value = "always", key = "OPT_TENTHS_ALWAYS" },
        { value = "below",  key = "OPT_TENTHS_BELOW" },
        { value = "never",  key = "OPT_TENTHS_NEVER" },
    }
    local function Current()
        local v = DoTimerForeverDB.timerTenths
        return (v == "below" or v == "never") and v or "always"
    end
    local function LabelOf(value)
        for _, c in ipairs(CHOICES) do
            if c.value == value then return L[c.key] end
        end
    end

    local label = PageLayout:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    label:SetPoint("TOPLEFT", PageLayout, "TOPLEFT", 28, -197)
    Localize(label, "OPT_TENTHS")

    local dropdown = CreateNameDropdown(PageLayout, 24, -214, 150, function(name)
        for _, c in ipairs(CHOICES) do
            if L[c.key] == name then DoTimerForeverDB.timerTenths = c.value end
        end
        RefreshTenths()
        TriggerRefresh()
    end)
    dropdown:SetScript("OnClick", function(self)
        if self.menu:IsShown() then
            self.menu:Hide()
        else
            local names = {}
            for i, c in ipairs(CHOICES) do names[i] = L[c.key] end
            self.Build(names, LabelOf(Current()))
            self.menu:Show()
        end
    end)
    dropdown:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:ClearLines()
        GameTooltip:AddLine(L.OPT_TENTHS, 1, 1, 1)
        GameTooltip:AddLine(L.OPT_TENTHS_TIP, nil, nil, nil, true)
        GameTooltip:Show()
    end)
    dropdown:SetScript("OnLeave", function() GameTooltip:Hide() end)
    PageLayout:HookScript("OnHide", function() dropdown.menu:Hide() end)

    local slider = CreateSlider(
        PageLayout, "OPT_TENTHS_TIME", 1, 59, 1, 24, -268,
        function(val)
            DoTimerForeverDB.tenthsBelow = val
            TriggerRefresh()
        end,
        "OPT_TENTHS_TIME_TIP"
    )
    local box = AttachExactBox(slider, 1, 59, 0)

    -- Re-reads the setting; greys out what does not apply (no time left shown,
    -- or a mode without threshold). Called by OnShow and the related options.
    RefreshTenths = function()
        local timerShown = DoTimerForeverDB.showTimerText ~= false
        dropdown:SetText(LabelOf(Current()))
        if timerShown then dropdown:Enable() else dropdown:Disable(); dropdown.menu:Hide() end
        label:SetTextColor(timerShown and 1 or 0.5, timerShown and 1 or 0.5, timerShown and 1 or 0.5)
        slider:SetValue(DoTimerForeverDB.tenthsBelow or DEFAULT_COLORS.tenthsBelow)
        box.Show(slider:GetValue())
        SetSliderEnabled(slider, box, timerShown and Current() == "below")
    end
    LocalizeFunc(function() if DoTimerForeverDB then RefreshTenths() end end)
end

-- Two-click confirmation for actions that overwrite or delete settings
local function ConfirmButton(button, key, action)
    local armedUntil = 0
    local function Reset()
        armedUntil = 0
        button:SetText(L[key])
    end
    button:SetScript("OnClick", function()
        if GetTime() < armedUntil then
            Reset()
            action()
        else
            armedUntil = GetTime() + 3
            button:SetText("|cffff4040" .. L.PROF_CONFIRM .. "|r")
            C_Timer.After(3.05, function() if GetTime() >= armedUntil then Reset() end end)
        end
    end)
    LocalizeFunc(Reset)
    Reset()
end

local function Say(msg) print("|cff9482c9DoTimer|r: " .. msg) end

local profCurrentLabel = PageProfiles:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
profCurrentLabel:SetPoint("TOPLEFT", PageProfiles, "TOPLEFT", 26, -70)
Localize(profCurrentLabel, "PROF_CURRENT")

local RefreshProfilesPage
local profCurrent = CreateNameDropdown(PageProfiles, 24, -87, 230, function(name)
    if name ~= ns.CurrentProfile() then
        ns.UseProfile(name)
        Say(string.format(L.PROF_USING, name))
    end
    RefreshProfilesPage()
end)

local profHelp = PageProfiles:CreateFontString(nil, "OVERLAY", "GameFontDisableSmall")
profHelp:SetPoint("TOPLEFT", PageProfiles, "TOPLEFT", 26, -116)
profHelp:SetWidth(410)
profHelp:SetJustifyH("LEFT")
Localize(profHelp, "PROF_HELP")

-- New profile from the current settings
local profNewLabel = PageProfiles:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
profNewLabel:SetPoint("TOPLEFT", PageProfiles, "TOPLEFT", 26, -165)
Localize(profNewLabel, "PROF_NEW")

local profNewBox = CreateFrame("EditBox", nil, PageProfiles, "InputBoxTemplate")
profNewBox:SetSize(180, 20)
profNewBox:SetPoint("TOPLEFT", PageProfiles, "TOPLEFT", 32, -182)
profNewBox:SetAutoFocus(false)
profNewBox:SetMaxLetters(40)

local profNewButton = CreateFrame("Button", nil, PageProfiles, "UIPanelButtonTemplate")
profNewButton:SetSize(110, 22)
profNewButton:SetPoint("LEFT", profNewBox, "RIGHT", 10, 0)
Localize(profNewButton, "PROF_CREATE")
local function CreateFromBox()
    local name = (profNewBox:GetText() or ""):match("^%s*(.-)%s*$")
    if name == "" then return end
    if ns.NewProfile(name) then
        profNewBox:SetText("")
        profNewBox:ClearFocus()
        Say(string.format(L.PROF_USING, name))
    else
        Say(string.format(L.PROF_EXISTS, name))
    end
    RefreshProfilesPage()
end
profNewButton:SetScript("OnClick", CreateFromBox)
profNewBox:SetScript("OnEnterPressed", CreateFromBox)
profNewBox:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)

-- Another profile: copy its settings here, or delete it
local profOtherLabel = PageProfiles:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
profOtherLabel:SetPoint("TOPLEFT", PageProfiles, "TOPLEFT", 26, -225)
Localize(profOtherLabel, "PROF_OTHER")

local selectedOther
local profOther = CreateNameDropdown(PageProfiles, 24, -242, 230, function(name)
    selectedOther = name
    RefreshProfilesPage()
end)

local profCopyButton = CreateFrame("Button", nil, PageProfiles, "UIPanelButtonTemplate")
profCopyButton:SetSize(170, 22)
profCopyButton:SetPoint("TOPLEFT", PageProfiles, "TOPLEFT", 24, -272)
ConfirmButton(profCopyButton, "PROF_COPY", function()
    if selectedOther and ns.CopyProfile(selectedOther) then
        Say(string.format(L.PROF_COPIED, selectedOther))
    end
    RefreshProfilesPage()
end)

local profDeleteButton = CreateFrame("Button", nil, PageProfiles, "UIPanelButtonTemplate")
profDeleteButton:SetSize(110, 22)
profDeleteButton:SetPoint("LEFT", profCopyButton, "RIGHT", 10, 0)
ConfirmButton(profDeleteButton, "PROF_DELETE", function()
    if selectedOther and ns.DeleteProfile(selectedOther) then
        Say(string.format(L.PROF_DELETED, selectedOther))
        selectedOther = nil
    end
    RefreshProfilesPage()
end)

local profResetButton = CreateFrame("Button", nil, PageProfiles, "UIPanelButtonTemplate")
profResetButton:SetSize(200, 22)
profResetButton:SetPoint("TOPLEFT", PageProfiles, "TOPLEFT", 24, -325)
ConfirmButton(profResetButton, "PROF_RESET", function()
    ns.ResetProfile()
    Say(L.PROF_RESET_DONE)
    RefreshProfilesPage()
end)

RefreshProfilesPage = function()
    if not ns.CurrentProfile then return end
    local current = ns.CurrentProfile()
    local names = ns.ProfileNames()
    profCurrent:SetText(current or "?")
    profCurrent.Build(names, current)
    local others = {}
    for _, n in ipairs(names) do if n ~= current then others[#others + 1] = n end end
    local stillThere = false
    for _, n in ipairs(others) do if n == selectedOther then stillThere = true end end
    if not stillThere then selectedOther = nil end
    profOther:SetText(selectedOther or ("|cff808080" .. L.PROF_PICK .. "|r"))
    profOther.Build(others, selectedOther)
    local has = selectedOther ~= nil
    if has then profCopyButton:Enable(); profDeleteButton:Enable() else profCopyButton:Disable(); profDeleteButton:Disable() end
end
LocalizeFunc(function() RefreshProfilesPage() end)

for _, dd in ipairs({ profCurrent, profOther }) do
    dd:SetScript("OnClick", function(self)
        if self.menu:IsShown() then self.menu:Hide() else RefreshProfilesPage(); self.menu:Show() end
    end)
end
PageProfiles:SetScript("OnShow", RefreshProfilesPage)
PageProfiles:SetScript("OnHide", function() profCurrent.menu:Hide(); profOther.menu:Hide() end)

-- After a profile switch / copy / reset: re-read every control
function ns.RefreshOptions()
    if OptionsFrame:IsShown() then
        local onShow = OptionsFrame:GetScript("OnShow")
        if onShow then onShow(OptionsFrame) end
    end
    RefreshProfilesPage()
end

-- -------------------------------------------------------------------------
-- Game Settings Integration (Esc > Options > AddOns)
-- A presentation page with a button that opens the DoTimer window: the
-- options window itself stays standalone (movable, usable with /dt).
-- -------------------------------------------------------------------------
local SETTINGS_NAME = "DoTimer Forever"

local function OpenFromGameSettings()
    -- Close the game settings first, otherwise they would cover our window
    if SettingsPanel and SettingsPanel:IsShown() then
        pcall(HideUIPanel, SettingsPanel)
    elseif InterfaceOptionsFrame and InterfaceOptionsFrame:IsShown() then
        pcall(HideUIPanel, InterfaceOptionsFrame)
    end
    OptionsFrame:Show()
end

local settingsPanel = CreateFrame("Frame")
settingsPanel.name = SETTINGS_NAME   -- used by the legacy InterfaceOptions API

local spLogo = settingsPanel:CreateTexture(nil, "ARTWORK")
spLogo:SetSize(64, 64)
spLogo:SetPoint("TOPLEFT", settingsPanel, "TOPLEFT", 12, -12)
spLogo:SetTexture("Interface\\AddOns\\DoTimerForever\\media\\dt-logo.tga")

local spVersion = settingsPanel:CreateFontString(nil, "OVERLAY", "GameFontHighlightLarge")
spVersion:SetPoint("LEFT", spLogo, "RIGHT", 12, 0)
spVersion:SetText(string.format("|cff9482c9DoTimer|r |cff00aaffForever|r |cff888888v%s|r", addonVersion))

local spDesc = settingsPanel:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
spDesc:SetPoint("TOPLEFT", spLogo, "BOTTOMLEFT", 4, -12)
spDesc:SetWidth(560)
spDesc:SetJustifyH("LEFT")
spDesc:SetWordWrap(true)
Localize(spDesc, "SETTINGS_DESC")

local spOpen = CreateFrame("Button", nil, settingsPanel, "UIPanelButtonTemplate")
spOpen:SetSize(240, 26)
spOpen:SetPoint("TOPLEFT", spDesc, "BOTTOMLEFT", 0, -16)
Localize(spOpen, "BTN_OPEN_OPTIONS")
spOpen:SetScript("OnClick", OpenFromGameSettings)

local spCmdTitle = settingsPanel:CreateFontString(nil, "OVERLAY", "GameFontNormal")
spCmdTitle:SetPoint("TOPLEFT", spOpen, "BOTTOMLEFT", 0, -20)
Localize(spCmdTitle, "SETTINGS_COMMANDS")

local spCommands = settingsPanel:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
spCommands:SetPoint("TOPLEFT", spCmdTitle, "BOTTOMLEFT", 0, -6)
spCommands:SetWidth(560)
spCommands:SetJustifyH("LEFT")
spCommands:SetSpacing(3)

local function UpdateSettingsCommands()
    spCommands:SetText(
        "|cff9482c9/dt|r : " .. L.HELP_OPTIONS .. "\n" ..
        "|cff9482c9/dt lock|r : " .. L.HELP_LOCK .. "\n" ..
        "|cff9482c9/dt reset|r : " .. L.HELP_RESET .. "\n" ..
        "|cff9482c9/dt lang <code>|r : " .. L.HELP_LANG
    )
end
UpdateSettingsCommands()
LocalizeFunc(UpdateSettingsCommands)

if Settings and Settings.RegisterCanvasLayoutCategory and Settings.RegisterAddOnCategory then
    local category = Settings.RegisterCanvasLayoutCategory(settingsPanel, SETTINGS_NAME)
    Settings.RegisterAddOnCategory(category)
    ns.settingsCategory = category
elseif InterfaceOptions_AddCategory then
    InterfaceOptions_AddCategory(settingsPanel)
end

DoTimerForever_ToggleOptions = function()
    if OptionsFrame:IsShown() then
        OptionsFrame:Hide()
    else
        OptionsFrame:Show()
    end
end