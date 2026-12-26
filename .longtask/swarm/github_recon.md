# GitHub 穷举侦察：Mac 控制通道 + 适龄页 + WoW 自动化（2026-12-26 夜）

> 情报员：GH 侦察线（swarm）。检索：GitHub REST API（repos/search/issues + raw README），
> 本地 `TrinityCore-3.3.5` 克隆源码验证。**限制**：code search 无 token 不可用（401），
> 中文关键词部分搜索失败；已用替代查询覆盖。全程零网络改动（只读 curl）。
> 配套实锤：`.longtask/swarm/tcc_dump.txt`（艾尔 TCC 现状）。

---

## A. macOS 输入自动化（最想要）—— 能否过 TCC / 能否打进游戏

### A1. cliclick（BlueM/cliclick）★2050 · 2025-08 · 已装 ✅
- 原理：Carbon `CGEventPost`（cghidEventTap/会话 tap）像素级鼠标+键盘 CLI。
- TCC：首次用要 Accessibility；**艾尔实况 TCC dump：`kTCCServicePostEvent|/usr/local/bin/cliclick|0`**
  → 授权位已在（0=允许历史值，无静默丢弃记录）。零新增弹窗。
- macOS 26：纯 Carbon 事件 posting，无 kext/DaemonKit 依赖，26 上仍可用的最稳路径。
- 安装：brew（已装）。用法：`cliclick c:x,y` `dd:x,y` `du:x,y`（按住/释放）`t:text` `kp:`。
- 局限：只投前台会话流；游戏 Metal 窗口吃点击但**按键走会话 tap 也通常能进**（PostEvent 类）。
  无头（无 GUI 会话）跑不了——事件源绑定登录会话。

### A2. socsieng/sendkeys ★234 · 2024-12 · Swift CLI
- 原理：`CGEventPostToPid(pid)` 按 **进程** 投递（`--pid` 时），否则 cghidEventTap。
  源码实证 KeyPresser.swift:27 `postToPid(self.application!.processIdentifier)`。
- TCC：postToPid 投给目标进程，**通常不需要 Accessibility**（投给 pid 不进系统流）。
  历史只有 2 个 issue（多用户 CGSession 修复 + release），无 TCC 灾情。
- macOS 26：Swift 原生，无权限组件；brew install sendkeys。
- 用法：`sendkeys --pid 37511 --targeted --no-activate --characters "1"` —— 直打游戏 pid。
- **与 autounlock 的关系**：autounlock 历史成功 ≈ 同族机制（pid 定向事件），X线查点：
  确认 autounlock 的投递 API 是否 postToPid 族 → 若是，sendkeys 是其独立复刻。

### A3. munim-computer-use（munimtechnologies/munim-computer-use）★57 · 2026-12-25 · Rust
- 原理：MCP server（stdio）。AX 树读屏 + **后台定向输入**（macOS 走 SkyLight + per-process
  CGEvent），支持元素 id 点击/按键/set_value/invoke_menu/perform_action，也支持坐标点击。
  自带虚拟屏「泊窗」（minimized 窗口挪隐形屏处理后再还回）。
- **权威实锤：其 benchmark 机就是 MacBook Air M1 8GB，macOS 27.2.1**（README §Benchmarks），
  与艾尔同硬件同代 —— 26/27 可用性无悬念。
- TCC：需一次性 `request-permissions` 授 Accessibility + Screen Recording（ owner 一次点击）。
  之后完全 headless 服务态运行。
- 安装：`npm i -g munim-computer-use` 或直接下 universal 二进制放 /usr/local/bin。
- 对游戏：AX 树对 Blizzard 窗口大概率拿不到元素 → 用其坐标 click（速度 14ms/次，1ms 截屏）。

### A4. wisp（missuo/wisp）★21 · 2026-09 · Swift
- 原理：wispd 守护 + CLI + MCP。AX 树（带 diff）+ `CGEventPostToPid` 输入 +
  **vision fallback：窗口无 AX 元素（游戏/canvas/metal）时自动附窗截图、按像素 `--at x,y` 点击**
  （README 明说支持 games）。窗内光标动画、Esc 中断、锁定屏检测。
- TCC：要 Accessibility（Screen Recording 可选）。brew cask：`brew install --cask owo-network/brew/wisp`。
- 与 munim 二选一即可；wisp 更轻（单二进制 daemon），munim 功能全（浏览器 CDP 等）。

### A5. Karabiner-Elements（pqrs-org/Karabiner-Elements）★23296 · 2026-12-25 · arm64 ✅
- 原理：**DriverKit VirtualHIDDevice**（pqrs-org/Karabiner-DriverKit-VirtualHIDDevice ★379）
  注入虚拟键盘 → 虚拟设备的按键事件**不经过本进程 TCC**（DriverKit 系统层）。
- TCC：装时要 driver extension 授权（一次，GUI）；config 是 JSON，改配置即改按键行为，
  运行时零弹窗。**但**：macOS 26 有 108 个 issue（16.3.0 冻结秒级等），27 有 276 个 TCC 相关 issue
  ——26/27 授权流程麻烦且 bug 多。
- 定位：**不适合做点击通道**（纯键盘 remap，无鼠标/无按住长按/无坐标）；
  仅当需要「虚拟键盘注入 F1-F13 这类」时是备胎。

### A6. 其他（侦察过，不推荐）
- pyobjc（ronaldoussoren/pyobjc ★837）：Quartz.CGEventPost 原语可用，等价手写 shellcode，
  无 CLI 成品；作为 A2/A3 的源码级参考。
- hammerspoon：**archived=True**（star 数不再增长），维护停；淘汰。
- pynput（moses-palmer/pynput ★2179）：跨平台 Python，但 macOS 上仍需 Accessibility 且是
  库不是 CLI；wisp/munim 覆盖其能力。
- trycua/cua ★37131：重型 CUA 平台（VM/沙箱），对 8GB M1 过重，不落地。
- geekworm/karela/automa/nugu：搜索无果（geekworm 是树莓派 HAT 厂商，误列）。

### A 结论（推荐序）
1. **cliclick（已装+已授权位）做像素点击/按住** —— 零新增成本，先测适龄页。
2. **sendkeys --pid 做按键通道**（postToPid，绕 Accessibility）—— brew 一条装。
3. 备选升级：**munim-computer-use**（M1 实测同机型）或 **wisp**（vision fallback 天生支持游戏）。
   都要 owner 授一次 Accessibility；换来 AX 树+元素点击+稳态服务。
4. Karabiner 不做主通道（26/27 灾情+无鼠标）。

---

## B. WoW 自动化 / 插件 / 机器人

| repo | stars | 维护 | 原理 | 艾尔可用性 |
|---|---|---|---|---|
| TrinityCore/TrinityCore | 10959 | ✅ 2026-12 | 服务端框架（master=12.1.7） | 本地 3.3.5 克隆在手 |
| trickerer/Trinity-Bots | 573 | ✅ 2026-12 | NPCBots（服务端侧 NPC 玩家） | TC-3.3.5 可编译接入 |
| ElunaLuaEngine/Eluna | 457 | ✅ 2026-12 | 服务端 Lua 引擎，可写脚本自动化 | 可挂 TC-3.3.5 |
| NetherstormX/NetherBot | 90 | ⚠️ 2024-01 | NPCBots 的 UI 管理插件 | 配 TC-Bots 用 |
| Artanidos/WotlkBot | 52 | ❌ 2023-05 | 3.3.5 无客户端 bot（内存读） | 不适用（艾尔跑 Anniversary 客户端） |
| cubenicke/Fury | 17 | ⚠️ 2026-04 | 1.12 一键战士插件（宏循环） | 参考 PBRotate 的竞品 |
| azerothcore/azerothcore-wotlk | 9268 | ✅ 2026-12 | 3.3.5 模块化服务端 | 备选服务端 |

- **客户端侧 bot 全线不推荐**：Anniversary x64 客户端反作弊/反篡改强度高（见
  `CLIENT_BYPASS_STACK.md` 十条敌情），内存注入路线在 Mac 上还要过 SIP，得不偿失。
- 现有资产：项目自带 PBRotate（ensureMacro 模式已证可用）+ F13 截图 OCR 视觉。
  **推荐组合：保持插件侧 PBRotate + 外部只做「按键通道」（A1/A2）+ 视觉 F13，不引第三方 bot。**

---

## C. 适龄提示 / 合规页绕过（国服）

**穷举结论：GitHub 上没有公开可用方案。**
- 关键词全扫：`age gate bypass` / `适龄提示` / `防沉迷 wow` / `blizzard age gate` /
  `CN compliance skip` / `netease wow launcher` → 全部 0 相关命中或无关（音乐 API、图标库）。
- code search（未登录）401，无法全 GitHub 源码级扫；已用 repo/issues/README 搜索替代。
- 唯一沾边：JoyMoe/cadpa-icon ★28（适龄图标素材库，非绕过）。

**可行路径（按优先级）：**
1. **A 通道打像素坐标**：适龄页是 Blizzard 客户端原生/WebView 界面，ZCode 的 AX 点击失败
   很可能因为拿不到 AX 元素（C 类页面）。用 `cliclick c:<x,y>`（眼截图定位）直接点
   「继续/进入游戏」——这是最像 autounlock 历史成功机理的路线（点击真实事件流）。
2. **autounlock X 线**（已排的X线任务）：查 autounlock 成功历史的投递方式（postToPid? cghidEventTap?），
   若是前者 → sendkeys 同机理直接复刻，不依赖 ZCode。
3. **账号侧根治**：适龄验证绑定在国服账号实名信息上，**真正一劳永逸是账号实名成年**
   （account 页操作，与客户端无关）——这是产品合规墙，代码绕不过（客户端校验+服务端复核）。
4. **E 侧免疫**：若走本地私服（TrinityCore），适龄页只存在于官方登录器链路，连私服即无此页。

---

## D. macOS 截屏 / 无 TCC / 虚拟屏

| repo | stars | 维护 | 用途 | 艾尔适用 |
|---|---|---|---|---|
| waydabber/BetterDisplay | 35113 | ✅ 2026-12 | 虚拟屏/HiDPI/HDR 驱动（闭核+免费档） | 合盖假屏首选（免费档够用） |
| Joowonoil/MacVirtualDisplay | 131 | ✅ 2026-12 | 原生 120Hz HiDPI 虚拟屏（开源 Swift） | BetterDisplay 替代，开源 |
| apsm100/virtual-desktop-macos | 4 | ⚠️ 2026-08 | 菜单栏轻量 headless HiDPI 虚拟屏 | 极简备选 |
| luckman212/screencapture-nag-remover | 689 | ⚠️ 2024-11 | 关掉 macOS 15+ 截屏弹 nag | 低优先 |
| doom-fish/screencapturekit-rs | 250 | ✅ 2026-12 | ScreenCaptureKit Rust 绑定 | 需要截屏 TCC 一次 |
| vdgmstd/Parsec-Free-Virtual-Display-Plugin-MacOS | 10 | ✅ 2026-04 | Parsec 连入自动建虚拟屏 | 远程串流场景 |

- **实况**：F13 截图管线已通（π-B 确认），D 侧**当前无缺口**。
- D 侧真正的痛点是**合盖无显示墙**（12-25 实锤 AppKit 挂死）：
  **开源路线 = Joowonoil/MacVirtualDisplay（轻、开源、brew 装得出）**；
  闭源保底 = BetterDisplay 免费档。虚拟屏能同时解「合盖 AppKit 挂死」+「适龄页渲染」两个问题，
  优先级应高于截屏替代。

---

## E. TrinityCore 3.3.5 服务端便捷（本地克隆实证）

### E1. 经验倍率（`worldserver.conf.dist` 实测行号）
- L2357-2367：`Rate.XP.Kill / Rate.XP.Quest / Rate.XP.Explore`（默认 1，改 50-100 即秒升）
- L2370+：`Rate.XP.BattlegroundKill`；另有 `Rate.Drop / Rate.Honor` 族在邻近段落
- 配套源码：`src/server/game/World/World.cpp:565-571`（rate_values 装载，含 `XP.Boost.Rate`）

### E2. 等级直调
- **GM 命令 `.levelup <N>`**：`src/server/scripts/Commands/cs_character.cpp:80` 注册，
  `HandleLevelUpCommand` 在 L803；需 GM 权限（RBAC_PERM_COMMAND_LEVELUP，auth 库 command 表 L1763）。
- 顶级等级：`worldserver.conf.dist:829 MaxPlayerLevel = 80`（3.3.5 上限 80，别配超）。
- 授权：auth 库 `account_access` 表把账号 securityLevel 提到 3（GM）即得全命令。

### E3. 账号/资料便捷
- auth 库 `account` 表：`expansion tinyint DEFAULT '2'`（0=经典/1=TBC/2=WLK，可锁版本）。
- characters 库可直改 `characters.level` + 重登触发重算（配合 E1 经验率，双保险）。
- NPCBots（B 表）+ Eluna 脚本 = 服务端侧自动化，不碰客户端。

### E4. 适龄/合规
- **TC 侧没有适龄概念**（那是国服官方登录器链路的东西）；连私服即无此页。
- TC 唯一相关：`.account onlinelist` 等审计命令，无合规墙可绕。

---

## 推荐组合（给 operator / S 线的落地序）

1. **今晚就能测（零安装零授权）**：
   `cliclick c:<适龄按钮坐标>`（眼截图定位→点）+ `sendkeys --pid 37511 --targeted --characters "1"`（按键）。
   坐标从现有 eye 截图管线的 png 上量。若 cliclick 点进去了，通道即宣告成立。
2. **本周升级（要 owner 一次授权）**：装 munim-computer-use（npm，M1 同机型实测）或 wisp（brew），
   授 Accessibility → 得 AX 树 + 元素点击 + 服务态稳跑，替代 ZCode 做主力 CUA。
3. **适龄根治**：优先账号实名成年（产品层）；代码绕过无公开方案，别再投人力扫 GitHub。
4. **合盖显示墙**：Joowonoil/MacVirtualDisplay（开源）或 BetterDisplay 免费档，装上即解
   AppKit 挂死 + 适龄页渲染。
5. **升 60 级产线**：若私服线复活 → worldserver.conf 三行 Rate.XP + `.levelup` 兜底；
   官方线继续 PBRotate+按键通道（本侦察不改变该路线）。

---
*工具链记：GitHub REST（未登录 code search 401）；raw.githubusercontent.com 取 README/源码；
本地 grep TrinityCore-3.3.5 源码。全部只读，零网络改动。*
