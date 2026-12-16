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
