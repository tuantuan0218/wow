# WIN 侧 WoW 产线准备侦察报告（只读，2026-12-26 夜）

> 执行者：WIN 侦察蜂群工人（只读侦察）。网络冻结令（operator 2026-12-26）全程遵守：
> 零网络改动，mihomo 只观察未触碰，未拉游戏，未跑任何连接测试。

## 1. mihomo / Clash 现状（实测 2026-12-26 夜）

| 项 | 结果 |
|---|---|
| 进程 | **活着**：clash-verge.exe (PID 12720) + verge-mihomo.exe (PID 21676)，路径 `C:\Program Files\Clash Verge\` |
| mihomo 启动时间 | 2026-12-26 09:20:56（今早 owner 侧拉起） |
| 监听端口 | 127.0.0.1:**7897**（代理）+ 127.0.0.1:7892 + 127.0.0.1:9097，**仅本机回环** |
| allow-lan | 未开（只有 127.0.0.1 监听 → Mac 经 192.168.1.2:7897 共享代理当前**不可达**） |

**账本勘误**：progress.md 6143/6147 行「mihomo 7897 已死」（12-25 记录）已过时——现役状态是活的。
12-20「Requesting TactKey 挂死」的最可疑解释（系统代理死）前置条件已消失。

## 2. WIN 私服线复活步骤清单

背景定谳（wow_game_check_20261225.md + progress 6143）：WIN 客户端（wowf 线）走 wow_loader.dll
重定向（加壳，静态零私服端点），realm 47.96.139.53/116.62.141.255:3724 TCP 双通（12-25 实测）；
12-20 卡死在「Requesting TactKey」，假说=当时系统代理死；「私服 CDN 服务端未恢复」旧账降级为待运行时验证。

| # | 步骤 | 现状 | 网络改动？ |
|---|---|---|---|
| 1 | mihomo(7897) 活着 | ✅ 已满足（09:20 起） | — |
| 2 | mihomo 节点健康确认（经代理探 blz/TactKey CDN） | ❌ 未测（本轮冻结禁网络操作，留给下轮只读 curl 即可验证，无需改动） | 否（只读测试） |
| 3 | 系统代理指向确认（Windows 系统代理是否挂 7897） | ❌ 未查注册表（只读可查，本轮未做） | 否（只读） |
| 4 | 运行时验证：拉起 Wow.exe 观察 Hotfix.log 是否仍挂 Requesting TactKey | ⏸ 待产线③ owner 窗口 | 否，但属游戏线操作 |
| 5 | 若 Mac 需共享 WIN 代理：Clash Verge 开 allow-lan（运行时 PATCH，重启还原） | ⏸ 未动 | **是 → 必须 owner 亲手** |
| 6 | Clash 节点切换 / 订阅更新 / hosts / netsh / 防火墙任何一项 | ⏸ 禁区 | **是 → 必须 owner 亲手** |
| 7 | 私服重定向目标确认（wow_loader 加壳，只能运行时抓） | ⏸ 待运行时 | 否 |

升 60 级侧（连上私服后，github_recon.md E 节实证）：
- worldserver.conf `Rate.XP.Kill/Quest/Explore`（TC-3.3.5 源码 L2357-2367）三行调倍率；
- GM 命令 `.levelup <N>`（cs_character.cpp:80/803）兜底；`MaxPlayerLevel=80` 别配超。
- 注意：服务端在远端（47.96.x.x），本地 TrinityCore-3.3.5 克隆仅源码（无编译产物），conf 改动在服务端侧=owner 域。

## 3. 仓库体检

- **git**：工作区无已跟踪文件改动；9 个未跟踪文件（.longtask/swarm/ 侦察产物 7 件 + tools/cdp_stop.py 等），均为他人/前序工位产物，未动未提交。
- **pytest**：`python -m pytest tests -q` → **243 passed in 3.81s**，exit 0 ✅（无超时）
- **verify-longtask.ps1**：exit **1**，FAIL 项唯一=「git 工作区净」（即上述 9 个未跟踪文件），其余 14 项全 [ok]。
  属账面 FAIL 非功能 FAIL；git 收口归整线处理。

## 4. 结论

- WIN 私服线唯一硬前置（mihomo 7897）**已由 owner 侧自然解决**，复活路线比 12-25 账本乐观。
- 复活下一步=只读网络验证（节点健康+系统代理指向，零改动）→ 运行时拉游戏验证 TactKey。
- 需 owner 亲手的只有两类：**任何网络改动**（allow-lan/节点/hosts 等）与**服务端 conf/GM 操作**。

VERDICT: PASS
