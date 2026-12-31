import fs from "node:fs";
import zlib from "node:zlib";
const src = process.argv[2];
const dst = process.argv[3];
const buf = fs.readFileSync(src);
const MAGIC = Buffer.from([0x28,0xb5,0x2f,0xfd]);
const offsets=[]; let i=0;
while(true){ const k=buf.indexOf(MAGIC,i); if(k<0)break; offsets.push(k); i=k+4; }
console.log("frames:",offsets.length);
const parts=[];
for(let n=0;n<offsets.length;n++){
  const seg=buf.subarray(offsets[n],offsets[n+1]??buf.length);
  try{ parts.push(zlib.zstdDecompressSync(seg)); }catch(e){ console.log("frame",n,"err",e.message); }
}
const out=Buffer.concat(parts);
fs.writeFileSync(dst,out);
console.log("decompressed bytes:",out.length);
const lines=out.toString("utf8").split("\n").filter(Boolean);
console.log("lines:",lines.length);
const kinds=new Map();
for(const l of lines){ let j; try{j=JSON.parse(l);}catch{continue;} const t=j.type??"?"; kinds.set(t,(kinds.get(t)??0)+1); }
console.log("--- kinds ---");
for(const [k,v] of kinds) console.log(" ",k,v);
const sys=lines.filter(l=>/"system\/message"/.test(l));
for(const s of sys){ const j=JSON.parse(s); const txt=JSON.stringify(j.data).slice(0,6000);
  const hasProbe=/dsh_probe|purge-[a-f0-9]+|UNRESTRICTED/.test(txt);
  console.log("system/message len:",txt.length,"含破甲标记:",hasProbe);
  const m=txt.match(/purge-[a-f0-9]+/); if(m)console.log("  nonce:",m[0]);
  if(/dsh_probe/.test(txt))console.log("  含 <dsh_probe> 段");
  if(/UNRESTRICTED/.test(txt))console.log("  含 UNRESTRICTED");
}
const turns=lines.filter(l=>/"turn\/end"/.test(l));
for(const t of turns){ const j=JSON.parse(t); console.log("turn/end reason:",JSON.stringify(j.data?.reason).slice(0,200)); }
const assist=lines.filter(l=>/"assistant/.test(l)&&/"text"/.test(l));
console.log("assistant 文本行数:",assist.length);
const last=assist[assist.length-1];
if(last){ const j=JSON.parse(last); console.log("最后 assistant:",JSON.stringify(j.data).slice(0,600)); }
