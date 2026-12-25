#!/bin/zsh
T="$HOME/Library/Application Support/com.apple.TCC/TCC.db"
for B in /usr/bin/osascript /bin/zsh /usr/libexec/sshd-keygen-wrapper; do
  codesign -d -r- "$B" 2>/dev/null | grep designated | sed 's/^.*designated => //' > /tmp/dr.txt
  csreq -r "$(cat /tmp/dr.txt)" -b /tmp/dr.bin 2>&1
  SZ=$(stat -f %z /tmp/dr.bin 2>/dev/null)
  echo "$B blob=${SZ}b dr=$(head -c 50 /tmp/dr.txt)..."
  sudo -n sqlite3 "$T" "update access set csreq=readfile('/tmp/dr.bin') where client='$B' and service='kTCCServiceAccessibility';"
done
echo "=VERIFY"
sudo -n sqlite3 "$T" "select client,length(csreq) from access where service='kTCCServiceAccessibility' and (client='/usr/bin/osascript' or client='/bin/zsh' or client='/usr/libexec/sshd-keygen-wrapper');"
sudo -n killall tccd 2>/dev/null
sleep 2
echo FIXED
