echo "=== 用户列表 ==="
ls /Users
echo "=== root 空密码? ==="
echo | su root -c 'id' 2>&1 | head -2
echo "=== sudo 空密码? ==="
echo | sudo -S -k -v 2>&1 | head -1
echo "=== sudoers.d ==="
ls -la /etc/sudoers.d/ 2>&1 | head -5
echo "=== 用户密码策略 ==="
dscl . -read /Users/zhaozicheng AuthenticationAuthority 2>/dev/null | head -5
echo "=== 是否有 UU/其他远程凭据 ==="
ls ~/Library/Preferences 2>/dev/null | grep -iE "uu|remote|teamviewer|anydesk" | head -5