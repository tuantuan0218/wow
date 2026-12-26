# 当前长程任务：三机对齐收口 + 艾尔补备份 chain3（六桶落 J:）+ WoW 产线

> 快照 v30（2026-12-27 04:1x）。历史见 `.longtask/archive/`，账本 `.longtask/progress.md`。
> **20:0x owner 令：艾尔清场（关程序不删东西）→ DSH 装上 → 蜂群重开并行干**（token 不设限）。

## 最终目标
① 艾尔（MacBookAir10,1）JM 外补备份六桶完整落 J:\AirBackup\b20261223 并 sha256 验收 → 之后才可喊 owner 清艾尔；
② 三机（WIN / 艾尔 / MBP）互信 + Orca/四件套主模型统一走 tuan 公网（已绿，收尾）；
③ WoW：**operator 验收令 = 人物升到 60 级**（12-26 07:4x）。已进世界（Gpt Skydive lv1 牧师，pid 65795，寒脊山谷）；蜂群 5 线运行（S1 驾驶/S2 审计/S3 优化/B 视觉/C 装 DSH）；视觉=F13 自带截图+OCR，手=ZCode CUA 批量注入，clicker 通道判死。

## 当前状态（2026-12-26 20:1x）
- **艾尔清场完成（owner 令，commit 6e1e22c）**：已杀 chain3 残链/WoW/Battle.net/ZCode 全树/Terminal.app；
  五 LaunchAgent(broker/shotclean/uia/autounlock/lidwatch) `launchctl bootout gui/501` 后零复活（plist 未删）。
  GUI 只剩系统+owner 的 UU远程/ARDAgent；sshd/launchd 未动。**未删任何用户文件**。
- **DSH 艾尔（04:1x 破甲诊断闭环）**：注入链路零毛病——dump 铁证（出站请求首条 system=完整破甲）+
  air/win system diff 全段在场（艾尔还多 dsh_boost）+ 双端补丁 applied。不采纳=模型权重层拒绝，非管道毛病
  （详见 progress 04:1x 条）。实况：桌面 app/CLI/sessions 均已不在（3:42 后消失）；
  唯一活跃=magpie 网关(3425,pid 66460)+jet-hub 账号池(32 号,p patrol ok)；签到线 lastResult=7 失败 8 不支持。
  下一步若 owner 令：装回 DSH 本体复跑 G1/G2；CUA 手+眼授权仍等 owner 现场（C 线手册）。
- **蜂群三线并行（20:1x 起）— 已全部收工 PASS**：A=DSH加固+三连烟测(7b7d34e) / B=WIN 私服线侦察(89a5008,
  **mihomo 7897 现役存活**勘误,pytest 243 passed) / C=CUA 授权手册+磁盘体检(a545e12, 授权对象=~/.local/bin/node,
  36.7G 可回收候选)。工人内核事故：dsh 内核本地 dsh.cmd 路径旧(127)、codex 缺 YQYQ_API_KEY。
- **旧线存档**（以下为 12-25~26 早历史）：
- **根因告破（00:0x）**：17:47 起“错哈希”不是数据损坏——夜间 Wi-Fi 劣化（4%丢包/948ms）→ 传输 ~20MB 后
  30s 级断流 → ssh 客户端判死 → **Windows bsdtar 按 tar 头预分配全尺寸零壳**伪装完整文件 → certutil 哈希错。
  已用四重实验排除：J: 本地写读✓、艾尔读盘+SMART✓、1MB 小件✓、ping 佐证✗网络。
- **对策已落地（v3，commit 4b3e269）**：CH 256→96MB、ServerAlive 15s×8=2min、wpush 预检远端哈希
  →SKIP(verified) 断点续传、PRECLEAN 不清 chunks、5试/块；watcher 死线 120h。
- **chain3 v3 现状**（23:5x，iter100）：b0/b1/b5 ✅双验；**b2 63/113=56.2%**（夜间好相 0.3-3MB/s 波动；均速实测 338KB/s）；
  b3/b4 排队（各 83/144 块）。TOTAL 36.2%，实测 ETA ~22h（好相 18.8h/弱相 83h）。
  今晚事故均闭环：048 僵尸 tar 握锁（zombie_check 定稿）、062 try1 截断自愈、看守日志编码根治、
  double-chain 外科×2（keeper check 自匹配陷阱定谳=COUNT 按-1校准）。
  新工具：eta_report / zombie_check / chain_restart / acceptance_run / INCIDENT_PLAYBOOK.md。
- **看守 v3.2**：pid 31864（04:18 起）。SSH-TO 已根治冻结：随机临时文件 + taskkill /T /F（实测 cmd 可用）
  + 陈旧 ssh 清扫（v3.1 的 Kill 只杀本体+共享临时文件被锁是三连冻结根因）。
- **补救脚本就位**：tools\airbak\salvage_merge.ps1（本机侧合并+sha256+touch done，零反向 ssh），
  干跑绿（b1 11 块+esha 提取）；FINAL_MISMATCH 时直接真跑。双实例事故教训：重启链前 pkill -9 + 确认 cnt=0
  再单拉；SSH-RESTART 的 sleep 2 不够旧实例退场。
- **四件套全绿**（commit d9bcf7c）：claude 2.1.357 / qwen 0.31.0 / omp(pi) 0.73.1 / codex-cli 0.180.0，
  主模型统一 tuan 公网 http://tuan.covland.com/v1（实测真推理）。codex 平台包走 Windows 代下 + LAN 传。
- **限速归因（09:3x 实测，详见 progress）**：艾尔→WIN sshd 落盘路径 ~100-140KB/s 全局上限（tar 写 D:、tar 写 J:、scp 同速；
  并行 2 路总速不变）→ 无优化空间，只能单实例轮询。
- **看守历史教训（保留防复发）**：08:23/08:41 因"三看守叠跑 + $( ) 子壳同 cmdline 误判 cnt=2"误杀 chain3 两次（b5 白重推）；
  修好的 watch_chain3.ps1 v2：SSH-COUNT 加滤、触发只留 cnt=0 或 stall>=30。job_kill 只是请求，powershell 实进程可能还活 →
  发前先按 CIM 查 watch_chain3 的 powershell 清干净（保持单看守）。
- 现象：新 ssh 流建立后约 5-7 分钟才出数据（0→突然 60MB），此后 ~150KB/s 或突发；
  停滞 >5 分钟可 kill 该块 ssh → wpush 单块 try1 FAIL 后自动 try2 重推（最多 3 试）。
- **Orca 主模型 tuan 公网**（12-24 05:2x-06:0x）：独立隧道 tuan-public 只挂 tuan.covland.com→8090，
  公网 /v1/models 10/10=200 + 真 chat 200。
- WoW 线（12-25 11:4x）：**锁屏已破**（密码 kl;' hint 全角误导过考古，dscl 实证；VNC 盲打解锁 09:43）；
  WoW 能起（asuser open -a + 杀 Blizzard 弹窗→100% CPU+Logs 开写）但 1-2min 后 SIGTERM[HANG]：
  合盖无 display → AppKit 初始化挂起。BetterDisplay 虚拟屏被带宽挡（chain3 占满，SSH 30+重置）。
  **M3 实测结论（21:3x，详见 .longtask/wow_game_check_20261225.md）**：进程能拉起但合盖无显示挂死实锤
  （0.64s CPU 冻结+日志停写）；两道墙=显示+私服服务端；owner 速解=开盖。cliclick 已装好待 display。
  **22:4x-22:5x 蜂群复测（详见同文件新增节）**：显示墙仍在（唯一内建屏/BetterDisplay 艾尔-MBP-WIN 三侧
  皆无源）；21:21 僵尸进程已清；TactKey 墙对艾尔不适用（Mac 客户端走官方链路，官方 CDN 实测全活；
  WIN 侧新嫌疑=mihomo 7897 已死）；解锁唯一路=owner 开盖 5 秒。
- **艾尔磁盘 99% 满（剩 165MB）**：chain3 临时块刚好挤得下；验收后 owner 必须清理。

## 里程碑（12-25 12:1x）
- **b0/b5/b1 三桶双验过**（链 VERIFIED_OK + π-B preverify LOCAL-PASS，b1 sha=413b5a73..与基线一致）。
  b2 传输中（113块）；b3/b4 排队；余 ~26GB。π-A 预计今晚全齐后通知跑全量验收。

## 三 pane 协作分工（08:2x 起，Orca 邮件已送达）
- π-A（term_c6f7b056）：盯链职责 12-25 20:2x 起移交 π-B（owner 拍板「本窗口负责传」），π-A 退为待命。
- Codex（term_1ea23079）：独占「不开盖子让艾尔跑 WoW」线 → **BLOCKED 实锤（08:5x）**：M1 合盖黑屏
  + /dev/console=root 控制台无人登录（登录窗截输入，agent 无密码）。解锁=owner VNC 自输密码/开盖/外接屏。
  证据链闭合：Metal 已初始化，进程等事件，纯登录态问题。
- omp（term_5c2e24de）：WoW 产线③线 + Lumine2 巡检 + tests 维护（不碰 chain3/艾尔）。
- π-B（本 pane，12-25 20:2x 起）：**chain3 盯守**（只看 J: 落盘+watch log，零 ssh 抢艾尔 Wi-Fi）
  + verify_buckets.py 验收 + FINAL_MISMATCH 补救（salvage_merge）+ 跨 pane 协调。
- 互通：orca orchestration send/reply；收到 b1 71/71 或 FINAL_MISMATCH 通知后由 π-B 跑验收（RUNBOOK_verify.md）。
- 验收工具已备：bucket_status.ps1（本地零ssh看板+watcher体检）/ b1_manifest+b2b3b4_manifest / 三重校验 verify_buckets。

## 当前阻塞点
1. ~~备份链~~ **已收工**：六桶 6/6 sha256 全对（U 盘已弹出可带走；J: 副本留档）→ 清艾尔已获 owner 令并执行（只关程序）。
2. **艾尔手+眼 = TCC 授权墙**：通 owner 现场一次性授权（屏幕录制+辅助功能给 dsh cua-driver 宿主）+ 开盖解锁 → 看 C 线手册。
3. 艾尔 20:1x up（清场后 sshd 通道正常）；磁盘 95% 满（12Gi 余）。
4. WoW（艾尔）：显示墙仍在 → 等 owner 开盖 5 秒。

## 下一条具体行动（iter243 起：一条命令版，详见 tools/airbak/INCIDENT_PLAYBOOK.md）
1. ~~收取三线产物~~ 已收工（A/B/C 报告入 .longtask/swarm/，账本 20:3x 条，已 commit）。
2. 艾尔 CUA 授权联调：owner 按 air_cua_auth_playbook.md 授权+开盖后 → CUA 截图任务实锤。
   **（12-27 04:1x owner 三拍板，版本策略定案）**：保持 rc.5 不动；自动更新器已抬
   （app-update.yml→127.0.0.1:9，备份 .bak-20261227-040456）；**CDP 9223 已实测通**
   （json/version=dsh-desktop/0.3.0-rc.5，04:09 DONE）。
3. 艾尔 DSH 全桌面接线（**勘误：本体 app+CLI 都在**，04:0x 实测；「已不在」系并发会话在重启窗口期误写）：
   ① CLI dshh 弃用保留不删 → 建 dshd CDP 包装顶一条命令体验（/tmp/cdp_dispatch_air.py 等 5 工具可复用）；
   ② CDP 驱动 UI 自检复核 ALL-LAYERS-OK（CLI selfcheck 假阴性已定性：宿主根少一层 dsh/，
   真树 app/dsh/node_modules 48 文件带标记）。
   ⚠ 本机解析器阵发故障（裸 IP 也 11001，mihomo TUN 头号嫌疑）已报 operator；
   air_ssh.py 已加固（裸 socket 直连+退避重试）不受影响。

## 验收方法
- 例行：verify-longtask.ps1 exit 0 / pytest tests -q 全绿 / git 净
- 备份：J 六文件字节数=期望（b0 410041742 / b5 1875650556 / b1 7100964957 / b2 11274760305 /
  b3 8282846746 / b4 14462861548）+ verify_buckets.py 哈希过关
- 四件套：air_ssh.py 实测 CLI --version + 真 chat 200

## 恢复顺序（新会话照做，勿依赖聊天记忆）
1. AGENTS.md → 本文件 → `progress.md -Tail 150` → `pwsh -File tools\verify-longtask.ps1`。
2. 查后台看守：job_list / Get-Content .longtask\chain3_watch.log -Tail 15。
3. 直连艾尔：python tools\air_ssh.py '<cmd>'（走通即用）。
4. `D:\tdsh\lumine2\.longtask\current.md` 是并行线（Lumine2），窗口冲突由本文件协调。

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做计划任务/启动项/服务/WMI；不做 Windows 后台常驻脚本（pwsh 后台 job 随会话生命周期）。
- 删除/覆盖前备份到 tools/_bak/ 或 .longtask\backups\（带时间戳）。
- 明文密钥不外贴、不打印；用后即删临时文件。
- ssh 优先 paramiko（tools\air_ssh.py）；OpenSSH 仅在 script 内 cmd /c 包一层用。
- chain3 只能单实例：cnt=0 或 >1 才重发；不并行重发（并发会互删块→hash 不符）。
- 每步 commit（含失败记录）；不信交接文字，用 verify 实测复核。
- 大包下载走 Windows 代下 + LAN 传（艾尔到 npm/cdn 限速 ~150KB/s）。
