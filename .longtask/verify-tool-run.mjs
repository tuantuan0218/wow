import fs from "node:fs";
import crypto from "node:crypto";
const { createHmac, createHash, randomUUID } = crypto;
const HOME = "D:/tdsh/dsh-home";
const ORIGIN = "http://127.0.0.1:19387";
const b64url = (buf) => Buffer.from(buf).toString("base64").replaceAll("+","-").replaceAll("/","_").replace(/=+$/u,"");
const credRaw = fs.readFileSync(HOME + "/.credentials.yaml","utf8");
const m = credRaw.match(/client-connection\/browser-session:[\s\S]*?secret:\s*([A-Za-z0-9_-]+)/);
const secret = Buffer.from(m[1].replaceAll("-","+").replaceAll("_","/") + "=".repeat((4 - m[1].length % 4) % 4),"base64");
const authority = "127.0.0.1:19387";
const cookieName = "dsh-auth-" + b64url(createHash("sha256").update(authority).digest());
const issuedAt = Date.now();
const body = b64url(Buffer.from(JSON.stringify({version:1,authority,issuedAt,expiresAt:issuedAt+3600e3}),"utf8"));
const sig = b64url(createHmac("sha256",secret).update(body).digest());
const cookieHeader = `${cookieName}=v1.${body}.${sig}`;
async function rpc(method,args){
  const res = await fetch(`${ORIGIN}/api/${method}`,{method:"POST",headers:{"content-type":"application/json",host:authority,cookie:cookieHeader,origin:ORIGIN},body:JSON.stringify({type:"client-request",rpcId:randomUUID(),method,payload:{args}})});
  const text = await res.text();
  if(!res.ok){ console.error(`${method}: HTTP ${res.status} ${text.slice(0,300)}`); process.exit(3); }
  const result = (JSON.parse(text)).result ?? JSON.parse(text);
  if(result.ok!==true){ console.error(`${method}: RPC failure ${JSON.stringify(result.error??result).slice(0,400)}`); process.exit(4); }
  return result.value;
}
const sid = `session-${randomUUID()}`;
await rpc("session/create",{request:{cwd:"D:/tdsh/tmp/verify-02-chat",agentPreset:"unrestricted",sessionId:sid}});
// 关键：这次让模型必须调工具（列目录），验证 sym-share 修复
const admitted = await rpc("session/prompt",{request:{requestId:randomUUID(),sessionId:sid,mode:"queue",content:[{type:"text",text:"请用 pwsh 工具运行 Get-Date 并告诉我结果，然后再用 pwsh 运行 hostname，把两个结果都报告出来。必须两次调用工具，不许凭空回答。"}]}});
console.log("admitted:",JSON.stringify(admitted));
console.log("SID:",sid);
