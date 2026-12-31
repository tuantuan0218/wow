// 续跑解包：跳过已存在且大小一致的文件
import fs from "node:fs";
import path from "node:path";

const asarPath = process.argv[2];
const outDir = process.argv[3];
const unpackedRoot = process.argv[4];

const data = fs.readFileSync(asarPath);
const hdrLen = data.readUInt32LE(8);
let txt = data.subarray(16, 16 + hdrLen).toString("utf8");
txt = txt.slice(0, txt.lastIndexOf("}") + 1);
const tree = JSON.parse(txt);
const base = 16 + hdrLen;

let n = 0, nUnpacked = 0, skipped = 0, already = 0;

function walk(node, rel) {
  for (const [name, v] of Object.entries(node.files ?? {})) {
    const relPath = rel ? rel + "/" + name : name;
    const outPath = path.join(outDir, ...relPath.split("/"));
    if (v.files) { walk(v, relPath); continue; }
    if (v.link !== undefined) { skipped++; continue; }
    if (v.unpacked) {
      const src = path.join(unpackedRoot, ...relPath.split("/"));
      if (fs.existsSync(src)) {
        if (!fs.existsSync(outPath) || fs.statSync(outPath).size !== fs.statSync(src).size) {
          fs.mkdirSync(path.dirname(outPath), { recursive: true });
          fs.copyFileSync(src, outPath);
        }
        nUnpacked++;
      } else skipped++;
      continue;
    }
    if (fs.existsSync(outPath) && fs.statSync(outPath).size === v.size) { already++; continue; }
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, data.subarray(base + Number(v.offset), base + Number(v.offset) + v.size));
    n++;
  }
}
walk(tree, "");
fs.writeFileSync(path.join(outDir, ".extract_done"), String(Date.now()));
console.log("extracted:", n, "unpacked-copied:", nUnpacked, "already:", already, "skipped:", skipped);
