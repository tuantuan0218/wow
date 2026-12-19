#!/bin/bash
# pinggy 边缘节点探测：重启隧道取端口 + DoH 探边缘域名 + 按 IP:端口 直连测试
pkill -f "free.pinggy.io" 2>/dev/null
sleep 1
rm -f /tmp/pg2.log
nohup /usr/bin/ssh -p 443 -o StrictHostKeyChecking=no -o ConnectTimeout=8 \
  -o ServerAliveInterval=20 -o ServerAliveCountMax=3 \
  -N -R0:localhost:22 -o ExitOnForwardFailure=yes tcp@free.pinggy.io >/tmp/pg2.log 2>&1 &
disown
sleep 12
P=$(sed -nE 's/.*Allocated port ([0-9]+).*/\1/p' /tmp/pg2.log | head -1)
echo "PORT=$P"
echo "=== DoH 边缘域名探测 ==="
for D in probe456.a.pinggy.link test-run123.run.pinggy-free.link tcp-a.pinggy.link tcp.pinggy.link a.pinggy.link; do
  R=$(curl -s --max-time 4 "https://dns.alidns.com/resolve?name=$D&type=A" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+' | head -1)
  echo "$D => ${R:-NXDOMAIN}"
done
echo "=== 边缘 IP 端口直连测试 ==="
IPS=$(for D in probe456.a.pinggy.link test-run123.run.pinggy-free.link tcp-a.pinggy.link a.pinggy.link; do
  curl -s --max-time 4 "https://dns.alidns.com/resolve?name=$D&type=A" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+'
done | sort -u)
echo "IPS=[$IPS]"
for IP in $IPS; do
  if nc -G 4 -z "$IP" "$P" 2>/dev/null; then echo "$IP:$P 通"; else echo "$IP:$P 断"; fi
done
if [ -n "$P" ]; then
  echo "=== 对通的 IP 直接 ssh 验证 ==="
  for IP in $IPS; do
    if nc -G 4 -z "$IP" "$P" 2>/dev/null; then
      OUT=$(/usr/bin/ssh -p "$P" -o BatchMode=yes -o ConnectTimeout=6 -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=/dev/null zhaozicheng@$IP 'hostname' 2>&1 | tail -1)
      echo "ssh $IP:$P => $OUT"
    fi
  done
fi