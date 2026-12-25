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
- （待补）安装结果、dsh --version 实测、headless 首跑结果、CUA 插件安装方案、Mac 侧最小配置。