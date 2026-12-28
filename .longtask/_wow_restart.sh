# 触发重新加载：WoW 客户端重启（进程在断线后处于半死状态，重启最干净）
# 先备份要看的日志
ls -la '/Applications/World of Warcraft/_forever_/Logs/' | grep -E 'WoWChat|Hotfix' | head -3
# kill WoW
kill 9761
sleep 5
ps aux | grep -i 'World of Warcraft' | grep -v grep | head -2 || echo 'WoW killed'
