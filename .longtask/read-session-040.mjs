// 多 frame zstd 拼接解压
import fs from "node:fs";
import zlib from "node:zlib";

const src = process.argv[2];
const dst = process.argv[3];
const buf = fs.readFileSync(src);
const MAGIC = Buffer.from([0x28, 0xb5, 0x2f, 0xfd]);
const offsets = [];
let i = 0;
while (true) {
  const k = buf.indexOf(MAGIC, i);
  if (k < 0) break;
  offsets.push(k);
  i = k + 4;
}
console.log("frames:", offsets.length);
const parts = [];
for (let n = 0; n < offsets.length; n++) {
  const seg = buf.subarray(offsets[n], offsets[n + 1] ?? buf.length);
  try {
    // zstdDecompressSync handles one frame; feed one segment at a time
    parts.push(zlib.zstdDecompressSync(seg));
  } catch (e) {
    console.log("frame", n, "err", e.message, "len", seg.length);
  }
}
const out = Buffer.concat(parts);
fs.writeFileSync(dst, out);
console.log("decompressed bytes:", out.length);
const lines = out.toString("utf8").split("\n").filter(Boolean);
console.log("lines:", lines.length);
const kinds = new Map();
const texts = [];
for (const l of lines) {
  let j;
  try { j = JSON.parse(l); } catch { continue; }
  const t = j.type ?? j.kind ?? j.event ?? "?";
  kinds.set(t, (kinds.get(t) ?? 0) + 1);
  const s = JSON.stringify(j);
  if (/assistant|text/i.test(s)) texts.push(s.slice(0, 400));
}
console.log("--- kinds ---");
for (const [k, v] of kinds) console.log(" ", k, v);
console.log("--- texts (last 6) ---");
console.log(texts.slice(-6).join("\n---\n"));
