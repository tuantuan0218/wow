echo "=== WoW TCP conns ==="
lsof -nP -i -a -p 9761 2>/dev/null | head -20
echo "=== all estab to remote ==="
netstat -an -p tcp 2>/dev/null | grep ESTABLISHED | head -20
