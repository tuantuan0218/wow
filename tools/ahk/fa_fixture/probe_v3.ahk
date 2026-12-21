#NoEnv
CoordMode, Pixel, Screen
DllCall("SetProcessDPIAware")
SetWorkingDir, %A_ScriptDir%
out := "TARGET=" . Pix(140,120) . "`n"
out .= "CURSE=" . Pix(186,120) . "`n"
out .= "CORR=" . Pix(232,120) . "`n"
out .= "BANE=" . Pix(278,120) . "`n"
out .= "SIPHON=" . Pix(324,120) . "`n"
out .= "NFALL=" . Pix(370,120) . "`n"
out .= "TORMENT=" . Pix(416,120) . "`n"
out .= "MANA=" . Pix(462,120) . "`n"
out .= "HP=" . Pix(508,120) . "`n"
out .= "MULTI=" . Pix(554,120) . "`n"
out .= "PET=" . Pix(600,120) . "`n"
FileDelete, probe_out.txt
FileAppend, %out%, probe_out.txt
ExitApp

Pix(x, y) {
    PixelGetColor, c, x, y, RGB
    StringRight, c, c, 10
    return c
}
