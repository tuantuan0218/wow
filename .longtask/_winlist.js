// winlist.js — CGWindowList 列出 Wow/Battle.net 窗口
ObjC.import('Cocoa')
function run() {
    var l = $.CGWindowListCopyWindowInfo($.kCGWindowListOptionAll, $.kCGNullWindowID)
    var a = $.CFBridgingRelease(l)
    var out = []
    for (var i = 0; i < a.length; i++) {
        var w = a[i]
        var owner = '' + (w['kCGWindowOwnerName'] || '')
        if (owner.indexOf('Wow') >= 0 || owner.indexOf('Battle') >= 0 || owner.indexOf('World') >= 0) {
            var b = w['kCGWindowBounds']
            out.push('#' + w['kCGWindowNumber'] + ' ' + owner +
                     ' onscreen=' + w['kCGWindowIsOnscreen'] +
                     ' layer=' + w['kCGWindowLayer'] +
                     ' alpha=' + w['kCGWindowAlpha'] +
                     ' rect=' + b.X + ',' + b.Y + ' ' + b.Width + 'x' + b.Height)
        }
    }
    return out.join('\n')
}
