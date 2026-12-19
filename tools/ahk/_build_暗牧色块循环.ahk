;@Ahk2Exe-SetName SpriestColorLoop
;@Ahk2Exe-SetDescription Color-Block Rotation Macro (wow repo skeleton)
;@Ahk2Exe-SetVersion 0.1.0.0
;@Ahk2Exe-SetOrigFilename SpriestColorLoop.exe
#NoEnv
#NoTrayIcon
#SingleInstance force
SetKeyDelay, -1

;════════════════════════════════════════════════════════════
; 暗牧色块循环 v0.1（照「随机延迟版」模板）
; 用法：FA 图标摆固定位置 → F10 逐个取色 → 填进下面配置区
;       NumpadAdd 启动 / NumpadSub 关闭 / F10 取色 / F10 同款
; 底部需粘贴「随机延迟版ahk.ahk」的 FindText 整段库（F10 下面那句以下）
;════════════════════════════════════════════════════════════

;═══ 配置区：F10 取色后填这里 ═══
; —— 图标采样点（屏幕绝对坐标，鼠标放图标中心按 F10）——
PAIN_X:=1722,    PAIN_Y:=904      ; 痛 图标中心
PLAGUE_X:=1719,  PLAGUE_Y:=897    ; 瘟疫 图标中心
EMBRACE_X:=1723, EMBRACE_Y:=910   ; 拥抱 图标中心
MB_X:=1728,      MB_Y:=959        ; 心爆 图标中心

; —— 颜色（F10 取色值，配合你在 FA 里配的颜色档位）——
; 建议档位：在位=绿色 / 剩余短=红色 / 缺失=黑色（FA 条件变色）
C_PAIN_RED:="0xFF0000"       ; 痛=红（该补了）
C_PAIN_OFF:="0x000000"       ; 痛=黑（没了，该补）
C_PLAGUE_RED:="0xFF0000"     ; 瘟疫=红
C_PLAGUE_OFF:="0x000000"     ; 瘟疫=黑
C_EMBRACE_OFF:="0x000000"    ; 拥抱=黑（没了，该补）
C_MB_READY:="0x00FF00"       ; 心爆=绿（CD 好）

; —— 键位（改成你实际的施法键）——
K_PAIN:="8"          ; 补痛
K_PLAGUE:="9"        ; 补瘟疫
K_EMBRACE:="0"       ; 补拥抱
K_MB:="8"            ; 心爆
K_POTION:="0"        ; 药水（a4 保留）

;—— 颜色比较容差（采样点有反锯齿时放宽，0=精确匹配）——
COLOR_VAR:=20

;----------- 以下代码初始化线程和参数，不要动 ---------------------------
Label=%1%
if (Label!="")
{
    Suspend, On
    if IsLabel(Label)
        Gosub, %Label%
    ExitApp
}
Menu, Tray, Icon
Class Thread
{
    __New(Label)
    {
        if (A_IsCompiled)
            Run, "%A_ScriptFullPath%" /f "%Label%",,, pid
        else
            Run, "%A_AhkPath%" /f "%A_ScriptFullPath%" "%Label%",,, pid
        this.pid:=pid
    }
    __Delete()
    {
        Process, Close, % this.pid
    }
}
;------------------- 以上代码不要动 ---------------------------

NumpadAdd::
    if (a:=!a)
    {
        aaa1:=new Thread("a1")
        aaa2:=new Thread("a2")
        aaa3:=new Thread("a3")
        aaa4:=new Thread("a4")
        SetTimer, TagCX, 0
    }
Return

NumpadSub::
    aaa1:=""
    aaa2:=""
    aaa3:=""
    aaa4:=""
    SetTimer, TagCX, off
Return

RandomDelay() {
    Random, delay, 50, 200
    Sleep, %delay%
}

;═══ 线程1：DoT 补挂（痛 > 瘟疫 > 拥抱）═══
a1:
loop
{
    TagCX:
    {
        ; 痛：红（剩余短）或黑（缺失）→ 补
        if (GetColor(PAIN_X,PAIN_Y) == C_PAIN_RED)
            or (GetColor(PAIN_X,PAIN_Y) == C_PAIN_OFF)
        {
            RandomDelay()
            Send {%K_PAIN%}
            Sleep, 800        ; 等施法/公共CD，防连按
        }
        ; 瘟疫：红或黑 → 补
        else if (GetColor(PLAGUE_X,PLAGUE_Y) == C_PLAGUE_RED)
            or (GetColor(PLAGUE_X,PLAGUE_Y) == C_PLAGUE_OFF)
        {
            RandomDelay()
            Send {%K_PLAGUE%}
            Sleep, 800
        }
        ; 拥抱：黑 → 补
        else if (GetColor(EMBRACE_X,EMBRACE_Y) == C_EMBRACE_OFF)
        {
            RandomDelay()
            Send {%K_EMBRACE%}
            Sleep, 800
        }
    }
}
return

;═══ 线程2：备用（灭斩杀 / 星辰鞭子，需要时仿上面写）═══
a2:
loop
{
    Sleep, 500
}
return

;═══ 线程3：心爆（CD 好=绿 → 按）═══
a3:
loop
{
    if (GetColor(MB_X,MB_Y) == C_MB_READY)
    {
        RandomDelay()
        Send {%K_MB%}
        Sleep, 500         ; 按完图标会转暗，天然防抖
    }
    Sleep, 50
}
return

;═══ 线程4：药水/大红（保留猎人版）═══
a4:
loop
{
    if (GetColor(1728,959)=="0xCD180F")    ; ← 改成你的药水血线检测点
    {
        RandomDelay()
        Send {%K_POTION%}
    }
    Sleep, 100
}
return

;═══ F10 取色（照抄，颜色直接进剪贴板）═══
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
    StringRight color,color,10
    return color
}

; ═══════════════════════════════════════════════════════════
; 从这里开始：把「随机延迟版ahk.ahk」的 FindText 整段库
; （; -----------------以下代码为图像识别的底层逻辑代码 以下）
; 全部复制粘贴到本文件末尾。切勿删除。
; ═══════════════════════════════════════════════════════════
