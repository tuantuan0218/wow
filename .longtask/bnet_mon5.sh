echo "==VD_PGREP=="
pgrep -fl vdisplay || echo DEAD
launchctl print gui/501/com.local.vdisplay 2>&1 | grep -E "state|exit" | head -4
cat /tmp/vdisplay.out 2>/dev/null | tail -2
echo "==PROXY_LAN_TEST=="
curl -s -m 6 -x http://192.168.1.2:7897 -o /dev/null -w "google_via_proxy: %{http_code}\n" https://www.google.com
echo "==NC_LEVEL3=="
nc -z -G 5 level3.blizzard.com 443 2>&1 && echo TCP443_OK || echo TCP443_FAIL
echo "==TACT_MANIFEST_TEST=="
curl -s -m 10 "https://level3.blizzard.com/tpr/bnt002/config/06eee6cd8de7331e30a3554e26939caa/config" -o /tmp/tact_test.bin -w "http=%{http_code} size=%{size_download}\n"
head -c 60 /tmp/tact_test.bin 2>/dev/null | od -c | head -2
echo =="SPLASH_WINDOW"==
python3 /tmp/winlist.py 2>/dev/null | grep -iE "battle|setup" || echo NO_WINDOW
