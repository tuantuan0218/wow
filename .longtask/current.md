# 当前长程任务：三机对齐收口 + 艾尔补备份 chain3（六桶落 J:）+ WoW 产线

> 快照 v21（2026-12-24 14:07）。历史见 `.longtask/archive/`，账本 `.longtask/progress.md`。

## 最终目标
① 艾尔（MacBookAir10,1）JM 外补备份六桶完整落 J:\AirBackup\b20261223 并 sha256 验收 → 之后才可喊 owner 清艾尔；
② 三机（WIN / 艾尔 / MBP）互信 + Orca/四件套主模型统一走 tuan 公网（已绿，收尾）；
③ WoW 产线自动循环 + Route A 大模型玩魔兽（挂起等 owner 开游戏，私服 CDN 恢复后）。

## 当前状态（2026-12-24 14:0x）
- **sssh-mesh 三机 6 向互信全通**（commit 8a5558b）：WIN/Air/MBP Mac 互信公钥互灌，WIN sshd 在位；
  直连艾尔走 `python tools\air_ssh.py '<cmd>'`（LAN 192.168.1.12:22，paramiko+KEY 登录，实测通）。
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
1. 盯 chain3：`python tools\air_ssh.py 'sh ~/.air_backup_staging/chain3_keeper.sh check'`；
   输出编码坏时把远端输出过 `tr -cd "a-zA-Z0-9:/. _-|\n"`。b5 完了 b1/b2/b3/b4 自动接着跑；
   先确认单实例（COUNT=1），再看要不要发修好的 watch_chain3.ps1。
2. 六桶齐 → 跑 verify_buckets.py + 老六项 sha256 复扫 → 报告 owner 可清艾尔。
3. 收工例行：`pwsh -File tools\verify-longtask.ps1` exit 0（先 commit 使 git 净）+ pytest。
4. 艾尔例行：上线自动发现；任务卡 zk_task.txt / gist 信箱。
5. WoW 等 owner：开游戏 → AHPuppet 自动加载 → owner 按 ALT-1 → 拍卖行开窗 → 全自动交易。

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
