# 找最近连接错误日志
ls -la '/Applications/World of Warcraft/_forever_/Errors/' 2>/dev/null | tail -5
echo ---
tail -40 '/Applications/World of Warcraft/_forever_/Logs/Connection.log' 2>/dev/null
echo ---WowConnection---
tail -40 '/Applications/World of Warcraft/_forever_/Logs/WowConnection.log' 2>/dev/null
