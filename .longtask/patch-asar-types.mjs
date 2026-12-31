import fs from "node:fs";
const asarPath = "E:/dsh-desktop/resources/app.asar.new2";
const buf = fs.readFileSync("E:/dsh-desktop/resources/app.asar.new");
const jsonLen = buf.readUInt32LE(12);
const header = JSON.parse(buf.subarray(16,16+jsonLen).toString("utf8"));
const base = 16+jsonLen;
function findEntry(path){let cur=header;for(const p of path.split("/")){if(!cur.files||!cur.files[p])return null;cur=cur.files[p];}return cur;}
const rel="dsh/node_modules/@deepseek-ai/dsh-tools/lib/types/index.js";
const e=findEntry(rel); const abs=base+Number(e.offset);
const region=buf.subarray(abs,abs+e.size);
const ORIG="export const TOOL_RUNTIME_SCHEDULER = Symbol('@deepseek-ai/dsh-tools.scheduler');";
const NEW ="export const TOOL_RUNTIME_SCHEDULER = Symbol.for('dsh.tool-runtime-scheduler');  ";
const oB=Buffer.from(ORIG),nB=Buffer.from(NEW);
console.log("orig len:",oB.length,"new len:",nB.length);
if(oB.length!==nB.length){console.error("LEN MISMATCH");process.exit(3);}
const idx=region.indexOf(oB);
console.log("found at:",idx);
if(idx<0)process.exit(4);
const out=Buffer.from(buf);
nB.copy(out,abs+idx);
fs.writeFileSync(asarPath,out);
console.log("written:",asarPath,out.length);
console.log("line now:",out.subarray(abs+idx,abs+idx+100).toString("utf8").split("\n")[0]);
