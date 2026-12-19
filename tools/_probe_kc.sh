echo "=== System keychain 全量 AirPort 条目（hex 解码 + 明文） ==="
sudo -n security dump-keychain /Library/Keychains/System.keychain 2>/dev/null | grep -E '"acct"<' | sort -u | head -40
echo ""
echo "=== Redmi / K70 相关条目 ==="
sudo -n security dump-keychain /Library/Keychains/System.keychain 2>/dev/null | grep -iE "redmi|k70" | head -6
echo "=== 尝试读 Redmi K70 Ultra 密码 ==="
PW=$(sudo -n security find-generic-password -D "AirPort network password" -a "Redmi K70 Ultra" -w /Library/Keychains/System.keychain 2>&1 | head -1)
echo "rc_out=$PW"
echo "=== 尝试读无空格热点密码（另一种查法：-s svce=AirPort + acct hex） ==="
python3 -c 'print(hex(0x20))' >/dev/null