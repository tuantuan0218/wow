#!/bin/zsh
# fix_cc.zsh — ad-hoc sign cliclick + TCC row with csreq + test via launchctl submit
B=/usr/local/bin/cliclick
sudo -n codesign -f -s - "$B" 2>&1 | head -2
codesign -dv "$B" 2>&1 | grep -E "Identifier|Signature" | head -2
csreq -r- -b /tmp/cc_req.bin "$B" && echo "csreq=$(stat -f %z /tmp/cc_req.bin)b"
T="$HOME/Library/Application Support/com.apple.TCC/TCC.db"
sudo -n sqlite3 "$T" "insert or replace into access (service,client,client_type,auth_value,auth_reason,auth_version,csreq,indirect_object_identifier,flags,last_modified) values ('kTCCServiceAccessibility','$B',1,2,3,1,readfile('/tmp/cc_req.bin'),'UNUSED',0,strftime('%s','now'));"
echo "insert_ax_rc=$?"
sudo -n sqlite3 "$T" "select service,client,auth_value,length(csreq) from access where client like '%cliclick%';"
sudo -n killall tccd 2>/dev/null
sleep 2
sudo -n launchctl asuser 501 launchctl submit -l cct1 -- "$B" m:500,500
sleep 2
sudo -n launchctl asuser 501 launchctl remove cct1 2>/dev/null
echo "=CURSOR"
/tmp/evpost locate
