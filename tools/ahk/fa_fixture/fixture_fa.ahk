#NoEnv
#NoTrayIcon
#SingleInstance Off
SetTitleMatchMode, 2
DllCall("SetProcessDPIAware")
SetWorkingDir, %A_ScriptDir%

; Six borderless 60x60 windows, solid background = pixel color.
; Centers: CURSE(140,150) BANE(220,150) CORR(300,150) SIPHON(140,240) IMMO(220,240) POT(300,240)
statesFile := "states.txt"
FileDelete, fixture_ready.txt
FileDelete, fixture.log
FileAppend, up`n, fixture.log

names := "CURSE,BANE,CORR,SIPHON,IMMO,POT"
xs := "110,190,270,110,190,270"
ys := "120,120,120,210,210,210"
Loop, Parse, names, `,
{
    idx := A_Index
    x := SubStr(xs, InStr(xs, ",",, 0, idx-1) + 1, 3)
    x := RegExReplace(x, ",.*$")
    if (idx = 1)
        x := 110
    if (idx = 2)
        x := 190
    if (idx = 3)
        x := 270
    if (idx = 4)
        x := 110
    if (idx = 5)
        x := 190
    if (idx = 6)
        x := 270
    if (idx <= 3)
        y := 120
    else
        y := 210
    Gui, %idx%:-Caption +ToolWindow +AlwaysOnTop
    Gui, %idx%:Color, 000000
    Gui, %idx%:Show, x%x% y%y% w60 h60, FA_%A_LoopField%
    CtrlIdx%A_LoopField% := idx
}
FileAppend, ready, fixture_ready.txt
last := ""
tick := 0
SetTimer, Poll, 100
return

Poll:
    tick := tick + 1
    if (mod(tick, 10) = 0)
        FileAppend, tick`n, fixture.log
    state := ""
    FileRead, state, %statesFile%
    if (state != last)
    {
        last := state
        ApplyAll(state)
    }
return

ApplyAll(state) {
    Loop, Parse, state, `n, `r
    {
        line := A_LoopField
        p := InStr(line, "=")
        if (p = 0)
            continue
        name := SubStr(line, 1, p - 1)
        val := SubStr(line, p + 1)
        hex := "000000"
        if (val = "RED")
            hex := "FF0000"
        else if (val = "GREEN")
            hex := "00FF00"
        gi := CtrlIdx%name%
        Gui, %gi%:Color, %hex%
        FileAppend, apply %name%=%val% gui%gi% el=%ErrorLevel%`n, fixture.log
    }
}
