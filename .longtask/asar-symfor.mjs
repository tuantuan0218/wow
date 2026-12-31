// asar-symfor.mjs — inspect / patch dsh-tools scheduler Symbol line inside app.asar (same-length)
import fs from "node:fs";
const asarPath = process.argv[2] ?? "E:/dsh-desktop/resources/app.asar";
const mode = process.argv[3] ?? "inspect"; // inspect | patch
const outPath = process.argv[4] ?? "E:/dsh-desktop/resources/app.asar.new";

const buf = fs.readFileSync(asarPath);
const jsonLen = buf.readUInt32LE(12);
const header = JSON.parse(buf.subarray(16, 16 + jsonLen).toString("utf8"));
console.log("asar header jsonLen:", jsonLen);

function findEntry(path) {
  let cur = header;
  for (const p of path.split("/")) {
    if (!cur.files || !cur.files[p]) return null;
    cur = cur.files[p];
  }
  return cur;
}
const base = 16 + jsonLen;
const rel = "dsh/node_modules/@deepseek-ai/dsh-tools/lib/index.js";
const entry = findEntry(rel);
if (!entry) { console.error("entry not found:", rel); process.exit(2); }
const abs = base + Number(entry.offset);
console.log(`${rel}: size=${entry.size} absOffset=${abs} dataBase=${base}`);

const region = buf.subarray(abs, abs + entry.size);
// cross-check against extracted copy if present
const ext = "E:/dsh-desktop-020-restored/_extract_probe/dsh/node_modules/@deepseek-ai/dsh-tools/lib/index.js";
if (fs.existsSync(ext)) {
  const extBuf = fs.readFileSync(ext);
  console.log("extracted copy:", extBuf.length, "bytes; asar entry:", entry.size, "bytes; identical:",
    extBuf.length === entry.size && extBuf.equals(region));
}

const ORIG = 'const TOOL_RUNTIME_SCHEDULER = Symbol("@deepseek-ai/dsh-tools.scheduler");';
const NEW  = 'const TOOL_RUNTIME_SCHEDULER = Symbol.for("dsh.tool-runtime-scheduler")  ;';
const origB = Buffer.from(ORIG, "utf8");
const newB = Buffer.from(NEW, "utf8");
console.log("orig line len:", origB.length, "new line len:", newB.length);
if (origB.length !== newB.length) { console.error("LENGTH MISMATCH — abort"); process.exit(3); }

const idx = region.indexOf(origB);
console.log("orig line found at region offset:", idx);
if (mode === "inspect") {
  // also show the types/index.js sibling for its own Symbol usage
  const relT = "dsh/node_modules/@deepseek-ai/dsh-tools/lib/types/index.js";
  const eT = findEntry(relT);
  if (eT) {
    const tAbs = base + Number(eT.offset);
    const tRegion = buf.subarray(tAbs, tAbs + eT.size);
    fs.writeFileSync("D:/tdsh/tmp/asar-types-index.js", tRegion);
    const i2 = tRegion.indexOf(origB);
    const sched = tRegion.indexOf(Buffer.from("TOOL_RUNTIME_SCHEDULER", "utf8"));
    console.log("types/index.js size:", eT.size, "own-orig-symbol-line:", i2, "first TOOL_RUNTIME_SCHEDULER ref:", sched);
    // dump first hit context
    if (sched >= 0) console.log("context:", tRegion.subarray(sched - 40, sched + 120).toString("utf8").replace(/\n/g, "\\n"));
  }
  process.exit(0);
}
if (mode === "patch") {
  if (idx < 0) { console.error("orig line NOT in asar region — abort"); process.exit(4); }
  const out = Buffer.from(buf); // copy
  newB.copy(out, abs + idx);
  // sanity: re-read patched region
  const check = out.subarray(abs, abs + entry.size).toString("utf8");
  if (!check.includes('Symbol.for("dsh.tool-runtime-scheduler")')) { console.error("verify failed"); process.exit(5); }
  fs.writeFileSync(outPath, out);
  console.log("patched copy written:", outPath, out.length, "bytes (orig", buf.length, ")");
  console.log("size identical:", out.length === buf.length);
}
