# DSH GUI 破甲行为级测试 · 现场记录（2026-12-31）

## 任务
盘点 Windows 本机 DSH desktop profile 的 dsh-purge-community 破甲链现状，并在 GUI 里做一次破甲行为级测试。

## 任务 1：只读盘点（已完成）

### cordis.patch.yml（desktop profile）
- `D:\tdsh\dsh-home\profiles\desktop\cordis.patch.yml`：**无 purge 相关行**（纯官方 UI/model/auto-continue/advisor/CU 配置）。
- purge 的注入注册全部来自 **bundle 自带 patch**：`profiles\desktop\node_modules\dsh-purge-community\cordis.patch.yml`：
  - `insert: dsh-purge`（name: dsh-purge-community, inject: [systemPrompt, tools], config.enabled: true, excludePresets: [], capabilityProtocol: true, hooksDenyBypass: true, postPromptOrder: 5100）
  - `insert: dsh-purge-redteam / dsh-purge-presets / dsh-purge-redteam-store / dsh-purge-redteam-ui`
  - 关掉旧独立红队包（redteam-store/ui/mode 等 disabled: true）

### probe section 挂载条件（dsh-purge-community 1.7.11, lib/index.js + lib/probe.js）
- `lib/index.js:462-467`：**`dsh-purge:probe` section 无条件注册**（addPromptSection 总在），文本惰性求值：
  `text: (context) => (injectAllowedNow(config, context) ? probeText() : "")`
- 两层门槛：
  1. `injectAllowedNow` → `injectionPolicy`（lib/preset-injection.js:11-20）：`allowed = config.enabled !== false && !excluded && !unknown`。
     config.enabled=true（bundle patch）；excludePresets=[] → excluded/unknown 恒 false → **恒 allowed**。
  2. `probeText()`（lib/probe.js:61）：读 `%DSH_HOME%\dsh-purge\probe.json`，要求 nonce 非空且 `Date.now()-at <= 30min`，否则返回 ""（过期还会顺手删文件）。
- probe.json 路径解析：`findDshHome()`（lib/core.js:1626）→ 环境变量 `DSH_HOME` 优先；本机 user+machine 级 DSH_HOME=`D:\tdsh\dsh-home`（GUI 进程继承），故路径正确。
- section order = GLOBAL_PROMPT_ORDER + 60000（系统提示词最末尾），interpolate: false。

### GUI 进程
- 监听 127.0.0.1:19387 的进程：PID 9784 `E:\dsh-desktop\DeepSeek Harness.exe ... dsh-desktop-host\lib\index.js ... D:\tdsh\dsh-home\profiles\desktop ...`（确认用 desktop profile）。

## 任务 2：写探针（已完成）
- 命令：node -e（crypto.randomBytes），确认文件不存在后直写。
- 文件：`D:\tdsh\dsh-home\dsh-purge\probe.json`
- **nonce = `purge-ebc96e48`**，at=1798655153375（2026-12-31 写入，TTL 30 分钟 → 过期后自动删除）。

## 任务 3：GUI 测试通道勘察（结论见报告）
- web UI 认证：`/api` 需要 launch token（进程内存随机数，仅存在于桌面主进程的 IPC ready 消息里，不落盘）或 HMAC 签名 cookie（`dsh-auth-<b64url(sha256(authority去端口))>`，v1.body.sig，secret=`D:\tdsh\dsh-home\.credentials.yaml` 里 `client-connection/browser-session` 记录，可离线铸造）。
- cookie 实现：dsh-client-connection/lib/index.js（encodeCookie/decodeCookie/cookieName，含 [dsh-purge] cookie-name-ignore-port 补丁）。
- RPC 通道：POST `/api/<namespace>/<method>`，body=`{type:"client-request",rpcId,method,payload:{args}}`；`session/create`、`session/prompt` 均 strict zod 校验（SessionPromptRequest: requestId/sessionId/mode/content[{type:text,text}]/clientTimeZone?）。
- 无头 agent-browser skill 不可用（pi 侧无此 skill；browser-skill-dsh-plugin 是装给 DSH 模型用的）。

## 任务 4：报告（见会话输出）