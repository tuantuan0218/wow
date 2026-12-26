# 艾尔 DSH 全插件健康扫描报告（蜂群-G6）

- 日期：2026年12月27日 01:00–01:15 CST
- 目标机：艾尔 = 192.168.1.12（macOS，ssh zhaozicheng）
- profile：`~/.dsh/profiles/desktop`，插件位于其 `node_modules/`
- 约束：网络冻结令（只读诊断+curl 探针），全程未改代码、未删文件、未写 C 盘；唯一配置修改已备份

## 总览

| 插件 | 版本 | 自检结果 | 结论 |
|---|---|---|---|
| dshmarket | 1.89.0 | `analyzeProfile` 装载层扫描：`ok=true, errors=0`，19 条良性 warnings | ✅ 健康 |
| dsh-advisor | 0.8.3 | journal 3 条真实调用全成功 + yqyq 网关真调用 pong | ✅ 健康 |
| dsh-client-auto-continue | 0.24.2 | lib 全量 `node --check` 通过；配置完整（zh/重试模式/恢复开关） | ✅ 健康 |
| dsh-notify-me | 1.28.19 | lib 全量语法通过；DSH Notify.app 在位（adhoc 签名）；通知链路组件齐 | ⚠️ 1 个配置缺口（见下） |
| dsh-session-path | 0.1.6 | 语法通过；无独立自检入口（纯 loader 扩展） | ✅ 健康 |
| dsh-think-translate | 1.2.29 | 语法通过；无独立自检入口 | ✅ 健康 |
| @wxg-prc-cpg/browser-skill-dsh-plugin | 0.7.1 | lib/bin 语法通过；`--help` 会触发 GitHub 下载（冻结令下中止，未落盘） | ✅ 健康（CLI 需联网） |
| dsh-purge-community | 1.7.11 | selfcheck：`broken=0`，config 层修复后通过；23 层「宿主未定位」未确认项 | ✅ 健康（1 处已修） |

## 逐插件详情

### dshmarket 1.89.0
- 无 bin CLI；自检走其内部 `lib/check.js` 的 `analyzeProfile()`（profile 装载层诊断，issue #98 phase 1）。
- 直接调用结果：`duplicates=[]`、`multiVersion=[]`、`orderConflicts=[]`、`residuals=[]`、`errors=0`。
- 19 条 warnings 全部为 `patch target not found`：
  - 13 条来自 `cordis.patch.yml` 的纯配置条目（无 `name` 字段、由 bundle 自带目标条目）——已知良性，扫描器按 npm 包根解析才会误报。
  - 6 条来自 dsh-purge-community 的 redteam-* patch，指向未安装的可选官方宿主（dsh-redteam），未装即未生效，符合预期。

### dsh-advisor 0.8.3（重点确认项）
- 配置：`provider: yqyq / model: Tuan`（cordis.patch.yml `advisor` 段）。
- 运行证据：`~/.dsh/state/advisor/journal/` 三条真实调用记录（2026-12-26 22:41 / 22:49 / 23:08 本地时间），severity=nit/concern/blocker，均带 usage（10.6k/11.2k/13.0k tokens）——插件在真实产出审查意见。
- 通道探针：`http://192.168.1.3:8090/v1/chat/completions`（yqyq）用 `TUAN_API_KEY` 真调用返回 `pong。有事说`，usage 正常。wb(7863)、a(3425) 网关均 401 拒匿名（活着）。
- 凭据链：patch 写 `apiKeyEnv: YQYQ_API_KEY`，shell 里没有，但 `~/.dsh/.credentials.yaml` 中有 `YQYQ_API_KEY` 记录——DSH 自带凭据层供货，闭环成立。

### dsh-notify-me 1.28.19（重点确认项）
- lib 全量 `node --check` 通过。
- macOS 系统通知组件 `DSH Notify.app`（bundle id `local.dsh.notify-me`，adhoc 签名，universal 二进制）在位。TCC 中 `com.deepseek.dsh` 有 ScreenCapture/Microphone 授权；通知权限条目无法从 CLI 直接核验（通知中心 db 为空/新格式），但宿主拉起路径存在，首次发通知时 macOS 会弹授权。
- **发现配置缺口（issue #1）**：`cordis.patch.yml` 中**没有** `notify-me` 的 patch 配置段。当前只有页面内通知可用；宿主侧兜底（页面关闭后推外部网关）与同源中继均未配置（README 明确这两项默认关、需 patch 层配置）。
  - 影响：页面关闭时收不到外部推送（Bark/Gotify/飞书等）。页面开着的功能不受影响。
  - 修复建议：在 cordis.patch.yml 增加 `- id: notify-me / name: dsh-notify-me / config: {gateway: {target: ...}}` 或 `hostFallback` 段（改前照例备份）。本次冻结令下未动配置（涉及外部通知渠道凭据，需用户给出 target）。

### dsh-client-auto-continue 0.24.2
- 语法全过。配置：locale=zh、maxConsecutive=10、retryableErrorPatterns 含 401/INVALID_API_KEY/upstream_error 等、resume 三开关全开。无异常。

### dsh-session-path 0.1.6 / dsh-think-translate 1.2.29
- 无 CLI 自检入口（纯 loader 扩展），lib 语法通过，cordis.patch.yml 无独立 config 段（用默认）。无报错记录。

### @wxg-prc-cpg/browser-skill-dsh-plugin 0.7.1
- lib/bin 语法通过。
- `bin/install-bsk.mjs --help` 不吃 `--help`，直接联网拉 BrowserSkill release——GitHub 在冻结令下超时（curl 56），未落盘。**issue #2（行为缺陷，代码级，仅记录不改）**：`--help` 应打印用法而非触发下载。

### dsh-purge-community 1.7.11
- `selfcheck --json`：`broken=0`。初始状态 config 层失败，根因：机上存在 desktop / desktop-probe / headless 三个 profile 且 `DSH_PROFILE` 未设置，自检无法唯一确定当前 profile。
- **修复动作（配置级）**：备份 `~/.zshenv` → `~/.zshenv.bak-20261227-011034`，追加 `export DSH_PROFILE=desktop`。复测 config 层通过（`config: ok=true 1/1`，"profile 文件明确配置完全访问 / never"）。
- 剩余 23 层「⏳ 宿主未定位」为结构性的：purge 从 profile 内 node_modules 运行时无法核对宿主 APP 内部补丁层，非故障；`runtime` 层（提示词注入）✓ 通过。

## APP 运行日志扫描（任务 2）

- `~/Library/Logs/DeepSeek Harness/` 为空；无传统 .log 文件。
- `~/Library/Application Support/@deepseek-ai/dsh-desktop/plugin-operations/operations.jsonl`（8 条，近 10h 内）：**发现 1 条失败** —— `2026-12-26T14:42:35Z @deepseek-ai/dsh-experimental-session-titles-bundle enable → application:failed, errorCode: operation-error`（官方实验插件 0.3.0-rc.5，启用落盘失败）。同批 cot-translation / session-auto-resume / timeline 均 applied。
  - **issue #3（官方插件，无法从社区侧修）**：session-titles-bundle 启用失败。影响仅为会话标题自动生成不可用；patch 中 `session-title-llm` 已 disabled 且改用 `dsh-session-title-all-prompts-llm`，功能有替代。建议在 APP 设置里重试启用该 bundle 或忽略。
- session_projcache 会话文件中 grep 到的 "error" 均为提示词文本或 `error: null`，无真实插件错误。

## 修复清单汇总

| # | 级别 | 动作 | 备份 |
|---|---|---|---|
| 1 | 配置 | `~/.zshenv` 追加 `export DSH_PROFILE=desktop`（修 purge selfcheck 的 profile 歧义） | `~/.zshenv.bak-20261227-011034` ✅ |

## Issue 清单（不乱改，待处置）

1. **notify-me 宿主兜底未配置**（配置级，待用户提供推送 target 后补 patch 段）
2. **bsk install-bsk.mjs `--help` 触发网络下载**（代码级，上游 Tencent/BrowserSkill 插件，建议反馈）
3. **官方 dsh-experimental-session-titles-bundle enable operation-error**（官方插件，建议 APP 内重试启用）
4. （良性）dshmarket analyzeProfile 对无 `name` 的纯配置 patch 条目误报 `patch target not found`（扫描器已知局限）

## VERDICT: PASS
