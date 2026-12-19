# bridge.ps1 — 模型-游戏桥：截屏(眼) / 键鼠注入(手)
# 用法：bridge.ps1 snap <保存路径>  |  bridge.ps1 click <x> <y> [left|right] [-fg]
#       bridge.ps1 key <VK码> [-fg]  |  bridge.ps1 type <ASCII文本> [-fg]  |  bridge.ps1 rect
param(
    [Parameter(Position=0)][string]$cmd = 'rect',
    [Parameter(Position=1)][string]$a1,
    [int]$x, [int]$y,
    [string]$btn = 'right',
    [switch]$fg,
    [string]$path,
    [string]$proc = 'Wow'
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
if (-not ('BW' -as [type])) {
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class BW {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint dx, uint dy, uint d, UIntPtr e);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte sc, uint f, UIntPtr e);
  [DllImport("user32.dll")] public static extern short VkKeyScan(char ch);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
}
"@
}
[void][BW]::SetProcessDPIAware()
$wow = Get-Process $proc -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $wow) { Write-Output "NOWOW:$proc"; exit 1 }
$h = $wow.MainWindowHandle
$r = New-Object BW+RECT
[void][BW]::GetWindowRect($h, [ref]$r)
$w = $r.R - $r.L; $ht = $r.B - $r.T
Write-Output ("RECT {0} {1} {2} {3}  ({4}x{5})" -f $r.L, $r.T, $r.R, $r.B, $w, $ht)

function Focus-Wow {
    [void][BW]::SetForegroundWindow($h)
    Start-Sleep -Milliseconds 400
}
function RawKey([byte]$vk) {
    [BW]::keybd_event($vk, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 45
    [BW]::keybd_event($vk, 0, 2, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 45
}

switch ($cmd) {
    'rect' { }
    'restore' {
        [void][BW]::ShowWindow($h, 9)
        Start-Sleep -Milliseconds 500
        [void][BW]::SetForegroundWindow($h)
        Start-Sleep -Milliseconds 300
        [void][BW]::GetWindowRect($h, [ref]$r)
        Write-Output ("RESTORED {0} {1} {2} {3}" -f $r.L, $r.T, $r.R, $r.B)
    }
    'snap' {
        $bmp = New-Object System.Drawing.Bitmap($w, $ht)
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $g.CopyFromScreen($r.L, $r.T, 0, 0, $bmp.Size)
        $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
        $g.Dispose(); $bmp.Dispose()
        Write-Output ("SAVED {0} {1}x{2}" -f $path, $w, $ht)
    }
    'click' {
        if ($fg) { Focus-Wow }
        [void][BW]::SetCursorPos($x, $y)
        Start-Sleep -Milliseconds 150
        $down = 0x0008; $up = 0x0010
        if ($btn -eq 'left') { $down = 0x0002; $up = 0x0004 }
        [BW]::mouse_event($down, 0, 0, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 70
        [BW]::mouse_event($up, 0, 0, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 150
        Write-Output ("CLICKED {0} {1} {2}" -f $btn, $x, $y)
    }
    'key' {
        if ($fg) { Focus-Wow }
        RawKey ([byte]($a1 -as [int]))
        Write-Output "KEY $a1"
    }
    'type' {
        if ($fg) { Focus-Wow }
        RawKey 0x0D
        Start-Sleep -Milliseconds 300
        foreach ($ch in $a1.ToCharArray()) {
            $res = [BW]::VkKeyScan($ch)
            if ($res -eq -1) { Write-Output "SKIP-CHAR $ch"; continue }
            $vk = [byte]($res -band 0xFF)
            $shift = ($res -shr 8) -band 1
            if ($shift) { [BW]::keybd_event(0x10, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 30 }
            RawKey $vk
            if ($shift) { [BW]::keybd_event(0x10, 0, 2, [UIntPtr]::Zero); Start-Sleep -Milliseconds 30 }
        }
        Start-Sleep -Milliseconds 300
        RawKey 0x0D
        Write-Output "TYPED $a1"
    }
}
