#Requires AutoHotkey v2.0.19
#SingleInstance Ignore

;@Ahk2Exe-SetName KeyRepeat
;@Ahk2Exe-SetDescription Personal Key Repeat Utility
;@Ahk2Exe-SetVersion 1.0.0.0
;@Ahk2Exe-SetOrigFilename KeyRepeat.exe
;@Ahk2Exe-SetCopyright Personal project - all rights reserved

; ============================================================
; KeyRepeat — 单键连发辅助（绿色、无安装、无网络、无持久化、普通用户权限）
; 行为模型：按切换键开启 → 以固定间隔重复发送同一按键 → 失焦自动停止。
; 技能选择由游戏内宏决定，本工具不做任何决策，行为等价于高频手按。
; ============================================================

AppName    := "KeyRepeat"
ConfigPath := A_ScriptDir "\config.ini"
Running    := false
ConfigOK   := true

; ---------- config ----------
DefaultConfig() {
    global ConfigPath
    IniWrite(1, ConfigPath, "General", "ConfigVersion")
    IniWrite(0, ConfigPath, "General", "StartEnabled")
    IniWrite(1, ConfigPath, "General", "ShowTray")
    IniWrite(1, ConfigPath, "General", "FocusLossStop")
    IniWrite("Wow.exe", ConfigPath, "Spam", "TargetExe")
    IniWrite("F8", ConfigPath, "Spam", "ToggleKey")
    IniWrite("F12", ConfigPath, "Spam", "PanicKey")
    IniWrite("1", ConfigPath, "Spam", "RepeatKey")
    IniWrite(45, ConfigPath, "Spam", "IntervalMs")
    IniWrite(1, ConfigPath, "Logging", "Enabled")
    IniWrite(1024, ConfigPath, "Logging", "MaxSizeKB")
    IniWrite(3, ConfigPath, "Logging", "KeepFiles")
}

ReadBoundedInt(section, key, fallback, minVal, maxVal) {
    global ConfigPath
    try {
        raw := IniRead(ConfigPath, section, key, fallback)
        if !IsInteger(raw)
            return fallback
        value := Integer(raw)
        return (value >= minVal && value <= maxVal) ? value : fallback
    } catch {
        return fallback
    }
}

if !FileExist(ConfigPath) {
    DefaultConfig()
}

LogEnabled    := ReadBoundedInt("Logging", "Enabled", 1, 0, 1)
MaxLogKB      := ReadBoundedInt("Logging", "MaxSizeKB", 1024, 64, 10240)
StartEnabled  := ReadBoundedInt("General", "StartEnabled", 0, 0, 1)
ShowTray      := ReadBoundedInt("General", "ShowTray", 1, 0, 1)
FocusLossStop := ReadBoundedInt("General", "FocusLossStop", 1, 0, 1)
IntervalMs    := ReadBoundedInt("Spam", "IntervalMs", 45, 20, 500)
TargetExe     := Trim(IniRead(ConfigPath, "Spam", "TargetExe", "Wow.exe"))
ToggleKey     := Trim(IniRead(ConfigPath, "Spam", "ToggleKey", "F8"))
PanicKey      := Trim(IniRead(ConfigPath, "Spam", "PanicKey", "F12"))
RepeatKey     := Trim(IniRead(ConfigPath, "Spam", "RepeatKey", "1"))

; ---------- logging ----------
WriteLog(level, message) {
    global LogEnabled, MaxLogKB
    if !LogEnabled
        return
    try {
        dir := A_ScriptDir "\logs"
        if !DirExist(dir)
            DirCreate(dir)
        path := dir "\app.log"
        if FileExist(path) && FileGetSize(path) >= MaxLogKB * 1024
            FileMove(path, dir "\app.1.log", true)
        stamp := FormatTime(A_Now, "yyyy-MM-dd HH:mm:ss")
        message := StrReplace(message, "`r", " ")
        message := StrReplace(message, "`n", " ")
        FileAppend(stamp " [" level "] " message "`r`n", path, "UTF-8")
    } catch {
        ; 日志故障不导致崩溃
    }
}

; ---------- state ----------
StartRepeat() {
    global Running, IntervalMs, TargetExe, RepeatKey, AppName
    Running := true
    SetTimer(SendTick, IntervalMs)
    A_IconTip := AppName " - Running (" RepeatKey "@" IntervalMs "ms -> " TargetExe ")"
    WriteLog("INFO", "State changed: running")
}

StopRepeat(silent := false) {
    global Running, AppName
    Running := false
    SetTimer(SendTick, 0)
    A_IconTip := AppName " - Stopped"
    if !silent
        WriteLog("INFO", "State changed: stopped")
}

ToggleRun(*) {
    global Running, ConfigOK
    if !ConfigOK {
        WriteLog("ERROR", "Toggle refused: config invalid")
        return
    }
    Running ? StopRepeat() : StartRepeat()
}

SendTick(*) {
    global Running, FocusLossStop, TargetExe, RepeatKey
    if !Running
        return
    if (FocusLossStop && !WinActive("ahk_exe " TargetExe)) {
        StopRepeat()
        WriteLog("INFO", "Focus lost -> auto stop")
        return
    }
    Send("{" RepeatKey "}")
}

PanicStop(*) {
    WriteLog("INFO", "Panic pressed -> exit")
    ExitApp
}

MenuExit(*) {
    WriteLog("INFO", "Exit from tray menu")
    ExitApp
}

; ---------- lifecycle ----------
HandleExit(reason, code) {
    WriteLog("INFO", "Exit reason=" reason " code=" code)
    return 0
}

HandleError(err, *) {
    try WriteLog("ERROR", "Unhandled error at line " err.Line ": " err.Message)
    ExitApp(1)
}

OnExit(HandleExit)
OnError(HandleError)

; ---------- input validation ----------
if (RepeatKey = "" || InStr(RepeatKey, "{") || InStr(RepeatKey, "}")) {
    WriteLog("ERROR", "Invalid RepeatKey: " RepeatKey)
    ConfigOK := false
}
if (TargetExe = "" || InStr(TargetExe, "\") || InStr(TargetExe, "/")) {
    WriteLog("ERROR", "Invalid TargetExe: " TargetExe)
    ConfigOK := false
}

try
    Hotkey(ToggleKey, ToggleRun)
catch Error as err {
    WriteLog("ERROR", "ToggleKey invalid: " err.Message)
    ConfigOK := false
}

try
    Hotkey(PanicKey, PanicStop)
catch Error as err {
    WriteLog("ERROR", "PanicKey invalid: " err.Message)
    ConfigOK := false
}

; ---------- tray ----------
A_TrayMenu.Add()
A_TrayMenu.Add("Toggle", ToggleRun)
A_TrayMenu.Add("Exit", MenuExit)
A_IconTip := AppName " - Stopped"
if !ShowTray
    A_IconHidden := true

; ---------- boot ----------
if (ConfigOK && StartEnabled) {
    WriteLog("INFO", "Application started (auto-start enabled)")
    StartRepeat()
} else {
    WriteLog("INFO", "Application started (stopped state)")
}
