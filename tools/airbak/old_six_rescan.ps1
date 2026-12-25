# old_six_rescan.ps1 — 老六项 sha256 复扫（M2 前置，12-23 口径复核）
$items = @(
  @{n='再见金黄色的树林2'; p='J:\Apple Mac Air 的备份\工程批次1\再见金黄色的树林2.tar.gz'},
  @{n='批次2_敕勒歌等';    p='J:\AirBackup\批次2_敕勒歌_breakoff_沙丘_执念_温州面馆.tar.gz'},
  @{n='超长12分轨';        p='J:\Apple Mac Air 的备份\分轨\超长12分轨.tar.gz.stream'},
  @{n='超长12.zip';        p='J:\Apple Mac Air 的备份\zip残留\超长12.zip.stream'},
  @{n='大切口.zip';        p='J:\Apple Mac Air 的备份\zip残留\大切口.zip.stream'},
  @{n='科幻后摇.zip';      p='J:\Apple Mac Air 的备份\zip残留\科幻后摇.zip.stream'}
)
foreach($i in $items){
  $f = Get-Item -LiteralPath $i.p -ErrorAction SilentlyContinue
  if(-not $f){ "{0} MISSING" -f $i.n; continue }
  $h = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLower()
  $side = "$($f.FullName).sha256"
  $want = if(Test-Path -LiteralPath $side){ (Get-Content -LiteralPath $side -Raw).Trim().Split(' ')[0].ToLower() } else { '(无边车)' }
  $ok = if($want -eq '(无边车)'){'?'} elseif($want -eq $h){'MATCH'} else {'MISMATCH'}
  "{0} len={1} sha={2} side={3} [{4}]" -f $i.n, $f.Length, $h.Substring(0,16), $want.Substring(0,[Math]::Min(16,$want.Length)), $ok
}
