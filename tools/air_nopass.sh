#!/bin/zsh
# 艾尔免弹窗整改 v2：规则写法 = write <right-name> 从 stdin 读 plist
set -u
BK="/Volumes/J/backup/air-authdb-20261225"
mkdir -p "$BK" 2>/dev/null
printf "kl;\n" | sudo -S -v 2>/dev/null
sudo -n true || { echo "SUDO_FAIL"; exit 1 }

RULES=(system.privilege.admin system.install.software system.install.apple-software system.install.root-user system.privilege.admin.apconsole)

for r in $RULES; do
  sudo security authorizationdb read "$r" > "/tmp/a-$$.plist" 2>/dev/null || { echo "SKIP(read fail): $r"; continue; }
  cp "/tmp/a-$$.plist" "$BK/${r}.orig.plist" 2>/dev/null
  if /usr/libexec/PlistBuddy -c "Set :authenticate-user false" "/tmp/a-$$.plist" 2>/dev/null; then
    if sudo security authorizationdb write "$r" < "/tmp/a-$$.plist" 2>/dev/null; then
      echo "CHANGED: $r"
    else
      echo "DENIED: $r"
    fi
  else
    echo "NO-KEY: $r"
  fi
  rm -f "/tmp/a-$$.plist"
done

echo "--- 验收 ---"
for r in $RULES; do
  printf "%-42s" "$r:"
  sudo security authorizationdb read "$r" 2>/dev/null | /usr/libexec/PlistBuddy -c "Print :authenticate-user" 2>/dev/null || echo "(no key)"
done
