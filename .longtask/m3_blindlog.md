# M3 盲操作日志（append-only）

## 2026-12-25 09:0x 注入实验 #1（ESC+空格+回车+点击屏幕中央）
- 通道：RFB 裸协议（vnc_rfb2.py），2880x1800，连接正常
- 注入内容：Esc(0xff1b) / Space(0x20) / Enter(0xff0d) / PointerEvent click at (1440,900)
- 观测：WTF/ 仍空，Logs/threadpool.log 仍 0 字节，进程 26489 CPU 0.0% PMEM 0.5% 无变化
- 结论：**无可观测反应**（第 1 次）
- 计划下一步：注入变体 #2（方向键+Tab+窗口拖拽+抓帧对比），若仍无反应 → 按 abort 线停手


## 2026-12-25 09:1x 注入实验 #2（方向键+Tab+F+双击+拖拽）
- 通道：RFB 裸协议，连接正常
- 注入：LEFT/UP/RIGHT/DOWN/TAB/F 各 1 次 + 双击中心 + 拖拽 (200,200)->(800,600)
- 观测：WTF/ 仍空、threadpool.log 仍 0 字节、CPU 0.0% PMEM 0.5% 无变化
- 结论：**连续 2 次无可观测反应** → 按 abort 线判「游戏未收到注入」→ 停手
- 根因推测：WoW 进程 26489 可能未创建可用窗口/未进入事件循环（缺登录服务器连接），
  或 macOS 对 RFB 注入到非前台/无窗口应用不转发事件
- 状态：BLOCKED，汇报等新指令


## 2026-12-25 10:4x M3 最终定性：合盖=无 display=AppKit 挂起被 kill
- 三次 crash（10:04/10:10/10:42）全为 SIGTERM[HANG]，栈一致：AppKit/HIToolbox RunLoop kevent wait
- 游戏每次跑 20-30s（CPU 99-100%+ Logs 初始化写 Connection initialized + BleepTokenManager）后主线程挂起被杀
- 根因：盖子合着 = 无 WindowServer display 输出 = 图形应用无法完成初始化
- 排除项：非锁屏（已解）、非 TCC 注入权限（cliclick 已装 /usr/local/bin/cliclick，待有 display 场景用）、非网络（CN 服 ping 通 776ms）
- 软件路穷尽，BLOCKED 等 owner 开盖/外接屏
- 遗产：cliclick 传输链路打通（sftp 文本通道 + base64 -D 解码 + md5 校验），可供后续复用


## 2026-12-25 11:5x BetterDisplay 虚拟屏路线失败复盘
- 尝试：WIN 代下 BetterDisplay-v5.4.2.dmg（39.7MB）→ 传艾尔
- 三重障碍：
  1. sftp put 二进制：卡死在 74%（29.5MB/39.7MB），paramiko put 大文件不稳定
  2. 文本通道续传：磁盘 100% 满（165MB 剩余），cat 追加时 "No space left on device"
  3. 分块断点续传：chain3 占满 Wi-Fi，SSH 连续 30+ 次 10054/EOF 重置，1MB 块传不完
- 结论：chain3 未完成前，>10MB 的软件传输不可行
- 已装成果保留：/usr/local/bin/cliclick（235KB，之前成功传输），等有 display 场景即可用
- M3 状态：BLOCKED 等 owner 决策（开盖 2 分钟 / 等 chain3 完成后重试 / 暂停）
- 已 reply π-B（msg_5ccaf4a8ac1a）
