# GitHub 换路线调研 — 模型打魔兽（2026-12-17 00:5x）

> 触发：用户令「换路线，去 GitHub 找路线」（前情：qwen 1.2-3.2s/步太慢、自研 loop
> 迭代疲劳、"完全不好使"）。搜索=GitHub API 三轮（wow llm / playerbots / mcp game），
> README 全部抓取存档 `_research\gh_*_README.md`（7 份）。

## 决定性分岔：机器人在哪个服务器玩

### 分岔 A：Forever 服（现有角色，`_forever_` 客户端在玩）
服务端碰不到 → 驱动只能走客户端侧。GitHub 无现成「LLM 驱动 WoW 角色」轮子：
- **TravinDSO/woweye**（4★，Python）：**就是给 Forever 服做的**（README 明写
  World of Warcraft: Forever + `_forever_` 目录探测）。游戏内 addon + MCP：
  角色全量状态/任务/背包/专业 + 地图标记/罗盘/信标。**只读+非实时**
  （SavedVariables 换文件，/eye sync 才更新）——当「感知腿」可用，当「驱动腿」不行。
- **familiar-wow/familiar**（0★，pre-alpha 无安装包）：同 Forever 起点，游戏内聊天窗 +
  MCP，纯顾问不驱动。观望。
- 驱动腿维持自研（lumine2+FA+PixelBridge），借三点提速：
  Cradle 的 skill memory（成功动作序列复用，减少模型调用）、
  skydive 帧哈希校验（省每步模型往返）、
  **Xeakaes/computer-use-for-all-agents**（10★，本地 HTTP/MCP 感知服务：
  OCR/帧流/键鼠/窗口/虚拟桌面/game-mode，可替自研感知管线，Windows 原生）。
- **BAAI-Agents/Cradle**（MIT）：截图进/键鼠出的通用游戏智能体，RDR2 等真 3D 游戏
  实证。但纯视觉范式=用户已有 loop 的同款痛点（VLM 慢），只借 skill memory 思想。

### 分岔 B：自建服（AzerothCore）——GitHub 上真正现成的路线 ★
- **Shard/wrath-mcp**（MIT，「packets, not pixels」）：AzerothCore C++ 模块
  （worldserver 内 HTTP/WS 桥）+ TS SDK + MCP server + inspector。
  代理动作=真客户端 opcode 走原版 handler，观察=白名单出站包（结构化状态）。
  **整条像素/注入/视觉栈全部作废**：qwen 只做决策（吃结构化状态，延迟大砍），
  输入物理限制（前台/VK/wVk）不存在，后台天然成立。
  部署：AzerothCore 指定 commit + modules/mod-wrathbench 编译 + conf（端口秘密/账号白名单）。
- **mod-playerbots/mod-playerbots**（**1259★**，活跃，中文文档）：AzerothCore
  playerbots 模块——类玩家 bot（副本/战场/任务/练级全实证），非 LLM 但微操零延迟。
  可与 wrath-mcp 叠加：LLM 指挥（MCP）+ playerbots 执行战斗微操。
  注意：需其 fork 分支 azerothcore-wotlk (Playerbot)，标准 AC 不行；Windows 可编译。
- 现状盘点：workspace 有 TrinityCore-3.3.5 源码（无 build），无 worldserver 在跑。
  客户端 71346=3.3.5a 可直连自建服（realmlist 改回）。落点=装 AzerothCore+模块，
  编译量级一晚。

## 候选速查表
| repo | ★ | 范式 | 对本项目的角色 |
|---|---|---|---|
| Shard/wrath-mcp | 1 | 服务端包直控+MCP | 分岔 B 主干，整栈替换 |
| mod-playerbots/mod-playerbots | 1259 | 服务端 bot 行为库 | 分岔 B 微操执行层 |
| TravinDSO/woweye | 4 | addon+MCP 只读感知 | 分岔 A 感知腿（同服！） |
| Xeakaes/computer-use-for-all-agents | 10 | 本地 MCP 键鼠+感知服务 | 分岔 A 感知/执行管线换血候选 |
| BAAI-Agents/Cradle | - | 截图+键鼠通用智能体 | 只借 skill memory 思想 |
| familiar-wow/familiar | 0 | 游戏内 AI 顾问 | 观望（pre-alpha） |
| BjornBrorsson/GameCLI-Agent | 12 | 回合制屏幕 agent | 不适用（非即时制） |

## 结论
「换路线」最实在的换法 = 分岔 B：**wrath-mcp + mod-playerbots**，模型从「看屏幕猜状态」
变成「读包做决策」，慢/瞎/卡墙三类问题同时消掉，且全栈现成可复用。
分岔 A 则无现成驱动轮子，只能改良自研（价值=保住 Forever 现有角色与产线）。

## 第二轮搜索（01:0x，Forever 服专属生态）——重大发现 ★★★
- **TortoiseBots/TortoiseBotsForever**（已克隆 `_research\clones\TortoiseBotsForever`，
  4740 文件，AGPL-3.0，v0.1.0-beta 2026-12-02，PR 序号 600+ 极活跃）：
  **ForeverCore（Karrz1/TrinityCore branch forever，WoW Forever Classic 1.60.1 服内核）
  的原生 PlayerBots 模块**。插 core 模块系统不改内核；bot=无头会话登入的普通角色。
  - 杀手功能：**自己的角色登成 bot**（summon/进队/带打）+ 自主练级（#92 a bot
    levels by itself）+ 副本自清（坦克 bot 带队 RFC）+ 任务/公会/AH 仪表盘。
  - 玩家控制面：`.bot` 命令 + TortoiseBotsForeverManager（`/tbfm` 插件），无需 GM。
  - 前置：核心必须换/合并 Karrz1/TrinityCore forever 分支（模块跟 core 走）。
- **Forever 服仓库群盘点**：
  | repo | 内容 | 需要什么权限 |
  |---|---|---|
  | Karrz1/TrinityCore (forever 分支) | Forever 服内核 | 跑服=自建同款内核 |
  | TortoiseBots/TortoiseBotsForever | playerbots 模块 | 装进内核（服侧） |
  | TortoiseBots/TortoiseBotsForeverManager | /tbfm 玩家控制插件 | 普通玩家 |
  | blairham/Overseer | Forever GM 面板 | GM |
  | blairham/ForeverAddons | Karrz bot tree 插件包 | 普通玩家 |
  | Patzlinger/ForeverCore | Forever addon suit | 普通玩家 |
  | TravinDSO/woweye | addon+MCP 只读感知 | 普通玩家 |
  | Lairon43/wow-forever-auto-farm-v1.01 | Forever 打怪刷金 **闭源 EXE**（mediafire+zip 密码）| 普通玩家；来源不明二进制，跑前沙箱 |
- 结论修正：用户所玩 Forever 服 = Classic 1.60.1 自定义服（71346 客户端），
  **其服务端生态在 GitHub 完全公开**。若用户能影响服主（或自建同款内核），
  TortoiseBotsForever 的「自己角色登成 bot」= 最短路线（模型层仍可作大脑叠加）。
- GitHub API 限流（60/h 无鉴权已耗尽）→ 改用 jsdelivr + git clone 继续挖。

## 第三轮：身份锤实 + 玩家路线收拢（01:4x）
- **无限服=WoW Forever 锤实（用户自己记录在案）**：progress 2928「支持无限服 _forever_」、
  3187「客户端=Forever 无限服（.flavor=wowf，Interface 16001）」——Interface 16001 与
  TortoiseBotsForever 的 Classic 1.60.1 精确一致。用户身份=无限服玩家
  （12-07 被服务端版本门禁 331 卡过；研究过竞品 SIO 挂机引擎=uupan 卡密产品）。
- **玩家在无限服用 bot 的三条路线**：
  - **T1（10 分钟可测）：查服上是否已开 bot**——装 TortoiseBotsForeverManager（/tbfm）
    或直接游戏里敲 `.bot`。若服主已随 Karrz1 内核带模块=白捡。需游戏重启装新插件。
  - **T2（一晚）：自建同款服玩 bot**——Karrz1 官方 repack `WoW-Forever-Bots-*.zip`
    开箱带 bot；71346 客户端能否连需对 client-builds.txt（服曾要求 70399）。
  - **T3（持续）：客户端侧自研改良**——现役 lumine2+FA+PixelBridge 路线
    + skydive 帧哈希 + Cradle skill memory。无限服角色不动。
  - （原「联系服主」并入 T1 前置询问：群里问一句服主开没开 bot。）
- 附证：DungeonsForever（无限副本手册）也来自 Forever 生态（github.com/ayuanbro），
  用户 AddOns 里的 DF_* 全家=同生态插件，佐证服=ForeverCore 系。

## 第四轮：skydive 生态全量验尸（02:0x，用户令"看看 skydive 有没有好的开源方案"）
- 生态一夜爆到 56 仓；抓 4 个新候选 README 存档 `skydive2_*_README.md`：
  wr-web/openskydive（12★，Electron 实时前台视觉）、cyanseek/OpenSkydive-Windows
  （C# 指针引导）、afei337/OpenSkydive-Windows（Mars 系 Windows 后台执行器：
  UIA+窗口消息投递，明确只点名计算器/记事本/画图）、Samad126/ghosthand
  （Rust，README 478 行明文：background 模式仅无障碍树，"no way to send synthetic
  key events to a background window"）。
- Mars 版 win-executor 重拉核对（15293B）：政策未变——92 行明文禁止对别窗
  SetForegroundWindow/SendInput/UIA SetFocus；type=投递 WM_CHAR（不更新 async
  key state，对 WoW 战斗键无效——12-16 实测同源）。
- **定案：skydive 全系（8 仓验尸）没有能后台驱动自绘游戏客户端的方案。**
  它们的"后台"=无障碍树/窗口消息，对办公应用有效；WoW 按 VK 层读键的物理
  无解于全系。正主 openskydive/skydive README 未变（1606B），Windows 仍在路线图。
- 对「模型打魔兽」，GitHub 全量搜完（两晚）最优现成轮子仍=无限服服务端生态
  （TortoiseBotsForever）；纯客户端侧无现成方案。
- T1 补充谨慎项（advisor）：若服上已开 bot，正式使用前先确认服规/问服主
  （服务端 bot 对 GM 和玩家可见度远高于客户端侧工具）；裸 `.bot` 探测本身无害。
