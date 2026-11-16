Get-Process node -ErrorAction SilentlyContinue | Sort-Object CPU -Descending | ForEach-Object {
  '{0,7}  CPU={1,10:N1}s  Mem={2,5}MB  start={3}' -f $_.Id, $_.CPU, [math]::Round($_.WorkingSet64/1MB), $_.StartTime
}
