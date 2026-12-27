// cdp_eval.js — CDP Runtime.evaluate 到 Harness renderer。用法: node cdp_eval.js '<expr>' [awaitMs]
const http = require('http');
function firstPage(cb){ http.get('http://127.0.0.1:9223/json', r=>{let d='';r.on('data',c=>d+=c);r.on('end',()=>{const pages=JSON.parse(d).filter(p=>p.type==='page');cb(pages[0]);});}).on('error',e=>{console.error('ERR',e.message);process.exit(2);}); }
firstPage(page=>{
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  ws.onopen = ()=>{ ws.send(JSON.stringify({id:1,method:'Runtime.evaluate',params:{expression:process.argv[2],awaitPromise:process.argv[3]==='1',returnByValue:true}})); };
  ws.onmessage = ev=>{ const m=JSON.parse(ev.data); if(m.id===1){ console.log(JSON.stringify(m.result&&m.result.result&&m.result.result.value!==undefined?m.result.result.value:m.result)); ws.close(); process.exit(0);} };
  setTimeout(()=>{console.error('TIMEOUT');process.exit(2);}, 30000);
});
