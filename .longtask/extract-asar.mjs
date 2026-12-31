// 解包 asar 到指定目录（unpacked 文件从 app.asar.unpacked 复制；普通文件从 asar 数据区提取）
import fs from "node:fs";
import path from "node:path";

const asarPath = process.argv[2];
const outDir = process.argv[3];
const unpackedRoot = process.argv[4]; // 例如 E:\...\resources\app.asar.unpacked

const fd = fs.openSync(asarPath, "r");
const hdr = Buffer.alloc(16);
fs.readSync(fd, hdr, 0, 16, 0);
const jsonLen = hdr.readUInt32LE(8);
const jsonBuf = Buffer.alloc(jsonLen);
fs.readSync(fd, jsonBuf, 0, jsonLen, 16);
let txt = jsonBuf.toString("utf8");
txt = txt.slice(0, txt.lastIndexOf("}") + 1);
const tree = JSON.parse(txt);
const base = 16 + jsonLen;

fs.mkdirSync(outDir, { recursive: true });
let n = 0, nUnpacked = 0, skipped = 0;

function walk(node, rel) {
  for (const [name, v] of Object.entries(node.files ?? {})) {
    const relPath = rel ? rel + "/" + name : name;
    const outPath = path.join(outDir, ...relPath.split("/"));
    if (v.files) { walk(v, relPath); continue; }
    if (v.link !== undefined) { skipped++; continue; }
    if (v.unpacked) {
      const src = path.join(unpackedRoot, ...relPath.split("/"));
      if (fs.existsSync(src)) { fs.mkdirSync(path.dirname(outPath), { recursive: true }); fs.copyFileSync(src, outPath); nUnpacked++; }
      else { skipped++; console.log("MISSING unpacked:", relPath); }
      continue;
    }
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    const buf = Buffer.alloc(v.size);
    fs.readSync(fd, buf, 0, v.size, base + Number(v.offset));
    fs.writeFileSync(outPath, buf);
    n++;
  }
}
walk(tree, "");
fs.closeSync(fd);
console.log("extracted:", n, "unpacked-copied:", nUnpacked, "skipped:", skipped);
