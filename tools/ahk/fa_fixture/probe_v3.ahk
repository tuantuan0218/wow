#NoEnv
CoordMode, Pixel, Screen
DllCall("SetProcessDPIAware")
SetWorkingDir, %A_ScriptDir%
; v0.4.4（PR#11 复审致命1整改）：取色点=色块中心（块 i=[100+46(i-1),+40)，中心 120+46(i-1)）
out := "TARGET=" . Pix(120,120) . "`n"
out .= "CURSE=" . Pix(166,120) . "`n"
out .= "CORR=" . Pix(212,120) . "`n"
out .= "BANE=" . Pix(258,120) . "`n"
out .= "SIPHON=" . Pix(304,120) . "`n"
out .= "NFALL=" . Pix(350,120) . "`n"
out .= "TORMENT=" . Pix(396,120) . "`n"
out .= "MANA=" . Pix(442,120) . "`n"
out .= "HP=" . Pix(488,120) . "`n"
out .= "MULTI=" . Pix(534,120) . "`n"
out .= "PET=" . Pix(580,120) . "`n"
FileDelete, probe_out.txt
FileAppend, %out%, probe_out.txt
ExitApp

Pix(x, y) {
    PixelGetColor, c, x, y, RGB
    StringRight, c, c, 10
    return c
}
