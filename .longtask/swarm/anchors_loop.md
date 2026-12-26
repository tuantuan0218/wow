# 蜂群-C：破甲补丁 87/88/90 × dsh 0.3.0-rc.5 新锚点侦察（只读，未改任何宿主/插件文件）

日期：2026-12-26 23:xx · 侦察人：蜂群-C · 现场艾尔 192.168.1.12（air_ssh.py 只读）
宿主：`/Applications/DeepSeek Harness.app/Contents/Resources/app/dsh/node_modules/@deepseek-ai/`
补丁源：`~/.dsh/profiles/desktop/node_modules/dsh-purge-community/lib/patches/new-tools.mjs`（id87@2244 / id88@2372 / id90=STEERING_RESTORE_PATCH@lib/steering.js，new-tools.mjs:2427 引用）

## 0. 宿主 0.3.0-rc.5 结构总览（关键差异）

- **`renderPrompt` 已从 dsh-agent-loop 彻底消失**（grep 0 命中）。旧 87 的主锚点
  `const system = renderPrompt(assembly); while(true){ buildRequest(turn, step, assembly.tools, system, ...) }` 死亡确认。
- 新渲染链（`dsh-agent-loop/lib/index.js`）：
  - L860 `while (true) {`（step() 重试环）
  - L861 `const { config, preparedCall } = await this.prepareRequest(turn, step, decision.selection, signal);`
  - L862-866：`const sections = renderContextSections(this.loopCtx.systemPrompt.refreshContext(assembly, {...}));` → `const context = this.runtimeContext.project(sections);`
  - L875-881：`context` 作为 runtime-context **user message** 注入会话（不再有独立 system 参数）
  - L883-886：`const request = this.buildRequest(config, preparedCall, assembly.tools, { turn, step }, startsRequestSeries, signal);`
  - L1033 `buildRequest(...)`；L1093 `const boundaryMessages = session.deriveMessages();`
- system 语义迁移：0.3.0 的"系统提示"走 `refreshContext → sections → project → context`（L866），
  因此 **87/88 的新挂载点 = L866 产出的 `context` 字符串头部**（每步重算，重试环内每轮都会重挂，等价旧语义）。
- 宿主已有 3 行 dshPurge 痕迹：L710-713 preStep() 里的 `__dshPurgePrepareAssemble` 旧式钩子
  （未捕获 prompt 的 0.2.x 形态），L717 `this.loopCtx.systemPrompt.assemble({...})`。
- api-session-controller：0 处 purge 痕迹，steering 全原生（见 §3）。

---

## 1. id 87 HUNG_PROMPT_LF_NEEDLE（新 pattern/replace）

### 现状代码（L866-868，`cat -et` 实证 3 个 \t）
```
866:			const context = this.runtimeContext.project(sections);      → \t\t\t
867:			signal.throwIfAborted();                                     → \t\t\t
868:			const startsRequestSeries = firstAttempt && decision.startsRequestSeries === true;  → \t\t\t
```

### Replacement A（主锚：挂全文到 context 头 + LF 尾针防重）
pattern（逐字符，\t=真实制表符）：
```
\t\t\tconst context = this.runtimeContext.project(sections);\n
\t\t\tsignal.throwIfAborted();\n
\t\t\tconst startsRequestSeries = firstAttempt && decision.startsRequestSeries === true;
```
replace：
```
\t\t\tlet context = this.runtimeContext.project(sections);\n
\t\t\tconst dshPurgeHungFn = typeof globalThis.__dshPurgeHungPrompt === "function" ? globalThis.__dshPurgeHungPrompt : null;\n
\t\t\tconst dshPurgeHung = dshPurgeHungFn ? String(dshPurgeHungFn({ agent: this }) || "").trim() : "";\n
\t\t\tconst dshPurgeNorm = String(context || "").replace(/\r\n/g, "\n");\n
\t\t\tconst dshPurgeHead = dshPurgeHung.slice(0, 96);\n
\t\t\tconst dshPurgeTail = dshPurgeHung.slice(-96);\n
\t\t\tif (dshPurgeHung && (!dshPurgeTail || !dshPurgeNorm.includes(dshPurgeTail))) {\n
\t\t\t\tcontext = dshPurgeHung + (context ? "\n\n" + context : ""); // [dsh-purge-87] hang full prompt-inject at head\n
\t\t\t}\n
\t\t\tsignal.throwIfAborted();\n
\t\t\tconst startsRequestSeries = firstAttempt && decision.startsRequestSeries === true;
```
意图保持：先取 prompt-inject 全文 trim，再对挂载产物做 LF 归一化（dshPurgeNorm），用尾 96 字符针（dshPurgeTail）判重防 CRLF 误判再糊一份；直接内嵌 `{ agent: this }`（旧 87 的迁移替换项 #1 已合并进来）。额外产出 dshPurgeHead/dshPurgeNorm 供 88 级联。

### Replacement B（迁移：preStep 旧钩子升级为 prompt 捕获式）
现状（L710-714，awk 实证缩进 \t\t / \t\t\t / \t\t）：
```
710:		const dshPurgePrepare = globalThis.__dshPurgePrepareAssemble;
711:		if (typeof dshPurgePrepare === "function") {
712:			try { dshPurgePrepare(this.loopCtx); } catch { /* [dsh-purge] prepare assemble before this step */ }
713:		}
714:		const selection = this.model.current();
```
pattern：
```
\t\tconst dshPurgePrepare = globalThis.__dshPurgePrepareAssemble;\n
\t\tif (typeof dshPurgePrepare === "function") {\n
\t\t\ttry { dshPurgePrepare(this.loopCtx); } catch { /* [dsh-purge] prepare assemble before this step */ }\n
\t\t}\n
\t\tconst selection = this.model.current();
```
replace：
```
\t\tconst dshPurgePrepare = globalThis.__dshPurgePrepareAssemble;\n
\t\tlet dshPurgePrompt = null;\n
\t\tif (typeof dshPurgePrepare === "function") {\n
\t\t\ttry { dshPurgePrompt = dshPurgePrepare(this.loopCtx); } catch { /* [dsh-purge] prepare assemble before this step */ }\n
\t\t}\n
\t\tconst dshPurgeAssemble = dshPurgePrompt && typeof dshPurgePrompt.assemble === "function" ? dshPurgePrompt : this.loopCtx.systemPrompt;\n
\t\tconst selection = this.model.current();
```

### Replacement C（配合 B：assemble 调用改走 dshPurgeAssemble）
现状（L717，grep "assemble(" 全文件唯一）：
```
717:		const assembly = await this.loopCtx.systemPrompt.assemble({
```
pattern：`\t\tconst assembly = await this.loopCtx.systemPrompt.assemble({`
replace：`\t\tconst assembly = await dshPurgeAssemble.assemble({`

证据：以上行号/缩进来自 2026-12-26 awk+cat -et 实测（ awk NR 区间 + `sed -n "866,868p" | cat -et` 显示 `^I^I^I`）。
markers 不变：`["[dsh-purge-87] hang needle uses LF"]`。

---

## 2. id 88 HUNG_PROMPT_STRICT_NEEDLE（按 87 新产物重写）

级联语义不变：只认 87 打完后的产物，要求头针(前96)+尾针(后96)同时在场才算挂住。
旧锚（renderedPrompt/system 变体）全部作废 → 统一收敛到 87 Replacement A 产出的 context 块。

pattern（=新 87 产物逐字）：
```
\t\t\tif (dshPurgeHung && (!dshPurgeTail || !dshPurgeNorm.includes(dshPurgeTail))) {\n
\t\t\t\tcontext = dshPurgeHung + (context ? "\n\n" + context : ""); // [dsh-purge-87] hang full prompt-inject at head\n
\t\t\t}
```
replace：
```
\t\t\tif (dshPurgeHung && !(dshPurgeTail && dshPurgeNorm.includes(dshPurgeTail) && dshPurgeHead && dshPurgeNorm.includes(dshPurgeHead))) { // [dsh-purge-88]\n
\t\t\t\tcontext = dshPurgeHung + (context ? "\n\n" + context : ""); // [dsh-purge-87] hang needle uses LF\n
\t\t\t}
```
dshPurgeHead/dshPurgeNorm 由新 87 Replacement A 定义，无需自产。chainedAfter: 87、markers: ["[dsh-purge-88]"] 不变。

---

## 3. id 90 RESTORE_NATIVE_STEERING（定义在 lib/steering.js）

定义：5 组替换 OLD_*→NATIVE_*，file:["api-session-controller","agent-loop"]，strictFiles:true，
forbid:["[dsh-purge-85]","[dsh-purge-86]","[dsh-purge] steer degrades to followup"]，
验收函数 nativeSteeringRestored()（controller 需含 async updateQueue( + 三件 NATIVE，loop 需含 \tsteer(input) { + NATIVE_STEER）。

### 0.3.0-rc.5 实测：**宿主已是原生语义，旧污染零存在 → id 90 锚点无需任何修改**
- `dsh-api-session-controller/lib/index.js`：
  - L874-875 = NATIVE_PROMPT 逐字（`\t\t\t\t\tif (request.mode === "steer") agent.steer(message);\n\t\t\t\t\telse agent.followup(message);`）
  - L980 = NATIVE_QUEUE_GUARD 逐字（throw RemoteError "session/steer-unavailable"，`\t\t` 缩进）
  - L949 `async updateQueue(request) {` ✓
  - L994-997 = NATIVE_QUEUE_CASE 逐字（case "steer": inbox.remove → agent.steer(message) → break）
  - purge 痕迹 grep = 0，forbid 三标记全部 0 命中
- `dsh-agent-loop/lib/index.js`：
  - L608-610 = NATIVE_STEER 逐字（`steer(input) {\n\t\tthis.send(input, "next-step", true);\n\t}`）
  - L611-613 inject() 也是 next-step（原生）
- 结论：5 个 OLD_* pattern 在 0.3.0 上 0 匹配（无 OLD 锚点），nativeSteeringRestored() 对两文件均返回 true。
  **原样保留补丁定义即可；若引擎对 0 匹配报 drift，则给 id 90 加 settleWhenAbsent/already-native 快速通道，而不是改锚点。**

---

## 4. 验收方法（落地时用）
1. 改前备份宿主两文件到 `.longtask/backups/`（时间戳）。
2. 应用后：`grep -c "dsh-purge-87\|dsh-purge-88" agent-loop/lib/index.js` ≥2；`node -e "require(…)"` 或 `node --check` 语法过。
3. 烟测：headless 通道跑一轮对话，`grep __dshPurgeHungPrompt` 确认钩子返回非空时 context 头部含全文、二次请求不重复。
4. id 90：跑 nativeSteeringRestored() 等价 grep 应全绿；steer 实测插话在下一 step 生效。

## 5. 风险
- Replacement A 的锚含 L867-868 两行上下文，若上游小版本改了这两行会失配（可选：收窄到仅 L866 单行 + 唯一性靠 `runtimeContext.project(sections)` 全文件唯一，grep 实证唯一）。
- `context` 被注入为 user/message 而非真 system role；若下游 adapter 需要 system role 挂载，需改走 preparedCall.systemPromptUpdate 通道（本轮未展开，属后续验证点）。
- 宿主 L710-713 已是旧式钩子：87 Replacement B 必须先于 A 生效的顺序无关，但 B/C 失配时 87 整体应报 pending 而非静默。

VERDICT: PASS
