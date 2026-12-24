#NoEnv
#NoTrayIcon
#SingleInstance Off
SetTitleMatchMode, 2
DllCall("SetProcessDPIAware")
SetWorkingDir, %A_ScriptDir%

; Reactive signal fixture v3.2: 11 solid windows + closed-loop reactions.
; - states_signal.txt drives the BASE color of each block (harness scenarios)
; - ..\run\keys.log drives REACTIONS (simulating the addon booking casts):
;     KEY:1 -> CURSE green   KEY:2 -> CORR green    KEY:3 -> BANE green
;     KEY:4 -> SIPHON green  KEY:5 -> TORMENT cyan 3s -> back
;     KEY:6 -> NFALL black (proc consumed)          KEY:7 -> MANA black
;     KEY:8/9 -> HP black                           KEY:0 -> nothing
statesFile := "states_signal.txt"
keysFile := "..\run\keys.log"

names := "TARGET,CURSE,CORR,BANE,SIPHON,NFALL,TORMENT,MANA,HP,MULTI,PET"
Loop, Parse, names, `,
{
    idx := A_Index
    if (idx = 1)
        x := 100
    else
        x := 100 + 46 * (idx - 1)
    Gui, %idx%:-Caption +ToolWindow +AlwaysOnTop
    Gui, %idx%:Color, 050505
    Gui, %idx%:Show, x%x% y100 w40 h40, FAWS_%A_LoopField%
    CtrlIdx%A_LoopField% := idx
    base%A_LoopField% := "050505"
    ov%A_LoopField% := ""
}

FileDelete, fixture_ready.txt
FileDelete, fixture.log
FileAppend, ready, fixture_ready.txt
last := ""
lastKeyContent := ""
tormentUntil := 0
tick := 0
SetTimer, Poll, 100
return

Poll:
    tick := tick + 1
    if (mod(tick, 10) = 0)
        FileAppend, tick`n, fixture.log
    if (tormentUntil > 0 && tick > tormentUntil)
    {
        tormentUntil := 0
        ovTORMENT := ""
        PaintSlot("TORMENT", baseTORMENT)
    }
    KeyReact()
    state := ""
    FileRead, state, %statesFile%
    if (state != last)
    {
        last := state
        ApplyBase(state)
    }
return

ApplyBase:
return

PaintSlot(key, hex)
{
    global
    gi := CtrlIdx%key%
    Gui, %gi%:Color, %hex%
    FileAppend, paint %key%=%hex%`n, fixture.log
}

ApplyBase(state)
{
    global
    Loop, Parse, state, `n, `r
    {
        line := A_LoopField
        p := InStr(line, "=")
        if (p = 0)
            continue
        name := SubStr(line, 1, p - 1)
        val := SubStr(line, p + 1)
        hex := HexOf(val)
        base%name% := hex
        ov%name% := ""
        gi := CtrlIdx%name%
        Gui, %gi%:Color, %hex%
        FileAppend, base %name%=%val%`n, fixture.log
    }
}

KeyReact()
{
    global
    content := ""
    FileRead, content, %keysFile%
    if (content = lastKeyContent)
        return
    Loop, Parse, content, `n, `r
    {
        line := A_LoopField
        if (line = "" or InStr(lastKeyContent, line))
            continue
        if (SubStr(line, 1, 4) != "KEY:")
            continue
        n := SubStr(line, 5, 1)
        FileAppend, react KEY:%n%`n, fixture.log
        if (n = "1")
        {
            ovCURSE := "00FF00"
            PaintSlot("CURSE", ovCURSE)
        }
        else if (n = "2")
        {
            ovCORR := "00FF00"
            PaintSlot("CORR", ovCORR)
        }
        else if (n = "3")
        {
            ovBANE := "00FF00"
            PaintSlot("BANE", ovBANE)
        }
        else if (n = "4")
        {
            ovSIPHON := "00FF00"
            PaintSlot("SIPHON", ovSIPHON)
        }
        else if (n = "5")
        {
            ovTORMENT := "00E5E5"
            tormentUntil := tick + 30
            PaintSlot("TORMENT", ovTORMENT)
        }
        else if (n = "6")
        {
            ovNFALL := "050505"
            PaintSlot("NFALL", ovNFALL)
        }
        else if (n = "7")
        {
            ovMANA := "050505"
            PaintSlot("MANA", ovMANA)
        }
        else if (n = "8" or n = "9")
        {
            ovHP := "050505"
            PaintSlot("HP", ovHP)
        }
    }
    lastKeyContent := content
}

HexOf(val)
{
    if (val = "GREEN")
        return "00FF00"
    if (val = "YELLOW")
        return "FFFF00"
    if (val = "BLUE")
        return "2659FF"
    if (val = "CYAN")
        return "00E5E5"
    if (val = "RED")
        return "FF0D0D"
    if (val = "ORANGE")
        return "FF8000"
    if (val = "MAGENTA")
        return "FF00FF"
    return "050505"
}
