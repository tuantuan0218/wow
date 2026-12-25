# chain_restart.ps1 — chain3 外科重启一键化（iter165，今晚三次手工固化为工具）
# 安全设计：pkill -9 → 确认 cnt=0 → nohup 单拉 → **独立连接** keeper check 复核
# 陷阱防御：keeper check 必须独立连接（同连接的父 zsh cmdline 含链名会自匹配成 COUNT=2，iter147 定谳）
# 用法: python tools\air_ssh.py 由本脚本内部调用；用法 pwsh -File tools\airbak\chain_restart.ps1
$ErrorActionPreference = 'Continue'
$py = 'python'
$ssh1 = 'pkill -9 -f airbak_chain3.sh; sleep 2; echo AFTER_KILL=$(ps ax | grep airbak_chain3.sh | grep -v grep | grep -v caffeinate | wc -l); cd /Users/zhaozicheng/.air_backup_staging && nohup sh airbak_chain3.sh > airbak_chain3.nohup 2>&1 & sleep 2; echo RELAUNCHED'
"== step1: kill + single relaunch =="
& $py tools\air_ssh.py $ssh1 2>&1 | ForEach-Object { "$_" }
Start-Sleep -Seconds 5
"== step2: independent keeper check =="
& $py tools\air_ssh.py 'sh /Users/zhaozicheng/.air_backup_staging/chain3_keeper.sh check 2>&1 | head -3' 2>&1 | ForEach-Object { "$_" }
"== 判读: COUNT=1 健康；COUNT=2 且两 PID 一稳一漂=1真链+子壳(按-1校准)；COUNT=0=拉起失败需重跑 =="
