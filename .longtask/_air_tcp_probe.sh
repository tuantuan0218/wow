# 探测登录服 TCP 3724 可达性（WoW 登录端口）
for ip in 12.129.222.61 12.129.222.62 12.129.254.61; do
  echo -n "$ip:3724 => "
  nc -z -G 5 $ip 3724 >/dev/null 2>&1 && echo OPEN || echo "CLOSED/FILTERED (rc=$?)"
done
echo ---443---
for ip in 12.129.222.62 34.125.112.208; do
  echo -n "$ip:443 => "
  nc -z -G 5 $ip 443 >/dev/null 2>&1 && echo OPEN || echo "CLOSED/FILTERED"
done
