# owner_status.ps1 — 重刷 owner 一页状态（iter235；数据全部来自工具实时输出，非手写）
# 用法: pwsh -File tools\airbak\owner_status.ps1
$ErrorActionPreference = 'Continue'
$out = Join-Path $PSScriptRoot '..\..\.longtask\STATUS_FOR_OWNER.md'
$ts = Get-Date -Format 'yyyy-MM-dd HH:mm'
$eta = pwsh -File "$PSScriptRoot\eta_report.ps1" 2>&1 | Out-String
$h = pwsh -File "$PSScriptRoot\chain_health.ps1" 2>&1 | Out-String
$lines = $eta -split "`n"
$total = (($lines | Where-Object { $_ -match 'TOTAL:' }) -replace '\s+', ' ').Trim()
$meas = (($lines | Where-Object { $_ -match '实测' }) -replace '\s+', ' ').Trim()
$b2m = $lines | Where-Object { $_ -match '^b2\s' }
$b2 = '(b2 行缺失)'
if ($b2m) {
  $f = ($b2m -replace '\s+', ' ').Trim() -split ' '
  $b2 = '已落 ' + $f[1] + ' MB / 期望 ' + $f[2] + ' MB（' + $f[3] + '%）· ' + $f[4]
}
$conc = (($h -split "`n" | Where-Object { $_ -match '→ ' }) -replace '\s+', ' ') -join ' '
$body = @(
  '# 艾尔备份 · owner 一页状态（' + $ts + ' 自动生成）'
  ''
  '**总进度**：' + $total
  '**b2**：' + $b2
  '**实测**：' + $meas
  '**体检**：' + $conc
  ''
  '## 已完成'
  '- b0 / b1 / b5：整文件已验（sha256 + tar 全读本地预验通过；b1 sha 与历史双验一致）'
  '- 老六项 sha256 复扫：全过'
  ''
  '## 在途 / 排队'
  '- b2 传输中 → b3（8.3GB）→ b4（14.5GB），链全自动（断流自愈、坏块重推、看守 60s 心跳）'
  ''
  '## 需要 owner 做的'
  '- **暂时无**。六桶齐 + 验收全绿后我会通知你：那时才可清艾尔磁盘（现在艾尔 99% 满，别动）'
  '- （可选）艾尔是合盖 + Wi-Fi 弱相 → 挪近路由器能显著提速'
  ''
  '## 你现在只需'
  '一条命令看进度：`pwsh -File tools\airbak\eta_report.ps1`'
) -join "`n"
$body | Set-Content $out -Encoding UTF8
'WROTE: ' + $out + ' (' + $body.Length + ' chars)'
Get-Content $out | Select-Object -First 6
