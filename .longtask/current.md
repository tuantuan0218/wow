# 当前长程任务：71309 产线自动循环（CD 真值 → rotator 翻页 → 零空按）

> 快照式 current.md（v2，2026-12-07 18:1x 重构，复用 p=np v2 模板）。单活节=本文件全部；
> 715 行 v1 历史全文已归档 `.longtask/archive/current-20261207-1815-v1.md`——旧节指令（含已作废的
> 331 充值、A/B/C 菜单、cd_mem_dbl 旧产线）**勿照走**，仅考古用。

## 最终目标
WoW 71309 客户端上自动循环产线稳定运转：CD 真值（混合双层）→ rotator 状态驱动翻页 →
用户零空按；补 buff 并行；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-08 00:0x：CD 判断两案已修+实锤，等下一场战斗复验）
- **第一案（成对跳满 CD）已修+验收**：PixelBridge castts-29 GCD 拦截门（commit 492dd27）
  ——OOC 重播种只判 du>0/st>0，API 对无个人 CD 技能返 GCD → 把「现在」当施法时刻
  → left 算成满 CD（23:11:51 灭/星辰同跳 018/030 实锤）。修后 23:55 战斗结束瞬间
  灭/星辰/拥抱全部平滑倒数、无成对跳变（病灶绝迹）。
- **第二案（心爆连按）已修+验收**：PBRotate v15-cdreceipt（492dd27）——MB.cd=0 且
  MB.ids 缺本服施法 id 10793 → SUCCEEDED 回执永不命中 → 每 GCD 点名 8092。
  修后按 8 间隔 2s→7s（≥5.5s CD），cdUntil 生效。
- dot_autopress 日志治理三连（0f73e2e）：reason 去抖（防 0.12s 刷屏）/退避整秒独立去抖/
  战斗结束假阳性排除（不再每场白退避 20s）。
- 两插件已部署+用户 /reload 生效（实测 PBVER=castts-29、PBRBuild=v15-cdreceipt）。

## 旧状态存档（22:4x 产线拉起节）
- **游戏在世界上**：Wow pid=14184（用户 19:50 自启，22:32 经 _drive_login 盲驱进世界，
  未重启游戏避免战网票据风险；General.log charselect → 截图实证进场）。
- **产线全起**（deploy_prod 修自杀 bug 后一次拉起）：buffprobe=27600 bp_tape=24508
  cd_channel=27112 auto_rotator=21920 keeper=27504 reader=18724 dot_autopress=13980。
- **体检工具**：`tools/prod_status.py` 全绿（进程+err+状态产物新鲜；exit 0）。
- keeper 已实弹补上 4 buff（心火/神圣/韧/暗影防护，22:33）；dot_autopress 在岗等战斗
  （脱战静默正确）；PBCT v2 真值锚 `slot=7;dur=1304` 已在 cd_channel.log 出现。
- deploy_prod.py 自杀 bug 已修（Stop 排除自身 PID + verify 排除自身 + --logs）；
  12-07 遗留 pytest 红项已对齐（rotator 弃判语义，128 全绿）+ preflight 绿。

## 已确认完成（勿重做）
- CD 真值根因定案+四修法（瘟疫/拥抱改玩家全局 cdUntil；星辰 name/sid 最新时间戳；PBCT v2
  同串原子导出；cd_channel 真值锚合并+rotator 删 TTL veto）→ 详录 `.longtask/cd_truth_fix_20261207.md`
- GetCooldownTimes 口径定案 **(start,duration)**，剩余 Lua 侧算 `st+du-GetTime()*1000`
- 判定架构终审：混合双层（当前页=ActionButton7 帧真值权威；其他页=施放时间戳外推）
- 六键时长终值：灭18 瘫痪24 拥抱30 心爆5.5 星辰30 鞭子0（PB_CD_DUR 一行可改）
- 停机补账收尾（commit f7313a2）：stop 旗标清理、.gitignore 补 `*.err`/`tools/*.stop`、
  vault 交接同步、工作流 v2 对齐（本文件快照化 + 项目 AGENTS.md + verify 脚本）

## 当前阻塞点
无技术阻塞。唯一等待：**用户进战斗**放六键 → 对照验收 4 条。

## 下一条具体行动
1. 用户进战斗放六键，盯 `tools/_prod_logs/cd_channel.log` + `prod_status.py`
2. 对照下方验收 4 条：全过 → 收官记录 + git commit；
   任一失败 → 按 `.longtask/cd_truth_fix_20261207.md` 排查并记录
3. （验收后再做）rotator 主循环选择器拍纯函数 pick_target + 补单测
   （step/pick_event/seed_prev 已退役备查；今日仅对齐了弃判语义）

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
1. ~~deploy_prod 自杀 bug~~ ✅已修（2026-12-07 22:3x）：Stop/verify 均排除自身 PID，新增 --logs 尾检。
2. bp_tape 重启会抄一条旧 buffprobe_state.json 假帧（fresh 门待加：wall_ts>60s 不写）。
   今日 22:32 重启时实测“写入失败 WinError 32”一次后自愈，未丢数据，仍待修。
3. cd_watch.py 仍读旧 cd_mem 字段（dur/start/addr），跑前先适配 cd_channel 形状。
4. rotator 1s 粒度：PB*CD 是整秒，翻页最多滞后 ~1s，属预期勿当 bug。
5. （新）rotator 主循环选择器无单测（step/pick_event 已退役备查），验收后补 pick_target。
