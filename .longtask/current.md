# 当前长程任务：三机对齐收口 + 艾尔补备份 chain3（六桶落 J:）+ WoW 产线

> 快照 v22（2026-12-24 22:5x）。历史见 `.longtask/archive/`，账本 `.longtask/progress.md`。

## 最终目标
① 艾尔（MacBookAir10,1）JM 外补备份六桶完整落 J:\AirBackup\b20261223 并 sha256 验收 → 之后才可喊 owner 清艾尔；
② 三机（WIN / 艾尔 / MBP）互信 + Orca/四件套主模型统一走 tuan 公网（已绿，收尾）；
③ WoW 产线自动循环 + Route A 大模型玩魔兽（挂起等 owner 开游戏，私服 CDN 恢复后）。

## 当前状态（2026-12-24 22:5x）
- **⚠️ 重大事故与时间线（12-24）**：b1 曾 27/27 块 100% 传到 J:（17:47）但未及验收 →
  **WIN 机 17:54:34 重启**（sshd 17:53:40 意停，BootTime 实锤；看守 powershell 同死）→
  b2 只传 4/43 → b3/b4 零块秒败 → 21:10:18 `b4 CHUNKS_FAILED / CHAIN3_END` 链退出。
  22:45 我误判重启链过晚（应先手动合并 b1）→ 新实例 PRECLEAN 把 b1 27 块清掉（7.1GB≈6.5h 白传，损失已落地）。
- **chain3 现状（22:4x）**：单实例 pid 88153 重推 b1（b1_001 起步）；DONE=2（b0+b5）。
  J:\AirBackup\b20261223 根目录现有 b0_misc.tar.gz 410,041,742 ✓ + b5_downloads_rest.tar.gz 1,875,650,556 ✓。
  余量：b1 7.10G + b2 11.27G + b3 8.28G + b4 14.46G ≈ 41GB；速度双态 45KB/s ↔ 1.3MB/s。
- **看守**：watch_chain3.ps1 v2 已重发单活（pid 22668，22:48:59 起，32h 死线，cnt=0 自动重启、stall>=30 unstick）。
  教训补充：keeper start 是前台 nohup（无 &）→ 会话超时曾误以为失败；之后 start/restart 命令尾加 `&` 或容忍超时。
- **四件套全绿**（commit d9bcf7c）：claude 2.1.357 / qwen 0.31.0 / omp(pi) 0.73.1 / codex-cli 0.180.0，
  主模型统一 tuan 公网 http://tuan.covland.com/v1（实测真推理）。codex 平台包走 Windows 代下 + LAN 传。
- **chain3 备份**（J:\AirBackup\b20261223）：单实例 pid 53590（08:46:49 起）；DONE=2 —— b0.done + **b5.done**
  （b5_downloads_rest.tar.gz 1,875,650,556 ✓，11:08:37 VERIFIED_OK；七块 b5_001..007 全 OK）。
  b1 已完 16/27 块（b1_015 OK 14:00:18；b1_016 在推 14:04:53 已 52MB），接着 b2→b3→b4；余 ~29.5GB。
  速度实录：双态波动 45KB/s ↔ 1.3MB/s（快态 ~3.3 分/块），b5 全程 10:22-11:08。
  桶序 b0→b5→b1→b2→b3→b4，256+ 块/桶，逐块 sha256+合并终验；J: 余 2.87TB。
- **限速归因（09:3x 实测，详见 progress）**：艾尔→WIN sshd 落盘路径 ~100-140KB/s 全局上限（tar 写 D:、tar 写 J:、scp 同速；
  并行 2 路总速不变）→ 无优化空间，只能单实例轮询。余 ~41GB ≈ 4 天量级。
- **看守**：watcher 是独立 powershell 进程 18612（单实例；job_list 空=已脱会话存活）。
- **看守**：08:23/08:41 因"三个 powershell 看守叠跑(07:40/07:53/08:27) + $( ) 子壳同 cmdline 误判 cnt=2"
  误杀 chain3 两次（b5 白重推）。已 taskkill 三看守；修 tools\airbak\watch_chain3.ps1（SSH-COUNT 加滤；
  触发只留 cnt=0 或 stall>=30）。教训：job_kill 只是请求，powershell 实进程可能还活 → 发前先按
  CIM 查 watch_chain3 的 powershell 清干净（保持单看守）。
- 现象：新 ssh 流建立后约 5-7 分钟才出数据（0→突然 60MB），此后 ~150KB/s 或突发；
  停滞 >5 分钟可 kill 该块 ssh → wpush 单块 try1 FAIL 后自动 try2 重推（最多 3 试）。
- **Orca 主模型 tuan 公网**（12-24 05:2x-06:0x）：独立隧道 tuan-public 只挂 tuan.covland.com→8090，
  公网 /v1/models 10/10=200 + 真 chat 200。
- WoW 线：71542 视觉销账挂起；AH 实弹等 owner 开游戏；战斗差分待重挂 fa_watch。

## 当前阻塞点
1. 备份链：等六桶全部传完 + `verify_buckets.py` 验收通过 → 才能喊 owner 清艾尔。
2. 艾尔侧剩余 owner 现场项：agent 账号 login（claude/codex 各自 login 流，凭据 owner 手持）。
3. WoW：私服 TactKey CDN 服务端未恢复 → 进游戏不可；等 owner 窗口。

## 下一条具体行动
1. 轮询 chain3（python tools\air_ssh.py 'tail airbak_chain3.log'，输出过 tr 消毒）直到六桶 DONE=6。
   若某桶 FINAL_MISMATCH：手动 WIN 侧 `copy /b chunks\B\B_001.bin+...+B_NNN.bin B\F.tar.gz` + certutil 对 bN.sha，
   过了在艾尔 touch bN.done（勿在线改运行中的 sh 脚本）。
2. 六桶齐（DONE=6 + J 六文件字节数=期望）→ 跑 tools\airbak\verify_buckets.py + 老六项 sha256 复扫 → 报 owner 可清艾尔。
3. 收工例行：pwsh -File tools\verify-longtask.ps1 exit 0（先 commit 使 git 净）+ pytest。

## 验收方法
- 例行：verify-longtask.ps1 exit 0 / pytest tests -q 全绿 / git 净
- 备份：J 六文件字节数=期望（b0 410041742 / b5 1875650556 / b1 7100969647 / b2 11274760305 /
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
