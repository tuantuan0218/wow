# chain3 事故处置手册（INCIDENT_PLAYBOOK，2026-12-25 夜间实战固化）

> 铁律：**先测量后记账**（测量与记账分两条命令；账文只引用已见输出）。
> 计数唯一正解 = `sh chain3_keeper.sh check`（ps|grep 会自匹配执行壳自身）。

## 确诊流程（按顺序，勿跳级）
1. `pwsh -File tools\airbak\bucket_status.ps1` — 六桶看板 + watcher 行（lag>5min=看守冻结）
2. `pwsh -File tools\airbak\zombie_check.ps1` — Win 侧接收端：ZOMBIE = 同目录双 tar 或 stale>20min
3. 直测在飞半块：`Get-Item J:\...\chunks\b2\b2_0NN.bin | len/mtime`（板面 sum 有 ~1min 滞后）
4. 需看链日志才发 ssh：`python tools\air_ssh.py 'tail -4 .../airbak_chain3.log'`

## 判读表（今晚实证）
| 现象 | 真因 | 处置 |
|---|---|---|
| certutil「另一个程序正在使用此文件」FAIL | Win 侧僵尸 tar 握锁（Mac ssh=0 不代表 Win 接收器死） | `zombie_check.ps1 -Kill` 杀最老僵尸；不需要动链 |
| Mac ps 无 ssh + 链日志停 >16min（L1 线） | 重试间隙 or 真死挂 | 先 zombie_check，再短探针日志；确死才 chain_restart |
| keeper check COUNT=2，两 PID 一稳一漂 | 1 真链 + 1 子壳（常态） | **按 -1 校准解读，禁止据此杀链** |
| win=[] FAIL | 截断（弱相） | 自动重推，不干预（看板块数短暂回落=空窗） |
| win≠mac 且 mac 恒定 | 传输劣化非源坏 | 不干预，等 try4/5 或 SKIP 补推 |
| 完成块 mtime 显老 | bsdtar 回写源时间 | 完成判据=len==期望值；frozen 只对 len<96MB 半块有意义 |
| 0 字节占位 | 链在飞（ramp 5-7min 首字节） | 不干预；>8min 才看板告警，>16min 才探 |
| 看板 watchdog「尾行不可解析」 | 日志混 UTF-8/UTF-16 | 已修（W() 钉 UTF-8）；重建法见 iter118 |

## 分层响应阈值
- L0 等自动：ServerAlive 2min 判死 → wpush try 重推（5 试）
- L1 探针：在飞半块 stale >16-20min → 短 ssh 看日志尾
- L2 外科：stall>=30（看守自动）或确死 → `pwsh -File tools\airbak\chain_restart.ps1`
- 重启窗口：先确认无看守（精确匹配 `-File` 且无 `-Command`），防看守见 cnt=0 双拉

## 工具清单
bucket_status（看板）· eta_report（进度+ETA）· zombie_check（锁僵尸）· chain_restart（外科重启）·
preverify_local（sha+基线对拍）· acceptance_run（六桶齐后一键验收）· air_ssh（utf-8 加固）

## 附：桶合并落地瞬间处理（b2/b3/b4 各一次）
1. 判据：ucket_status 里该桶出现整文件（FILE-PRESENT）且 chunks 目录消失 = 链已合并（链会自消费 chunks）。
2. 立刻零 ssh 预验：pwsh -File tools\airbak\preverify_local.ps1 -Bucket bN（sha+tar+基线自动对拍，b2/b3/b4 有 π-A 预录基线）。
   - BASELINE-OK → 记 progress，等下一桶。
   - BASELINE-MISMATCH → 走 backup 的 FINAL_MISMATCH 路线：pwsh -File tools\airbak\salvage_merge.ps1 -Bucket bN -DryRun → 实跑。
   - LOCAL-FAIL(尺寸/tar) → 查链日志该桶是否有 GIVEUP 块；报 π-A 重推该桶。
3. 六桶全齐 → pwsh -File tools\airbak\acceptance_run.ps1 -Full（含 ssh 拉基线，先确认 π-A 停探测窗口）。
4. 全过后：progress 记 + current ①线标完成 + 通知 owner 艾尔可清 + vault 同步 + commit。

## 值守标准动作（iter216 起：一条命令代替手工拼 4 条）
pwsh -File tools\airbak\chain_health.ps1 → 输出结论行：
- → OK：一切正常，保持守候（只测不写） = 稳态，不写账（状态变迁驱动）
- → ZOMBIE-FOUND ... = 跑 zombie_check.ps1 -Kill
- → 半块 stale>16min ... = L1 短探针（python tools\air_ssh.py 'tail -4 .../airbak_chain3.log'）
- → 0字节占位 stale>16min ... = 同上
- 块落地 / 跨阈值 / 事故 → 才写 progress + commit

工具清单补充：**chain_health（体检+建议，首选）** · bucket_status · eta_report · zombie_check · chain_restart · preverify_local · acceptance_run · air_ssh

## 附：满尺寸 ≠ 好块（iter332 实锤，2026-12-26）
- 现象：J: 上 chunk 长度=100663296 但内容坏（bsdtar 满长写+流中断）；02:18 链日志曾有 try1 FAIL win=[] mac=[286a..]。
- 校验模板：Mac dd if=/Users/zhaozicheng/.air_backup_staging/<桶>.tar.gz bs=1048576 skip=<(块号-1)*96> count=96 | shasum -a 256
  对比 Win (Get-FileHash J:\AirBackup\b20261223\chunks\<桶>\<桶>_<NNN>.bin -Algorithm SHA256).Hash.ToLower()。
- 处置：等链 SKIP 重验（wpush 预检不符即 del+重推）；勿手工删块。
- 口径：bucket_status 块数=长度口径 ≠ 哈希通过；真绿以 verify_buckets.py / preverify_local.ps1 为准。

## 附：wpush attempt1 挂死（04:1x 实锤，2026-12-26）
- 现象：b2_088 在飞 0 字节 stale=17min，链日志停在 `b2_087 OK(try1)` 后无任何 try FAIL 行
  = wpush 卡在 attempt1 的 `tar cf - | ssh` 管道内部（该行无超时；ServerAlive 只防 2min 无应答，
  小包通/数据面零流动时连接不死 → 重试循环永不启动，**不会自愈**）。
- 处置（按序）：
  1. `python tools\air_ssh.py "ps aux | grep 192.168.1.2 | grep -v grep"` 找卡死 ssh；
  2. `kill <PID>`（Mac 侧杀客户端即可）→ tar 管道返回 → wpush 哈希对拍 FAIL → 自动 5 试新连接续跑；
     无需 chain_restart、不丢已验块（04:14 实证：看守陈旧 ssh 清扫等效kill后 04:14:04 b2_088 OK(try1)）。
  3. kill 后新 attempt 仍 0 字节 → 才是 Win 侧 J: 写挂起，走 chain_restart。
- 根治：v4 脚本 wpipe 零净增才杀（终版 e0b5824：后台管道 $!=ssh 客户端直 kill；300s 轮询远端块字节数，
  **连续 3 查相等=15min 零增长**才 kill；SZ=ERR 跳过不计数防 ssh 抖动误杀；墙钟不限死：
  96MiB/1200s≈82KB/s>弱相实测65KB/s，纯墙钟会 livelock 永差口气）；
  运行中链不可热改脚本（sh 逐行读），终版已部署 Mac staging=airbak_chain3_v4.sh（md5 1fffe3ed 两侧对拍一致），下次拉链时启用。
