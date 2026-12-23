$ErrorActionPreference = 'Continue'
$py = 'I:\Python314\python.exe'
$git = 'D:\Git\cmd\git.exe'
$vault = 'I:\Obsidian\vaults\第二大脑'
$card = "$vault\02-Projects\wow-艾尔备份复检-20261223.md"
$log = @()

& $py D:\tdsh\wow\tools\manifest_recheck_20261223.py 2>&1 | ForEach-Object { $log += "manifest: $_" }

Copy-Item 'D:\tdsh\wow\.longtask\vault_card_20261223.md' $card -Force
$log += "card_exists: $(Test-Path -LiteralPath $card)"

& $git -C $vault add '02-Projects/wow-艾尔备份复检-20261223.md' 2>&1 | ForEach-Object { $log += "gitadd: $_" }
& $git -C $vault commit -m 'wow-艾尔备份复检-20261223：批次包全绿+260626双失+艾尔未归档61G清单' 2>&1 | ForEach-Object { $log += "gitcommit: $_" }

$manifestOk = Select-String -LiteralPath 'J:\AirBackup\MANIFEST.md' -Pattern '全面复检' -Quiet
$stat = [pscustomobject]@{
    time = (Get-Date -Format s)
    manifest_ok = [bool]$manifestOk
    card_ok = (Test-Path -LiteralPath $card)
    card_bytes = (Get-Item -LiteralPath $card -ErrorAction SilentlyContinue).Length
    log = $log
}
$stat | ConvertTo-Json -Depth 3 | Set-Content 'D:\tdsh\wow\.longtask\outside_write_status.json' -Encoding UTF8