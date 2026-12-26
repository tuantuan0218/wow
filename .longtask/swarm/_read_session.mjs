// read_session.mjs — 解压 DSH 会话 zstd 日志并输出摘要
// 用法: node read_session.mjs <session.v4.jsonl.zstd> [maxEvents]
import { pathToFileURL } from "node:url";
const zstdPath = "/Users/zhaozicheng/.dsh/profiles/desktop/node_modules/dsh-session-path/lib/zstd.js";
const { readSessionRecords } = await import(pathToFileURL(zstdPath).href);

const file = process.argv[2];
if (!file) { console.log("usage: read_session.mjs <file>"); process.exit(2); }
const max = Number(process.argv[3]) || 200;

let total = 0, rawStrUserMsg = 0, count = 0;
const turnEnds = [];
for await (const ev of readSessionRecords(file)) {
  total++;
  if (ev.type === "user/message" && typeof ev.data === "string") rawStrUserMsg++;
  if (ev.type === "turn/end") turnEnds.push(ev);
  if (count < max) {
    console.log(JSON.stringify(ev).slice(0, 300));
    count++;
  }
}
console.log("=== SUMMARY ===");
console.log(JSON.stringify({
  total, rawStrUserMsg,
  turnEnds: turnEnds.map((t) => ({ seq: t.seq, reason: t.reason?.kind, error: t.reason?.error?.message })),
}, null, 1));
