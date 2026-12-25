# WoW 进游戏实测（2026-12-25 21:1x-21:3x，π-B 窗口，owner 口令「看看能不能进游戏」）

## 结论：进不了。进程能拉起，但卡死在启动初始化。
## 证据链（全部实测）
1. `sudo launchctl asuser 501 open -a "/Applications/World of Warcraft/_forever_/World of Warcraft.app"`（09:43 实证配方）→ 进程起（PID 54424→54427）。
2. 启动日志写过一轮：`_forever_/Logs/` General/Housing/Professions/WowConnection/Aurora 5 个 log 均有 mtime（find -mmin -3 命中）。
3. 35 秒观测窗：TIME 恒定 0:00.64、CPU 0.0%、无任何新 log、WowConnection.log 无新行 → **AppKit 无显示挂死**（与 11:4x SIGTERM[HANG] 同根因：合盖无显示、BetterDisplay 未装）。
4. 国服 CDN 主机可达但裸探 403（blzdist-wow.necdn.leihuo.netease.com，非决定性）。
## 两道墙
- 墙①（本地）：合盖无显示 → 挂死。解法 A：owner 开盖 5 秒（最快，游戏即活）。解法 B：装 BetterDisplay 虚拟屏（~20MB 下载，当前弱 Wi-Fi 阶段装不动，需等窗口或暂停 chain3 腾带宽）。
- 墙②（服务端）：私服 TactKey CDN 服务端未恢复（current.md 记录）→ 即使显示好了也进不了世界。只能 owner 侧恢复。
## 给 owner 的一句话
开盖试一把最快；私服服务端得你恢复。二选一都不动 = 游戏线继续挂起（进程侧证据已固化在本文件）。
## 备注
- Mac 侧口谕（12-23）：Mac 线只交付国服战网本体，不装私服。
- 锁屏已破（kl;'），GUI 会话活着（/dev/console=zhaozicheng，21:0x 实测）。

## 12-25 22:4x-22:5x 蜂群复测（π-B，四子代理并行，全部新鲜实测）

### 结论：仍进不了。显示墙原样健在；TactKey 墙对艾尔不适用。

### 墙①显示墙——新鲜实锤（艾尔短探针 12s 单发，零重试）
- 显示器清单：唯一 Built-In Retina 2560x1600（Main Display=Yes），无外接、无虚拟屏。
- BetterDisplay 未装（NO_BETTERDISPLAY）；MBP 侧也查过（Agent D）：/Applications、~/Applications、
  全盘 Spotlight、dmg 缓存全空，无任何虚拟屏工具可拷。
- GUI 会话活：/dev/console=zhaozicheng；睡眠被 UURemote assertion 压住（sleep 0）——合盖也不睡，只是没显示面。
- 21:21 拉起的 WoW（PID 54427）探针时还僵着：状态 S、累计 CPU 1.00s、_forever_/Logs 8 个日志全 0 字节、
  gx.log/Hotfix.log 根本没生成 → 卡死在渲染初始化之前，与显示墙定谳吻合。
- 22:5x 复测收尾：该僵尸已 TERM 清掉（ZOMBIE_CLEARED）；chain3 单链健在（PID 76484）。
- 保留项：AppleSmartBattery 无 clamshell 键（M1 上取法不同），合盖位未从 SMC 直接坐实——
  但功能证据决定性：拉起即零日志挂死 + 现在仍无第二块屏。

### 墙②TactKey/私服线——对艾尔不适用 + 旧账改写（WIN 侧 Agent A 实测）
- 艾尔客户端 .build.info（根目录）= branch cn、CDN Hosts blzdist-wow.necdn.leihuo.netease.com（网易雷火官方）、
  build key 2544a6cb… 与 WIN 同源（wowf 产品线）；Mac 侧无 wow_loader 重定向 → 走官方链路，
  12-25 两次拉起都死在显示层，从未到过网络层。
- WIN 侧官方链路全活：cn.version.battlenet.com.cn 200/0.19s、SSO 400(服务在)、私服 realm
  47.96.139.53/116.62.141.255:3724 TCP 双通。
- **新嫌疑取代旧账：WIN 的 mihomo 代理 7897 已死**（无监听、无进程、3 个 pythonw 卡 SYN_SENT）——
  12-20「Requesting TactKey 挂死」最可疑现役解释=系统代理死，而非「私服 CDN 服务端未恢复」；
  二进制静态扫描（Wow.exe+wow_loader.dll，含 UTF-16LE）零私服端点，loader 加壳运行时解密。
- wow_loader 静态不可提取 → 私服重定向目标只能运行时定，本轮禁拉游戏未验。

### BetterDisplay 路线今晚三条全死（定案，勿再试）
1. betterdisplayapp.com = **NXDOMAIN**（阿里 DoH 223.5.5.5 实证，域名本身没了，非墙）；
   代理 7898 对境外 reset、github 直连超时、1.1.1.1 DoH 超时——WIN 境外下载通道全灭。
2. MBP 无装无缓存（Agent D 全盘查证）。
3. 艾尔磁盘 99% 满（165MB），dmg 12-25 11:5x 已实证传不动（74% 卡死+No space left）。

### 解锁条件（挂起待 owner）
- **开盖 5 秒 = 唯一可行解锁**（owner 22:28 就在家开炉石，物理距离一步）；开盖后客户端即活
  （GUI 会话/睡眠/cliclick 全就位，国服官方链路实测全通，凭据 owner 手持）。
- 次日备选：等 chain3 六桶完 + owner 清艾尔磁盘后，从可达渠道重下 BetterDisplay（官网已死，需另找源）。
- WIN 私服线（本机）若要复活：先起 mihomo（7897），再谈 TactKey——属产线③ owner 窗口，本轮未动。
