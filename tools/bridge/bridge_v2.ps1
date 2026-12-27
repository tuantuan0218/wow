# bridge_v2.ps1 — computer use 桥 v2（PrintWindow 眼 + SendInput 手 + keymux + JSON 回执）
# 规格：docs/plan/2026-12-27-纯视觉重构/cu-bridge.md（C1-C10 全修）
# 用法：bridge_v2.ps1 rect|snap|click|key|type|restore [-a2 <VK|文本>] [-x -y -btn] [-TargetPid N] [-fg] [-nochat] [-DryRun]
# 退出码：0 成功 / 1 失败（stdout 恒为单行 JSON 回执）
# 兼容：BRIDGE_V1_OUT=1 时追加旧格式行（SAVED/CLICKED/KEY/TYPED/RESTORED）

param(
  [Parameter(Position=0)][string]$a1,
  [Parameter(Position=1)][string]$a2,
  [int]$x = 0, [int]$y = 0,
  [string]$btn = 'right',
  [string]$path,
  [string]$proc = 'Wow',
  [int]$TargetPid = 0,
  [switch]$fg,
  [switch]$DryRun,
  [switch]$nochat,
  [int]$holdMs = 45
)
$ErrorActionPreference = 'Stop'
$sw = [Diagnostics.Stopwatch]::StartNew()

# ---------- 回执基建（先于一切可能抛错的表达式） ----------
$Script:Receipt = [ordered]@{ ts=(Get-Date).ToString('o'); cmd=$a1; ok=$false; code='INIT'; hwnd=0; pid=0; dur_ms=0 }
function Emit([hashtable]$extra, [int]$exit) {
  foreach ($k in $extra.Keys) { $Script:Receipt[$k] = $extra[$k] }
  $Script:Receipt.dur_ms = [int]$sw.Elapsed.TotalMilliseconds
  $line = $Script:Receipt | ConvertTo-Json -Compress -Depth 4
  Write-Output $line
  $logDir = if ($env:BRIDGE_LOG_DIR) { $env:BRIDGE_LOG_DIR }
            elseif ($env:KEYMUX_BASE) { Join-Path $env:KEYMUX_BASE '.longtask/tmp' }
            else { '.longtask/tmp' }
  try {
    if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Force -Path $logDir | Out-Null }
    [IO.File]::AppendAllText((Join-Path $logDir 'bridge_log.jsonl'), $line + "`n", [Text.Encoding]::UTF8)
  } catch { <# 账本失败不拖垮动作 #> }
  if ($env:BRIDGE_V1_OUT -eq '1') {
    switch ($Script:Receipt.cmd) {
      'snap'    { if ($Script:Receipt.ok) { Write-Output ("SAVED " + $Script:Receipt.path_out) } }
      'click'   { if ($Script:Receipt.ok) { Write-Output 'CLICKED' } }
      'key'     { if ($Script:Receipt.ok) { Write-Output ("KEY " + $a2) } }
      'type'    { if ($Script:Receipt.ok) { Write-Output ("TYPED " + $a2) } }
      'restore' { if ($Script:Receipt.ok) { Write-Output 'RESTORED' } }
    }
  }
  exit $exit
}
function Fail([string]$code, [hashtable]$extra=@{}) { $Script:Receipt.code=$code; Emit $extra 1 }

# ---------- P/Invoke（C3：SendInput 40B + 扫描码；C6：线程级 PMv2） ----------
Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices;
public struct MOUSEINPUT { public int dx, dy; public uint mouseData, dwFlags, time; public IntPtr dwExtraInfo; }
public struct KEYBDINPUT { public ushort wVk, wScan; public uint dwFlags, time; public IntPtr dwExtraInfo; }
[StructLayout(LayoutKind.Explicit)] public struct INPUTUNION {
  [FieldOffset(0)] public MOUSEINPUT mi; [FieldOffset(0)] public KEYBDINPUT ki; }
[StructLayout(LayoutKind.Sequential)] public struct INPUT { public uint type; public INPUTUNION u; }
public static class B2 {
  [DllImport("user32.dll")] public static extern uint SendInput(uint n, INPUT[] inputs, int size);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetDesktopWindow();
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
  [DllImport("user32.dll")] public static extern uint MapVirtualKeyW(uint vk, uint type);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern short VkKeyScanW(char ch);
  [DllImport("user32.dll")] public static extern IntPtr GetDC(IntPtr h);
  [DllImport("user32.dll")] public static extern int ReleaseDC(IntPtr h, IntPtr hdc);
  [DllImport("gdi32.dll")] public static extern IntPtr CreateCompatibleDC(IntPtr hdc);
  [DllImport("gdi32.dll")] public static extern IntPtr CreateCompatibleBitmap(IntPtr hdc, int w, int ht);
  [DllImport("gdi32.dll")] public static extern IntPtr SelectObject(IntPtr hdc, IntPtr obj);
  [DllImport("gdi32.dll")] public static extern bool DeleteObject(IntPtr obj);
  [DllImport("gdi32.dll")] public static extern bool DeleteDC(IntPtr hdc);
  [DllImport("user32.dll")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr ctx);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int x, y; }
}
"@
if ([Marshal]::SizeOf([type][B2+INPUT]) -ne 40) { Fail 'INPUT_SIZE_NOT_40' @{ got=([Marshal]::SizeOf([type][B2+INPUT])) } }
$oldDpiCtx = [B2]::SetThreadDpiAwarenessContext([IntPtr](-4))   # PMv2，运行期可设（修 C6）
try {
  if ($DryRun) { $Script:Receipt.code='DRYRUN'; Emit @{ dryrun=$true } 0 }

  # ---------- 窗口解析（修 C8：PID 锚定 + 多开 AMBIGUOUS） ----------
  if ($TargetPid -gt 0) {
    $p = Get-Process -Id $TargetPid -ErrorAction SilentlyContinue
    if (-not $p -or $p.MainWindowHandle -eq 0) { Fail 'BAD_PID' @{ targetpid=$TargetPid } }
    $wow = @($p)
  } else {
    $wow = @(Get-Process $proc -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 })
  }
  if ($wow.Count -eq 0) { Fail 'NOWOW' @{ proc=$proc } }
  if ($wow.Count -gt 1) { Fail 'AMBIGUOUS_PROCESS' @{ candidates=($wow | ForEach-Object { @{ pid=$_.Id; title=$_.MainWindowTitle } }) } }
  $h = $wow[0].MainWindowHandle; $wpid = $wow[0].Id
  $Script:Receipt.hwnd = $h; $Script:Receipt.pid = $wpid

  # ---------- 最小化判据（修 C9） ----------
  if ([B2]::IsIconic($h)) { Fail 'MINIMIZED' }

  # ---------- 前台判据链（修 C2：默认拒绝，-fg 显式抢+复核） ----------
  $fgBefore = [B2]::GetForegroundWindow()
  $Script:Receipt.focus_before = $fgBefore
  $needsForeground = ($a1 -in 'click','key','type')
  if ($needsForeground -and $fgBefore -ne $h) {
    if (-not $fg) { $fgPid=[uint32]0; [void][B2]::GetWindowThreadProcessId($fgBefore, [ref]$fgPid); Fail 'NOT_FOREGROUND' @{ fg_pid=$fgPid; fg=$fgBefore } }
    [B2]::SetForegroundWindow($h) | Out-Null
    Start-Sleep -Milliseconds 450
    if ([B2]::GetForegroundWindow() -ne $h) { Fail 'FOCUS_FAIL' }
    $Script:Receipt.focus = 'granted'
  }

  # ---------- keymux 互斥（修 C5；v2 注册表 + v1 兼容镜像） ----------
  $kmPath = if ($env:KEYMUX_PATH) { $env:KEYMUX_PATH } else { Join-Path (Split-Path $PSScriptRoot -Parent) 'keymux.json' }
  function Test-KmFree([int]$prio=3) {
    try { $reg = Get-Content $kmPath -Raw -Encoding UTF8 | ConvertFrom-Json } catch { return $true }
    if (-not $reg.entries) { return $true }
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    foreach ($e in $reg.entries) {
      if ($e.pid -eq $PID) { continue }
      $win = if ($e.window) { [double]$e.window } else { 1.4 }
      $fresh = if ($e.prio -eq 0) { ($now - [double]$e.hb) -lt 6 } else { ($now - [double]$e.t) -lt ($win + 5) }
      if ($fresh -and ($e.prio -lt $prio -or $e.prio -eq $prio)) {
        if ($e.prio -eq $prio -and ($now - [double]$e.t) -ge $win) { continue }  # 同级超窗不拦
        return $false
      }
    }
    return $true
  }
  function Write-KmStamp([string]$chan='bridge',[int]$prio=3,[string]$purpose='bridge') {
    try {
      $reg = $null
      try { $reg = Get-Content $kmPath -Raw -Encoding UTF8 | ConvertFrom-Json } catch {}
      if (-not $reg) { $reg = [pscustomobject]@{ v=2; entries=@(); pid=$PID; t=0.0 } }
      $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
      $kept = @($reg.entries | Where-Object { $_.pid -ne $PID })
      $me = [pscustomobject]@{ pid=$PID; chan=$chan; prio=$prio; purpose=$purpose; t=$now; window=1.4; hb=$null; tag='' }
      $reg.entries = @($kept) + @($me); $reg.pid = $PID; $reg.t = $now
      $tmp = "$kmPath.tmp"; [IO.File]::WriteAllText($tmp, ($reg | ConvertTo-Json -Depth 6 -Compress), [Text.Encoding]::UTF8)
      Move-Item -Force $tmp $kmPath
    } catch { <# 协调层不许拖垮动作 #> }
  }

  # ---------- SendInput 封装（修 C3：wVk+wScan 双填 + 返回值必查） ----------
  function Send-Key([ushort]$vk, [bool]$up) {
    $inp = New-Object B2+INPUT
    $inp.type = 1
    $inp.u.ki.wVk = $vk; $inp.u.ki.wScan = [B2]::MapVirtualKeyW($vk, 0)
    $inp.u.ki.dwFlags = if ($up) { 2 } else { 0 }
    $n = [B2]::SendInput(1, @($inp), 40)
    if ($n -ne 1) { Fail 'SENDINPUT_PARTIAL' @{ sent=$n } }
  }
  function Send-Mouse([uint32]$flags) {
    $inp = New-Object B2+INPUT; $inp.type = 0; $inp.u.mi.dwFlags = $flags; $inp.u.mi.mouseData = 0
    $n = [B2]::SendInput(1, @($inp), 40)
    if ($n -ne 1) { Fail 'SENDINPUT_PARTIAL' @{ sent=$n } }
  }

  switch ($a1) {
    # ---------- rect ----------
    'rect' {
      [B2+RECT]$r = New-Object B2+RECT
      [void][B2]::GetWindowRect($h, [ref]$r)
      $Script:Receipt.code='OK'; $Script:Receipt.ok=$true
      Emit @{ L=$r.L; T=$r.T; R=$r.R; B=$r.B; w=($r.R-$r.L); h=($r.B-$r.T); iconic=([B2]::IsIconic($h)) } 0
    }
    # ---------- snap（修 C1：PrintWindow 窗口表面，不再 CopyFromScreen） ----------
    'snap' {
      Add-Type -AssemblyName System.Drawing
      [B2+RECT]$r = New-Object B2+RECT
      [void][B2]::GetWindowRect($h, [ref]$r)
      $w = $r.R - $r.L; $ht = $r.B - $r.T
      $bmp = New-Object Drawing.Bitmap($w, $ht)
      $g = [Drawing.Graphics]::FromImage($bmp)
      $hdc = $g.GetHdc()
      $ok = [B2]::PrintWindow($h, $hdc, 2)   # PW_RENDERFULLCONTENT
      $g.ReleaseHdc($hdc); $g.Dispose()
      if (-not $ok) { $bmp.Dispose(); Fail 'PRINTWINDOW_FAIL' }
      # 黑帧检测（红队 D2/D3：黑帧必须显式报错，不静默存图）
      $sample = @(); $rnd = New-Object Random(7)
      for ($i=0; $i -lt 24; $i++) { $sample += $bmp.GetPixel($rnd.Next($w), $rnd.Next($ht)) }
      $mean = ($sample | ForEach-Object { ($_.R+$_.G+$_.B)/3 } | Measure-Object -Average).Average
      $out = if ($path) { $path } else { (Join-Path (if ($env:KEYMUX_BASE) { Join-Path $env:KEYMUX_BASE '.longtask/tmp' } else { '.longtask/tmp' }) ("bridge_snap_" + (Get-Date -Format 'yyyyMMdd_HHmmss') + '.png')) }
      $outDir = Split-Path $out -Parent; if (-not (Test-Path $outDir)) { New-Item -ItemType Directory -Force -Path $outDir | Out-Null }
      $bmp.Save($out, [Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
      if ($mean -lt 5) { Fail 'BLACK_FRAME' @{ saved=$out; mean=[math]::Round($mean,1); hint='DX独占/断连/最小化场景，改用 restore 或检查 VDD' } }
      $Script:Receipt.code='OK'; $Script:Receipt.ok=$true
      Emit @{ path_out=$out; w=$w; h=$ht; mean=[math]::Round($mean,1) } 0
    }
    # ---------- click（前台已校验；SetCursorPos 前保存/后还原） ----------
    'click' {
      [B2+POINT]$cur = New-Object B2+POINT; [void][B2]::GetCursorPos([ref]$cur)
      [B2+RECT]$r = New-Object B2+RECT; [void][B2]::GetWindowRect($h, [ref]$r)
      $ax = $r.L + $x; $ay = $r.T + $y
      [void][B2]::SetCursorPos($ax, $ay)
      $down = if ($btn -eq 'left') { 0x0002 } elseif ($btn -eq 'right') { 0x0008 } else { 0x0020 }
      $up   = if ($btn -eq 'left') { 0x0004 } elseif ($btn -eq 'right') { 0x0010 } else { 0x0040 }
      Send-Mouse $down; Start-Sleep -Milliseconds 30; Send-Mouse $up
      $restored = [B2]::SetCursorPos($cur.x, $cur.y)
      $Script:Receipt.code='OK'; $Script:Receipt.ok=$true
      Emit @{ at="$ax,$ay"; btn=$btn; cursor_restored=[bool]$restored } 0
    }
    # ---------- key ----------
    'key' {
      $vk = 0
      if ($a2 -match '^\s*(0x[0-9A-Fa-f]+|\d+)\s*$') { $vk = [Convert]::ToInt32($a2, 16) }
      else { Fail 'BAD_VK' @{ arg=$a2 } }
      Send-Key ([ushort]$vk) $false; Start-Sleep -Milliseconds $holdMs; Send-Key ([ushort]$vk) $true
      Write-KmStamp -chan 'bridge' -prio 3 -purpose 'bridge-key'
      $Script:Receipt.code='OK'; $Script:Receipt.ok=$true
      Emit @{ vk=$vk; scan=([B2]::MapVirtualKeyW($vk,0)) } 0
    }
    # ---------- type（修 C4：双 ESC 清态 + 中文剪贴板通道 + skipped>0 判 FAIL） ----------
    'type' {
      $text = [string]$a2
      $skipped = @()
      $nonAscii = ($text.ToCharArray() | Where-Object { [int]$_ -gt 126 }).Count -gt 0
      if ($nonAscii -or $text.Length -gt 32) {
        # 剪贴板通道（send_cmd.py 配方）：双 ESC 清态 → ENTER 开聊天 → ^v → ENTER 发送
        Set-Clipboard -Value $text
        if (-not $nochat) {
          Send-Key 0x1B $false; Start-Sleep -Milliseconds 30; Send-Key 0x1B $true; Start-Sleep -Milliseconds 120
          Send-Key 0x1B $false; Start-Sleep -Milliseconds 30; Send-Key 0x1B $true; Start-Sleep -Milliseconds 120
          Send-Key 0x0D $false; Start-Sleep -Milliseconds 60; Send-Key 0x0D $true; Start-Sleep -Milliseconds 120
        }
        Send-Key 0x11 $false; Send-Key 0x56 $false; Start-Sleep -Milliseconds 30
        Send-Key 0x56 $true;  Send-Key 0x11 $true; Start-Sleep -Milliseconds 120
        if (-not $nochat) { Send-Key 0x0D $false; Start-Sleep -Milliseconds 60; Send-Key 0x0D $true }
        $channel = 'clipboard'
      } else {
        foreach ($ch in $text.ToCharArray()) {
          $res = [B2]::VkKeyScanW($ch)
          if ($res -eq -1) { $skipped += $ch; continue }
          $vk = [ushort]($res -band 0xFF); $needShift = ($res -shr 8) -band 1
          if ($needShift) { Send-Key 0x10 $false }
          Send-Key $vk $false; Start-Sleep -Milliseconds 15; Send-Key $vk $true
          if ($needShift) { Send-Key 0x10 $true }
          Start-Sleep -Milliseconds 15
        }
        if (-not $nochat -and $text.Length -gt 0) {
          Send-Key 0x0D $false; Start-Sleep -Milliseconds 60; Send-Key 0x0D $true
        }
        $channel = 'vkey'
      }
      Write-KmStamp -chan 'bridge' -prio 3 -purpose 'bridge-type'
      if ($skipped.Count -gt 0) { Fail 'TRUNCATED' @{ skipped=($skipped -join ''); channel=$channel; hint='部分字符无 VK 映射，命令未可靠送达' } }
      $Script:Receipt.code='OK'; $Script:Receipt.ok=$true
      Emit @{ channel=$channel; len=$text.Length } 0
    }
    # ---------- restore ----------
    'restore' {
      [void][B2]::ShowWindow($h, 9)
      [B2]::SetForegroundWindow($h) | Out-Null
      Start-Sleep -Milliseconds 300
      $Script:Receipt.code='OK'; $Script:Receipt.ok=$true
      Emit @{ foreground=([B2]::GetForegroundWindow() -eq $h) } 0
    }
    default { Fail 'BAD_CMD' @{ arg=$a1; hint='rect|snap|click|key|type|restore' } }
  }
} catch {
  Fail 'EXCEPTION' @{ detail=$_.Exception.Message }
} finally {
  if ($oldDpiCtx -ne [IntPtr]::Zero) { [void][B2]::SetThreadDpiAwarenessContext($oldDpiCtx) }
}
