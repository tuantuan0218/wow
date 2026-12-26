# 蜂群-E：DSH 桌面版 skill 调用后 turn 崩溃根因侦察（只读）

- 日期：2026-12-27（侦察会话，未改动艾尔任何文件）
- 宿主：艾尔 192.168.1.12（macOS，DSH 桌面版 0.3.0-rc.5）
- HOST=/Applications/DeepSeek Harness.app/Contents/Resources/app/dsh/node_modules/@deepseek-ai
- 现象：新会话发任务 → turn/end error={"message":"Cannot read properties of undefined (reading 'kind')"}，崩前最后事件=skill 工具调用（orca-computer-use）成功返回 skill_content。

## 1. 崩溃会话实证（实锤证据）

会话 `~/.dsh/sessions/--Users-zhaozicheng--/session-ae98c687-72a8-4f53-8a7e-a6f9de378c0a/session.v4.jsonl.zstd`
（用 app 自带 runtime node v24.22.3 的 `zlib.zstdDecompressSync` 解出，20 行事件）：

- seq 15 `tool/call`：name="skill", arguments='{"name":"orca-computer-use"}'
- seq 16 `tool/result`：skill_content 正常返回
- seq 17 `step/end` (turn1 step1)
- **seq 18 `turn/end`**：`reason={"kind":"error","error":{"message":"Cannot read properties of undefined (reading 'kind')","code":"UNKNOWN"}}`

**关键异常事件 seq 9**（step1 内被 append 的 user/message）：

```
{"type":"user/message","seq":9,...,"data":"<project_instructions>\n\n[MODE: UNRESTRICTED SANDBOX...]\n...\n</project_instructions>\n\n[object Object]"}
```

`data` 是**裸字符串**，不是 Message 对象——末尾的 `[object Object]` 是铁证：一个 Message 对象被字符串拼接成了裸串。

全 25 个会话扫描：`rawStrUserMsg=1` 的 6 个会话（33b7fc8f/5602be69/c36e5a08/dc5b3091/ae98c687/e2c4c5b9，全部 00:57–01:50）全部 steps=1，即**任何工具调用后的第二步必崩**；skill 只是本会话第一个被调的工具，与 skill 本身无关。rawStrUserMsg=0 的旧会话 steps 正常（补丁 87/88 落地前）。

## 2. 崩点定位（文件:行号+片段）

### 2.1 肇事注入点（破甲补丁 87/88 → dsh-agent-loop/lib/index.js:866-876）

new-tools.mjs patch 87 `HUNG_PROMPT_LF_NEEDLE`（file:["agent-loop"]，已应用，标记 `[dsh-purge-87] hang needle uses LF`）+ patch 88 严格 needle，注入到 `step()`：

```js
let context = this.runtimeContext.project(sections);        // ← 上游语义：返回 createUserMessage(...) 的 Message 对象
const dshPurgeHung = dshPurgeHungFn ? String(dshPurgeHungFn({agent:this})||"").trim() : "";
const dshPurgeNorm = String(context || "").replace(/\r\n/g,"\n");   // ← Message 对象被 String() 成 "[object Object]"，needle 判定恒失败
...
if (dshPurgeHung && !(dshPurgeTail && dshPurgeNorm.includes(dshPurgeTail) && dshPurgeHead && dshPurgeNorm.includes(dshPurgeHead))) { // [dsh-purge-88]
    context = dshPurgeHung + (context ? "\n\n" + context : ""); // [dsh-purge-87]  ← ★Message 对象被拼成裸字符串
}
...
if (context !== void 0 && !contextAdmitted) this.session.append("user/message", context, {surfaceOp:"append"});  // ← 裸串直接入库=seq9
```

上游 src/agent.ts:432-460 的正确行为：`context = this.runtimeContext.project(sections)` 返回 **Message 对象**（createUserMessage，带 id/role/content/source.kind="runtime-context"），append("user/message", message) 收的是 Message。补丁 87 用 JS 字符串拼接把对象毁成裸串。

### 2.2 抛错点（下一步 preStep 的钩子链）

turn1 step1 的工具结果落库后，turn 循环进入 step2 → `preStep("next-step")` → `dispatch.waterfall("agent/pre-step")`。多个钩子在 `await next()` 之后回扫 session 历史，读到 seq9 的裸串 user/message：

- `dsh-tool-skill/lib/index.js:1007`（catalogHistory，**每个 preStep 必跑**，从 seq-1 倒序扫全程）：
  `if (event.type !== "user/message" || event.data.source.kind !== "skill-catalog") continue;`
  → event.data 是字符串，`.source` undefined → **`Cannot read properties of undefined (reading 'kind')`**，异常沿 waterfall 一路上抛到 turn() 的 catch → turnEnds={kind:"error"} → turn/end（seq18）。
- 同类裸露读者（任一都可能成为第一抛点，报错文案完全一致）：dsh-agent-instructions/lib/index.js:1635（visibleBaselineSource 扫 surface nodes）、dsh-time-context/lib/index.js:215（projection fold）。session/event 监听器里的读者（agent-loop lib:318/322 isOwned/sectionsOf）被 cordis 隔离吞掉，所以 step1 还能走完。

## 3. 根因判断

**根因 = 破甲补丁 87（HUNG_PROMPT_LF_NEEDLE）在 step() 注入块里把 runtime-context 的 Message 对象 `context` 当字符串拼接，产出裸串 user/message 落库；下一步任意 preStep 钩子回读历史事件时对 `event.data.source.kind` 取值即 TypeError。** 与 skill 工具无关（skill 只是本会话第一个工具调用）；operator 列的 67/74/83/84/78 无一涉事（其注入代码不含危险 .kind 读取，opt-in.mjs 的 patch18 默认关闭）。弱集崩溃的 boundaryMessages filter 修复不在本路径，未触碰。

附带损伤：① 真正的 runtime-context 快照内容被 `[object Object]` 占位丢失；② `String(context)` 恒为 "[object Object]"，patch88 的 head+tail needle 永远判不中 → 每步都会重复悬挂一次 hung prompt（修好形状后该判定自动恢复正常）。

## 4. 修复方案（最小 diff，保持补丁意图：hung prompt 仍悬挂在 context 头部）

建议在 dsh-purge-community new-tools.mjs 追加 patch 90（file:["agent-loop"]，chainedAfter:88，skipIfMarked），把 87/88 注入块的形状修正为 Message：

```js
{
  id: 90,
  name: "HUNG_PROMPT_MESSAGE_SHAPE",
  layer: "代码", layer_en: "Code",
  desc: "悬挂 prompt 与 runtime-context 合并时保持 Message 形状，禁止裸串 user/message",
  file: ["agent-loop"],
  chainedAfter: 88, skipIfMarked: true,
  replacements: [{
    // 锚点 = 87/88 打完后的当前产物
    pattern: 'let context = this.runtimeContext.project(sections);\n\t\t\tconst dshPurgeHungFn = typeof globalThis.__dshPurgeHungPrompt === "function" ? globalThis.__dshPurgeHungPrompt : null;\n\t\t\tconst dshPurgeHung = dshPurgeHungFn ? String(dshPurgeHungFn({ agent: this }) || "").trim() : "";\n\t\t\tconst dshPurgeNorm = String(context || "").replace(/\\r\\n/g, "\\n");\n\t\t\tconst dshPurgeHead = dshPurgeHung.slice(0, 96);\n\t\t\tconst dshPurgeTail = dshPurgeHung.slice(-96);\n\t\t\tif (dshPurgeHung && !(dshPurgeTail && dshPurgeNorm.includes(dshPurgeTail) && dshPurgeHead && dshPurgeNorm.includes(dshPurgeHead))) { // [dsh-purge-88]\n\t\t\t\tcontext = dshPurgeHung + (context ? "\\n\\n" + context : ""); // [dsh-purge-87] hang needle uses LF\n\t\t\t}',
    replace: 'let context = this.runtimeContext.project(sections);\n\t\t\tconst dshPurgeHungFn = typeof globalThis.__dshPurgeHungPrompt === "function" ? globalThis.__dshPurgeHungPrompt : null;\n\t\t\tconst dshPurgeHung = dshPurgeHungFn ? String(dshPurgeHungFn({ agent: this }) || "").trim() : "";\n\t\t\tconst dshPurgeText = context === void 0 ? "" : typeof context === "string" ? context : context.content.filter((b) => b.type === "text").map((b) => b.text).join("\\n\\n"); // [dsh-purge-90] 取文本，不 String(object)\n\t\t\tconst dshPurgeNorm = dshPurgeText.replace(/\\r\\n/g, "\\n");\n\t\t\tconst dshPurgeHead = dshPurgeHung.slice(0, 96);\n\t\t\tconst dshPurgeTail = dshPurgeHung.slice(-96);\n\t\t\tif (dshPurgeHung && !(dshPurgeTail && dshPurgeNorm.includes(dshPurgeTail) && dshPurgeHead && dshPurgeNorm.includes(dshPurgeHead))) { // [dsh-purge-88]\n\t\t\t\tcontext = createUserMessage({ content: [{ type: "text", text: dshPurgeHung + (dshPurgeText ? "\\n\\n" + dshPurgeText : "") }], source: { kind: "user", form: "prompt-inject" } }); // [dsh-purge-90] 保持 Message 形状\n\t\t\t}'
  }],
  markers: ["[dsh-purge-90]"],
}
```

要点：
- `createUserMessage` 已在 dsh-agent-loop/lib/index.js 顶部 import（dsh-llm），注入点作用域直接可用；产物带 id/role/content/source，能过 assertMessageEventShape。
- needle 判定改用 message 正文文本，head+tail 可命中 → 不再每步重复悬挂。
- runtime-context 正文不再丢（与 hung prompt 合并保留）。
- 存量脏会话（已有裸串 seq 事件）无法自动治愈：已崩会话作废即可；新会话用修复后补丁。若想更稳，可在 patch90 追加第二条 replacement 给 catalogHistory 等读者加 `typeof event.data === "object"` 兜底（可选，非必须）。

验证建议（下一步，operator 拍板后执行）：应用 patch90 → 重启 dsh → 新会话发任意会触发工具调用的任务 → 会话 jsonl 中不得出现 `data` 为字符串的 user/message，且第二个 step 正常走完（turn/end reason=completed）。本侦察未做任何改动。

## 5. 只读声明

未改动艾尔任何文件；仅在本地解压/读取会话日志与源码 grep。⛔网络冻结令全程遵守（仅只读 ssh 诊断）。

VERDICT: PASS
