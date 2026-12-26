// send_task.mjs — CDP 新会话+发任务（简化自 cuaspawn_robust.mjs）
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const task = process.argv[2] || "回复：OK";
let page = null;
for (let i = 0; i < 10; i++) {
  try {
    const list = await (await fetch('http://127.0.0.1:9223/json/list')).json();
    page = list.find(p => p.type === 'page');
    if (page) break;
  } catch {}
  await sleep(3000);
}
if (!page) { console.log('NO-PAGE'); process.exit(2); }
console.log('PAGE:', page.title);
const ws = new WebSocket(page.webSocketDebuggerUrl);
let id = 0;
const send = (method, params) => new Promise(res => {
  const i = ++id;
  const h = (ev) => { const m = JSON.parse(ev.data); if (m.id === i) { ws.removeEventListener('message', h); res(m.result); } };
  ws.addEventListener('message', h);
  ws.send(JSON.stringify({ id: i, method, params }));
});
const ev2 = async (expr) => (await send('Runtime.evaluate', { expression: expr })).result?.value;
ws.onopen = async () => {
  await sleep(2500);
  console.log('NEW:', await ev2(`(() => {
    const els = Array.from(document.querySelectorAll('button, [role=button], span, div'));
    const el = els.reverse().find(e => e.textContent.trim().startsWith('新会话') && e.offsetParent);
    if (el) { el.click(); return 'ok'; } return 'nf';
  })()`));
  await sleep(2000);
  console.log('TYPE:', await ev2(`(() => {
    const tas = Array.from(document.querySelectorAll('textarea, [contenteditable=true]'));
    const ta = tas.find(e => e.offsetParent);
    if (!ta) return 'no-input';
    if (ta.tagName === 'TEXTAREA') {
      const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
      setter.call(ta, ${JSON.stringify(task)});
      ta.dispatchEvent(new Event('input', { bubbles: true }));
    } else {
      ta.focus();
      document.execCommand('insertText', false, ${JSON.stringify(task)});
    }
    return 'typed:' + ta.tagName;
  })()`));
  await sleep(900);
  console.log('SEND:', await ev2(`(() => {
    const tas = Array.from(document.querySelectorAll('textarea, [contenteditable=true]'));
    const ta = tas.find(e => e.offsetParent);
    const ke = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true });
    if (ta) ta.dispatchEvent(ke);
    return ta ? 'enter' : 'no-input';
  })()`));
  ws.close();
  setTimeout(() => process.exit(0), 1200);
};
setTimeout(() => process.exit(2), 60000);
