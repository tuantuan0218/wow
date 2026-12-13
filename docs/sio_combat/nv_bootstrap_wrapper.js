(function(run) {
    if (window.__sio_script_state__ !== 'not-started') return;
    window.__sio_script_state__ = 'pending';
    window.__sioNativeValue('script-status', 'pending');
    function start() {
        if (window.__sio_script_state__ !== 'pending') return;
        window.__sio_script_state__ = 'running';
        window.__sioNativeValue('script-status', 'running');
        try {
            run();
            // Success means synchronous initialization returned; async work has its own lifecycle.
            window.__sio_script_state__ = 'succeeded';
            window.__sioNativeValue('script-status', 'succeeded');
        } catch (error) {
            window.__sio_script_state__ = 'failed';
            window.__sioNativeValue('script-status', 'failed: ' + String(error));
            try { console.error('[SIO] battle.dat initialization failed:', error); } catch (_) {}
        }
    }
    if (document.readyState === 'loading')
        document.addEventListener('DOMContentLoaded', start, {once: true});
    else start();
})(function() {
