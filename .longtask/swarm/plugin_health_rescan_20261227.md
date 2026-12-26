# 艾尔 DSH 装载层复扫报告（恢复 403 挂死会话断点）

- 日期：2026-12-27 06:0x CST
- 目标机：艾尔 = 192.168.1.12（ssh zhaozicheng，paramiko 直连 tools/air_ssh.py，全程只读诊断）
- 背景：旧会话 01a2b3ec（D:\pi\agent-web\sessions\--D--tdsh-wow--\2026-12-26T19-56-15-292Z_*.jsonl）尾部连续
  `bq: Authorization failed (HTTP 403)` 挂死。断点 = node 调 dshmarket `analyzeProfile()` 失败。
- 挂死根因：脚本把 ESM 调用写成 `/tmp/aprof.cjs` 且用顶层 `await`（仅 ESM 合法），装载即崩。

## 前提实证（回应「旧探测 grep 为空未证实」）

- `package.json`: dshmarket **1.89.0**，`"type": "module"`（ESM 确认）
- `lib/check.js:1256`: `export function analyzeProfile(profileDirectory, options = {})`（真导出，非注释）
- 艾尔 node：`~/.local/bin/node` = **v22.23.2**（顶层 await 合法）
- 修复写法：`/tmp/aprof.mjs`（.mjs + 动态 import + await），一轮跑通

## 扫描结果（04:27 重启 + agent-team 补丁后的最新窗口）

| 指标 | 值 |
|---|---|
| **summary.ok / errors** | **true / 0 条（0 真实错误）** |
| bundles / rows | 16 / 13 |
| duplicates / multiVersion / orderConflicts / residuals | 全 0 |
| warnings | 22 条，全部 `patch target not found` |
| peerMismatches | 91 条：satisfied(optional)=12，**unsatisfied 79 条全部 resolved:null（0 条真版本冲突）** |

### warnings 22 条构成（对账 G6 的 19 条）

- 6 条 dsh-purge-community redteam-*（G6 已定性：指向未装的可选官方宿主 dsh-redteam，预期）
- 16 条 user-patch 层，其中 **3 条新 = agent-team / ui-cua / cua-macos**（04:27 补丁）
  - 文件实证：`cordis.patch.yml` L206/211/215 在位，指向 `@deepseek-ai/dsh-agent-team`、`@deepseek-ai/dsh-cua`、`@deepseek-ai/dsh-cua-macos`（宿主层包）
  - 运行时证据：team 端到端测试已通过（spawn_teammate×3、team_task_* 67 调、双任务 completed）
  - 定性：**补丁在位且生效**；analyzeProfile 是纯文件系统扫描（check.js 头注释自述），看不到 app bundle 内的 patch 目标 → 属 G6 issue #4 已知扫描器局限，非故障
- 算术自洽：19 = 13 纯配置 + 6 redteam；22 = 16 + 6；差值 3 恰为 04:27 三块新补丁

### peerMismatches 79 条 unsatisfied 定性

- 全部 `resolved:null`（宿主内置 peer 在 profile 层 node_modules 解析不到），非版本不匹配
- 无任何 `resolved 非 null 且不满足 range` 的条目 → **0 真实错误**结论成立

## 时效复核（不引用旧结论充数）

- `operations.jsonl` 现 **10 条**（G6 时 8）：新增仅 `terminal-bundle enable 20:12:22 started→applied ✓`
- **04:27 重启至今无新 failed**（G6 的 session-titles 失败是 14:42:35 旧条目，无重复）

## G6 遗留 issue 现状

| # | 内容 | 现状 |
|---|---|---|
| 1 | notify-me 宿主兜底未配置 | 未变（待 owner 提供推送 target） |
| 2 | bsk install-bsk.mjs `--help` 触发联网下载 | 未变（上游代码级） |
| 3 | session-titles-bundle enable 失败 | 旧条目，无新失败；有替代（session-title-all-prompts） |
| 4 | analyzeProfile 对纯配置条目误报 | 本次再证（3 条新补丁同因误报），扫描器已知局限 |

## 结论（回答 owner「所有插件都查过吗、没有任何报错吗」）

- **profile 层 8 插件**（dshmarket / advisor / auto-continue / notify-me / session-path / think-translate / browser-skill / purge-community）：G6 已逐一验过，本次 analyzeProfile 复扫 `ok=true, errors=0` 维持。
- **宿主层 team 套件 12 包**：不属于 profile 层扫描口径，由 team E2E 真任务测试 + analyzeProfile rows/官方 bundle 无 parseError 覆盖；两个口径分开看，均无真实报错。
- 唯一「非绿」项仍是 G6 三个遗留 issue（1 个配置待定、2 个记录在案），非装载层报错。

## 清理

艾尔 /tmp 已清 7 件临时产物：aprof.cjs / aprof.mjs / aprof2.mjs / aprof3.mjs / t2stat.cjs / sess2.jsonl / selfcheck.json（复 ls 确认 0 残留）。

## VERDICT: PASS
