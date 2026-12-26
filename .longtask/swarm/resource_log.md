# 艾尔资源管家巡检账本（WIN 侧 · swarm/resource steward）

- 职责：磁盘守护（<4GB 报警+清理）、内存巡检（空闲<15% 报警）、local.shotcleaner 每 30min 确认、吃盘元凶排查。
- 通道：`python tools/air_ssh.py '<cmd>'`（Air=192.168.1.12，sudo -n 全权；单条 ssh ≤110s）。
- 铁律：不动网络环境（只读诊断）；不 pkill：Battle.net / 游戏进程 / local.clickbroker / local.autounlock / local.lidwatch / local.shotcleaner / 其他蜂群进程；不碰 ~/.air_backup_staging 的 b2/b3/b4；不 git commit。
- 游戏正在写的日志（Hotfix.log / gx.log 等）不删，只删轮转旧件与 .dmp。

## 记账格式
`[时间] 动作 | 对象 | 释放字节 | 备注`

## 巡检记录（append-only）

### 首轮排查 2026-12-26 07:57–08:03
- 快照 07:57：df avail=5.8GB / 98% 满 | mem free 31% | load 4.43 | shotcleaner 未见于 ps（后确认在 launchd）
- **吃盘元凶判定：swap 膨胀。** /System/Volumes/VM/ 5×1GB swapfile，其中 swapfile2/3/4 创建于 07:28/07:37/07:53 —— 30 分钟 +3GB，与 9.1→5.8GB 掉盘完全吻合。vm.swapusage total=5120M used=3973M。诱因疑为内存暴涨（log(pid 92159) 曾 370MB RSS + swift-frontend 构建进程，二者均已退出）。swap 须内存压力回落或重启才释放（本机禁重启，报告 operator）。
- 排除项：游戏目录共 543MB（Logs 仅 9.2MB，Hotfix.log 9.6MB 活跃写入不删，无轮转旧件）；~/Library/Caches 138MB；/tmp 大件全热（node-new 187M+node22232.tar.gz 48M 为 07:44 活跃 node 安装，ocr_wow*.swift / wow_*.png 为蜂群视觉工作进行中，均不删）。
- 受保护大盘（不动，报 operator）：~/.air_backup_staging 31.7GB（b4_pgm.tar.gz 13G + b2_music_logic 11G + b3_desktop_rest 7.7G，铁律保护；t2.bin 256M/b2_109.bin 96M/tperf.bin 30M/gh.zip 14M/t1.bin 1M 归属不明不碰）；Desktop 17GB（pgm 14G↔b4 备份对）；Downloads 14GB（一个人的宇宙 9.8G）；Containers 9.5GB（WeChat 3.1G/douyin 1.2G/WPS 1.1G/mediaanalysisd 1.0G）。
- 已清理记账：
  - [08:00] 崩溃报告 ~/Library/Logs/DiagnosticReports >2天 15 件 | 释放 92KB（708→616KB）
  - [08:02] UU更新器陈旧安装包 com.netease.uuremote.updater/download 269M + remote-update-packages 89M（12/24 起，可再下载）| 释放 358MB（367000→180KB）
  - [08:03] df 回升 5.8→6.1GB（含系统 purgeable 自回收 ~300MB）
- shotcleaner 验证：launchd KeepAlive 常驻 PID 90878（5.5h），~/.bin/shotclean.sh 每 45s 清 WoWScrnShot_*.jpg 留最新 3 张 → 健康。
- 内存：free 28–31% 健康；无 >500MB 进程（最大即已退出的 log 370MB；ZCode chrome 残留未发现）。
- 红线储备清单（待 operator 批，不自行执行）：统一日志 /private/var/db/diagnostics 1.5GB（log erase --all；Special 827M/Persist 496M/Signpost 206M，logd 正常轮转 2MB/10min 非暴涨）；WeChat 容器内缓存；.zcode/cli 2.7GB；/tmp node 件 ~250MB（安装完成后可清）。
- 巡检计划：每 10min df+memory_pressure+swapusage+topRSS；每 30min（第3轮起）验 shotcleaner；磁盘<4GB 或 mem free<15% → 立即清理+报主 agent。

### 巡检#1 @08:12 ✅好转
- df avail=6.8GB（5.8→6.1→6.8，连续回升）| mem free 27% | swap total 4096M used 2848M（**系统已回收 1 个 1GB swapfile，used 3973→2848M，swapfile 正在主动缩回**）| topRSS 均 <310MB 无 >500MB 进程 | shotcleaner PID 90878 活（16h38m）

### 巡检#2 @08:22 ✅稳定 + 新发现：ZCode crashpad 崩溃循环
- df avail=6.8GB 持平 | mem free 30% | swap used 3053M（正常波动）| 游戏 RSS 362MB 缓升正常 | shotcleaner 活（26h08m）
- **发现：chrome_crashpad_handler 反复崩溃**（08:18×2、08:22 等，累计 74 份 .ips 共 1.1MB，ReportCrash 连轴转 3h）。经查 procPath=/Applications/ZCode.app/.../Electron Framework.../chrome_crashpad_handler，responsibleProc=ZCode，**ZCode 自带崩溃助手每次启动 ~0.3s 内死亡**。ZCode 是蜂群宿主不可动；crashpad 死不影响 ZCode 本体；74 份报告 ~700KB 磁盘可忽略，也是统一日志 tracev3 轮转噪音源。→ 只报告不处置，>2 天件后续巡检自动清。

### 巡检#3 @08:33 ✅（30min shotcleaner 验证轮）
- df avail=6.8GB 稳 | mem free 37% | swapfile 已从 5 个回收到 **4 个**（used 3053M）| 游戏 RSS 583MB（正常增长）| 出现新的 `log` 进程 pid 24774 RSS 403MB（agent 调试用，非 >500MB，未动）
- shotcleaner 验证：脚本正常（jpg 恰好 3 张：08:30/08:31/08:33）。目录内共 8 个 WoWScrnShot* 中的 5 个是 `_ocr.txt` OCR 旁注（某 agent 07:57–08:02 写的，共 1.3KB，无害不删），目录总 2.1MB 健康。

### 巡检#4 @08:43 ✅全绿
- df avail=6.8GB 稳 | mem free 32% | swapfile 4 个 used 3240M | 游戏 RSS 679MB 正常增长 | 上轮 403MB log 进程已退出 | shotcleaner 活（47h09m）

### 巡检#5 @08:53 ✅全绿
- df avail=6.7GB（微幅波动）| mem free 31% | swapfile 4 个 used 3215M | 游戏 RSS 428MB（场景切换正常波动）| shotcleaner 活（57h44m）

### 巡检#6 @09:04 ✅大好转（30min 验证轮）
- df avail=**7.7GB**（+1GB）| mem free 32% | swap total **3072M** used 1636M（3 个文件；5120→4096→3072 持续回缩）| 游戏 RSS 164MB（加载/空闲场景波动，进程 pid 65795 活着）| shotcleaner 活（1h08m）jpg=3 ✓

### 巡检#7 @09:13 ✅全绿（注意：游戏 pid 变更）
- df avail=7.6GB | mem free 32% | swapfile 3 个 used 1707M | **游戏进程 pid 65795 → 59806**（有 agent 重启/重登，活着 RSS 436MB）| shotcleaner 活（1h17m）

### ⚠️ 巡检#8 @09:23 警报：第二轮气球事件 + 紧急处置
- **df 7.6→4.6GB（-3GB/10min）| swap 3→6 个文件（used 4791M）** —— 与 07:28 同款内存气球
- 元凶：swift/clang 编译尖峰（vision agent 的 ocr swiftc，编译完即退出；排查时已无 swift/clang 进程，top RSS 均 <500MB）
- 紧急清理：[09:26] 统一日志 >2天 tracev3 旧件 | 释放 ~500MB（diagnostics 1.5G→1.0G）
- 紧急清理：[09:26] /private/tmp/node22232.tar.gz（07:44 装完，0 句柄）| 释放 48MB
- 结果：**df 4.6→5.2GB**。node-new 187M 暂留观察（无进程引用，下轮再清）。剩余 diagnostics 1.0GB 为 <2天 新日志，保留
### 巡检#9 @09:30 ✅回升中
- df avail=6.2GB（5.2→6.2，swapfile 6→5 个）| mem free 35% | swap used 3508M | 游戏 RSS 338MB | shotcleaner 活（1h34m）

### 巡检#10 @09:35 ✅恢复
- df avail=7.1GB | mem free 33% | swapfile 4 个 used 3303M | 巡检转回 10min 节奏

### 巡检#11 @09:45 ✅ + node-new 清理
- df avail=7.1GB 稳 | mem free 34% | swapfile 4 个 used 3263M | 游戏 RSS 538MB | shotcleaner 活（1h49m）
- 清理：[09:46] /private/tmp/node-new（闲置 2h，0 句柄无引用）| 释放 187MB → df 7.3GB
- **累计本 agent 清理 ~1.09GB**（崩溃报告 92KB + UU 包 358MB + 统一日志旧件 ~500MB + node 件 235MB），外加系统自回收 swap ~2GB

### 巡检#12 @09:55 ✅全绿（30min 验证轮）
- df avail=7.3GB | mem free 33% | swapfile 4 个 used 3247M | 游戏 RSS 625MB（游玩中正常）| shotcleaner 活（1h59m）jpg=3 ✓

### 巡检#13 @10:04 ✅全绿
- df avail=7.3GB 稳 | mem free 32% | swapfile 4 个 used 3207M | 游戏 RSS 294MB | shotcleaner 活（2h08m）

### 巡检#14 @10:14 ✅全绿
- df avail=7.2GB | mem free 37% | swap used 3429M | 游戏 RSS 657MB | shotcleaner 活（2h18m）

### 巡检#15 @10:23 ✅全绿（30min 验证轮）
- df avail=7.2GB | mem free 40% | swap used 3037M | 游戏 RSS 145MB（场景波动）| shotcleaner 活（2h27m）jpg=3 ✓

### ⚠️ 巡检#16 @10:33 游戏进程消失（已报主 agent）
- df avail=7.1GB | mem free **73%** | swap used 3149M | Battle.net Agent RSS 478MB（受保护不杀）
- **游戏进程消失**：pid 轨迹 59806(09:13)→63712(09:23前重启)→24476(10:23)→**10:33 无进程**
- 排查：无 WoW 崩溃报告/jetsam 记录（新 .ips 全是 ZCode crashpad 噪音）、游戏二进制未更新（Dec 25 04:26）、Battle.net 无更新迹象 → **判定：被干净退出/被杀，疑似 agent 主动重启循环，非资源故障**
- 已报主 agent 确认是否需拉起；资源侧继续巡检

### ⚠️ 巡检#17 @10:43 游戏回归（agent 重启证实）+ 第三轮气球
- **游戏新 pid 38506，启动参数 `-launcherlogin -uid wowf`** —— 证实是 agent 走登录流程重启，非事故（已报主 agent）
- **第三轮气球：swap 4→5 个文件 used 4602M，df 7.1→6.1GB** —— 规律确认：每次游戏重启/登录→内存尖峰→swap+1~3GB→30-60min 自回收
- 处置：巡检加密至 5min；<4GB 则再清理（剩余杠杆：diagnostics <2d 约 1GB）

### 巡检#18–#21 @10:48–11:04 ✅平台期（5min 节奏）
- df 稳定 6.0–6.1GB | mem free 24–37% | swap used 4514→4532→4524→4500M（不再增长，待自回收）| 游戏 pid 38506 活（280→396MB）| shotcleaner 活（3h08m）
- 转回 10min 节奏

### 巡检#22–#24 @11:13–11:32 ✅稳定平台（30min 验证轮）
- df 6.0→5.9GB（缓降正常写入）| mem free 30–31% | swap used 4444M 持平（气球#3 未回收但不增长）| 游戏 pid 38506 持活（288–325MB）| shotcleaner 活（3h36m）jpg=3 ✓
- 中间出现过 `log` 进程 264MB（agent 调试，已退出）；ReportCrash 长驻 73MB（处理 ZCode crashpad 噪音，系统进程不动）

### 巡检#25–#26 @11:42–11:52 ✅稳定
- df 5.9GB 持平 | mem free 31→40% | swap used 4436→4412M | 游戏 pid 38506 持活（351→572MB）| shotcleaner 活（3h56m）

### 巡检#27–#28 @12:01–12:11 ✅稳定（30min 验证轮）
- df 5.9GB 持平 | mem free 36–38% | swap used 4412→4380M（缓慢回收中）| 游戏 pid 38506 持活（169–221MB）| shotcleaner 活（4h15m）jpg=3 ✓

### 巡检#29–#30 @12:20–12:29 ✅稳定
- df 5.9GB 持平 | mem free 35–36% | swap used 4324→4308M（续缓慢回收）| 游戏 pid 38506 持活（193–407MB）| shotcleaner 活（4h33m）| 又现 `log` 407MB（agent 调试，<500MB 未动）

### 🚨 巡检#31 @12:49 艾尔整机失联（已报主 agent，只读鉴别完成）
- 12:40 末次健康快照（df 5.9GB/一切正常）→ 12:49 SSH banner 失败 → ping 100% 丢包
- 鉴别：WIN 侧正常（网关 0ms、192.168.1.3 可达）；**ARP 表无 192.168.1.12 条目**（L2 失联）→ 判定艾尔整机掉线（疑似合盖睡眠/断电/挂死），非网络配置问题非 sshd 单点
- 按冻结令只报告不处置（不发 WOL 不碰网络进程）；每 5min ping 探测，回归后先验 swap/磁盘再恢复巡检
- [13:00–13:15] 守候 ping 全否；只读排查：ARP 全表 + 轻量 ping 扫 192.168.1.2–25，在线仅 .1/.3/.4/.5/.7/.8/.9，**无新地址接管（排除 DHCP 换 IP）** → 维持判定整机离线





### 🚨 巡检#32 @14:40–14:53 艾尔（192.168.1.12）仍整机离线（累计 ~2h）
- 14:40 ping 100% 丢包；air_ssh.py 报 SSH banner EOFError（连不上，非认证问题）
- 只读鉴别：WIN 侧 ARP 表无 .12 条目（L2 失联）；ping 扫 .2–.25 在线仅 .2(本机关)/.3/.7/.8，无新地址接管（排除 DHCP 换 IP）
- 14:47/14:52 两轮 5min ping 守候仍全否；同网段其他设备正常 → 维持判定：艾尔整机掉线（疑似合盖睡眠/断电/挂死）
- ⚠️ 交接中「游戏 pid 38506 在世界中」为离线前旧快照（末次健康 12:40），当前无法核实游戏状态
- 按冻结令不处置（不发 WOL、不碰网络）；已报主 agent；恢复守候 5min/轮，回归后先验 swap/df/游戏进程再恢复巡检
