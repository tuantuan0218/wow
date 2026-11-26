# -*- coding: utf-8 -*-
# uia_buttons.py — 枚举战网窗口内的可点元素（UIA）
# 用法: python tools/uia_buttons.py <pid> [名称过滤]
import ctypes, sys, subprocess, re

PID = int(sys.argv[1])
FILT = sys.argv[2] if len(sys.argv) > 2 else ''

ps = '''
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes | Out-Null
$root = [System.Windows.Automation.AutomationElement]::RootElement
$cond = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::ProcessIdProperty, %PID%)
$win = $root.FindFirst([System.Windows.Automation.TreeScope]::Children, $cond)
if (-not $win) { Write-Output 'NO-WINDOW'; exit }
$all = $win.FindAll([System.Windows.Automation.TreeScope]::Descendants,
    [System.Windows.Automation.Condition]::TrueCondition)
foreach ($e in $all) {
    try {
        $n = $e.Current.Name
        if (-not $n) { continue }
        $ct = $e.Current.ControlType.ProgrammaticName
        $r = $e.Current.BoundingRectangle
        $en = $e.Current.IsEnabled
        Write-Output ("{0} | {1} | on={2} | ({3},{4}) {5}x{6}" -f $ct, $n, $en, [int]$r.X, [int]$r.Y, [int]$r.Width, [int]$r.Height)
    } catch {}
}
'''.replace('%PID%', str(PID))
out = subprocess.run(['powershell', '-NoProfile', '-STA', '-Command', ps],
                     capture_output=True, text=True, timeout=120, encoding='utf-8', errors='replace')
lines = out.stdout.splitlines()
if FILT:
    pat = re.compile(FILT)
    lines = [l for l in lines if pat.search(l)]
for l in lines:
    print(l)
if out.stderr.strip():
    print('[stderr]', out.stderr.strip()[:300])
