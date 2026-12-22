#NoEnv
#NoTrayIcon
#SingleInstance Off
SetTitleMatchMode, 2
DllCall("SetProcessDPIAware")

; KEY_ECHO: logs digit hotkeys 0-9 + Tab into ..\run\keys.log, keeps itself active. (PR#11 fix #1)
SetWorkingDir, %A_ScriptDir%
logFile := "..\run\keys.log"
FileDelete, %logFile%
FileAppend, ECHO_UP`n, %logFile%
Gui, -Caption +ToolWindow +AlwaysOnTop
Gui, Color, 101010
Gui, Add, Text, cWhite, KEY_ECHO listening 0-9 + Tab
Gui, Show, x900 y100 w300 h120, KEY_ECHO
SetTimer, Reassert, 400
return

Reassert:
    if !WinActive("KEY_ECHO")
        WinActivate, KEY_ECHO
return

0::
1::
2::
3::
4::
5::
6::
7::
8::
9::
Tab::
    FileAppend, KEY:%A_ThisHotkey%|%A_TickCount%`n, %logFile%
return
