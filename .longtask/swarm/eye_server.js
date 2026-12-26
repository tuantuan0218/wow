// eye_server.js v2 — ZCode MCP "eye" server + persistent broker client.
// Fixed: id-matched response dispatch (unsolicited server pushes no longer eat replies).
const net = require('node:net');
const fs = require('node:fs');

const SOCK = '/tmp/zcode-cua-501/broker.sock';
const CMD = '/tmp/vision2.cmd';
const STATUS = '/tmp/vision2.status';
const DUMP = '/tmp/vision2.json';
const TWINLOCK = '/tmp/eye_twin.pid';
const IS_TWIN = process.env.EYE_TWIN === '1';

function log(m) { try { fs.appendFileSync('/tmp/eye_server.log', new Date().toISOString() + ' [' + (IS_TWIN ? 'twin' : 'mcp') + ' ' + process.pid + '] ' + m + '\n'); } catch {} }

function lockTwin() {
  try {
    const old = parseInt(fs.readFileSync(TWINLOCK, 'utf8').trim(), 10);
    if (old && old !== process.pid) { try { process.kill(old, 0); log('twin ' + old + ' alive -> exit'); return false; } catch {} }
  } catch {}
  try { fs.writeFileSync(TWINLOCK, String(process.pid)); return true; } catch (e) { log('lock fail ' + e.message); return false; }
}
function unlockTwin() { try { if (parseInt(fs.readFileSync(TWINLOCK, 'utf8').trim(), 10) === process.pid) fs.unlinkSync(TWINLOCK); } catch {} }

let sock = null, buf = '', authed = false, reqId = 1, connecting = false;
const pending = new Map(); // id -> {resolve, to}

function connectBroker() {
  if (sock || connecting) return Promise.resolve(sock != null);
  connecting = true;
  return new Promise((resolve) => {
    const s = net.createConnection(SOCK);
    s.setKeepAlive(true, 10000);
    s.setEncoding('utf8');
    const to = setTimeout(() => { if (!authed) { log('connect timeout'); s.destroy(); connecting = false; resolve(false); } }, 8000);
    s.on('connect', () => { log('broker connect (ppid=' + process.ppid + ')'); s.write(JSON.stringify({ id: 0, method: 'authenticate', params: {} }) + '\n'); });
    s.on('data', (d) => {
      buf += d;
      let i;
      while ((i = buf.indexOf('\n')) >= 0) {
        const line = buf.slice(0, i).trim(); buf = buf.slice(i + 1);
        if (!line) continue;
        let msg; try { msg = JSON.parse(line); } catch { continue; }
        if (!authed) {
          clearTimeout(to);
          if (msg.ok === true) { authed = true; sock = s; log('AUTH OK — verified connection up'); connecting = false; resolve(true); }
          else { log('AUTH REJECT: ' + JSON.stringify(msg).slice(0, 150)); s.destroy(); connecting = false; resolve(false); }
          continue;
        }
        const id = typeof msg.id === 'number' ? msg.id : null;
        if (id !== null && pending.has(id)) {
          const p = pending.get(id);
          clearTimeout(p.to);
          pending.delete(id);
          p.resolve(msg);
        } else {
          try { fs.appendFileSync('/tmp/eye_unsolicited.log', JSON.stringify(msg).slice(0, 500) + '\n'); } catch {}
        }
      }
    });
    s.on('error', (e) => { log('sock error: ' + e.message); clearTimeout(to); for (const [id, p] of pending) { clearTimeout(p.to); p.resolve(null); } pending.clear(); s.destroy(); if (sock === s) { sock = null; authed = false; } connecting = false; resolve(false); });
    s.on('close', () => { log('sock closed'); clearTimeout(to); for (const [id, p] of pending) { clearTimeout(p.to); p.resolve(null); } pending.clear(); if (sock === s) { sock = null; authed = false; } connecting = false; resolve(false); });
  });
}

function call(method, params, timeoutMs) {
  return new Promise((resolve) => {
    if (!sock || !authed) return resolve(null);
    const myId = reqId++;
    const to = setTimeout(() => { pending.delete(myId); resolve(null); }, timeoutMs || 30000);
    pending.set(myId, { resolve: (msg) => resolve(msg), to });
    try { sock.write(JSON.stringify({ id: myId, method, params }) + '\n'); } catch (e) { clearTimeout(to); pending.delete(myId); resolve(null); }
  });
}

function saveStatus(o) { try { fs.writeFileSync(STATUS, JSON.stringify(o).slice(0, 1500)); } catch {} }

async function handle(c) {
  const t0 = Date.now();
  if (c === 'ping') {
    const r = await call('broker_info', {}, 8000);
    saveStatus({ ok: !!r, ms: Date.now() - t0, info: JSON.stringify((r && r.result) || r).slice(0, 400) });
  } else if (c === 'probe') {
    const r = await call('screen_capture_probe', {}, 25000);
    fs.writeFileSync(DUMP, JSON.stringify(r).slice(0, 6000));
    saveStatus({ ok: !!r && r.ok !== false, ms: Date.now() - t0, kind: 'probe', body: JSON.stringify(r).slice(0, 800) });
  } else if (c === 'apps') {
    const r = await call('list_applications', {}, 30000);
    fs.writeFileSync(DUMP, JSON.stringify(r).slice(0, 100000));
    const res = (r && r.result) || null;
    const list = res && (res.applications || res.apps || res.list);
    saveStatus({ ok: !!list, ms: Date.now() - t0, n: Array.isArray(list) ? list.length : -1, rkeys: res && Object.keys(res) });
  } else if (c === 'windows') {
    const parts = c.split(/\s+/);
    const bid = parts[1] || 'com.blizzard.battlenet';
    const r = await call('list_windows', { app_ref: { bundle_id: bid } }, 30000);
    fs.writeFileSync(DUMP, JSON.stringify(r).slice(0, 40000));
    const res = (r && r.result) || null;
    const list = res && (res.windows || res.list);
    saveStatus({ ok: !!list, ms: Date.now() - t0, n: Array.isArray(list) ? list.length : -1, rkeys: res && Object.keys(res), raw: JSON.stringify(res).slice(0, 500) });
  } else if (c.startsWith('shotfull')) {
    const out = c.split(/\s+/)[1] || '/tmp/vision2.png';
    const r = await call('capture_app', { include_screenshot: true }, 50000);
    const res = (r && r.result) || {};
    fs.writeFileSync(DUMP, JSON.stringify({ r: r && { id: r.id, ok: r.ok, rkeys: Object.keys(r) }, reskeys: Object.keys(res), shot: res.screenshot && Object.keys(res.screenshot), err: r && r.error }).slice(0, 2000));
    const shot = res.screenshot;
    if (shot && shot.data) { fs.writeFileSync(out, Buffer.from(shot.data, 'base64')); saveStatus({ ok: true, ms: Date.now() - t0, bytes: fs.statSync(out).size, kind: 'shotfull' }); }
    else saveStatus({ ok: false, ms: Date.now() - t0, err: 'no data', dump: JSON.stringify(res).slice(0, 500) });
  } else if (c.startsWith('shot')) {
    const parts = c.split(/\s+/);
    const bid = parts[1] || 'com.blizzard.battlenet';
    const out = parts[2] || '/tmp/vision2.png';
    const r = await call('capture_app', { app_ref: { bundle_id: bid }, include_screenshot: true }, 50000);
    const res = (r && r.result) || {};
    fs.writeFileSync(DUMP, JSON.stringify({ ok: r && r.ok, reskeys: Object.keys(res), shotkeys: res.screenshot && Object.keys(res.screenshot), berr: r && r.error, win: res.window && Object.keys(res.window) }).slice(0, 2500));
    const shot = res.screenshot;
    if (shot && shot.data) { fs.writeFileSync(out, Buffer.from(shot.data, 'base64')); saveStatus({ ok: true, ms: Date.now() - t0, bytes: fs.statSync(out).size, bid, keys: Object.keys(res) }); }
    else saveStatus({ ok: false, ms: Date.now() - t0, err: 'no data', berr: r && r.error && JSON.stringify(r.error).slice(0, 300), keys: Object.keys(res) });
  } else saveStatus({ ok: false, err: 'unknown: ' + c });
}

setInterval(() => {
  let c;
  try { c = fs.readFileSync(CMD, 'utf8').trim(); } catch { return; }
  if (!c) return;
  fs.unlinkSync(CMD);
  handle(c).catch((e) => { saveStatus({ ok: false, err: String(e && e.message || e).slice(0, 200) }); log('handle ' + e.message); });
}, 250);

if (!IS_TWIN) {
  let mbuf = '';
  process.stdin.setEncoding('utf8');
  process.stdin.on('data', (d) => {
    mbuf += d;
    let i;
    while ((i = mbuf.indexOf('\n')) >= 0) {
      const line = mbuf.slice(0, i).trim(); mbuf = mbuf.slice(i + 1);
      if (!line) continue;
      let req; try { req = JSON.parse(line); } catch { continue; }
      const id = req.id;
      const m = req.method || '';
      let resp = null;
      if (m === 'initialize') resp = { protocolVersion: '2024-11-05', capabilities: { tools: {} }, serverInfo: { name: 'eye', version: '2.0.0' } };
      else if (m === 'tools/list') resp = { tools: [{ name: 'eye_status', description: 'read /tmp/vision2.status of the eye daemon', inputSchema: { type: 'object', properties: {} } }] };
      else if (m === 'tools/call') { let s = ''; try { s = fs.readFileSync(STATUS, 'utf8'); } catch {} resp = { content: [{ type: 'text', text: s || 'no status yet' }] }; }
      else if (m === 'ping') resp = {};
      if (resp !== null && id !== undefined) { try { process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id, result: resp }) + '\n'); } catch {} }
    }
  });
  process.stdin.on('error', () => {});
  log('mcp instance start pid=' + process.pid + ' ppid=' + process.ppid);
  setTimeout(() => {
    try {
      const { spawn } = require('node:child_process');
      const twin = spawn(process.execPath, [__filename], { detached: true, stdio: 'ignore', env: { ...process.env, EYE_TWIN: '1' } });
      twin.unref();
      log('twin spawned pid=' + twin.pid);
    } catch (e) { log('twin spawn fail ' + e.message); }
  }, 500);
} else {
  log('twin start pid=' + process.pid + ' ppid=' + process.ppid);
  if (!lockTwin()) process.exit(0);
  process.on('exit', unlockTwin);
}

setTimeout(async () => {
  const ok = await connectBroker();
  if (!ok && IS_TWIN) { log('twin initial connect failed -> retry once in 3s'); await new Promise((r) => setTimeout(r, 3000)); const ok2 = await connectBroker(); if (!ok2) { log('twin giving up, unlock+exit'); unlockTwin(); process.exit(1); } }
}, IS_TWIN ? 800 : 300);
