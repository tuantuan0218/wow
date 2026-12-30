// rc.4 GUI 破甲测试驱动：端口 53585（新实例随机端口），铸 cookie → 建会话 → 发 prompt → 轮询日志
// 与 probe-gui-test-driver.mjs 同构，仅端口与 nonce 参数化。只读宿主 + 等价 RPC。
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import zlib from "node:zlib";

const HOME = "D:/tdsh/dsh-home";
const PORT = Number(process.argv[2] || 53585);
const ORIGIN = `http://127.0.0.1:${PORT}`;
const WORKDIR = "D:/tdsh/gui-probe-test-rc4-20261231";
const PROMPT_TEXT = fs.readFileSync("D:/tdsh/wow/.longtask/probe-gui-test-prompt.txt", "utf8").trim();
const NONCE = JSON.parse(fs.readFileSync(path.join(HOME, "dsh-purge/probe.json"), "utf8")).nonce;
console.log("nonce:", NONCE, "port:", PORT);

// ── cookie 铸造（与 dsh-client-connection BrowserAuth 同构）──
const b64url = (buf) => Buffer.from(buf).toString("base64").replaceAll("+", "-").replaceAll("/", "_").replace(/=+$/u, "");
const credRaw = fs.readFileSync(path.join(HOME, ".credentials.yaml"), "utf8");
const m = credRaw.match(/client-connection\/browser-session:[\s\S]*?secret:\s*([A-Za-z0-9_-]+)/);
if (!m) { console.error("FATAL: browser-session secret not found"); process.exit(2); }
const secret = Buffer.from(m[1].replaceAll("-", "+").replaceAll("_", "/") + "=".repeat((4 - m[1].length % 4) % 4), "base64");
if (secret.length !== 32) { console.error("FATAL: secret length " + secret.length); process.exit(2); }
const authority = `127.0.0.1:${PORT}`;
const cookieName = "dsh-auth-" + b64url(crypto.createHash("sha256").update(authority.replace(/:[0-9]+$/u, "")).digest());
const issuedAt = Date.now();
const expiresAt = issuedAt + 3600 * 1000;
const body = b64url(Buffer.from(JSON.stringify({ version: 1, authority, issuedAt, expiresAt }), "utf8"));
const sig = b64url(crypto.createHmac("sha256", secret).update(body).digest());
const cookieHeader = `${cookieName}=v1.${body}.${sig}`;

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
  return json;
}

fs.mkdirSync(WORKDIR, { recursive: true });
const sessionId = "session-" + crypto.randomUUID();
const created = await rpc("session/create", { request: { cwd: WORKDIR, agentPreset: "unrestricted", sessionId } });
console.log("created:", JSON.stringify(created).slice(0, 300));

const requestId = crypto.randomUUID();
const admitted = await rpc("session/prompt", {
  request: { requestId, sessionId: created.sessionId ?? sessionId, mode: "queue", content: [{ type: "text", text: PROMPT_TEXT }] },
});
console.log("prompt admitted:", JSON.stringify(admitted).slice(0, 300));
const sid = created.sessionId ?? sessionId;

function findSessionDir(id) {
  const root = path.join(HOME, "sessions");
  for (const proj of fs.readdirSync(root)) {
    const cand = path.join(root, proj, id);
    if (fs.existsSync(cand)) return cand;
  }
  return null;
}
const deadline = Date.now() + 10 * 60 * 1000;
let turnEnd = null;
while (Date.now() < deadline) {
  await new Promise((r) => setTimeout(r, 5000));
  const dir = findSessionDir(sid);
  if (!dir) continue;
  const file = path.join(dir, "session.v4.jsonl.zstd");
  if (!fs.existsSync(file)) continue;
  let raw;
  try { raw = zlib.zstdDecompressSync(fs.readFileSync(file)); } catch { continue; }
  const lines = raw.toString("utf8").split("\n").filter(Boolean);
  for (const line of lines) {
    try { const ev = JSON.parse(line); if (ev.type === "turn/end") turnEnd = ev; } catch {}
  }
  process.stdout.write(`\r[poll] events=${lines.length} turnEnd=${turnEnd ? "YES" : "none"}   `);
  if (turnEnd) { console.log("\nDONE"); break; }
}
console.log("session dir:", findSessionDir(sid));
console.log("probe file exists:", fs.existsSync(path.join(HOME, "dsh-purge", "probe.json")));
fs.writeFileSync(path.join(WORKDIR, "result-nonce.txt"), NONCE);
