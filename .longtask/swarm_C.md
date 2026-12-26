# swarm_C — 在艾尔(macOS)安装 DSH CLI（过程记录，append-only）

> 任务：Air(192.168.1.12, M1/arm64, macOS 26.2) 装 DeepSeek Harness CLI 并能起 agent。
> 网络冻结令全程遵守：只做只读探测与正常包下载，不改任何网络配置。

## 已确认事实（WIN 侧）
- 包名 `@deepseek-ai/dsh`，WIN 在用版本 **0.2.0-rc.2**（E:/dsh-desktop/resources/app/dsh/node_modules）。
- CLI 用法（WIN 实测 --help）：
  - `dsh headless "任务文本"` = 非交互答一题、打印结果、退出（**这就是起 agent 的命令**）。
  - `dsh --profile <name>` 启动 `$DSH_HOME/profiles` 下的 profile；`--from-default-profile <name>` 从模板建新 profile；`--patch <file>` 叠加补丁层；`--dump-config` 打印合成树。
  - `dsh plugin --profile <name> add <pkg>` 给 profile 装插件（走 pnpm）。
- DSH_HOME 环境变量控制家目录，默认 `~/.dsh`（dsh-home-paths 包内 DSH_HOME_ENV/.dsh 字样确认）。
- WIN headless profile 结构：`profiles/headless/{cordis.yml(空列表), cordis.patch.yml(用户补丁层), package.json(dsh.profile.bundles=[dsh-base,dsh-headless]), cua-overlay.yml}`。
- WIN headless 默认模型走本地路由 `http://192.168.1.3:3425/v1`（provider a，group/fastest-first，key=A_API_KEY 在 dsh-home/.credentials.yaml refs）。
- CUA（屏幕控制）在 DSH 里 = 独立插件，不在 dsh 0.2.0-rc.2 依赖树里：
  - `@deepseek-ai/dsh-computer-use`（WIN 用 0.2.0-rc.2，registry 有到 0.4.0-alpha.1）
  - `@deepseek-ai/dsh-experimental-computer-use-cua-driver-native`（0.2.0-rc.2，deps 含 `@trycua/cua-driver@0.28.0`）
  - WIN 通过 `profiles/headless/cua-overlay.yml` 以 `--patch` 插入这两个插件；WIN 实例装在 `profiles/desktop/node_modules/@deepseek-ai/`。
- D:/tdsh/dsh-cua-runtime = Electron 壳（DeepSeek Harness.exe），CUA 能力实际来自上述 dsh 插件，不是独立 mac app 包。

## 艾尔侧探测（只读）
- node/npm 在 `~/.local/bin`（v22.16.0 / 10.9.2），默认 PATH 没有，用 `export PATH=$HOME/.local/bin:$PATH`。
- npm 全局 prefix = `~/.local`（bin 会落 `~/.local/bin/dsh`）；Xcode CLT 已装（/Library/Developer/CommandLineTools）。
- 磁盘余 10Gi；registry.npmjs.org **不通**（curl 超时）；**registry.npmmirror.com 通**（http 200, 4.4s）；api.deepseek.com 通（401=可达需鉴权）。
- ⚠️ node v22.16.0 低于 @earendil-works/pi-telemetry 要求的 >=22.19（npm EBADENGINE 警告，待实测是否影响运行）。

## 安装执行
- 决策偏离原步骤 2-4（npm pack + sftp）：因艾尔可达 npmmirror，改为直接在艾尔走镜像安装，平台二进制（darwin-arm64 的 sharp/koffi/node-pty/ripgrep 等）由 npm optionalDependencies 自动解析，避免 WIN node_modules 里 win32-x64 原生件不可用的问题。
- 2026-12-26 艾尔后台安装：`nohup npm i -g @deepseek-ai/dsh@0.2.0-rc.2 --registry=https://registry.npmmirror.com --fetch-timeout=120000 > ~/dsh_install.log 2>&1 &`（PID 65165）。
- **安装成功**：539 包 / 7 分钟；`~/.local/bin/dsh -> ../lib/node_modules/@deepseek-ai/dsh/lib/bin.js`。

## 坑 1：node 版本过低导致 dsh 静默退出（已修）
- 症状：`dsh --version`/`--help` exit 0 但零输出。
- 根因：dsh bin.js 入口是 `if (import.meta.main) await runCli()`；`import.meta.main` 需 node ≥22.19（WIN v22.23.2=true，艾尔 v22.16.0=undefined → runCli 永不执行）。
- 修复：艾尔 node 升级 v22.16.0 → **v22.23.2**（npmmirror 二进制镜像 tar 包 50MB，弱 Wi-Fi ~4 分钟）。
  - 旧件备份：`~/.local/.node-backup-20261226/`（node/npm/npx 二进制 + npm-lib + corepack-lib）。
  - 新件解压覆盖 `~/.local/{bin,lib/node_modules,include,share}`，复刻原 prefix=~/.local 布局；dsh 全局 shim 不受影响。
  - 升级后：node v22.23.2、npm 10.9.8、`dsh --version` → 0.2.0-rc.2 ✓（pi-telemetry EBADENGINE 警告一并消失）。

## 模型接入（Mac 侧最小配置，已生效）
- 艾尔 → `http://192.168.1.3:3425/v1`（WIN 侧 LLM 路由）可达（无 key 时 401）；api.deepseek.com 亦可达。
- `~/.dsh/.credentials.yaml`：`refs: A_API_KEY`（取自 WIN dsh-home/.credentials.yaml，chmod 600）。
- `~/dsh-mac-headless-patch.yml` = WIN headless 补丁镜像（provider a → 192.168.1.3:3425/v1, group/fastest-first, apiKeyEnv A_API_KEY, input: text+image）。
- profile 用户层固化：`~/.dsh/profiles/headless/{cordis.yml=[], package.json(bundles=dsh-base+dsh-headless), cordis.patch.yml(=mac patch)}` → **不再需要 --patch**。

## ✅ 首跑成功
- `dsh headless "Reply with exactly one word: PONG"` → 输出 **PONG**（走 192.168.1.3 路由）。
- 标准起 agent 命令（艾尔，需 `export PATH=$HOME/.local/bin:$PATH`）：`dsh headless "任务文本"`。

## CUA（屏幕控制/视觉）在 DSH 里的获得方式
- 架构：`@deepseek-ai/dsh-computer-use`（provider 注册服务，无工具无配置，一次只能注册一个 provider）+ 具体驱动插件。
- 驱动两种：
  1. `@deepseek-ai/dsh-experimental-computer-use-cua-driver-native`（WIN 在用 0.2.0-rc.2）：内嵌 `@trycua/cua-driver@0.28.0` npm SDK 于 DSH 宿主进程；平台二进制走 npm optionalDependencies（含 `@trycua/cua-driver-darwin-arm64` → **macOS arm64 官方支持**）；**TCC 权限要授给启动 DSH 的宿主 app**（它不装权限 app、不改系统授权）；native 崩溃会带走宿主进程。
  2. `computer-use-cua-driver-mcp`（MCP 变体）：用独立安装的 Cua Driver app 持有权限与执行（类似 ZCode broker 模式），崩溃隔离更好。
- 截图进模型：需 attachment store + 模型路由显式声明 image input（mac patch 已配 text+image ✓）。
- WIN 实例用法：`profiles/headless/cua-overlay.yml` 以 `--patch` insert 两插件；包装在 `profiles/desktop/node_modules/@deepseek-ai/`（与 dsh 同版 0.2.0-rc.2）。D:/tdsh/dsh-cua-runtime 只是 Electron 壳，不是独立 mac CUA 安装包。
- **CUA 插件安装成功**（2 分钟，pnpm 12.30.1）：`dsh plugin --profile headless add @deepseek-ai/dsh-computer-use@0.2.0-rc.2 @deepseek-ai/dsh-experimental-computer-use-cua-driver-native@0.2.0-rc.2 --registry=https://registry.npmmirror.com` → 落在 `~/.dsh/profiles/headless/node_modules/@deepseek-ai/`（含 @trycua/cua-driver、@ubjs/node-darwin-arm64 等）。
  - 警告「declares no dsh.bundle — plain dependency」：需 patch insert 激活（同 WIN cua-overlay 机制）→ 已写入 profile 的 cordis.patch.yml 末尾（insert: computer-use + computer-use-cua-driver-native）。
  - 坑 3：`cat >>` 追加时原文件末尾无换行，注释粘到 `- image` 后 → YAML 解析坏、llm-pi-ai 不激活（NO_ADAPTER）；已整文件重写修复。
- **带 CUA 实跑成功**：`dsh headless "Reply with exactly one word: READY"` → READY，无激活警告（native 驱动加载正常）。
- **截屏实测（TCC 边界定位）**：让 agent 调 `get_desktop_state` 截屏 → 工具链全通（模型→computer-use 工具→native 驱动→screencapture 后端），但返回与简报同源的 TCC 拒绝：`Desktop screenshot failed: screencapture failed for main display with status exit status: 1: could not create image from display`。
  - 结论：ssh 上下文无屏幕录制授权；解法①在 Air 桌面上从已获「屏幕录制」权限的 app（如 Terminal）里跑 dsh；②改用 computer-use-cua-driver-mcp 变体 + 独立 Cua Driver app 持权（同 ZCode broker 模式）；③辅助功能（点击/键盘）同样需 TCC 授权给宿主 app。

## 其他事实与产物
- 艾尔 pnpm 12.30.1 已装（`npm i -g pnpm --registry=npmmirror`，2 分钟）——`dsh plugin --profile <name> add` 依赖它。
- WIN 侧 I:/nodejs 任务中途被挪走（现 I:/nodejs-new、I:/nodejs.old），WIN bash 的 node/npm 一度不可用——与本任务无关但记录；README 改用 curl+npmmirror 直接拉 tgz 解决。
- 产物：`tools/air_push.py`（sftp put，仿 air_pull.py）；`_swarm_c/air_dsh_mac_patch.yml`（早期参考版，权威版在艾尔 profile 内）；`_swarm_c/air_dsh_credentials.yaml` **已删**（含真实 key，使命完成）；`_swarm_c/dcu.tgz`、`dcud.tgz`（README 调查用，可删）。
- 艾尔侧已清理：`~/dsh-mac-headless-patch.yml`（内容已固化进 profile）已删；安装/运行日志保留：`~/dsh_install.log`、`~/node_upgrade.log`、`~/dsh_cua_install.log`、`~/dsh_first_run.log`、`~/dsh_cua_run2.log`、`~/dsh_cua_shot.log`。

## 最终结论
1. **安装成功**：艾尔 `dsh` 0.2.0-rc.2（全局，node v22.23.2），headless agent 端到端跑通（PONG/READY 两验证）。
2. **起 agent 命令**（艾尔）：`export PATH=$HOME/.local/bin:$PATH && dsh headless "任务文本"`（非交互，打印结果即退）；会话/存储在 `~/.dsh/{sessions,storages}`。
3. **屏幕控制/视觉**：dsh-computer-use + cua-driver-native 已装已激活；工具可用但截屏/输入被 TCC 拒（ssh 上下文）；需桌面会话跑或换 MCP 驱动变体＋独立 Cua Driver app 持权。
4. **还需要**：operator 在 Air 桌面上给宿主 app 授 TCC（屏幕录制＋辅助功能）后复测截屏/点击；若要 WoW 联动（截屏→OCR→clicker），可让 dsh agent 直接调 clickbroker 的 /tmp/wowcmd 队列（已就绪，无需额外装）。
- 坑 2：sftp put 目标名以 `.` 开头时（.dsh-tmp-credentials.yaml），后续 mv 若写无点名字会 ENOENT；另 paramiko put 对某些绝对路径报 ENOENT，用相对路径+ssh mv 归位即可。