#NoEnv
#NoTrayIcon
#SingleInstance Off
SetKeyDelay, -1
SendMode, Event
SetTitleMatchMode, 2
CoordMode, Mouse, Screen
CoordMode, Pixel, Screen
DllCall("SetProcessDPIAware")

;════════════════════════════════════════════════════════════
; 术士全自动循环 v0.4.5（无限服 1.60.1 深痛苦折磨流，issue #6）
; 配套插件：ForeverAuras_Warlock_Signal v0.4.5（/wsr 色块信号条，纯读）
; 循环核心：腐蚀+痛苦灾祸+生命虹吸 三DoT → 折磨加速结算
;           夜幕瞬发暗影箭（可中断引导）→ 生命分流/吸取生命续航
; 纪律：灾祸黄级不补（保末跳高伤）；折磨引导只被夜幕/黑块级维护打断
; 本文件必须保持 GBK/ANSI 编码保存（中文注释），别转 UTF-8
;
; v0.4.5（2026-12-27，v0.4.4 引擎线 × v0.4.1 配置线合并终版）：
;   基线=v0.4.4 引擎全量整改（取色点=色块中心；B1/B2 FireKey 被挡穿透降级防饿死；
;   B3 DRAIN_HOLD_MS 引导保持窗；B5 互斥退出带提示；B7 idle/hold 日志节流；
;   B12 Ctrl+Alt+S/X 启停；决策日志统一 decisions_v4.log）；
;   合入=v0.4.1 增量（owner 已认可方向）：
;   ① 配置外置 config.ini（exe/ahk 同目录同份，改完重启生效；缺项回落内置默认）
;   ② F11 自检：一键读 11 槽颜色进剪贴板+悬浮提示，校准肉眼可验
;   ③ LOG_FILE 相对路径自动锚定脚本目录（A1 同类根因预防）
;════════════════════════════════════════════════════════════

;═══ 配置装载：config.ini 优先，缺项用内置默认（默认=色块中心，验收免配置直跑）═══
iniPath := A_ScriptDir . "\config.ini"
IniRead, X_TARGET,   %iniPath%, coords, X_TARGET,   120
IniRead, Y_TARGET,   %iniPath%, coords, Y_TARGET,   120
IniRead, X_CURSE,    %iniPath%, coords, X_CURSE,    166
IniRead, Y_CURSE,    %iniPath%, coords, Y_CURSE,    120
IniRead, X_CORR,     %iniPath%, coords, X_CORR,     212
IniRead, Y_CORR,     %iniPath%, coords, Y_CORR,     120
IniRead, X_BANE,     %iniPath%, coords, X_BANE,     258
IniRead, Y_BANE,     %iniPath%, coords, Y_BANE,     120
IniRead, X_SIPHON,   %iniPath%, coords, X_SIPHON,   304
IniRead, Y_SIPHON,   %iniPath%, coords, Y_SIPHON,   120
IniRead, X_NFALL,    %iniPath%, coords, X_NFALL,    350
IniRead, Y_NFALL,    %iniPath%, coords, Y_NFALL,    120
IniRead, X_TORMENT,  %iniPath%, coords, X_TORMENT,  396
IniRead, Y_TORMENT,  %iniPath%, coords, Y_TORMENT,  120
IniRead, X_MANA,     %iniPath%, coords, X_MANA,     442
IniRead, Y_MANA,     %iniPath%, coords, Y_MANA,     120
IniRead, X_HP,       %iniPath%, coords, X_HP,       488
IniRead, Y_HP,       %iniPath%, coords, Y_HP,       120
IniRead, X_MULTI,    %iniPath%, coords, X_MULTI,    534
IniRead, Y_MULTI,    %iniPath%, coords, Y_MULTI,    120
IniRead, X_PET,      %iniPath%, coords, X_PET,      580
IniRead, Y_PET,      %iniPath%, coords, Y_PET,      120   ; PET 块预留（引擎不采样，宠物管理未自动化，复审 B10）

;═══ 键位（config.ini [keys] 可覆盖；改成你动作条实际按键，互不重复）═══
IniRead, K_CURSE,    %iniPath%, keys, K_CURSE,    1    ; 元素诅咒
IniRead, K_CORR,     %iniPath%, keys, K_CORR,     2    ; 腐蚀术
IniRead, K_BANE,     %iniPath%, keys, K_BANE,     3    ; 痛苦灾祸
IniRead, K_SIPHON,   %iniPath%, keys, K_SIPHON,   4    ; 生命虹吸
IniRead, K_TORMENT,  %iniPath%, keys, K_TORMENT,  5    ; 折磨（引导）
IniRead, K_SB,       %iniPath%, keys, K_SB,       6    ; 暗影箭（夜幕瞬发）
IniRead, K_TAP,      %iniPath%, keys, K_TAP,      7    ; 生命分流
IniRead, K_DRAIN,    %iniPath%, keys, K_DRAIN,    8    ; 吸取生命
IniRead, K_STONE,    %iniPath%, keys, K_STONE,    9    ; 治疗石/药水
IniRead, K_TAB,      %iniPath%, keys, K_TAB,      Tab  ; 切换目标（AoE 轮挂）

;═══ 节奏与阈值（config.ini [runtime] 可覆盖）═══
IniRead, COLOR_VAR,     %iniPath%, runtime, COLOR_VAR,     8     ; 色块判读容差（抗取色抖动）
IniRead, GCD_MS,        %iniPath%, runtime, GCD_MS,        420   ; 全局发键最小间隔
IniRead, AoE_CYCLE,     %iniPath%, runtime, AoE_CYCLE,     2500  ; 多怪轮挂切目标间隔
IniRead, TORMENT_CD,    %iniPath%, runtime, TORMENT_CD,    1500  ; 折磨重发冷却（引导中由青色块自锁）
IniRead, MAINT_CD,      %iniPath%, runtime, MAINT_CD,      1500  ; DoT 补挂冷却
IniRead, DRAIN_HOLD_MS, %iniPath%, runtime, DRAIN_HOLD_MS, 4800  ; 吸取生命引导保持窗（复审 B3）
IniRead, SEND_GUARD,    %iniPath%, runtime, SEND_GUARD,    ahk_exe Wow.exe  ; 前台守卫（owner review #5）
IniRead, LOG_MODE,      %iniPath%, runtime, LOG_MODE,      0     ; 1=决策日志
IniRead, LOG_FILE,      %iniPath%, runtime, LOG_FILE,      %A_ScriptDir%\decisions_v4.log
; 相对路径防呆（A1 同类根因：相对路径跟随进程 CWD 会静默写失败）
if (SubStr(LOG_FILE, 2, 1) != ":" && SubStr(LOG_FILE, 1, 2) != "\\")
    LOG_FILE := A_ScriptDir . "\" . LOG_FILE

;═══ 信号条状态色（插件 SetColorTexture 定值，别动）═══
C_GREEN:=0x00FF00
C_YELLOW:=0xFFFF00
C_BLACK:=0x050505
C_BLUE:=0x2659FF
C_CYAN:=0x00E5E5
C_RED:=0xFF0D0D
C_ORANGE:=0xFF8000
C_MAGENTA:=0xFF00FF

;═══ 环境变量覆盖（验收夹具专用，日常不用；优先级 env > config.ini > 内置默认）═══
EnvGet, _fawsGuardOv, FAWS_SEND_GUARD
if (_fawsGuardOv = "OFF")
    SEND_GUARD := ""
else if (_fawsGuardOv != "")
    SEND_GUARD := _fawsGuardOv
EnvGet, _fawsLogOv, FAWS_LOG_MODE
if (_fawsLogOv != "")
    LOG_MODE := _fawsLogOv + 0
EnvGet, _fawsLogFileOv, FAWS_LOG_FILE
if (_fawsLogFileOv != "")
    LOG_FILE := _fawsLogFileOv

;----------- 以下引擎代码，非必要别动 ---------------------------
Label=%1%
if (Label!="")
{
    Suspend, On
    if IsLabel(Label)
        Gosub, %Label%
    ExitApp
}
DllCall("CreateMutex", "Ptr", 0, "Int", 0, "Str", "WarlockV4_Mutex")
if (A_LastError = 183)
{
    ToolTip, 术士全自动循环已在运行（本实例退出）
    Sleep, 1500
    ExitApp
}
Menu, Tray, Icon
running:=0
lastFire:={}
lastAny:=0
tickN:=0

EngineStart:
    if (running)
        return
    running:=1
    SetTimer, Tick, 80
    ToolTip, 术士全自动循环 v0.4.5 已启动 (NumpadAdd 或 Ctrl+Alt+S 启动 / NumpadSub 或 Ctrl+Alt+X 停止)
    SetTimer, HideTip, -2500
    LogDecide("ENGINE", "start", "ok")
Return

EngineStop:
    if (!running)
        return
    running:=0
    SetTimer, Tick, Off
    ToolTip, 术士循环已停止
    SetTimer, HideTip, -2000
    LogDecide("ENGINE", "stop", "ok")
Return

NumpadAdd::
^!s::
    Gosub, EngineStart
Return

NumpadSub::
^!x::
    Gosub, EngineStop
Return

HideTip:
    ToolTip
Return

;═══ 主决策节拍：优先级链，每拍最多发一键 ═══
; v0.4.4 整改（PR#11 复审）：FireKey 被冷却/守卫挡住返回 false 时穿透降级到下一优先级
;（自上而下首个可发即停，优先序不变）；多怪(MAGENTA)分支保持停拍边界（多怪禁引导，T7 语义）；
; DRAIN 引导保持窗防自打断（B3）；idle/hold 日志 12 拍节流（B7）。
Tick:
    if (!running)
        return
    tickN++
    cTarget:=Sample(X_TARGET, Y_TARGET)
    if (!ColorNear(cTarget, C_GREEN))
    {
        if (Mod(tickN, 12) = 0)
            LogDecide("GATE", "no-target", "idle")
        return
    }
    cHp:=Sample(X_HP, Y_HP)
    if ColorNear(cHp, C_RED)
    {
        if FireKey(K_STONE, "STONE", "hp-red", 8000)
            return
    }
    if ColorNear(cHp, C_ORANGE)
    {
        if FireKey(K_DRAIN, "DRAIN", "hp-orange", DRAIN_HOLD_MS)
            return
    }
    cMana:=Sample(X_MANA, Y_MANA)
    if (ColorNear(cMana, C_BLUE) or ColorNear(cMana, C_CYAN))
    {
        if FireKey(K_TAP, "TAP", "mana-low", 2000)
            return
    }
    cNf:=Sample(X_NFALL, Y_NFALL)
    if ColorNear(cNf, C_BLUE)
    {
        if FireKey(K_SB, "SB", "nightfall-proc", 500)
            return
    }
    cCurse:=Sample(X_CURSE, Y_CURSE)
    if (ColorNear(cCurse, C_BLACK) or ColorNear(cCurse, C_YELLOW))
    {
        if FireKey(K_CURSE, "CURSE", "curse-refresh", MAINT_CD)
            return
    }
    cCorr:=Sample(X_CORR, Y_CORR)
    if (ColorNear(cCorr, C_BLACK) or ColorNear(cCorr, C_YELLOW))
    {
        if FireKey(K_CORR, "CORR", "corr-refresh", MAINT_CD)
            return
    }
    cBane:=Sample(X_BANE, Y_BANE)
    if ColorNear(cBane, C_BLACK)
    {
        if FireKey(K_BANE, "BANE", "bane-black-only", MAINT_CD)
            return
    }
    cSip:=Sample(X_SIPHON, Y_SIPHON)
    if (ColorNear(cSip, C_BLACK) or ColorNear(cSip, C_YELLOW))
    {
        if FireKey(K_SIPHON, "SIPHON", "siphon-refresh", MAINT_CD)
            return
    }
    cTor:=Sample(X_TORMENT, Y_TORMENT)
    if ColorNear(cTor, C_CYAN)
    {
        if (Mod(tickN, 12) = 0)
            LogDecide("CHANNEL", "torment", "hold")
        return
    }
    cMulti:=Sample(X_MULTI, Y_MULTI)
    if ColorNear(cMulti, C_MAGENTA)
    {
        ; 多怪模式：Tab 轮挂 + DoT 维护（上方已跑），禁止引导折磨（T7 设计语义）；
        ; Tab 被 AoE_CYCLE 冷却挡住时也在此停拍——多怪模式下不穿透到引导（B1 穿透的边界）
        FireKey(K_TAB, "TAB", "aoe-cycle", AoE_CYCLE)
        return
    }
    FireKey(K_TORMENT, "TORMENT", "channel", TORMENT_CD)
return

;═══ F11 自检：读 11 块颜色 → 剪贴板 + 悬浮提示（v0.4.1 增量②）═══
F11::
    d := "TARGET=" . Sample(X_TARGET,Y_TARGET)
    d := d . "`nCURSE=" . Sample(X_CURSE,Y_CURSE)
    d := d . "`nCORR=" . Sample(X_CORR,Y_CORR)
    d := d . "`nBANE=" . Sample(X_BANE,Y_BANE)
    d := d . "`nSIPHON=" . Sample(X_SIPHON,Y_SIPHON)
    d := d . "`nNFALL=" . Sample(X_NFALL,Y_NFALL)
    d := d . "`nTORMENT=" . Sample(X_TORMENT,Y_TORMENT)
    d := d . "`nMANA=" . Sample(X_MANA,Y_MANA)
    d := d . "`nHP=" . Sample(X_HP,Y_HP)
    d := d . "`nMULTI=" . Sample(X_MULTI,Y_MULTI)
    d := d . "`nPET=" . Sample(X_PET,Y_PET)
    Clipboard := d
    ToolTip, %d%`n──已复制到剪贴板，对照 config.ini 坐标──
    SetTimer, HideTip, -8000
Return

;═══ F10 取色（校准信号条坐标/颜色用）═══
F10::
    MouseGetPos, mouseX, mouseY
    PixelGetColor, color, %mouseX%, %mouseY%, RGB
    Clipboard = (%mouseX%,%mouseY%)=="%color%"
    ToolTip, %mouseX%，%mouseY% %color%`n已复制到剪贴板`n5秒后消失
    Sleep 3000
    ToolTip
return

Sample(x, y)
{
    PixelGetColor, c, x, y, RGB
    StringRight, c, c, 10
    return c
}

ColorNear(c1, c2)
{
    global COLOR_VAR
    if (StrLen(c1) < 8 or StrLen(c2) < 8)
        return false
    r1 := HexVal(SubStr(c1,3,2)), g1 := HexVal(SubStr(c1,5,2)), b1 := HexVal(SubStr(c1,7,2))
    r2 := HexVal(SubStr(c2,3,2)), g2 := HexVal(SubStr(c2,5,2)), b2 := HexVal(SubStr(c2,7,2))
    if (Abs(r1-r2) > COLOR_VAR)
        return false
    if (Abs(g1-g2) > COLOR_VAR)
        return false
    if (Abs(b1-b2) > COLOR_VAR)
        return false
    return true
}

HexVal(h)
{
    return HexNib(SubStr(h,1,1)) * 16 + HexNib(SubStr(h,2,1))
}

HexNib(c)
{
    n := Asc(c)
    if (n >= 48 && n <= 57)
        return n - 48
    if (n >= 97 && n <= 102)
        return n - 87
    if (n >= 65 && n <= 70)
        return n - 55
    return 0
}

FireKey(k, name, why, cd)
{
    global GCD_MS, SEND_GUARD, lastFire, lastAny, LOG_MODE
    now := A_TickCount
    prev := lastFire[name]
    if (prev != "" and now - prev < cd)
        return false
    if (lastAny != 0 and now - lastAny < GCD_MS)
        return false
    if (SEND_GUARD != "")
        if !WinActive(SEND_GUARD)
        {
            LogDecide(name, why, "guard-blocked")
            return false
        }
    Send, {%k%}
    lastFire[name] := now
    lastAny := now
    LogDecide(name, why, "sent")
    return true
}

LogDecide(slot, color, act)
{
    global LOG_MODE, LOG_FILE
    if (LOG_MODE != 1)
        return
    FileAppend, % A_Now . "|" . slot . "|" . color . "|" . act . "`n", %LOG_FILE%
}