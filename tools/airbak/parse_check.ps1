# parse_check.ps1 - 三件套语法体检（防下次 watcher 重启拉起坏代码）
$files = 'watch_chain3.ps1','bucket_status.ps1','salvage_merge.ps1'
$fail = 0
foreach ($f in $files) {
  $p = Join-Path $PSScriptRoot $f
  try { [scriptblock]::Create((Get-Content $p -Raw)) | Out-Null; "OK   $f" }
  catch { $fail++; "FAIL $f : $($e = $_.Exception.Message)" }
}
if ($fail) { exit 1 } else { exit 0 }
