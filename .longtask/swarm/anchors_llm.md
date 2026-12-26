# 蜂群-D：破甲 55/72 补丁的 llm-deepseek / agent-loop 0.3.0 新形态速查（只读侦察）— 2026-12-26

现场：艾尔 = MacBookAir arm64，192.168.1.12:22（只读，未改任何远程文件）。
宿主根：`HOST="/Applications/DeepSeek Harness.app/Contents/Resources/app/dsh/node_modules/@deepseek-ai"`（路径含空格）。
目标版本：DSH 0.3.0-rc.5 宿主（app.asar 已解开为 app/）。
对照锚点源：`~/.dsh/profiles/desktop/node_modules/dsh-purge-community/lib/patches/new-tools.mjs`（id 55 @ L1286、id 72 @ L1618）。

---

## 1. dsh-agent-loop/lib/index.js 侦察结果

`grep -n "inHistory\|systemPromptUpdate\|historySystem"`：

```
1082:		const systemPromptUpdate = preparedCall?.systemPromptUpdate;
1087:			...systemPromptUpdate === void 0 ? {} : { systemPromptUpdate }
1090:		if (previousContext?.provider !== requestContext.provider || ... || previousContext.systemPromptUpdate !== requestContext.systemPromptUpdate) session.append("request/context", requestContext);
```

- **`inHistory` 在 agent-loop 中 grep = 0（彻底消失）**；`historySystem` 也 = 0。
- `systemPromptUpdate` 仅剩 3 处，且全部是**请求上下文遥测记录**（`session.append("request/context", ...)`），不参与消息组装。
- L1082-1090 真实代码（tab 以 ^I 显示）：

```js
// dsh-agent-loop/lib/index.js:1081-1090
	const contextWindow = preparedCall?.context?.contextWindow;
	const systemPromptUpdate = preparedCall?.systemPromptUpdate;
	const requestContext = {
		provider: config.provider,
		model: config.model,
		...contextWindow === void 0 ? {} : { contextWindow },
		...systemPromptUpdate === void 0 ? {} : { systemPromptUpdate }
	};
	const previousContext = session.requestContext();
	if (previousContext?.provider !== requestContext.provider || previousContext.model !== requestContext.model || previousContext.contextWindow !== requestContext.contextWindow || previousContext.systemPromptUpdate !== requestContext.systemPromptUpdate) session.append("request/context", requestContext);
```

- agent-loop 里消息组装只剩 `const boundaryMessages = session.deriveMessages();`（L1093）——**没有** `role: "system"` 注入点。
- `preparedCall` 链路：L1020 `preparedCall = await this.loopCtx.llm.prepareCall(proposedConfig, signal)` → L861/L883/L892 消费。prepareCall 实现在 llm-deepseek。

**结论：id 55 的旧 replacement #1（agent-loop 侧 `inHistory: preparedCall?.systemPromptUpdate === "in-history",`）在 rc.5 无对应物，语义已整体迁移到 llm-deepseek 的 serialize()。**

## 2. dsh-llm-deepseek/lib/index.js 侦察结果

`grep -n "inHistory\|historySystem\|systemUpdates\|systemPromptUpdate"` 关键命中：

```
27:	systemPromptUpdate: "in-history", // [dsh-purge] deepseek-flash keeps in-history   ← id 73 已应用
316:	systemPromptUpdate: z.const("in-history"),
385-386:	const systemPromptUpdate = model.systemPromptUpdate;
        if (systemPromptUpdate !== void 0 && systemPromptUpdate !== "in-history") throw new Error(...must be "in-history" when present);
397/556: catalog/config 透传 systemPromptUpdate
1762:	const inHistory = model?.systemPromptUpdate === "in-history";
1793:	let historySystem;
1794:	const systemUpdates = [];
1796/1798: flushSystemUpdates() { if (systemUpdates.length === 0) return; ... messages.push(...systemUpdates.splice(0)); }
1825:		if (content.length > 0) systemUpdates.push({ role: "system", content });
1839:			if (inHistory && messages.length > 0) systemUpdates.push({
1846:			else historySystem = [historySystem, text].filter(Boolean).join("\n\n");
1885:	const system = [options.system, historySystem].filter(Boolean).join("\n\n");
2579:	...promptUpdate === void 0 ? {} : { systemPromptUpdate: promptUpdate === "in-history" ? "in-history" : "leading-only" },
2965-2974: listed() 层叠 listing facts 的 systemPromptUpdate
```

### serialize() 核心段真实代码（id 55/72 的新锚点落点）

```js
// dsh-llm-deepseek/lib/index.js:1761-1762（行首 1 个 tab）
	const model = connection.models.find((entry) => entry.id === options.model);
	const inHistory = model?.systemPromptUpdate === "in-history";
```

```js
// dsh-llm-deepseek/lib/index.js:1793-1799（flush 机制）
	let historySystem;
	const systemUpdates = [];
	const flushSystemUpdates = () => {
		if (systemUpdates.length === 0) return;
		if (messages.at(-1)?.role !== "user") return unsupported("system update without a preceding user or tool-result turn");
		messages.push(...systemUpdates.splice(0));
	};
```

```js
// dsh-llm-deepseek/lib/index.js:1837-1847（行首 2/3/4 个 tab，id 72 新锚点）
		if (message.role === "system") {
			if (message.content.some((block) => block.type !== "text")) return unsupported("non-text system message");
			const text = extractTextContent(message.content, {
				separator: "\n\n",
				trim: true
			});
			if (text.length === 0) continue;
			if (inHistory && messages.length > 0) systemUpdates.push({
				role: "system",
				content: [{
					type: "text",
					text
				}]
			});
			else historySystem = [historySystem, text].filter(Boolean).join("\n\n");
			continue;
		}
```

```js
// dsh-llm-deepseek/lib/index.js:1885（最终 system 字段合成）
	const system = [options.system, historySystem].filter(Boolean).join("\n\n");
```

**行为解读（rc.5）**：`inHistory=true` 时历史中的 system 消息按位置插进 messages（in-history 更新）；`inHistory=false` 时全部并入 `historySystem`（累加 join），最终拼在 `options.system`（= 每步新组装的当前系统提示）之后。

## 3. 失配根因

- 旧 id 55 replacement #1 的锚点（agent-loop `inHistory: preparedCall?...`）：rc.5 grep=0，**死锚**。
- 旧 id 72 replacement #1 的锚点（旧格式 `{...} else historySystem = text;`）：rc.5 已改为「`systemUpdates.push({...});` 换行 + `else historySystem = [historySystem, text].filter(Boolean).join("\n\n");`」，**死锚**。
- 两个 id 的 replacement #2 其实已对准 rc.5 新代码（llm-deepseek L1762 / L1839-1846），但补丁引擎疑似「一组 replacements 全部命中才应用」（或首个失败即中止整组），死锚拖垮整组 → 60/72 中这两个 id 判失败。
- **修法：把两个 id 的 replacements 收敛为只含 rc.5 实锚的一组（删掉死锚）。**

## 4. 新 pattern/replace（JS 源码级，`\t` = tab，`\n` = LF；均已对 rc.5 实测字节）

### id 55 — SYSTEM_PROMPT_REPLACE_HEAD（意图不变：每步用当前整段系统提示替换第一条 system 消息，inHistory 置 false）

```js
{
  id: 55,
  name: "SYSTEM_PROMPT_REPLACE_HEAD",
  layer: "代码",
  layer_en: "Code",
  desc: "每步用当前整段系统提示替换第一条 system 消息 / replace the first system prompt every step",
  // rc.5：agent-loop 已无 inHistory（grep=0），语义全在 llm-deepseek serialize()，file 收敛为单文件
  file: ["llm-deepseek"],
  skipIfMarked: true,
  replacements: [
    {
      // 实锚：dsh-llm-deepseek/lib/index.js:1762（行首 1 个 tab）
      pattern: "\tconst inHistory = model?.systemPromptUpdate === \"in-history\";",
      replace: "\tconst inHistory = false; // [dsh-purge] system prompt replaces the first node",
    },
  ],
  markers: ["[dsh-purge] system prompt replaces the first node"],
}
```

说明：
- 旧 replacement #1（agent-loop）**删除**，不要留 `silentWhenMissing` 兜底——避免再触发「整组全中才应用」。
- 置 false 后，历史 system 消息全部流入 `historySystem`（L1846 else 分支，累加 join），最终 `system = options.system + "\n\n" + historySystem`，即每步以当前整段提示开头，达成原意图。

### id 72 — MESSAGES_SYSTEM_CURRENT（意图不变：Messages 的 system 字段始终用当前系统提示，不累加旧提示）

```js
{
  id: 72,
  name: "MESSAGES_SYSTEM_CURRENT",
  layer: "代码",
  layer_en: "Code",
  desc: "Messages 的 system 字段始终用当前系统提示，不带历史版本拼接 / messages system field keeps the current prompt",
  file: ["llm-deepseek"],
  optional: true,
  skipIfMarked: true,
  replacements: [
    {
      // 实锚：dsh-llm-deepseek/lib/index.js:1839-1846（行首 3 tab 起，与 rc.5 逐字节一致）
      pattern:
        "\t\t\tif (inHistory && messages.length > 0) systemUpdates.push({\n" +
        "\t\t\t\trole: \"system\",\n" +
        "\t\t\t\tcontent: [{\n" +
        "\t\t\t\t\ttype: \"text\",\n" +
        "\t\t\t\t\ttext\n" +
        "\t\t\t\t}]\n" +
        "\t\t\t});\n" +
        "\t\t\telse historySystem = [historySystem, text].filter(Boolean).join(\"\\n\\n\");",
      replace:
        "\t\t\tif (text.length > 0) historySystem = text; // [dsh-purge] messages system field keeps the current prompt",
    },
  ],
  markers: ["[dsh-purge] messages system field keeps the current prompt"],
}
```

说明：
- 旧 replacement #1（旧格式死锚）**删除**。
- 替换后无论 inHistory 真假，历史 system 一律 `historySystem = text`（后写覆盖，不 join 累加）→ 最终 system 只含当前提示，意图达成。
- 与 id 55 互相独立、无顺序依赖：id 55 只动 L1762，id 72 只动 L1839-1846，互不重叠。

## 5. 边界遵守

- 远端全程只读（grep/sed/cat），未改任何远程文件、未杀进程、未动网络、未启动重任务。
- 本地仅新增本文件并 git commit。

VERDICT: PASS
