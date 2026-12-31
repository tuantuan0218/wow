import fs from "node:fs";
const p = process.argv[2];
const fd = fs.openSync(p, "r");
const b = Buffer.alloc(16);
fs.readSync(fd, b, 0, 16, 0);
const jsonLen = b.readUInt32LE(8);
const jsonBuf = Buffer.alloc(jsonLen);
fs.readSync(fd, jsonBuf, 0, jsonLen, 16);
let txt = jsonBuf.toString("utf8");
txt = txt.slice(0, txt.lastIndexOf("}") + 1);
const tree = JSON.parse(txt);
const base = 16 + jsonLen;
function get(rel) { let node = tree; for (const part of rel.split("/")) node = node.files?.[part]; return node; }
for (const rel of ["dsh/package.json", "dsh/node_modules/@deepseek-ai/dsh-tools/package.json"]) {
  const e = get(rel);
  if (!e) { console.log(rel, "not found"); continue; }
  console.log(rel, "keys:", Object.keys(e).join(","));
  const buf = Buffer.alloc(e.size);
  fs.readSync(fd, buf, 0, e.size, base + Number(e.offset));
  console.log("first 200 chars:", JSON.stringify(buf.toString("utf8").slice(0, 200)));
}
fs.closeSync(fd);
