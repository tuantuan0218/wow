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



