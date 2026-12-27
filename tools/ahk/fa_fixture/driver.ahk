#NoEnv
#SingleInstance Off
SendMode, Input
SetKeyDelay, -1
k = %1%
if (k = "ADD")
    Send, {NumpadAdd}
if (k = "SUB")
    Send, {NumpadSub}
Sleep, 200