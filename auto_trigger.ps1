cd D:\tdsh\wow
$sv = "D:\World of Warcraft\_forever_\WTF\Account\155878451#2\SavedVariables\PBFinal.lua"
Write-Output "自动触发器 v2：2 小时窗口"
$deadline = (Get-Date).AddHours(2)
while((Get-Date) -lt $deadline){
    if(Test-Path $sv){
        Write-Output "[$(Get-Date -Format HH:mm:ss)] 数据落盘！运行 finalize.py..."
        I:\Python314\python.exe -X utf8 D:\tdsh\wow\finalize.py
        break
    }
    Start-Sleep -Seconds 20
}
