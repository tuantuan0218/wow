#NoEnv
CoordMode, Pixel, Screen
DllCall("SetProcessDPIAware")
SetWorkingDir, %A_ScriptDir%
out := "CURSE=" . Pix(140,150) . "`n"
out .= "BANE=" . Pix(220,150) . "`n"
out .= "CORR=" . Pix(300,150) . "`n"
out .= "SIPHON=" . Pix(140,240) . "`n"
out .= "IMMO=" . Pix(220,240) . "`n"
out .= "POT=" . Pix(300,240) . "`n"
FileDelete, probe_out.txt
FileAppend, %out%, probe_out.txt
ExitApp

Pix(x, y) {
    PixelGetColor, c, x, y, RGB
    StringRight, c, c, 10
    return c
}