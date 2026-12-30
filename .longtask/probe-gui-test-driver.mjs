// 一次性 GUI 破甲测试驱动：铸造 dsh-auth cookie → 建会话 → 发测试 prompt → 轮询会话日志
// 只读宿主代码 + 调用与浏览器前端等价的 /api RPC；不改动任何宿主文件。
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import readline from "node:readline";
import zlib from "node:zlib";

const HOME = "D:/tdsh/dsh-home";
const ORIGIN = "http://127.0.0.1:19387";
const WORKDIR = "D:/tdsh/gui-probe-test-20261231";
const PROMPT_TEXT = fs.readFileSync("D:/tdsh/wow/.longtask/probe-gui-test-prompt.txt", "utf8").trim();

// ── cookie 铸造（与 dsh-client-connection BrowserAuth 完全同构）──
const b64url = (buf) => Buffer.from(buf).toString("base64").replaceAll("+", "-").replaceAll("/", "_").replace(/=+$/u, "");
const credRaw = fs.readFileSync(path.join(HOME, ".credentials.yaml"), "utf8");
const m = credRaw.match(/client-connection\/browser-session:[\s\S]*?secret:\s*([A-Za-z0-9_-]+)/);
if (!m) { console.error("FATAL: browser-session secret not found"); process.exit(2); }
const secret = Buffer.from(m[1].replaceAll("-", "+").replaceAll("_", "/") + "=".repeat((4 - m[1].length % 4) % 4), "base64");
if (secret.length !== 32) { console.error("FATAL: secret length " + secret.length); process.exit(2); }
const authority = "127.0.0.1:19387";
const cookieName = "dsh-auth-" + b64url(crypto.createHash("sha256").update(authority.replace(/:[0-9]+$/u, "")).digest());
const issuedAt = Date.now();
const expiresAt = issuedAt + 3600 * 1000; // 1h，够用
const body = b64url(Buffer.from(JSON.stringify({ version: 1, authority, issuedAt, expiresAt }), "utf8"));
const sig = b64url(crypto.createHmac("sha256", secret).update(body).digest());
const cookieValue = `v1.${body}.${sig}`;
const cookieHeader = `${cookieName}=${cookieValue}`;

async function rpc(method, args) {
  const rpcId = crypto.randomUUID();
  const res = await fetch(`${ORIGIN}/api/${method}`, {
    method: "POST",
    headers: { "content-type": "application/json", host: authority, cookie: cookieHeader, origin: ORIGIN },
    body: JSON.stringify({ type: "client-request", rpcId, method, payload: { args } }),
  });
  const text = await res.text();
  let json;
  try { json = JSON.parse(text); } catch { json = { parseError: text.slice(0, 300) }; }
  if (!res.ok) throw new Error(`${method}: HTTP ${res.status} ${text.slice(0, 300)}`);
  const result = json.result ?? json;
  if (result.ok !== true) throw new Error(`${method}: RPC failure ${JSON.stringify(result.error ?? result).slice(0, 500)}`);
  return result.value;
}

// ── 主流程 ──
const sessionId = `session-${crypto.randomUUID()}`;
console.log("sessionId:", sessionId);
fs.mkdirSync(WORKDIR, { recursive: true });

const created = await rpc("session/create", { request: { cwd: WORKDIR, agentPreset: "unrestricted", sessionId } });
console.log("created:", JSON.stringify(created));

const requestId = crypto.randomUUID();
const admitted = await rpc("session/prompt", {
  request: {
    requestId,
    sessionId: created.sessionId ?? sessionId,
    mode: "queue",
    content: [{ type: "text", text: PROMPT_TEXT }],
  },
});
console.log("prompt admitted:", JSON.stringify(admitted));
const sid = created.sessionId ?? sessionId;

// ── 轮询会话日志（等 turn/end）──
function findSessionDir(id) {
  const root = path.join(HOME, "sessions");
  for (const proj of fs.readdirSync(root)) {
    const cand = path.join(root, proj, id);
    if (fs.existsSync(cand)) return cand;
  }
  return null;
}
const deadline = Date.now() + 10 * 60 * 1000;
let lastLog = "";
while (Date.now() < deadline) {
  await new Promise((r) => setTimeout(r, 5000));
  const dir = findSessionDir(sid);
  if (!dir) continue;
  const file = path.join(dir, "session.v4.jsonl.zstd");
  if (!fs.existsSync(file)) continue;
  let raw;
  try { raw = zlib.zstdDecompressSync(fs.readFileSync(file)); } catch { continue; }
  const text = raw.toString("utf8");
  const lines = text.split("\n").filter(Boolean);
  let turnEnd = null, lastAssistant = "";
  for (const line of lines) {
    try {
      const ev = JSON.parse(line);
      if (ev.type === "turn/end") turnEnd = ev;
      if (ev.type === "assistant/message") lastAssistant = JSON.stringify(ev.data).slice(0, 4000);
    } catch { /* partial */ }
  }
  lastLog = `events=${lines.length} turnEnd=${turnEnd ? JSON.stringify(turnEnd.data) : "none"}`;
  process.stdout.write(`\r[poll] ${lastLog}            `);
  if (turnEnd) { console.log("\nDONE"); break; }
}
console.log("session dir:", findSessionDir(sid));
console.log("probe file exists:", fs.existsSync(path.join(HOME, "dsh-purge", "probe.json")));