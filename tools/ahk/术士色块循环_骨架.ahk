#NoEnv
#NoTrayIcon
#SingleInstance Off
SetKeyDelay, -1
SetBatchLines, -1
SendMode, Event
SetTitleMatchMode, 2
CoordMode, Mouse, Screen
CoordMode, Pixel, Screen
DllCall("SetProcessDPIAware")

;════════════════════════════════════════════════════════════
; 术士色块循环 v0.2（2026-12-20，对应协作 issue #6）
; 照暗牧骨架移植 + 修复四线程架构三个硬伤：
;   1) v0.1 #SingleInstance force 按脚本路径互杀线程 → 改 Off + 主进程命名互斥
;   2) v0.1 主进程 SetTimer TagCX 与 a1 线程重复发键 → 主进程只管开关
;   3) v0.1 COLOR_VAR 定义了但没用上 → 全部颜色比对走 RGB 通道级容差
; 其余新增：Send 前前台守卫 SEND_GUARD / OnExit 清理子线程 / LOG_MODE 决策日志
;           / 血线颜色可配置 C_POT
; 用法：FA 术士图标包摆固定位置 → F10 逐个取色 → 填进下面配置区
;       NumpadAdd 启动 / NumpadSub 关闭 / F10 取色
; FA 五槽顺序（a1 补挂优先级）：诅咒 → 痛苦 → 腐蚀 → 吸取生命 → 献祭
; 配色档约定：绿=在位 / 红=剩余短（该补） / 黑=缺失（必须补）
; 本文件必须保持 GBK/ANSI 编码保存（中文注释），别转 UTF-8
;════════════════════════════════════════════════════════════

;═══ 配置区：F10 取色后填这里 ═══
; —— 图标采样点（屏幕绝对坐标，鼠标放图标中心按 F10，下面是占位坐标）——
CURSE_X:=1700,   CURSE_Y:=897     ; 诅咒（元素/鲁莽）图标中心
BANE_X:=1712,    BANE_Y:=904      ; 痛苦（灾祸）图标中心
CORR_X:=1722,    CORR_Y:=910      ; 腐蚀术图标中心
SIPHON_X:=1732,  SIPHON_Y:=916    ; 吸取生命图标中心
IMMO_X:=1742,    IMMO_Y:=922      ; 献祭图标中心
POT_X:=1728,     POT_Y:=959       ; 血线检测点（a4 用，改成你血条低血位置）

; —— 颜色（F10 取色值，配合你在 FA 里配的颜色档位）——
; 档位：绿=在位 / 红=剩余短 / 黑=缺失
C_CURSE_RED:="0xFF0000"       ; 诅咒=红
C_CURSE_OFF:="0x000000"       ; 诅咒=黑
C_CURSE_ON:="0x00FF00"        ; 诅咒=绿（在位）
C_BANE_RED:="0xFF0000"        ; 痛苦=红
C_BANE_OFF:="0x000000"        ; 痛苦=黑
C_BANE_ON:="0x00FF00"         ; 痛苦=绿
C_CORR_RED:="0xFF0000"        ; 腐蚀=红
C_CORR_OFF:="0x000000"        ; 腐蚀=黑
C_CORR_ON:="0x00FF00"         ; 腐蚀=绿
C_SIPHON_RED:="0xFF0000"      ; 吸取生命=红
C_SIPHON_OFF:="0x000000"      ; 吸取生命=黑
C_SIPHON_ON:="0x00FF00"       ; 吸取生命=绿
C_IMMO_RED:="0xFF0000"        ; 献祭=红
C_IMMO_OFF:="0x000000"        ; 献祭=黑
C_IMMO_ON:="0x00FF00"         ; 献祭=绿

; —— 键位（每个技能独立键，无冲突；改成你实际的施法键）——
K_CURSE:="1"         ; 诅咒（元素/鲁莽）
K_BANE:="2"          ; 痛苦（灾祸）
K_CORR:="3"          ; 腐蚀术
K_SIPHON:="4"        ; 吸取生命
K_IMMO:="5"          ; 献祭
K_FILLER:="6"        ; 暗影箭（填充，五个 DoT 全在位时按）
K_STONE:="7"         ; 治疗石/药水（a4 血线触发）

;—— 血线判定颜色（F10 取你血条低血量时的颜色）——
C_POT:="0xCD180F"

;—— 颜色比较容差（采样点有反锯齿时放宽，0=精确匹配）——
COLOR_VAR:=20

;—— 前台守卫：发键前必须处于激活态的窗口（WinTitle；支持 ahk_class/ahk_exe）——
; 正式使用推荐 "ahk_exe Wow.exe"，避免键打进别的窗口；留空=不守卫
SEND_GUARD:=""

;—— 决策日志（验收/排障用）：LOG_MODE=1 时把每次判定追加写进 LOG_FILE ——
LOG_MODE:=0
LOG_FILE:="warlock_loop.log"

;----------- 以下代码初始化线程和参数，不要动 ---------------------------
Label=%1%
if (Label!="")
{
    Suspend, On
    if IsLabel(Label)
        Gosub, %Label%
    ExitApp
}
; 主进程：命名互斥防重复启动（线程子进程带 Label 参数，直接跳过这里）
DllCall("CreateMutex", "Ptr", 0, "Int", 0, "Str", "WarlockColorLoop_Main_Mutex")
if (A_LastError = 183)   ; ERROR_ALREADY_EXISTS
    ExitApp
OnExit, CleanupThreads
Menu, Tray, Icon
g_threadPids:=[]
Class Thread
{
    __New(Label)
    {
        global g_threadPids
        if (A_IsCompiled)
            Run, "%A_ScriptFullPath%" /f "%Label%",,, pid
        else
            Run, "%A_AhkPath%" /f "%A_ScriptFullPath%" "%Label%",,, pid
        this.pid:=pid
        g_threadPids.Push(pid)
    }
    __Delete()
    {
        Process, Close, % this.pid
    }
}

NumpadAdd::
    if (a)
        return
    a:=1
    aaa1:=new Thread("a1")
    aaa2:=new Thread("a2")
    aaa3:=new Thread("a3")
    aaa4:=new Thread("a4")
    ToolTip, 术士循环已启动
    SetTimer, HideTip, -2000
Return

NumpadSub::
    a:=0
    aaa1:=""
    aaa2:=""
    aaa3:=""
    aaa4:=""
    ToolTip, 术士循环已停止
    SetTimer, HideTip, -2000
Return

HideTip:
    ToolTip
Return

CleanupThreads:
    for i, pid in g_threadPids
        Process, Close, %pid%
Return

RandomDelay() {
    Random, delay, 50, 200
    Sleep, %delay%
}

;═══ 线程1：DoT 补挂（诅咒 > 痛苦 > 腐蚀 > 吸取生命 > 献祭）═══
a1:
loop
{
    cCurse:=GetColor(CURSE_X,CURSE_Y)
    if (ColorNear(cCurse, C_CURSE_RED) or ColorNear(cCurse, C_CURSE_OFF))
    {
        LogDecide("CURSE", cCurse, "press " K_CURSE)
        RandomDelay()
        SafeSend(K_CURSE)
        Sleep, 800        ; 等施法/公共CD，防连按
    }
    else
    {
        cBane:=GetColor(BANE_X,BANE_Y)
        if (ColorNear(cBane, C_BANE_RED) or ColorNear(cBane, C_BANE_OFF))
        {
            LogDecide("BANE", cBane, "press " K_BANE)
            RandomDelay()
            SafeSend(K_BANE)
            Sleep, 800
        }
        else
        {
            cCorr:=GetColor(CORR_X,CORR_Y)
            if (ColorNear(cCorr, C_CORR_RED) or ColorNear(cCorr, C_CORR_OFF))
            {
                LogDecide("CORR", cCorr, "press " K_CORR)
                RandomDelay()
                SafeSend(K_CORR)
                Sleep, 800
            }
            else
            {
                cSiphon:=GetColor(SIPHON_X,SIPHON_Y)
                if (ColorNear(cSiphon, C_SIPHON_RED) or ColorNear(cSiphon, C_SIPHON_OFF))
                {
                    LogDecide("SIPHON", cSiphon, "press " K_SIPHON)
                    RandomDelay()
                    SafeSend(K_SIPHON)
                    Sleep, 800
                }
                else
                {
                    cImmo:=GetColor(IMMO_X,IMMO_Y)
                    if (ColorNear(cImmo, C_IMMO_RED) or ColorNear(cImmo, C_IMMO_OFF))
                    {
                        LogDecide("IMMO", cImmo, "press " K_IMMO)
                        RandomDelay()
                        SafeSend(K_IMMO)
                        Sleep, 800
                    }
                }
            }
        }
    }
    Sleep, 60
}
return

;═══ 线程2：备用（厄运/元素切换、宠物指令等，需要时仿 a1 写）═══
a2:
loop
{
    Sleep, 500
}
return

;═══ 线程3：暗影箭填充（五个 DoT 全部绿=在位 → 按）═══
a3:
loop
{
    if (ColorNear(GetColor(CURSE_X,CURSE_Y), C_CURSE_ON)
        and ColorNear(GetColor(BANE_X,BANE_Y), C_BANE_ON)
        and ColorNear(GetColor(CORR_X,CORR_Y), C_CORR_ON)
        and ColorNear(GetColor(SIPHON_X,SIPHON_Y), C_SIPHON_ON)
        and ColorNear(GetColor(IMMO_X,IMMO_Y), C_IMMO_ON))
    {
        LogDecide("FILLER", "all-green", "press " K_FILLER)
        RandomDelay()
        SafeSend(K_FILLER)
        Sleep, 600         ; 接近公共CD节奏；怕与 a1 抢 GCD 就调大
    }
    Sleep, 50
}
return

;═══ 线程4：血线 → 治疗石/药水 ═══
a4:
loop
{
    cPot:=GetColor(POT_X,POT_Y)
    if ColorNear(cPot, C_POT)
    {
        LogDecide("POT", cPot, "press " K_STONE)
        RandomDelay()
        SafeSend(K_STONE)
    }
    Sleep, 100
}
return

;═══ F10 取色（颜色对比片段直接进剪贴板，坐标看提示框）═══
F10::
    MouseGetPos, mouseX, mouseY
    PixelGetColor, color, %mouseX%, %mouseY%, RGB
    Clipboard = (%mouseX%,%mouseY%)=="%color%"
    ToolTip, %mouseX%，%mouseY% 颜色是：%color%`n已复制到剪贴板，粘贴到配置区`n5秒后自动消失
    Sleep 3000
    ToolTip
return

GetColor(x,y)
{
    PixelGetColor, color, x, y, RGB
    StringRight, color, color, 10
    return color
}

; 通道级容差比对：两色 RGB 每通道差值都 <= COLOR_VAR 视为相等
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

; v1 的 "0xFF"+0 不做十六进制换算（实测恒为 0），必须手动 nibble 解析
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

; 发键守卫：SEND_GUARD 非空时，目标窗口不在前台就不发
SafeSend(k)
{
    global SEND_GUARD
    if (SEND_GUARD != "")
        if !WinActive(SEND_GUARD)
            return false
    Send, {%k%}
    return true
}

; 决策日志：slot/颜色/动作 一行一条，验收脚本读这个对账
LogDecide(slot, color, act)
{
    global LOG_MODE, LOG_FILE
    if (LOG_MODE != 1)
        return
    FileAppend, % A_Now . "|" . slot . "|" . color . "|" . act . "`n", %LOG_FILE%
}