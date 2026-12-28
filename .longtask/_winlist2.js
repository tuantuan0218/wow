// winlist2.js — CGWindowList 最小版(不桥接 CF 对象, 直接 dump)
ObjC.import('Cocoa')
function run(argv) {
    var l = $.CGWindowListCopyWindowInfo($.kCGWindowListOptionAll, $.kCGNullWindowID)
    var a = ObjC.deepUnwrap(l)
    var out = []
    for (var i = 0; i < a.length; i++) {
        var w = a[i]
        var owner = '' + (w.kCGWindowOwnerName || '')
        if (owner.indexOf('Wow') >= 0 || owner.indexOf('Battle') >= 0 || owner.indexOf('World') >= 0) {
            var b = w.kCGWindowBounds || {}
            out.push('#' + w.kCGWindowNumber + ' ' + owner +
                     ' onscreen=' + w.kCGWindowIsOnscreen +
                     ' layer=' + w.kCGWindowLayer +
                     ' rect=' + b.X + ',' + b.Y + ' ' + b.Width + 'x' + b.Height +
                     ' name=' + (w.kCGWindowName || ''))
        }
    }
    return out.join('\n') || 'EMPTY'
}
