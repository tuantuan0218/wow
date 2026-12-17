ACC="赵梓丞的 iPhone"
echo "=== A. 不带密码连热点（看钥匙串能否自动取） ==="
sudo -n networksetup -setairportnetwork en0 "赵梓丞的 iPhone" 2>&1 | head -3
echo "rc=$?"
echo "=== B. asuser 501 上下文读钥匙串 ==="
sudo -n launchctl asuser 501 sudo -u zhaozicheng security find-generic-password -a "$ACC" -w /Library/Keychains/System.keychain 2>&1 | head -3
echo "rcB=$?"
echo "=== C. unlock System keychain ==="
sudo -n security unlock-keychain -p "" /Library/Keychains/System.keychain 2>&1 | head -3
echo "rcC=$?"
sudo -n security find-generic-password -a "$ACC" -w /Library/Keychains/System.keychain 2>&1 | head -3
echo "rcC2=$?"
echo "=== D. 当前 en0 状态 ==="
sudo -n networksetup -getairportnetwork en0 2>&1; ipconfig getifaddr en0