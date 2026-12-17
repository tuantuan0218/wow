(function(processId, runPath, clientFilename) {
    if (window.__sio_bridge_ready__) return;
    var nativeValue = window.__sioNativeValue;
    if (typeof nativeValue !== 'function') throw new Error('native bridge unavailable');
    var state = {process_id: processId, run_path: runPath, clientFilename: clientFilename, http_server: 'http://localhost:5000',
                 val: '', val_encoded: ''};
    window.setVal = function(key, value) {
        if (arguments.length === 1) { value = key; key = ''; }
        else if (arguments.length !== 2) throw new TypeError('setVal requires value or key and value');
        var text = String(value);
        var encoded = encodeURIComponent(text);
        if (nativeValue('set', String(key), text) !== true) throw new Error('native value was not committed');
        state.val = text;
        state.val_encoded = encoded;
        return true;
    };
    window.getVal = function(key) {
        if (arguments.length === 0) key = '';
        else if (arguments.length !== 1) throw new TypeError('getVal accepts an optional key');
        return nativeValue('get', String(key));
    };
    window.clearVal = function(key) {
        if (arguments.length === 0) key = '';
        else if (arguments.length !== 1) throw new TypeError('clearVal accepts an optional key');
        return nativeValue('clear', String(key));
    };
    window.runexe = function(exePath, args) {
        if ((arguments.length !== 1 && arguments.length !== 2) || typeof exePath !== 'string' ||
            (arguments.length === 2 && typeof args !== 'string'))
            throw new TypeError('runexe requires an EXE path string and optional argument string');
        return arguments.length === 1 ? nativeValue('runexe', exePath) : nativeValue('runexe', exePath, args);
    };
    state.runexe = window.runexe;
    state.setVal = window.setVal;
    state.getVal = window.getVal;
    state.clearVal = window.clearVal;
    window.__g = state;

    var nativeNotify = window.__sioNativeNotify;
    var timer = null;
    var nativeErrorReported = false;
    function report(error) {
        try { console.error('[SIO] native notification:', error); } catch (_) {}
    }
    function subscribe() {
        try {
            nativeNotify(true);
            nativeErrorReported = false;
            return true;
        } catch (error) {
            if (!nativeErrorReported) report(error);
            nativeErrorReported = true;
            return false;
        }
    }
    function drain() {
        if (!subscribe() || typeof window.onNativeNotify !== 'function') return;
        for (var i = 0; i < 32; ++i) {
            var callback = window.onNativeNotify;
            if (typeof callback !== 'function') break;
            var message;
            try {
                message = JSON.parse(nativeNotify());
            } catch (error) {
                report(error);
                break;
            }
            if (message === null) break;
            try { callback.call(window, message[0], message[1]); }
            catch (error) { report(error); }
        }
    }
    function startNotifications() {
        if (timer !== null) return;
        subscribe();
        timer = window.setInterval(drain, 100);
    }
    window.addEventListener('pagehide', function() {
        if (timer !== null) window.clearInterval(timer);
        timer = null;
        try { nativeNotify(false); } catch (error) { report(error); }
    });
    window.addEventListener('pageshow', startNotifications);
    startNotifications();
    window.__sio_bridge_ready__ = true;
    window.__sio_script_state__ = 'not-started';
    window.__sio_injected__ = true; // Legacy bridge-ready flag.
})
