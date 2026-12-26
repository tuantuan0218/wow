# 蜂群-FIX：艾尔 DSH 桌面版 "Invalid value used in weak set" 崩溃（修复中）

- 日期：2026-12-27 01:50–02:1x（本会话）
- 宿主：艾尔 192.168.1.12（macOS，DSH 桌面版 0.3.0-rc.5，破甲 1.7.11）
- AGENT_LOOP=/Applications/DeepSeek Harness.app/Contents/Resources/app/dsh/node_modules/@deepseek-ai/dsh-agent-loop/lib/index.js
- PATCHES=~/.dsh/profiles/desktop/node_modules/dsh-purge-community/lib/patches/new-tools.mjs

## 0. 与并行会话的协调（重要）

本会话接入时发现**并行执行者已在艾尔动过手**（时间线）：
- 00:2x 破甲 apply 批次（40/55/72/87/88 等，new-tools.mjs.bak-20261227-0022 → bak2-0023 加了补丁 40 的 0.3.0 presentation 变体）
- 01:50 重启 APP；agent-loop/lib/index.js 备份 `.bak-0150`，diff = **正是任务1保底修法**：L1103 `session.deriveMessages().filter((m) => m && typeof m === "object")`
- 02:04 再次重启；备份 `.bak-0204-kind`，diff = L885 `decision.messages` 迭代加 `message && message.source &&` 守卫（kind 崩溃防御）
- 02:05 本地仓库出现 swarm-E 只读根因报告（kind_crash.md，commit 458da22）

⇒ 任务 1 的「运行时保底」已被并行线完成；本会话职责 = ①持久化补丁定义 ②CDP 验证 ×2 ③根因闭环（与 swarm-E 结论对齐）。

## 1. 根因（已实锤，补丁 40 排除）

weakset 与 kind 两个崩溃**同根**：

1. 破甲补丁 87/88（HUNG_PROMPT_LF_NEEDLE / STRICT_NEEDLE，file:["agent-loop"]）在 agent-loop L866-876 注入：
   `context = dshPurgeHung + (context ? "\n\n" + context : "")` —— 但上游 `runtimeContext.project(sections)` 返回的是 **Message 对象**（createUserMessage，带 id/role/content/source.kind="runtime-context"）。字符串拼接把对象毁成裸串（`String(obj)` → "[object Object]"）。
2. 裸串经 `session.append("user/message", context)` 落库（会话日志里 `data` 为裸字符串）。
3. **weakset 崩点**：`dsh-session/lib/index.js:166` `deriveEventMessage()` 对 `user/message` 事件直接 `return event.data`（裸串原样返回）→ `deriveMessages()` 产物含字符串 → agent-loop L1105-1108 `this.frozenMessages.add(message)`（WeakSet）→ **TypeError: Invalid value used in weak set**（WeakSet 拒收原始值）。
4. **kind 崩点**（swarm-E 定谳）：下一步 preStep 钩子（dsh-tool-skill catalogHistory 等）读 `event.data.source.kind` → 字符串无 .source → TypeError。
5. 补丁 40 的 presentation 变体不产 undefined/裸串，与两崩无关 → **嫌疑排除**，无需二分。
6. headless 不崩：headless profile 未应用 87/88（无该注入）。

## 2. 已做（运行时，并行线）

- L1103 filter（防 weakset）：`.filter((m) => m && typeof m === "object")` —— 字符串被滤掉，WeakSet 不再崩。✅ 01:50
- L885 source 守卫（防 agent-loop 内 kind 崩）：✅ 02:04
- 注意：**dsh-tool-skill 等 preStep 读者的 kind 崩未被运行时守卫覆盖**（在别的包），根因不除，带工具调用的会话仍可能崩。

## 3. 本会话完成的工作

### 3.1 持久化运行时守卫（补丁 97/98，new-tools.mjs）
并行线只改了 bundle 没写补丁定义，重装/重打即丢。本会话补上（备份 new-tools.mjs.bak6-20261227-0230）：
- **补丁 97 BOUNDARY_MESSAGES_OBJECT_GUARD**（agent-loop）：`session.deriveMessages()` → `.filter((m) => m && typeof m === "object")`，两条 replacement（原生行 + 并行线遗留注释行归一到 97 的 marker）。
- **补丁 98 RUNTIME_CONTEXT_SOURCE_GUARD**（agent-loop）：`message.source.kind` → `message && message.source && message.source.kind`（并行线 02:04 运行时修复的持久化）。
- 两者均 `skipIfMarked + silentWhenMissing`。

### 3.2 修复自检退红（补丁 87 markersAny）
补丁 91（HUNG_PROMPT_MESSAGE_SHAPE）级联重写了 87 的注入块，87 的旧 marker `[dsh-purge-87] hang needle uses LF` 被替换掉 → 87 判 skipped → 自检层「会话消息投递与挂载」（ids 87/88/90）broken。修法：87 加 `markersAny: true`，markers 增加 `[dsh-purge-91] keep Message shape`（悬挂功能已由 91 的新代码实现，marker 即凭证）。

### 3.3 验证（APP 重启 + CDP 9223，runtime node v24.22.3 + dsh-session-path zstd reader）
1. 「回复：OK」×2 → 两轮 turn/end `reason=completed`，`rawStrUserMsg=0`，无 error ✅
2. 带工具调用场景（旧崩溃场景=工具调用后的第二步）：「用 apply_patch 写 /private/tmp/dshfix_probe.txt」→ tool/call + tool/result 正常，step1→step2 走完，turn/end completed；turn2（advisor 插话）也 completed ✅
3. 全层自检：`ok: true, state: ok, broken: 0, pending: 0`（ALL-LAYERS-OK 保持）✅
4. 全量补丁状态：applied 72 / skipped 5 / na 12 / disabled 2 / **pending 0** ✅

### 3.4 补丁 40 二分（按任务 3 要求）
无需执行：kind_crash.md（swarm-E）+ 本会话源码取证已实锤根因在 87/88 的裸串拼接，与 40 无关（40 只动 system-prompt presentation.sections，不产 user/message）。40 嫌疑排除。

## 3.5 reviewer 复核（FAIL → 修正 → PASS）

reviewer（glm-5.3-flash，02:57–03:04 只读核对）发现：
1. **87 的 markersAny 指向的 marker 与 bundle 实况不符**：并行线 02:49–02:54 又改了同一对文件（91.replace 改为 `void createUserMessage`＝挂载 DISABLED；新增 91b：`project(sections.filter(...))` 把 dsh-purge sections 排除出 runtime-context），bundle 实存 marker 是 `[dsh-purge-91] text only` / `[dsh-purge-91] context mount DISABLED` / `[dsh-purge-91b]`，我原写的 `[dsh-purge-91] keep Message shape` 已不存在 → 87 退回 skipped、自检再次 broken。
2. **markersAny 误报风险**：marker 应取 87 自身 hunk 的产物串，不能借 91 的 marker。
3. 并行线仍在改文件 → 我 02:3x 的验证结论过期，需重验。

修正（03:10，备份 new-tools.mjs.bak9-20261227-0310）：
- 87 markers 改为 `["[dsh-purge-87] hang needle uses LF", "const assembly = await dshPurgeAssemble.assemble({"]`（后者=87 rep3 的产物串，只可能由 87 产生；87 的 preStep migrate hunk（L710-719）在 bundle 实存）。
- 91 挂载 DISABLED 由并行线有意为之（assemble waterfall 负责 0.3.0 注入，appending 会刷屏）——尊重，不改。

复验（03:06–03:15，APP 02:54 版本）：
- 补丁状态 87/88/90/91/97/98 全 applied；自检 ok:true state:ok broken:0 pending:0 ✅
- marker 唯一性：97/98/87新marker 在 bundle 各 1 处，无误报路径 ✅
- CDP 终验：①「回复：OK」→ turn/end completed、rawStrUserMsg=0 ✅ ② apply_patch 工具调用（3 steps、2 次工具调用、旧崩点=工具调用后第二步）→ turn/end completed、rawStrUserMsg=0 ✅

## 4. 结论

1. **weakset 与 kind 崩溃同根**：补丁 87/88 把 runtime-context 的 Message 对象拼成裸串 user/message 落库 → ① deriveEventMessage 对 user/message 原样 return event.data（字符串）→ boundaryMessages 含字符串 → WeakSet.add 崩（weakset）；② preStep 钩子读 event.data.source.kind 崩（kind）。
2. **根因修复 = 补丁 91（+91b）**（并行线 02:13–02:54 按 swarm-E 方案落地并两轮迭代）：91 取文本不 String(object)；91b 把 dsh-purge sections 排除出 runtime-context；挂载改由 assemble waterfall 负责（91 内挂载 DISABLED 防刷屏）。
3. **保底持久化 = 补丁 97/98**（本会话）：即使未来再出现非对象/缺 source 的历史事件，边界消息与迭代不再崩。
4. 自检 ALL-LAYERS-OK、owner 不升级 1.9.x 约束未动、网络冻结令全程遵守（仅只读诊断 + 本机修复）。

## 5. 关键文件

- 补丁定义：~/.dsh/profiles/desktop/node_modules/dsh-purge-community/lib/patches/new-tools.mjs（97/98 在 L2355-2392；87 markersAny 在 L2287-2289）
- 运行时：/Applications/.../dsh-agent-loop/lib/index.js（L866-876 由 91 重写；L886 source 守卫；L1104 filter）
- 备份链：new-tools.mjs.bak（bak6-20261227-0230 为本会话前状态）；index.js.bak-{0150,0204-kind,0216-p91}
- 工具：远端 ~/dshfix/{read_session.mjs,send_task.mjs}；本地 .longtask/swarm/{_read_session.mjs,_send_task.mjs,_patch9798.fragment.mjs}
- 关联：.longtask/swarm/kind_crash.md（swarm-E 根因报告，commit 458da22）

VERDICT: PASS
