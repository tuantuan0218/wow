# GuGuAssistant 0.3.82 安装侦察报告

- 日期: 2026-12-19；来源: `D:\tdsh\wow\_incoming\guguah\GuGuAssistant-0.3.82-Setup.exe`
- sha256: `0055dcff52829a2f398552bbaa25e9419c9b279e0cf4b4b8103410db7a227db1`（1,029,120 字节，PE32+ x64 GUI，asInvoker 免管理员）
- 反编译产物: `_incoming\guguah\decomp_082_setup\`（安装器）+ `decomp_082_app\`（应用本体，ilspycmd 9.1）
- 反编译工具链: 便携 dotnet 9.0.23 运行时在 `D:\tdsh\tools\dotnet-9.0.23\`（D 盘，本机无系统级 dotnet）

## 1. 安装器类型判定（file/PE 侦察）
**不是 NSIS / 不是 Inno / 不是 MSI** —— 自研 .NET 9 WinForms 单文件安装器（程序集名 `GuGuAH.Assistant`，自包含引导器）。
结构：exe 内嵌 zip（appPayload：根启动器 `GuGuAssistant.exe` 74KB + `runtime\{GuGuAssistant.exe(183KB apphost), GuGuAssistant.dll(1MB), deps.json, runtimeconfig.json}`）+ 资源 `runtimeManifest`（263 文件 sha256 映射 + 2 个微软官方运行时包地址）+ 资源 `uninstaller`（Uninstall.exe）+ 3 行版本 manifest（下载 URL/sha/版本号）。
本 exe 不含 runtimePayload → 安装时需在线拉运行环境。

## 2. 静默参数侦察：**没有静默安装，没有 /DIR=**
全部 CLI 面（Main 反编译实证）：
| 参数 | 用途 |
|---|---|
| `--self-test <out>` | 自检 |
| `--preview <png>` | 截安装界面预览图 |
| `--apply-update <pid> <exe>` | 应用内升级流程（隐藏目录确认） |
| `--apply-update-silent <pid> <exe> <pipe>` | 同上+静默（仅更新流程，报告走命名管道） |
- 字符串里的 `/S`、`silent` 属于更新流程/元数据噪音；**全新安装 = 纯 GUI**（目录文本框 + 浏览器 + 两个勾选框），无命令行目录参数、无静默开关。
- 默认路径 `C:\GuGuAH`；目录可任意改（GUI 选择器）。目标目录校验：必须完整根路径、不得为盘根、**全路径链上不得有 junction/symlink（NoLinks）**、必须空目录或已有合法安装标记。

## 3. 裁决：不执行安装器（必然写 C 盘），走 portable 解包
全新安装必然写 C 盘的证据（Installer.Install() 反编译）：
1. `Register(root)` 无条件写 `HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\GuGuAHAssistant`（注册表 hive 在 C）；
2. 开始菜单快捷方式无条件写 `%APPDATA%\...\Start Menu\Programs\咕咕赚钱助手同步器.lnk`（C）；
3. 桌面快捷方式默认勾选（C，可 GUI 取消但无 CLI 控制）；
4. 安装期运行时先下载到 `%LOCALAPPDATA%\GuGuAH\RuntimeDownloads\runtime-<sha>.part`（~75MB 暂存 C，装完删）。
结论：即使目录选 D，C 盘注册表+开始菜单+安装期缓存写入不可避免 → 按任务规则**不装**，改为便携解包（已执行，比 7z 通用解包更精确）。

## 4. Portable 解包（已执行，D 盘可运行形态）
- 产物: `D:\tdsh\wow\_incoming\guguah\gugu-portable\`（116MB）
  - `GuGuAssistant.exe`（根启动器，转发到 runtime\ 并做 RuntimeCache 清理）
  - `runtime\` = 263 个运行时文件 + `GuGuAssistant.exe/dll/deps.json/runtimeconfig.json`（appPayload 5 文件）
- 重建方法：`runtimeManifest` 指定 2 个微软官方包，已从 `builds.dotnet.microsoft.com` 下载并 sha256 双校验通过：
  - `dotnet-runtime-9.0.20-win-x64.zip` sha256 `1f645d05…9903503`（35,977,436 B，182 entries）
  - `windowsdesktop-runtime-9.0.20-win-x64.zip` sha256 `21f43dd7…dcd513`（39,104,486 B，81 entries）
  - 按 entries 映射解入 `runtime\` 后 **263/263 文件哈希全绿**（等价于安装器 `RuntimePackage.Matches()` 验收，未来升级会复用本地运行时）。
- 厂商通道已死：`guguah.com/static/downloads/GuGuAssistant-{0.3.80..0.3.83,latest}-lite-runtime.zip` 实测全 404/超时（0.3.82 版本 manifest 里的 URL 同样 404）→ 原厂离线包不可得，微软官方包是唯一运行时来源。
- 附带下载（D 盘留档）：`dotnet-runtime-9.0.23-win-x64.zip`、`windowsdesktop-runtime-9.0.23-win-x64.zip`（给反编译器用的工具运行时）、两个 9.0.20 包本体。

## 5. 数据目录：**完全便携（exe 同级 data\）**
`LocalStore.Root = InstallRoot\data`，`InstallRoot = InstallFiles.RootForExecutable(ProcessPath)`（exe 所在根）：
- `data\settings.json` — 全部偏好与账号（Preferences）
- `data\queue\*.lua` — 待上传扫描队列（安装器明示「待上传扫描保留」）
- `data\updates\` — 自更新下载区
- WoW 插件（GUGU）不装这里，存**游戏目录** Interface\AddOns（插件 zip 0.3.73 已在 `_incoming\guguah\GUGU-0.3.73.zip`，未部署）

## 6. 登录 / 上传所需字段（应用侧侦察）
**登录 = PKCE OAuth（浏览器跳转 + 本地回调），token 全程在应用内，报告不涉账号值：**
1. `POST /auth/native/start`（携带 code_challenge/state）→ 返回 `authorization_url`；
2. 应用起本地 `http://127.0.0.1:{port}/callback/` 收回调（state 校验 + 43 字符 code）；
3. `POST /auth/native/exchange` → 返回 `token/email/id`；
4. 存入 `data\settings.json`：`LocalAccountToken`（**DPAPI CurrentUser 无熵 base64**，`LocalStore.Protect`）、`LocalAccountEmail`、`LocalAccountId`、`AccountVerified=true`。
- Preferences 关键字段：`Consent/ConsentReviewed`（首跑授权）、`AutoStart`（读写 HKCU Run 键 `GuGuAHAssistant`，值 `"<exe>" --tray`）、`AutoUpdate`（默认 true）、`GameFolders`（游戏目录列表）、`Transfers/CompletedReceipts`（上传队列/回执）、`ReferenceUpdates`。
- 上传所需 = 登录 token（Bearer）+ data\queue\*.lua 扫描文件（由 GUGU 插件产出后同步器解析入队）。

## 7. API base 与端点族（decomp_082_app 实证）
- **BaseAddress = `https://www.guguah.com`**（AccountLogin.cs:806；Origin 常量同）
- 账号：`/auth/native/start`、`/auth/native/exchange`、`/auth/logout`、`/auth/handoff`
- 上传：`/api/contributions/{preflight,queue/,scans,scan-summary,scan-summaries,scan-summary-capabilities,receipts}`、`/api/addon-market-prices`、`/api/contributors/enroll`
- 遥测：`POST https://www.guguah.com/ops/<path>`
- 清单：插件 `/downloads/addon-latest.json`；自更新 `/downloads/assistant-latest.json`（下载源白名单=该域 /downloads/ https 默认端口）

## 8. C 盘触点残余（便携形态下）
- 日常运行：**0**（注册表只读；LegacyRoot `%LOCALAPPDATA%\GuGuAH\Assistant` 仅作旧数据迁移探测，本机不存在）
- 用户登录时：DPAPI 写 `%APPDATA%\Microsoft\Protect\`（OS 级，任何存凭据的应用皆有，属用户登录步骤内部）
- 自动更新（默认开）：下载新 Setup.exe 到 **D 盘** `data\updates\lite\<ver>\`；对本目录 `Matches(9.0.20 精确哈希)=绿` → 复用本地运行时，不走 C 缓存。仅当官方未来换 runtime 版本时，会往 `%LOCALAPPDATA%\GuGuAH\RuntimeDownloads` 暂存（装完即删）。
- 若将来跑官方安装器/`--apply-update` 入口：会补写 HKCU 卸载项（安装版语义，可接受/可再清理）。

## 9. 启动取证（2026-12-19 07:0x，便携版实弹）
- 发射: `Start-Process D:\tdsh\wow\_incoming\guguah\gugu-portable\GuGuAssistant.exe`（分离）
- 进程: `GuGuAssistant`（PID 15904，实际宿主 `...\gugu-portable\runtime\GuGuAssistant.exe`，根启动器转发后即退）
- 主窗口: 「咕咕赚钱助手同步器」=登录主界面（UIAutomation 控件清单实证）：
  `登录` 按钮在（未登录）· `打开咕咕交易所网站` · `已安装 · 随插件更新`（自动发现游戏目录
  `D:\World of Warcraft\_forever_\Interface\AddOns`）· `已检测 1 个账号的扫描文件` ·
  `同步器 0.3.82 · 插件 0.3.31.3（最新 0.3.83）` · `进入同步界面` · `更新未完成，点击重试`
  （插件在线更新未完成，服务器 flaky，游戏目录未被改动——AddOns 全部 mtime 保持 12-17）
- 截图: `D:\tdsh\wow\.longtask\tmp\gugu_login.png`（2560x960 PNG，663KB）
- **C 盘零写入实锤**（运行全程后核查）: `%LOCALAPPDATA%\GuGuAH` 未创建 / 开始菜单无 lnk /
  HKCU Uninstall 键未创建 / HKCU Run 未设置；游戏目录未触碰。
- `data\` 首跑**未创建**（设置仅在变更时落盘；扫描检测直读游戏目录）——比预期更干净。
- 运行后完整性复核: runtime\ 263/263 哈希复验全绿（运行未污染任何文件）。
- 收尾: `Stop-Process -Name GuGuAssistant -Force` → 全部进程清零，无驻留。

## 10. 残余项
1. **用户登录未做也不做**（任务红线：账号步骤交回用户；界面 `登录` 按钮即入口）。
2. GUGU 插件升级未完成（现装 0.3.31.3 → 最新 0.3.83）：同步器界面有「更新咕咕赚钱助手插件」按钮可代装（写游戏目录，D 盘）；`_incoming\guguah\GUGU-0.3.73.zip` 为旧版插件存档，勿混用。
3. 无开始菜单/桌面快捷方式、无卸载注册项（portable 代价；如需可后补）。
4. guguah.com 服务器 flaky（runtime 全 404、addon 更新未完成）——联网依赖项都要容忍重试。
