# 当前长程任务：71309 产线自动循环（CD 真值 → rotator 翻页 → 零空按）

> 快照式 current.md（v2，2026-12-07 18:1x 重构，复用 p=np v2 模板）。单活节=本文件全部；
> 715 行 v1 历史全文已归档 `.longtask/archive/current-20261207-1815-v1.md`——旧节指令（含已作废的
> 331 充值、A/B/C 菜单、cd_mem_dbl 旧产线）**勿照走**，仅考古用。

## 最终目标
WoW 71309 客户端上自动循环产线稳定运转：CD 真值（混合双层）→ rotator 状态驱动翻页 →
用户零空按；补 buff 并行；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-07 08:0x：全停机，用户令「存档+关游戏」）
- **代码终态已部署**：PBRotate v14-cdledger + PixelBridge castts-28（commit 6dabfcf）已进游戏目录
  `Interface\AddOns\`，**下次开游戏自然生效，无需 /reload**。
- **产线进程全停**：rotator 29036 / cd_channel 21788 / keeper 28896 / probe 14644 / tape 32036 /
  _uncensor_pin 12356 / gamemode_guard 14188 / Wow 17572 已杀，复查 wow 项目进程 0 残留。
- pi 基础设施（litellm/uvicorn/canary_writer）非本项目产物，保留未动。
- 331 已解除（用户已充值），71309 全栈可用。

## 已确认完成（勿重做）
- CD 真值根因定案+四修法（瘟疫/拥抱改玩家全局 cdUntil；星辰 name/sid 最新时间戳；PBCT v2
  同串原子导出；cd_channel 真值锚合并+rotator 删 TTL veto）→ 详录 `.longtask/cd_truth_fix_20261207.md`
- GetCooldownTimes 口径定案 **(start,duration)**，剩余 Lua 侧算 `st+du-GetTime()*1000`
- 判定架构终审：混合双层（当前页=ActionButton7 帧真值权威；其他页=施放时间戳外推）
- 六键时长终值：灭18 瘫痪24 拥抱30 心爆5.5 星辰30 鞭子0（PB_CD_DUR 一行可改）
- 停机补账收尾（commit f7313a2）：stop 旗标清理、.gitignore 补 `*.err`/`tools/*.stop`、
  vault 交接同步、工作流 v2 对齐（本文件快照化 + 项目 AGENTS.md + verify 脚本）

## 当前阻塞点
无技术阻塞。唯一等待：**用户开游戏**进行战斗验收（验收 4 条见下）。

## 下一条具体行动
1. 开 Wow：`I:\Python314\python.exe D:\tdsh\wow\tools\relaunch_game.py`（等 36s 自动登录）
2. 拉产线：`I:\Python314\python.exe -X utf8 -u D:\tdsh\wow\tools\deploy_prod.py cd_channel auto_rotator`
   （probe/tape/keeper 未起则一并；★deploy_prod 有 PowerShell 自匹配自杀 bug，见硬约束）
3. 用户进战斗放六键 → 对照验收 4 条
4. 全过 → 收官记录 + git commit；任一失败 → 按 `.longtask/cd_truth_fix_20261207.md` 排查并记录

## 验收方法（战斗中看 `tools/_prod_logs/cd_channel.log`）
1. `raw.PBCT` 出现 `slot=N;st≈4.6e7;dur=NNNN;rem=NNNN` 且 rem 递减 → 真值锚活了
2. 瘟疫/拥抱目标死亡/切换时不再假就绪（left 平滑倒数）
3. 无 R 空按、无 A↔B 振荡翻页
4. 星辰 cast 后 PBSTARCD 正常 030→029 递减
- 例行：`pytest tests` 全绿（改动后必跑）；`pwsh -File tools\verify-longtask.ps1` exit 0

## 恢复顺序（新会话照做，勿依赖聊天记忆）
1. `D:\tdsh\wow\AGENTS.md` → 本文件
2. `Get-Content D:\tdsh\wow\.longtask\progress.md -Tail 120`
3. `.longtask\cd_truth_fix_20261207.md`（本轮专项）
4. `pwsh -File D:\tdsh\wow\tools\verify-longtask.ps1`（期望 exit 0）
5. 执行「下一条具体行动」
- v1 全文：`.longtask\archive\current-20261207-1815-v1.md`（考古；旧「下一步」一概作废）
- 第二大脑交接：`02-Projects/wow-CD真值根因修复-20261207.md`（vault 为独立 git 仓库，改后需单独 commit）

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做 Windows 计划任务/启动项/服务/WMI；删除/覆盖前先备份。
- 改插件两步走：改 repo(game_addons) → Copy 部署 `Interface\AddOns\`（原版备份 `tools/_bak/`）
  → 升 PBVER → /reload 或下次启动验证 PBVER 变化。只改 repo 不部署 = 白改（12-07 教训）。
- 重启带日志的产线进程前：先 Copy 日志 → `.longtask\backups\`（deploy_prod 已内建）。
- ★deploy_prod.py 自杀 bug 未修：PowerShell `-match 'cd_channel'` 匹配到自身 → exit 127。
  现用 taskkill//PID + Start-Process；修好前别信它的 Stop。
- 键盘注入前必须判前台==Wow（send_cmd 事故：用户在欧易看盘时被灌入乱串，需用户自查）。
- 不信交接文字：用 verify 脚本/实测复核；Git Bash 调 send_cmd 需 `MSYS_NO_PATHCONV=1`。
- 每步 git commit；验收失败也记录原因与下一步，不隐藏。
- 判据口径：灭只看 CD 无血量门；enm 不能当门（用 frd）；CDVSTATE 已除名（静态串非活信道）。

## 未爆弹（下场开机前过目）
1. deploy_prod 自杀 bug（上）待修：PID 精确匹配或排除自身。
2. bp_tape 重启会抄一条旧 buffprobe_state.json 假帧（fresh 门待加：wall_ts>60s 不写）。
3. cd_watch.py 仍读旧 cd_mem 字段（dur/start/addr），跑前先适配 cd_channel 形状。
4. rotator 1s 粒度：PB*CD 是整秒，翻页最多滞后 ~1s，属预期勿当 bug。
