// brq.js — 标准 node 客户端：连 CUA helper broker.sock、authenticate、调一个方法
// 用法: node /tmp/brq.js [method] [paramsJson]
//   node /tmp/brq.js broker_info
//   node /tmp/brq.js press_key '{"keycode":105}'
const net = require('net');
const SOCK = '/tmp/zcode-cua-501/broker.sock';
const METHOD = process.argv[2] || 'broker_info';
let PARAMS = {};
try { if (process.argv[3]) PARAMS = JSON.parse(process.argv[3]); } catch (e) { console.log('BAD_PARAMS ' + e.message); process.exit(2); }

const s = net.createConnection(SOCK);
let buf = '';
let authed = false;
const to = setTimeout(() => { console.log('TIMEOUT'); process.exit(3); }, 25000);

s.on('connect', () => {
  s.write(JSON.stringify({ id: 0, method: 'authenticate', params: {} }) + '\n');
});
s.on('data', (d) => {
  buf += d;
  let i;
  while ((i = buf.indexOf('\n')) >= 0) {
    const line = buf.slice(0, i).trim();
    buf = buf.slice(i + 1);
    if (!line) continue;
    let msg;
    try { msg = JSON.parse(line); } catch { continue; }
    if (!authed) {
      if (msg.ok === true) {
        authed = true;
        console.log('AUTH_OK');
        s.write(JSON.stringify({ id: 1, method: METHOD, params: PARAMS }) + '\n');
      } else {
        console.log('AUTH_REJECT ' + JSON.stringify(msg).slice(0, 400));
        process.exit(4);
      }
      continue;
    }
    clearTimeout(to);
    console.log('RESP ' + JSON.stringify(msg).slice(0, 3000));
    process.exit(0);
  }
});
s.on('error', (e) => { console.log('SERR ' + (e && e.message)); process.exit(5); });
s.on('close', () => { if (!authed) console.log('CLOSED_BEFORE_AUTH'); });
