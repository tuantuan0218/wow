// 并行解包 asar：头部解析一次，文件写入用 worker_threads 并行
import fs from "node:fs";
import path from "node:path";
import { Worker, isMainThread, workerData, parentPort } from "node:worker_threads";

const asarPath = process.argv[2];
const outDir = process.argv[3];
const unpackedRoot = process.argv[4];
const CONC = Number(process.argv[5] || 8);

if (isMainThread) {
  const data = fs.readFileSync(asarPath);
  const hdrLen = data.readUInt32LE(8);
  let txt = data.subarray(16, 16 + hdrLen).toString("utf8");
  txt = txt.slice(0, txt.lastIndexOf("}") + 1);
  const tree = JSON.parse(txt);
  const base = 16 + hdrLen;

  // 收集所有文件（flat list）
  const files = [];
  function walk(node, rel) {
    for (const [name, v] of Object.entries(node.files ?? {})) {
      const relPath = rel ? rel + "/" + name : name;
      if (v.files) { walk(v, relPath); continue; }
      if (v.link !== undefined) continue;
      files.push({ relPath, unpacked: !!v.unpacked, offset: v.offset !== undefined ? Number(v.offset) : 0, size: Number(v.size || 0) });
    }
  }
  walk(tree, "");

  fs.mkdirSync(outDir, { recursive: true });
  const chunks = Array.from({ length: CONC }, () => []);
  files.forEach((f, i) => chunks[i % CONC].push(f));

  const t0 = Date.now();
  let done = 0;
  await Promise.all(chunks.map((chunk, wi) => new Promise((res, rej) => {
    const w = new Worker(new URL(import.meta.url), {
      workerData: { asarPath, outDir, unpackedRoot, base, chunk, wi },
    });
    w.on("message", (m) => { done += m.n; if (done % 2000 === 0) process.stdout.write(`\rprogress: ${done}/${files.length}`); });
    w.on("error", rej);
    w.on("exit", (c) => c === 0 ? res() : rej(new Error("worker " + wi + " exit " + c)));
  })));
  console.log(`\ndone: ${done}/${files.length} in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
} else {
  const { asarPath, outDir, unpackedRoot, base, chunk, wi } = workerData;
  const data = fs.readFileSync(asarPath);
  let n = 0;
  for (const f of chunk) {
    const outPath = path.join(outDir, ...f.relPath.split("/"));
    if (f.unpacked) {
      const src = path.join(unpackedRoot, ...f.relPath.split("/"));
      if (fs.existsSync(src)) { fs.mkdirSync(path.dirname(outPath), { recursive: true }); fs.copyFileSync(src, outPath); }
    } else {
      fs.mkdirSync(path.dirname(outPath), { recursive: true });
      fs.writeFileSync(outPath, data.subarray(base + f.offset, base + f.offset + f.size));
    }
    n++;
  }
  parentPort.postMessage({ n });
}