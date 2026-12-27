// cdp_send.js — 向 Harness 会话输入框注入文本并回车发送。
// 用法: node cdp_send.js '<message>'
const http = require('http');
http.get('http://127.0.0.1:9223/json', r=>{let d='';r.on('data',c=>d+=c);r.on('end',()=>{
  const page = JSON.parse(d).filter(p=>p.type==='page')[0];
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  const msg = process.argv[2].replace(/\\/g,'\\\\').replace(/"/g,'\\"').replace(/\n/g,'\\n');
  const expr = `(function(){
    var el=document.querySelector('div.JZLxKW_input');
    if(!el) return 'NO_INPUT';
    el.focus();
    document.execCommand('insertText', false, "${msg}");
    setTimeout(function(){ el.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',keyCode:13,bubbles:true}));
      el.dispatchEvent(new KeyboardEvent('keyup',{key:'Enter',keyCode:13,bubbles:true})); }, 400);
    return 'SENT:' + el.textContent.slice(0,40);
  })()`;
  ws.onopen=()=>ws.send(JSON.stringify({id:1,method:'Runtime.evaluate',params:{expression:expr,returnByValue:true}}));
  ws.onmessage=ev=>{const m=JSON.parse(ev.data); if(m.id===1){console.log(JSON.stringify(m.result)); ws.close(); process.exit(0);}};
  setTimeout(()=>{console.error('TIMEOUT');process.exit(2)},20000);
});}).on('error',e=>{console.error('ERR',e.message);process.exit(2);});
