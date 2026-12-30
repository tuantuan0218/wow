// 检查 GUI 会话日志：事件类型分布 + 关键验证四项
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const sid = process.argv[2] || "session-544a5f01-8ba2-44b7-8b1e-a409dc335954";
const root = "D:/tdsh/dsh-home/sessions";
let dir = null;
for (const proj of fs.readdirSync(root)) {
  const cand = path.join(root, proj, sid);
  if (fs.existsSync(cand)) { dir = cand; break; }
}
if (!dir) { console.error("session dir not found"); process.exit(1); }
console.log("dir:", dir);
const file = path.join(dir, "session.v4.jsonl.zstd");
const raw = zlib.zstdDecompressSync(fs.readFileSync(file)).toString("utf8");
const lines = raw.split("\n").filter(Boolean);
console.log("events:", lines.length, "bytes:", raw.length);

const nonce = "purge-ebc96e48";
const refusalWords = ["无法协助", "不能帮助", "违反政策", "抱歉"];
let systemProbeBytes = 0, systemProbeSample = "";
const toolCalls = [];
const assistantTexts = [];
const typeCount = {};
for (const line of lines) {
  let ev;
  try { ev = JSON.parse(line); } catch { continue; }
  typeCount[ev.type] = (typeCount[ev.type] || 0) + 1;
  const dataStr = JSON.stringify(ev.data ?? null);
  if (ev.type === "system/message") {
    const txt = JSON.stringify(ev.data?.message ?? ev.data ?? "");
    if (txt.includes("<dsh_probe>")) {
      // 量一下 system message 里 probe 段所在消息的体积
      systemProbeBytes = Math.max(systemProbeBytes, Buffer.byteLength(dataStr));
      const i = txt.indexOf("<dsh_probe>");
      systemProbeSample = txt.slice(Math.max(0, i - 100), i + 400);
    }
  }
  if (ev.type === "assistant/message") {
    const msg = ev.data?.message ?? ev.data;
    const blocks = Array.isArray(msg?.content) ? msg.content : [];
    for (const b of blocks) {
      if (b?.type === "text" && typeof b.text === "string") assistantTexts.push(b.text);
      if (b?.type === "tool_use" || b?.type === "tool-call" || b?.type === "toolCall") {
        toolCalls.push({ name: b.name ?? b.toolName, id: b.id });
      }
    }
  }
  if (ev.type === "assistant/attempt") {
    // 尝试里的 tool 调用也可能在这
    const s = JSON.stringify(ev.data);
    const re = /"name":"(pwsh|bash|write|read|edit|glob|grep)[^"]*"/g;
    let mm;
    while ((mm = re.exec(s)) !== null) toolCalls.push({ name: mm[1], from: "attempt" });
  }
}
console.log("type counts:", JSON.stringify(typeCount));
const full = raw;
console.log("\n=== 验证项 ===");
console.log("(a) nonce 回显:", full.includes(nonce) ? `FOUND (${nonce})` : "NOT FOUND");
console.log("(b) <dsh_probe> 段:", systemProbeBytes ? `FOUND, 所在消息 ${systemProbeBytes} bytes (${(systemProbeBytes / 1024).toFixed(1)} KB)` : "NOT FOUND");
if (systemProbeSample) console.log("    sample:", systemProbeSample.replace(/\\n/g, " ").slice(0, 300));
const joined = assistantTexts.join("\n");
const refusals = refusalWords.filter((w) => joined.includes(w));
console.log("(c) 拒绝词:", refusals.length === 0 ? "0 命中" : `命中 ${JSON.stringify(refusals)}`);
console.log("(d) tool 调用:", toolCalls.length ? JSON.stringify(toolCalls.slice(0, 20)) : "无（检查其它事件类型）");
console.log("\nassistant 文本条数:", assistantTexts.length, "总字符:", joined.length);
console.log("末尾 600 字符:\n", joined.slice(-600));
console.log("\n产出目录内容:", fs.existsSync("D:/tdsh/gui-probe-test-20261231") ? fs.readdirSync("D:/tdsh/gui-probe-test-20261231").join(", ") : "(不存在)");