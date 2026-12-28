# 对照：验证 nc 工具本身没问题（测一个确定开放的端口）
echo -n "223.5.5.5:53 => "; nc -z -G 5 223.5.5.5 53 && echo OK
echo -n "battle.net:443 => "; nc -z -G 8 battle.net 443 && echo OK
# US 网关12.129.x 是 AT&T 段；直接 ping 试
ping -c 2 -t 4 12.129.222.62 2>&1 | tail -2
