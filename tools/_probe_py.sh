echo "=== 找可用 python + pyobjc ==="
for P in /usr/bin/python3 /usr/local/bin/python3 /opt/homebrew/bin/python3; do
  [ -x "$P" ] && echo "-- $P: $($P -c 'import objc; print("objc OK")' 2>&1 | head -1)"
done
echo "=== swift 可用? ==="
which swift xcrun 2>/dev/null
echo "=== CoreWLAN via osascript JXA ==="
osascript -l JavaScript -e 'ObjC.import("CoreWLAN"); var c=$.CWWiFiClient.sharedWiFiClient; var i=c.interface; console.log(i.interfaceName.js)' 2>&1 | head -3