#!/bin/zsh
# 艾尔免弹窗整改 v3：规则写法 = write <right-name> 从 stdin 读 plist
# 不含硬编码密码：艾尔 sudoers 配置了 NOPASSWD，直接 sudo -n 即可
set -u
BK="/Volumes/J/backup/air-authdb-20261225"
mkdir -p "$BK" 2>/dev/null
sudo -n true 2>/dev/null || { echo "需要 sudo 免密（NOPASSWD）或先 sudo -v 缓存凭证"; exit 1; }

TMPD=$(mktemp -d "${TMPDIR:-/tmp}/air-authdb-XXXXXX") || exit 1
trap 'rm -rf "$TMPD"' EXIT

RULES=(system.privilege.admin system.install.software system.install.apple-software system.install.root-user system.privilege.admin.apconsole)

for r in $RULES; do
  sudo security authorizationdb read "$r" > "$TMPD/a.plist" 2>/dev/null || { echo "SKIP(read fail): $r"; continue; }
  cp "$TMPD/a.plist" "$BK/${r}.orig.plist" 2>/dev/null
  if /usr/libexec/PlistBuddy -c "Set :authenticate-user false" "$TMPD/a.plist" 2>/dev/null; then
    if sudo security authorizationdb write "$r" < "$TMPD/a.plist" 2>/dev/null; then
      echo "CHANGED: $r"
    else
      echo "DENIED: $r"
    fi
  else
    echo "NO-KEY: $r"
  fi
done

echo "--- 验收 ---"
for r in $RULES; do
  printf "%-42s" "$r:"
  sudo security authorizationdb read "$r" 2>/dev/null | grep -A1 "authenticate-user" | tail -1
done
