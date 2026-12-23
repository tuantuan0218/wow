// CDP client for ZCode on Mac (connects to 127.0.0.1:9222 directly).
// Usage: node zcdp.mjs tail|check [chars]
//        node zcdp.mjs send <text...>
const PORT = 9222;
const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
const page = list.find(x => String(x.title).includes('ZCode'));
if (!page) { console.log('NO_ZCODE_PAGE'); process.exit(2); }
const ws = await new Promise((res, rej) => {
  const w = new WebSocket(page.webSocketDebuggerUrl);
  w.onopen = () => res(w); w.onerror = e => rej(new Error('ws_error'));
  setTimeout(() => rej(new Error('ws_open_timeout')), 10000);
});
let n = 0; const waiters = new Map();
ws.onmessage = e => { const m = JSON.parse(e.data); if (waiters.has(m.id)) { waiters.get(m.id)(m); waiters.delete(m.id); } };
const call = (method, params) => new Promise((res, rej) => {
  const id = ++n; waiters.set(id, res);
  ws.send(JSON.stringify({ id, method, params }));
  setTimeout(() => { if (waiters.has(id)) { waiters.delete(id); rej(new Error('cdp_timeout ' + method)); } }, 15000);
});
const mode = process.argv[2] || 'tail';
if (mode === 'tail') {
  const chars = Number(process.argv[3] || 700);
  const r = await call('Runtime.evaluate', { expression: `document.body.innerText.slice(-${chars})` });
  console.log(r.result?.result?.value ?? JSON.stringify(r).slice(0, 300));
} else if (mode === 'send') {
  const text = process.argv.slice(3).join(' ');
  await call('Runtime.evaluate', { expression: `document.querySelector('[data-testid="v4-composer-input"]').focus(); 'f'` });
  await call('Input.insertText', { text });
  const kd = `(()=>{const e=document.querySelector('[data-testid="v4-composer-input"]');e.focus();e.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true}));e.dispatchEvent(new KeyboardEvent('keyup',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true}));return 'ev_ok'})()`;
  const k = await call('Runtime.evaluate', { expression: kd });
  await new Promise(r => setTimeout(r, 2500));
  const len = await call('Runtime.evaluate', { expression: `document.querySelector('[data-testid="v4-composer-input"]').innerText.length` });
  console.log('SEND key=' + JSON.stringify(k.result?.result?.value) + ' composer_len=' + (len.result?.result?.value ?? '?'));
} else if (mode === 'check') {
  const r = await call('Runtime.evaluate', { expression: `(()=>{const t=document.body.innerText;const m=t.match(/(工作中|处理中|活跃中|等待引导)/);return JSON.stringify({state:m&&m[1],tail:t.slice(-260)})})()` });
  console.log(r.result?.result?.value ?? JSON.stringify(r).slice(0, 300));
}
ws.close(); process.exit(0);
