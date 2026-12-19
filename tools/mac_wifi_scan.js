ObjC.import('CoreWLAN');
var out = [];
try {
  var c = $.CWWiFiClient.sharedWiFiClient;
  var i = c.interface;
  out.push('iface=' + i.interfaceName.js + ' power=' + i.powerOn + ' ssid=' + (i.ssid ? i.ssid.js : 'null'));
  var r = i.scanForNetworksWithNameError(null, null);
  var set = r;
  try { set = r.objectAtIndex(0); } catch (e) { try { set = r[0]; } catch (e2) {} }
  var arr = set.allObjects;
  var list = [];
  var cnt = 0;
  try { cnt = arr.count; } catch (e) { cnt = arr.length; }
  for (var k = 0; k < cnt; k++) {
    var n;
    try { n = arr.objectAtIndex(k); } catch (e) { n = arr[k]; }
    list.push([n.rssiValue, n.ssid ? n.ssid.js : '<hidden>', n.bssid ? n.bssid.js : '']);
  }
  list.sort(function(a,b){return b[0]-a[0];});
  for (var m = 0; m < list.length && m < 30; m++) out.push('rssi=' + list[m][0] + '  ' + list[m][1] + '  ' + list[m][2]);
  out.push('total=' + list.length);
} catch (e) {
  out.push('exc=' + e);
}
out.join('\n');
