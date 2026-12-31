// 0.4 真实对话验收：铸造 cookie → session/create → session/prompt → 轮询是否产生 turn 输出
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";

const HOME = "D:/tdsh/dsh-home-040";
const PORT = Number(process.argv[2] || 60161);
const ORIGIN = `http://127.0.0.1:${PORT}`;
const WORKDIR = "D:/tdsh/tmp/verify-040-chat";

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

async function rpc(method, args, timeoutMs = 60000) {
  const rpcId = crypto.randomUUID();
  const res = await fetch(`${ORIGIN}/api/${method}`, {
    method: "POST",
    headers: { "content-type": "application/json", host: authority, cookie: cookieHeader, origin: ORIGIN },
    body: JSON.stringify({ type: "client-request", rpcId, method, payload: { args } }),
    signal: AbortSignal.timeout(timeoutMs),
  });
  const text = await res.text();
  let json;
  try { json = JSON.parse(text); } catch { json = { parseError: text.slice(0, 300) }; }
  if (!res.ok) throw new Error(`${method}: HTTP ${res.status} ${text.slice(0, 300)}`);
  const result = json.result ?? json;
  if (result.ok !== true) throw new Error(`${method}: RPC failure ${JSON.stringify(result.error ?? result).slice(0, 500)}`);
  return result.value;
}

const sessionId = `session-${crypto.randomUUID()}`;
fs.mkdirSync(WORKDIR, { recursive: true });
console.log("STEP1 session/create ...");
const created = await rpc("session/create", { request: { cwd: WORKDIR, agentPreset: "unrestricted", sessionId } });
console.log("created:", JSON.stringify(created).slice(0, 400));

const sid = created.sessionId ?? sessionId;
console.log("STEP2 session/prompt (sid=" + sid + ") ...");
const admitted = await rpc("session/prompt", {
  request: {
    requestId: crypto.randomUUID(),
    sessionId: sid,
    mode: "queue",
    content: [{ type: "text", text: "回复两个字：在。" }],
  },
});
console.log("admitted:", JSON.stringify(admitted).slice(0, 400));

function findSessionDir(id) {
  const root = path.join(HOME, "sessions");
  if (!fs.existsSync(root)) return null;
  for (const proj of fs.readdirSync(root)) {
    const cand = path.join(root, proj, id);
    if (fs.existsSync(cand)) return cand;
  }
  return null;
}

console.log("STEP3 waiting for turn output ...");
const deadline = Date.now() + Number(process.argv[3] || 90000);
let dir = null;
while (Date.now() < deadline) {
  await new Promise((r) => setTimeout(r, 3000));
  if (!dir) dir = findSessionDir(sid);
  if (!dir) { console.log("  no session dir yet"); continue; }
  const files = fs.readdirSync(dir);
  console.log("  dir:", dir, "files:", files.join(","));
  const done = files.find((f) => f.includes("turn") || f.endsWith(".jsonl"));
  if (done) {
    const st = fs.statSync(path.join(dir, done));
    console.log("  ", done, st.size, "bytes");
    if (st.size > 200) { console.log("RESULT: PASS (session produced output)"); process.exit(0); }
  }
}
console.log("RESULT: TIMEOUT (no output within deadline)");
process.exit(1);
