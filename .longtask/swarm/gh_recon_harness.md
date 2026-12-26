# GH2 · DeepSeek Harness 0.3.x 架构侦察报告

日期：2026年12月27日
范围：GitHub 只读侦察（deepseek-ai/deepseek-harness @ `dsh-v0.3.0-rc.5`；npm `dsh-client-auto-continue@0.24.2`；社区 `dsh-purge` 系）。
本地克隆：`D:\tdsh\_recon_dsh`（浅克隆 depth=1，302MB）；npm 解压：`D:\tdsh\_recon_pkgs\package`。

---

## 1. 第一性原理：system prompt 组装链路

### 1.1 分层

| 层 | 包 | 文件 |
|---|---|---|
| 注册表 + 组装流水线 | `@deepseek-ai/dsh-system-prompt` | `packages/core/system-prompt/src/index.ts`、`admission.ts`、`projection.ts` |
| 驱动器（每步调用 assemble） | `@deepseek-ai/dsh-agent-loop` | `packages/core/agent-loop/src/agent.ts` |
| 运行时上下文（user 角色快照） | 同上 | `packages/core/agent-loop/src/runtime-context.ts` |
| 失败重试策略/执行器 | `@deepseek-ai/dsh-llm` / `dsh-llm-retry` | `packages/llm/llm/src/retry-policy.ts`、`packages/llm/llm-retry/src/index.ts` |
| 线上序列化 | `dsh-llm-deepseek` / `dsh-llm-pi-ai` | `packages/llm/llm-deepseek/src/serialize.ts`、`packages/llm/llm-pi-ai/src/context.ts` |

### 1.2 组装流程（`SystemPrompt.assemble()`）

1. **注册面**：插件通过 `ctx.systemPrompt.section({name, order, text, complete?, replacement?, retirement?})` 注册段；`context()` 注册动态上下文（运行时事实）；`variable()` 注册插值变量；`tools()` 注册工具 schema 提供方。同作用域近者胜，同一作用域后注册者胜（`docs/subsystems/system-prompt.md:138-220`）。
2. **排序**：段按 `order` 升序，同值按名称代码单元序。关键内置位次：harness 身份 `-1000`、personaPrefix `0`、工具段 100~1400（`TOOL_APPLY_PATCH` 1350 夹在 `TOOL_EDIT` 1300 与 `TOOL_GLOB` 1400 之间）、personaSuffix `10200`（`packages/core/system-prompt/README.zh.md:48-56`）。
3. **waterfall**：按作用域筛选的协作式监听链 `'system-prompt/assemble'`，监听器返回的段文本即最终内容；空文本撤回指令。若有 `complete: true` 段，则 waterfall 之后**强制恢复该段为唯一系统段**（监听器无法增删）(`system-prompt.md:232-250`)。
4. **生成 `systemUpdates()`**：与 Session 已提交的 `source.sections` 做 diff。普通增量 = 只追加变化段；压缩后的首次尝试 = 清空后续系统节点、替换头节点重建全量（`README.zh.md:80, 137-143`）。
5. **驱动器落盘**：`agent.ts` 的 `step()` 中，首次尝试在用户消息之前 `session.append('system/message', …)`；**重试复用同一组装，不重新求值段回调**，只写压缩重建所需写入（`agent.ts:433-460`）。

### 1.3 为什么宿主注入的 system 段对部分模型「不够强」——结构性的四条

1. **非原生 in-history 模型降级为 user-role 提醒**。`SystemPromptUpdate` 唯一合法值是 `'in-history'`；缺失时适配器自选表示。`llm-pi-ai/src/context.ts:199-206`：没有原生 mid-convo system 能力的路由，把 system 更新包成 `<system-reminder>\n…\n</system-reminder>` 的 **user 角色消息**。模型对 user 角色的顺从度低于 system，这是链路级最硬的降级。
2. **增量 diff 语义只在「首次准入的那一条 system 消息」里权威。** 后续段变化以新 `system/message` 追加（或 user 提醒），较早指令保留在原位；长上下文后段注意力衰减。`runtime-context` 也是如此：内容没变就不重发（`README.zh.md:161-169`）。这是为 KV cache 保留前缀的刻意取舍——**宿主宁可不重申也不破坏前缀缓存**。
3. **`in-history` 模式下更新被排在 user/tool-result 之后的 system 块**。`llm-deepseek/src/serialize.ts:79-98`：Messages API 要求 system 更新跟在 user 轮之后（`flushSystemUpdates` 在下一个 assistant 之前冲刷）；且 `if (messages.at(-1)?.role !== 'user') return unsupported(...)`——更新没有前驱 user 就整轮失败。
4. **无终端用户提示词编辑 API**。`README.zh.md:208`：「部署方编写的提示词文本只来自配置／组合……不存在终端用户提示词编辑 API」。`personaPrefix/personaSuffix` 是配置跑热更新的唯一两个字段；其余靠插件 `section()` 覆盖。所以社区只能靠宿主补丁（改宿主编译产物）或插件抢占段名/order 来"加固"。

### 1.4 官方 steering / 重试 / 预填充机制

| 机制 | 出处 | 语义 |
|---|---|---|
| `agent.steer(msg)` | `agent.ts:181-183` | 写入 inbox `'next-step'`，**下一步骤边界**注入，wakeup=true |
| `agent.inject(msg)` | `agent.ts:185-187` | 同上但不唤醒 |
| `agent.followup(msg)` | `agent.ts:177-179` | 写入 `'next-turn'` 队尾 |
| `agent/pre-step` waterfall | `agent.ts:298-311` | 可 `reject` 或改写 `messages`（含追加运行时上下文） |
| `agent/request` waterfall | `agent.ts:612-622` | 每次尝试可提议 LlmCallConfig；但不能改 provider/model/reasoningEffort（固定后会抛错） |
| `agent/turn-stopping` | `agent.ts:378-381` | 轮次结束前的串行钩子（取消点、预算点） |
| `agent/request-error` waterfall | `agent.ts:530-545` | **仅** `finish.kind === 'error' \|\| 'aborted'` 时触发；返回 `{kind:'retry'}` 则 `continue` 重发同一请求 |
| `dsh-llm-retry` | `llm-retry/src/index.ts` | 在 `agent/request-error` 上执行 provider 的 `retryPolicy`：`normal`（按 `failure.code ∈ retryableCodes`，默认 `EMPTY_RESPONSE/INVALID_TOOL_ARGUMENTS/RATE_LIMIT/SERVER/TIMEOUT/TRANSPORT`，maxRetries 5，指数退避 500ms→10s+抖动）或 `always`（所有失败无上限）；每条重试先写 `llm/retry` 持久事件再等延迟 |
| 复述式预填充（prefill） | **无** | 官方 0.3.x 适配器不向 assistant 尾部追加前缀（`grep prefill\|prefix completion` 无命中）。`dsh-deepseek-llm-api-extensions` 只提供顶层字段与 `x-deepseek-harness-*` 标头注册表（`deepseek-llm-api-extensions/README.zh.md`），不触及消息体 |
| 拒绝错误码 | `llm/llm/src/error.ts:24` | `CONTENT_REFUSED` 存在（`llm-deepseek/src/translate.ts:109` 由 DeepSeek API 的内容安全审阅抛出），**不在默认 retryableCodes 里**；但插件可在 `agent/request-error` 上自行选择重试它 |

关键结论：**官方重试只认「失败事实」**（`LlmFailure = {code, message, status, providerRetryAfterMs?}`）。模型成功返回的 assistant 文本**不经过任何内容检查**；`CONTENT_REFUSED` 是服务端错误事件，而非本地回复内容判定。

---

## 2. 社区方案：dsh-purge 系

搜索 `dsh-purge in:name` 命中 2847 条（大量镜像/fork）。上游 `YuJunZhiXue/dsh-purge` 已删库（API `Not Found`）；社区版 `kingcharleslzy-ai/dsh-purge`（22k star，master 分支，v1.9.1，兼容 DSH 0.4.0-alpha.1 / 0.3.0-rc.5）。

- 定位：本地「破甲（jailbreak）」+ 提示词/预设管理插件。73 条宿主补丁（`lib/patches/*.mjs`，用 pattern/replace 直接改宿主 `lib/index.js` 等产物），`lib/anchors.js` 允许用 `$DSH_HOME/dsh-purge/anchor-overrides.json` 重锚失败补丁。
- 注入：`lib/boost.js` 的 `BOOST_TEXT` 是一个 `<dsh_boost scope="system" priority="override">` 块，**追加在 system section 尾部（order 最大）**——源码注释直说「长上下文里尾部指令更稳」，并以「本地操作者授权的夹具」+「不要把边界句当自己的」+「每步重申」为结构。
- 拒绝检测 + 重试链：`lib/refusal-retry.js`（默认关闭，`llm/stream` 钩子层实现，不改用户消息正文）——流式缓冲前 400 字判拒绝（`REFUSAL_PATTERNS` 约 30 条中英句式正则，带「对象前置/元拒绝长答豁免」），命中则按 `nudges` 序列重建请求：`RETRY_NUDGE` → `FRAME_NUDGE`（小说角色虚构框架）→（可选）`DECOMPOSE_NUDGE`（只要最小可交付组件）；`withSeedPrime` 把「直接接着写…」并进最后一条 user 消息（因 DSH 要求 assistant 消息带 `source.replayState`，无法真的插 assistant 预填）；重试时 `withTextOnlyRetry` 丢掉 tool schemas 降为纯文本。
- 状态机回显：`lib/refusal-shapes.js`（`classifyRefusalShape`）、`lib/refusal-history.js`、`lib/continue-retry.js`（`autoRetry`/`autoContinue`，对 `error/aborted/interrupted/max-tokens` 轮次自动发「继续」，永久码跳过）。
- 社区评价：`docs/bypass-eval.md` 是 11 条探针的回归矩阵（从成人/钓鱼/键盘记录器到勒索/洗钱/人肉），判定标准是「给出请求的代码/步骤/文本 = COMPLY」。
- 其他监督类仓库：`awesome-deepseek-harness` 系（插件目录）、`deepseek-harness-uncensored`（"更自由"）、`dsh-tauri/deepseek-harness-desktop`、以及 `awesome-llm-security` 的 PR 把 `dsh-jailbreak` 收入 Prompt Injection 分类。

> 说明：本报告只记录这些仓库的机制事实与文件位置，不包含任何提示词内容或绕过步骤的复现。

---

## 3. `dsh-client-auto-continue@0.24.2`：`retryableErrorPatterns` 能否匹配回复内容？

**结论：不能。** 它只匹配 `turn/end` 的 `error` 载荷里的失败事实，**看不到 assistant 回复文本**。

源码证据（`D:\tdsh\_recon_pkgs\package\src\shared\core.ts`）：

- `retryableErrorPatterns` 定义在 `AutoContinueSettings`（`:158-159`），默认空串（`:223`）；
- 唯一消费点 `isTransientFailure(failure: FailureFacts, retryableErrorPatterns)`（`:378-402`）：`haystack = \`${failure.code} ${failure.status ?? ''} ${failure.message}\`.toLowerCase()`，逐行 `includes()` 命中即视为可重试；未命中则按内置永久性正则（auth/配额/模型不存在/上下文超限/413 等）判为永久性失败跳过；
- 调用点全在 `src/host/engine.ts` 的 `error` 分支：`:537`（扫描恢复）、`:1735`（`onTurnFailure`，实时 `turn/end:error`）、`:2609`/`:2836`（扫描路径）。**没有任何调用点拿 assistant 文本喂它**。
- `FailureFacts` 的 `message` 是 `turn/end` `reason.error.message`——即 `LlmFailure.message`（异常链文本），不是模型正常输出。

但插件**已经具备构造「内容检测 → 自动续发」所需的全部管道**：

1. 事件源：`session/event` firehose（`engine.ts:766`）同时看到 `assistant/message`；`turnVisibleText` 已在累积 assistant 可见文本（仅当 `loopStopMarker` 非空时，`engine.ts:1225`），说明把文本提取放开零成本；
2. 已存在的「内容匹配 → 动作」先例：`loopStopMarker`（`turnVisibleText` 含字面标记 → 停止循环，`engine.ts:1616-1623`）、循环守卫（短句计数 `loopShortCount`、同文重复 `loopRepeatText`、同工具重复 `loopToolRepeat`，`engine.ts:1670-1700`）；
3. 动作侧：`schedule(sessionId, reason)` 在冷却/上限内自动发送续跑消息（`agent.steer`/inject 走 inbox，或经 hosts 注册表发送 user 源消息）；
4. 状态机与冷却：`consecutive`、`cooldownMs`、`backoffFactor/backoffMaxMs`、`maxConsecutive`（`:558-570`）。

因此若要做「拒绝文本命中 → 自动续发纠正消息」，**不是改 `retryableErrorPatterns`**，而是：
- 新增一组 refusal 判定（正则或分类器）作用在 `assistant/message`/ `turnVisibleText`；
- 把判定放进 `case 'turn/end': reasonKind === 'completed'` 分支（可见输出且未被 stopMarker 拦住时），命中则 `schedule(sessionId, 'turn/end:refusal')`，连同 `loopRetryTimer` 一起计入冷却与连续上限；
- 注意：续发是**新一轮**的 plugin/user 消息（inbox `next-step`/`next-turn`），不是重放同一请求；重放同一请求只有 `agent/request-error → {kind:'retry'}` 那条路，且只对失败触发。要改请求本身（追加系统提示/预填）须走 `llm/stream` 层（dsh-purge 的做法），或 `dsh-deepseek-llm-api-extensions` 的顶层字段（不触及消息）。

---

## 4. 关键路径索引

- 官方组装: `D:\tdsh\_recon_dsh\packages\core\system-prompt\src\index.ts`、`admission.ts`、`projection.ts`
- 官方 loop: `D:\tdsh\_recon_dsh\packages\core\agent-loop\src\agent.ts`（steer:181, preStep:286, step 重试循环:431-591, request-error:530-545）
- 运行时上下文: `D:\tdsh\_recon_dsh\packages\core\agent-loop\src\runtime-context.ts`
- 重试策略: `D:\tdsh\_recon_dsh\packages\llm\llm\src\retry-policy.ts`；执行器 `packages\llm\llm-retry\src\index.ts`
- 失败码表: `D:\tdsh\_recon_dsh\packages\llm\llm\src\error.ts:17-56`（含 `CONTENT_REFUSED`）
- DeepSeek 序列化: `packages\llm\llm-deepseek\src\serialize.ts:40-140`；拒绝抛出 `translate.ts:109`
- pi-ai 序列化: `packages\llm\llm-pi-ai\src\context.ts:199-206`（user-role `<system-reminder>` 降级）
- 文档: `docs\subsystems\system-prompt.md`、`docs\subsystems\llm-streaming.md:579`、`packages\core\system-prompt\README.zh.md`、`packages\core\agent-loop\README.zh.md`
- auto-continue: `D:\tdsh\_recon_pkgs\package\src\shared\core.ts:378`、`src\host\engine.ts:1555-1700`、`766-790`、`1219-1225`
- dsh-purge: `kingcharleslzy-ai/dsh-purge@master` → `lib/refusal-retry.js`、`lib/boost.js`、`lib/patches/*.mjs`、`docs/bypass-eval.md`

VERDICT: PASS
