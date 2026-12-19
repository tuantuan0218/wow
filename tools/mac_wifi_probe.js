ObjC.import('CoreWLAN');
var out = [];
try {
  var c = $.CWWiFiClient.sharedWiFiClient;
  var i = c.interface;
  out.push('iface=' + i.interfaceName.js + ' power=' + i.powerOn);
  var r = i.scanForNetworksWithNameError(null, null);
  out.push('resultClass=' + (r ? r.klass.toString() : 'null'));
  out.push('desc=' + ObjC.unwrap(ObjC.deepUnwrap ? ObjC.deepUnwrap(r) : null));
} catch (e) { out.push('exc=' + e); }
out.join('\n');
