import fs from "node:fs";
import crypto from "node:crypto";
const HOME = "D:/tdsh/dsh-home";
const ORIGIN = "http://127.0.0.1:19387";
const b64url = (buf) => Buffer.from(buf).toString("base64").replaceAll("+","-").replaceAll("/","_").replace(/=+$/u,"");
const credRaw = fs.readFileSync(HOME + "/.credentials.yaml","utf8");
const m = credRaw.match(/client-connection\/browser-session:[\s\S]*?secret:\s*([A-Za-z0-9_-]+)/);
const secret = Buffer.from(m[1].replaceAll("-","+").replaceAll("_","/") + "=".repeat((4 - m[1].length % 4) % 4),"base64");
const authority = "127.0.0.1:19387";
const cookieName = "dsh-auth-" + b64url(crypto.createHash("sha256").update(authority).digest());
const issuedAt = Date.now();
const body = b64url(Buffer.from(JSON.stringify({version:1,authority,issuedAt,expiresAt:issuedAt+3600e3}),"utf8"));
const sig = b64url(crypto.createHmac("sha256",secret).update(body).digest());
const cookieHeader = `${cookieName}=v1.${body}.${sig}`;
async function rpc(method,args){
  const res = await fetch(`${ORIGIN}/api/${method}`,{method:"POST",headers:{"content-type":"application/json",host:authority,cookie:cookieHeader,origin:ORIGIN},body:JSON.stringify({type:"client-request",rpcId:crypto.randomUUID(),method,payload:{args}})});
  const text = await res.text();
  let json; try{ json=JSON.parse(text);}catch{ json={parseError:text.slice(0,300)}; }
  if(!res.ok){ console.error(`${method}: HTTP ${res.status} ${text.slice(0,300)}`); return null; }
  const result = json.result ?? json;
  if(result.ok!==true){ console.error(`${method}: RPC failure ${JSON.stringify(result.error??result).slice(0,300)}`); return null; }
  return result.value;
}
const sid = `session-${crypto.randomUUID()}`;
const created = await rpc("session/create",{request:{cwd:"D:/tdsh/tmp/verify-02-chat",agentPreset:"unrestricted",sessionId:sid}});
console.log("created:",JSON.stringify(created));
const admitted = await rpc("session/prompt",{request:{requestId:crypto.randomUUID(),sessionId:sid,mode:"queue",content:[{type:"text",text:"请只回复三个字：修好了。不要使用任何工具。"}]}});
console.log("admitted:",JSON.stringify(admitted));
console.log("SID:",sid);
