# 当前长程任务：三机对齐收口 + 艾尔补备份 chain3（六桶落 J:）+ WoW 产线

> 快照 v24（2026-12-25 00:4x）。历史见 `.longtask/archive/`，账本 `.longtask/progress.md`。

## 最终目标
① 艾尔（MacBookAir10,1）JM 外补备份六桶完整落 J:\AirBackup\b20261223 并 sha256 验收 → 之后才可喊 owner 清艾尔；
② 三机（WIN / 艾尔 / MBP）互信 + Orca/四件套主模型统一走 tuan 公网（已绿，收尾）；
③ WoW 产线自动循环 + Route A 大模型玩魔兽（挂起等 owner 开游戏，私服 CDN 恢复后）。

## 当前状态（2026-12-25 00:1x）
- **根因告破（00:0x）**：17:47 起“错哈希”不是数据损坏——夜间 Wi-Fi 劣化（4%丢包/948ms）→ 传输 ~20MB 后
  30s 级断流 → ssh 客户端判死 → **Windows bsdtar 按 tar 头预分配全尺寸零壳**伪装完整文件 → certutil 哈希错。
  已用四重实验排除：J: 本地写读✓、艾尔读盘+SMART✓、1MB 小件✓、ping 佐证✗网络。
- **对策已落地（v3，commit 4b3e269）**：CH 256→96MB、ServerAlive 15s×8=2min、wpush 预检远端哈希
  →SKIP(verified) 断点续传、PRECLEAN 不清 chunks、5试/块；watcher 死线 120h。
- **chain3 v3 现状**：单实例 pid 91606（00:0x 起），b1 96MB 块推进中；DONE=2（b0+b5）；余 ~41GB（b1 71块/b2 113/b3 83/b4 144）。
- **看守 v3.1**：pid 28160（00:36 起，cnt=1 绿）；SSH 探测 20s 硬超时（Start-Process+WaitForExit+Kill）+ssh -n+keepalive
  （旧版建连后挂起会永久冻循环，当晚两次实锤）；temp 落 D 盘（铁律不写 C）；restart 命令已修 `&;`→`&`。
  实锤：b1_001 OK(try1) 00:29:52，96MB≈84KB/s，中途停摆被 2min 容忍扛过（旧 30s 早死了）——v3 有效。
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
- WoW 线：71542 视觉销账挂起；AH 实弹等 owner 开游戏；战斗差分待重挂 fa_watch。

## 当前阻塞点
1. 备份链：等六桶全部传完 + `verify_buckets.py` 验收通过 → 才能喊 owner 清艾尔。
2. 艾尔侧剩余 owner 现场项：agent 账号 login（claude/codex 各自 login 流，凭据 owner 手持）。
3. WoW：私服 TactKey CDN 服务端未恢复 → 进游戏不可；等 owner 窗口。

## 下一条具体行动
1. 每会话恢复先看 `.longtask\chain3_watch.log` 尾部：见 WATCHER_END/未齐或无新增行 → CIM 查 watch_chain3 的
   powershell，无则重发（v3 死线 120h：`Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','D:\tdsh\wow\tools\airbak\watch_chain3.ps1'`）。
2. 轮询 chain3（python tools\air_ssh.py 'tail airbak_chain3.log'，输出过 tr 消毒）直到六桶 DONE=6。
   若某桶 FINAL_MISMATCH：手动 WIN 侧 `copy /b chunks\B\B_001.bin+...+B_NNN.bin B\F.tar.gz` + certutil 对 bN.sha，
   过了在艾尔 touch bN.done（勿在线改运行中的 sh 脚本）。
3. 六桶齐（DONE=6 + J 六文件字节数=期望）→ 跑 tools\airbak\verify_buckets.py + 老六项 sha256 复扫 → 报 owner 可清艾尔。
4. 收工例行：pwsh -File tools\verify-longtask.ps1 exit 0（先 commit 使 git 净）+ pytest。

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
