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
