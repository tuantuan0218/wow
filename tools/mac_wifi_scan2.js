ObjC.import('CoreWLAN');
ObjC.import('Foundation');
var out = [];
try {
  var c = $.CWWiFiClient.sharedWiFiClient;
  var i = c.interface;
  out.push('iface=' + i.interfaceName.js + ' power=' + i.powerOn);
  var err = Ref();
  var set = i.scanForNetworksWithNameError(null, err);
  out.push('setNil=' + (set.isNil ? set.isNil() : 'n/a'));
  if (!set.isNil()) {
    var arr = set.allObjects;
    var cnt = arr.count;
    out.push('count=' + cnt);
    var list = [];
    for (var k = 0; k < cnt; k++) {
      var n = arr.objectAtIndex(k);
      list.push([n.rssiValue, n.ssid.isNil() ? '<hidden>' : n.ssid.js, n.bssid.isNil() ? '' : n.bssid.js]);
    }
    list.sort(function(a,b){return b[0]-a[0];});
    for (var m = 0; m < list.length && m < 30; m++) out.push('rssi=' + list[m][0] + '  ' + list[m][1] + '  ' + list[m][2]);
  } else {
    out.push('err=' + (err[0] ? err[0].localizedDescription.js : 'unknown'));
  }
} catch (e) { out.push('exc=' + e); }
out.join('\n');
