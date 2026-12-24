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
; 术士全自动循环 v0.4（无限服 1.60.1 深痛苦折磨流，issue #6）
; 配套插件：ForeverAuras_Warlock_Signal（/wsr 色块信号条，纯读）
; 循环核心：腐蚀+痛苦灾祸+生命虹吸 三DoT → 折磨加速结算
;           夜幕瞬发暗影箭（可中断引导）→ 生命分流/吸取生命续航
; 纪律：灾祸黄级不补（保末跳高伤）；折磨引导只被夜幕/黑块级维护打断
; 本文件必须保持 GBK/ANSI 编码保存（中文注释），别转 UTF-8
;
; v0.4.4（2026-12-24，PR#11 复审 36 条整改）：取色点改色块中心（致命1坐标）；
; FireKey 阻塞穿透防饿死（B1/B2）；DRAIN 引导保持窗（B3）；决策日志统一 decisions_v4.log（A1）；
; idle/hold 日志节流（B7）；互斥退出带提示（B5）；Ctrl+Alt+S/X 启停（B12）
;════════════════════════════════════════════════════════════

;═══ 配置区一：信号条色块坐标（/wsr coords 抄这里，屏幕绝对坐标；取色点=色块中心，修复复审致命1坐标三方矛盾）═══
X_TARGET:=120,  Y_TARGET:=120
X_CURSE:=166,   Y_CURSE:=120
X_CORR:=212,    Y_CORR:=120
X_BANE:=258,    Y_BANE:=120
X_SIPHON:=304,  Y_SIPHON:=120
X_NFALL:=350,   Y_NFALL:=120
X_TORMENT:=396, Y_TORMENT:=120
X_MANA:=442,    Y_MANA:=120
X_HP:=488,      Y_HP:=120
X_MULTI:=534,   Y_MULTI:=120
X_PET:=580,     Y_PET:=120   ; PET 块预留（引擎不采样，宠物管理未自动化，复审 B10）

;═══ 配置区二：键位（改成你动作条实际按键，互不重复）═══
K_CURSE:="1"      ; 元素诅咒
K_CORR:="2"       ; 腐蚀术
K_BANE:="3"       ; 痛苦灾祸
K_SIPHON:="4"     ; 生命虹吸
K_TORMENT:="5"    ; 折磨（引导）
K_SB:="6"         ; 暗影箭（夜幕瞬发）
K_TAP:="7"        ; 生命分流
K_DRAIN:="8"      ; 吸取生命
K_STONE:="9"      ; 治疗石/药水
K_TAB:="Tab"      ; 切换目标（AoE 轮挂）

;═══ 配置区三：节奏与阈值 ═══
COLOR_VAR:=8        ; 色块判读容差（抗取色抖动）
GCD_MS:=420         ; 全局发键最小间隔
AoE_CYCLE:=2500     ; 多怪轮挂切目标间隔
TORMENT_CD:=1500    ; 折磨重发冷却（引导中由青色块自锁）
MAINT_CD:=1500      ; DoT 补挂冷却
DRAIN_HOLD_MS:=4800 ; 吸取生命引导保持窗：防每1.5s重按自打断（复审 B3）
SEND_GUARD:="ahk_exe Wow.exe"  ; 前台守卫：只对 Wow 前台发键（owner review #5）；验收场景用 FAWS_SEND_GUARD=OFF 覆盖
LOG_MODE:=0         ; 1=决策日志
LOG_FILE:="decisions_v4.log"   ; 与 fa_验收 对账文件名统一（复审 A1）

;═══ 信号条状态色（插件 SetColorTexture 定值，别动）═══
C_GREEN:=0x00FF00
C_YELLOW:=0xFFFF00
C_BLACK:=0x050505
C_BLUE:=0x2659FF
C_CYAN:=0x00E5E5
C_RED:=0xFF0D0D
C_ORANGE:=0xFF8000
C_MAGENTA:=0xFF00FF

;═══ 环境变量覆盖（验收夹具专用，日常不用）═══
; FAWS_SEND_GUARD=OFF → 关闭前台守卫；其他非空值 → 覆盖守卫串
EnvGet, _fawsGuardOv, FAWS_SEND_GUARD
if (_fawsGuardOv = "OFF")
    SEND_GUARD := ""
else if (_fawsGuardOv != "")
    SEND_GUARD := _fawsGuardOv
; FAWS_LOG_MODE=1 → 决策日志开启（验收对账用）
EnvGet, _fawsLogOv, FAWS_LOG_MODE
if (_fawsLogOv != "")
    LOG_MODE := _fawsLogOv + 0
; FAWS_LOG_FILE → 日志绝对路径覆盖（复审 A1/A5 根因修复：相对路径跟随进程 CWD，
; Set-Location 不影响子进程，曾致日志静默写失败/"落盘待查"）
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

NumpadAdd::
    if (running)
        return
    running:=1
    SetTimer, Tick, 80
    ToolTip, 术士全自动循环 v0.4 已启动
    SetTimer, HideTip, -2000
Return

NumpadSub::
    running:=0
    SetTimer, Tick, Off
    ToolTip, 术士循环已停止
    SetTimer, HideTip, -2000
Return

;── 笔记本无小键盘启停（复审 B12）──
^!s::
    Gosub, NumpadAdd
Return

^!x::
    Gosub, NumpadSub
Return

HideTip:
    ToolTip
Return

;═══ 主决策节拍：优先级链，每拍最多发一键 ═══
; v0.4.4 整改（PR#11 复审 36 条）：FireKey 被冷却/守卫挡住返回 false 时不再裸 return
; 饿死全链（B1/B2）——穿透降级到下一优先级，优先序不变（自上而下首个可发即停）；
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