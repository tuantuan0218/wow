$load = Get-CimInstance Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'"
Write-Output ("CPU: " + $load.PercentProcessorTime + "%")
$os = Get-CimInstance Win32_OperatingSystem
Write-Output ("Free commit: " + [math]::Round($os.FreeVirtualMemory/1KB) + " MB")
Write-Output ("Free phys: " + [math]::Round($os.FreePhysicalMemory/1KB) + " MB")
$du = @(Get-Process du -ErrorAction SilentlyContinue)
Write-Output ("du remaining: " + $du.Count)
