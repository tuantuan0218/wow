# 蜂群：艾尔 dsh-purge-community（破甲）安装失败修复 — 2026-12-26

## 结论
**修好了。** 真实卡点不是网络/镜像，而是 **pnpm 11 的 ignored-builds 硬错误**。
官方安装器 + 官方 plugin add 均已通过（exit 0），`dsh-purge --status` 插件根已定位宿主。

## 根因链
1. 手动复现（这次带 `ELECTRON_RUN_AS_NODE=1`，Electron 没挂 GUI）拿到真实 stderr：
   `[ERR_PNPM_IGNORED_BUILDS] Ignored build scripts: protobufjs@7.6.6` → pnpm exit 1。
   （pnpm 11.28.5；runtime 自带 pnpm：`.../Resources/runtime/primary-runtime/dependencies/pnpm/bin/pnpm.mjs`）
2. 第一次尝试在 profile 的 `pnpm-workspace.yaml` 加 `onlyBuiltDependencies: [protobufjs]`——
   pnpm 11 已弃用该键（config get 能读到但不生效），ignored-builds 状态仍记录在
   `node_modules/.modules.yaml` 的 `ignoredBuilds` 里，add 依旧 exit 1。
3. `pnpm ignored-builds` 给出官方修法：workspace yaml 用 **`allowBuilds: { 包名: true }`** + `pnpm rebuild`。
4. rebuild 时踩两个小坑：
   - `node: command not found` → 用 app 自带 wrapper `/Applications/DeepSeek Harness.app/Contents/Resources/runtime/bin/node`，
     该 wrapper 需要 `DSH_DESKTOP_NODE_EXECUTABLE` 指向 Electron 二进制。
   - rebuild 后 `.modules.yaml` 的 ignoredBuilds 记录被清除（grep 无匹配）。

## 落盘变更（均已备份 .bak-时间戳）
- `~/.dsh/profiles/desktop/pnpm-workspace.yaml`：新增
  ```yaml
  allowBuilds:
    protobufjs: true
  ```
  （原 onlyBuiltDependencies 试验写法已移除；minimumReleaseAgeExclude 等原条目原样保留）
- 备份：`pnpm-workspace.yaml.bak-20261226T222508`

## 验证记录
- 手动 plugin add：`cli.js plugin --profile desktop add /tmp/dsh-purge-community-1.7.11.tgz` → **Done, RC=0**
- 官方安装器重跑：
  `DSH_APP="/Applications/DeepSeek Harness.app" DSH_HOME=$HOME/.dsh sh /tmp/install.sh --archive=... --sha256=feb9...b1a`
  → `{"ok": true, "backup_id": "2026-12-26T14-29-38-024Z-b6a2e76a", "restart_required": true, "preserved_settings": true}`
  注意 DSH_APP 必须传 **.app 目录**，传二进制路径会报 "Selected application does not exist"。
- `node_modules/.bin/dsh-purge --status`（需 `DSH_DESKTOP_NODE_EXECUTABLE` + PATH 指向 app runtime/bin）：
  - 插件根：**已找到**（官方宿主在 app.asar，点「应用」会解开 Resources/app 并自动重启）
  - 补丁清单 88 条正常列出，0/88 已清洗（待 owner 在 APP 界面点「应用」写入宿主补丁）
- 插件文件落位：`~/.dsh/profiles/desktop/node_modules/dsh-purge-community/` + `.bin/dsh-purge`、`.bin/purge-community`

## 交接注意
- 以后在这台 Air 上跑 pnpm 相关命令，PATH 要带：
  `export DSH_DESKTOP_NODE_EXECUTABLE="/Applications/DeepSeek Harness.app/Contents/MacOS/DeepSeek Harness"`
  `export PATH="/Applications/DeepSeek Harness.app/Contents/Resources/runtime/bin:$PATH"`
- 下一步（owner 手工）：退出并重开 DSH APP → 左侧「Purge → 状态」点『应用』写入宿主补丁（写入前自动备份）。
- 本次未动任何网络环境，未删任何用户文件；网络冻结令全程遵守。

VERDICT: PASS
