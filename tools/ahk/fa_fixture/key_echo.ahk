#NoEnv
#NoTrayIcon
#SingleInstance Off
SetTitleMatchMode, 2
DllCall("SetProcessDPIAware")
SetWorkingDir, %A_ScriptDir%
logFile := "..\run\keys.log"
FileDelete, %logFile%
FileAppend, ECHO_UP`n, %logFile%
Gui, -Caption +ToolWindow +AlwaysOnTop
Gui, Color, 101010
Gui, Add, Text, cWhite, KEY_ECHO listening 1-7
Gui, Show, x900 y100 w300 h120, KEY_ECHO
SetTimer, Reassert, 400
return

Reassert:
    if !WinActive("KEY_ECHO")
        WinActivate, KEY_ECHO
return

1::
2::
3::
4::
5::
6::
7::
    FileAppend, KEY:%A_ThisHotkey%|%A_TickCount%`n, %logFile%
return
