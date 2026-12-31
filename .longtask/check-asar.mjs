import fs from "node:fs";
const p = process.argv[2];
const fd = fs.openSync(p, "r");
const b = Buffer.alloc(16);
fs.readSync(fd, b, 0, 16, 0);
const jsonLen = b.readUInt32LE(8);
const jsonBuf = Buffer.alloc(jsonLen);
fs.readSync(fd, jsonBuf, 0, jsonLen, 16);
fs.closeSync(fd);
let txt = jsonBuf.toString("utf8");
// 尾部可能有 padding，找到最后一个 }
const end = txt.lastIndexOf("}");
txt = txt.slice(0, end + 1);
let parsed = null;
try { parsed = JSON.parse(txt); } catch (e) { console.log("JSON parse fail:", e.message); }
if (parsed) console.log("JSON parse OK, top keys:", Object.keys(parsed).slice(0,5).join(","));
const found = [];
const walk = (node, prefix) => {
  for (const [k, v] of Object.entries(node.files ?? {})) {
    const p2 = prefix ? prefix + "/" + k : k;
    if (v.files) walk(v, p2);
    else if (/dsh-desktop-host.*index\.js$|dsh-tools.*index\.js$/.test(p2)) found.push(p2);
  }
};
if (parsed) walk(parsed, "");
console.log("匹配条目数:", found.length);
console.log(found.slice(0, 10).join("\n"));
