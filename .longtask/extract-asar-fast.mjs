// 解包 asar（整块读入 + 内存切片，快）
import fs from "node:fs";
import path from "node:path";

const asarPath = process.argv[2];
const outDir = process.argv[3];
const unpackedRoot = process.argv[4];

const data = fs.readFileSync(asarPath); // ~116MB 一次读入
const hdrLen = data.readUInt32LE(8);
let txt = data.subarray(16, 16 + hdrLen).toString("utf8");
txt = txt.slice(0, txt.lastIndexOf("}") + 1);
const tree = JSON.parse(txt);
const base = 16 + hdrLen;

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
      else skipped++;
      continue;
    }
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, data.subarray(base + Number(v.offset), base + Number(v.offset) + v.size));
    n++;
  }
}
walk(tree, "");
console.log("extracted:", n, "unpacked-copied:", nUnpacked, "skipped:", skipped);
