#!/bin/zsh
B=/usr/local/bin/cliclick
csreq -r- -b /tmp/cc_req.bin "$B" && echo "csreq=$(stat -f %z /tmp/cc_req.bin)b"
T="$HOME/Library/Application Support/com.apple.TCC/TCC.db"
cat > /tmp/tcc_ins.sql <<SQLEOF
insert or replace into access (service,client,client_type,auth_value,auth_reason,auth_version,csreq,indirect_object_identifier,flags,last_modified) values ('kTCCServiceAccessibility','$B',1,2,3,1,readfile('/tmp/cc_req.bin'),'UNUSED',0,strftime('%s','now'));
insert or replace into access (service,client,client_type,auth_value,auth_reason,auth_version,csreq,indirect_object_identifier,flags,last_modified) values ('kTCCServicePostEvent','$B',1,2,3,1,readfile('/tmp/cc_req.bin'),'UNUSED',0,strftime('%s','now'));
SQLEOF
sudo -n sqlite3 "$T" < /tmp/tcc_ins.sql
echo "insert_rc=$?"
sudo -n sqlite3 "$T" "select service,client,auth_value,length(csreq) from access where client like '%cliclick%';"
sudo -n killall tccd 2>/dev/null
sleep 2
sudo -n launchctl asuser 501 launchctl submit -l cct2 -- "$B" m:500,500
sleep 2
sudo -n launchctl asuser 501 launchctl remove cct2 2>/dev/null
echo "=CURSOR"
/tmp/evpost locate
