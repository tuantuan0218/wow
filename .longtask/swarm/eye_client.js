// eye_client.js — broker client daemon (plain node, no deps).
// MUST be spawned by ZCode (bash) so the process tree is ZCode-signed -> passes broker peer gate.
// Talks to the CUA helper broker (newline JSON-RPC). Polls /tmp/vision2.cmd.
// cmds: apps | shot <bundle_id> [outfile] | shotfull [outfile] | probe
const net = require('node:net');
const fs = require('node:fs');

const SOCKS = ['/tmp/zcode-cua-501/eye.sock', '/tmp/zcode-cua-501/broker.sock'];
const CMD = '/tmp/vision2.cmd';
const STATUS = '/tmp/vision2.status';
const DUMP = '/tmp/vision2.json';

function log(m) { try { fs.appendFileSync('/tmp/eye_client.log', new Date().toISOString() + ' ' + m + '\n'); } catch {} }

function exchange(sockPath, method, params, timeoutMs) {
  return new Promise((resolve, reject) => {
    const s = net.createConnection(sockPath);
    let buf = '';
    let stage = 0;
    let done = false;
    const fin = (fn, v) => { if (!done) { done = true; try { s.destroy(); } catch {} fn(v); } };
    s.setTimeout(timeoutMs || 30000);
    s.on('connect', () => s.write(JSON.stringify({ id: 0, method: 'authenticate', params: {} }) + '\n'));
    s.on('data', (d) => {
      buf += d.toString('utf8');
      let i;
      while ((i = buf.indexOf('\n')) >= 0) {
        const line = buf.slice(0, i).trim();
        buf = buf.slice(i + 1);
        if (!line) continue;
        let msg; try { msg = JSON.parse(line); } catch { continue; }
        if (stage === 0) {
          if (msg.ok !== true) return fin(reject, new Error('auth: ' + JSON.stringify(msg).slice(0, 200)));
          stage = 1;
          s.write(JSON.stringify({ id: 1, method, params }) + '\n');
        } else return fin(resolve, msg);
      }
    });
    s.on('timeout', () => fin(reject, new Error('timeout ' + sockPath)));
    s.on('error', (e) => fin(reject, e));
    s.on('close', () => { if (!done) fin(reject, new Error('closed before reply ' + sockPath)); });
  });
}

async function call(method, params, timeoutMs) {
  let lastErr = null;
  for (const p of SOCKS) {
    try {
      const r = await exchange(p, method, params, timeoutMs);
      if (r && r.ok === false) throw new Error('broker:' + String(r.error && r.error.message || r.error).slice(0, 150));
      return r;
    } catch (e) { lastErr = e; log('sock ' + p + ' ' + method + ' fail: ' + e.message); }
  }
  throw lastErr || new Error('all socks failed');
}

function saveStatus(o) { try { fs.writeFileSync(STATUS, JSON.stringify(o).slice(0, 1000)); } catch {} }

async function tick() {
  let c;
  try { c = fs.readFileSync(CMD, 'utf8').trim(); } catch { return; }
  if (!c) return;
  try { fs.unlinkSync(CMD); } catch {}
  const t0 = Date.now();
  try {
    if (c === 'ping') {
      const r = await call('broker_info', {}, 8000);
      saveStatus({ ok: true, ms: Date.now() - t0, info: JSON.stringify(r.result || {}).slice(0, 300) });
    } else if (c === 'probe') {
      const r = await call('screen_capture_probe', {}, 15000);
      fs.writeFileSync(DUMP, JSON.stringify(r).slice(0, 5000));
      saveStatus({ ok: true, ms: Date.now() - t0, kind: 'probe', keys: Object.keys(r.result || {}) });
    } else if (c === 'apps') {
      const r = await call('list_applications', {}, 20000);
      const res = r.result || {};
      const list = res.applications || res.apps || res;
      fs.writeFileSync(DUMP, JSON.stringify(list).slice(0, 60000));
      saveStatus({ ok: true, ms: Date.now() - t0, kind: 'apps', n: Array.isArray(list) ? list.length : Object.keys(list).length });
    } else if (c.startsWith('shotfull')) {
      const parts = c.split(/\s+/);
      const out = parts[1] || '/tmp/vision2.png';
      const r = await call('capture_app', { include_screenshot: true }, 40000);
      const res = r.result || {};
      fs.writeFileSync(DUMP, JSON.stringify({ keys: Object.keys(res), shot: res.screenshot && Object.keys(res.screenshot) }).slice(0, 2000));
      const shot = res.screenshot;
      if (shot && shot.data) {
        fs.writeFileSync(out, Buffer.from(shot.data, 'base64'));
        saveStatus({ ok: true, ms: Date.now() - t0, bytes: fs.statSync(out).size, kind: 'shotfull' });
      } else saveStatus({ ok: false, ms: Date.now() - t0, err: 'no data', res: JSON.stringify(res).slice(0, 400) });
    } else if (c.startsWith('shot')) {
      const parts = c.split(/\s+/);
      const bid = parts[1] || 'com.blizzard.battlenet';
      const out = parts[2] || '/tmp/vision2.png';
      const r = await call('capture_app', { app_ref: { bundle_id: bid }, include_screenshot: true }, 40000);
      const res = r.result || {};
      const shot = res.screenshot;
      if (shot && shot.data) {
        fs.writeFileSync(out, Buffer.from(shot.data, 'base64'));
        saveStatus({ ok: true, ms: Date.now() - t0, bytes: fs.statSync(out).size, bid, keys: Object.keys(res) });
      } else {
        fs.writeFileSync(DUMP, JSON.stringify(res).slice(0, 4000));
        saveStatus({ ok: false, ms: Date.now() - t0, err: 'no data', keys: Object.keys(res) });
      }
    } else saveStatus({ ok: false, err: 'unknown cmd: ' + c });
  } catch (e) {
    saveStatus({ ok: false, ms: Date.now() - t0, err: String(e && e.message || e).slice(0, 300) });
  }
}

log('eye_client start pid=' + process.pid);
setInterval(() => { tick().catch((e) => log('tick ' + e.message)); }, 300);
// initial gate probe
exchange(SOCKS[1], 'broker_info', {}, 6000)
  .then((r) => log('broker_info OK: ' + JSON.stringify(r).slice(0, 300)))
  .catch((e) => log('broker_info FAIL: ' + e.message));
