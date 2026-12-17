# 当前长程任务：71309 产线自动循环（CD 真值 → 施法决策 → 零空按）

> 快照式 current.md（v2.1，2026-12-08 03:1x 重写）。单活节=本文件全部；
> 历史见 `.longtask/archive/` 与 progress.md——旧节指令一概作废勿照走。

## 最终目标
WoW 71309 客户端自动循环产线稳定：CD 真值 → PBRotate 决策 → dot_autopress
施法 → keeper 补 buff，用户零空按；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-08 03:1x：三案修复已部署，等 /reload + 下场战斗复验）
- **结构缺陷实锤（本轮最大发现）**：键 5-0 = MULTIACTIONBAR6BUTTON1-6
  **技能按钮**（痛/瘟疫/拥抱/震爆/星辰/鞭子），不是翻页宏——PBCT 今晚只有
  slot=7/19，页 3/4/5 从未出现 → auto_rotator 的「翻页」实为**重复施法/乱放
  星辰**（按 0x39 与 STAR 0→30 同秒两次实锤）。rotator 已改只读观测模式
  （commit 2ef35ca），施法唯一归 dot_autopress；R 由用户按（=灭，页1）。
- **键 9=星辰碎片实锤**：rotator 02:33:10 按 0x39 同秒 STAR=30；02:33:11
  键 0 按下无跳变 → 键 0≠星辰（用户定案=鞭子）。旧「填充按 9」=把星辰当
  鞭子乱放 → dot_autopress 规则C v2：星辰就绪(PBSTARCD≤2s)优先按 9，
  填充改按 0。
- **MB 落空零反馈**：02:0x 三场按 8 连按 4-9 次零施法（同窗痛/拥抱瞬发成功
  → 按键链路通；拒绝原因未知，疑蓝/距离/GCD 吞键/服务端真 CD>5.5s）。
  修：PBRotate v16-mbreceipt `_G.PBRMBCAST` 计数 + MB cdEps=0.4s 边界余量；
  dot_autopress 按 8 核对回执增量，连续 3 次无回执 → 降频 10s。
- **插桩（castts-31）**：UI_ERROR_MESSAGE→_G.PBUIERR、MB FAILED→_G.PBMBFAIL
  （hist 已证 FAILED b 参数=明文 spellID）、OOC GetSpellCooldown(10945)
  duration→_G.PBMBDUR（定案 5.5 vs 6.0）；cd_channel 消费四诊断通道。
- **keeper 两修**：①友善目标门 frd=1 跳过（02:02:08-17 韧 5 连败根因=单体
  buff 落到友方身上）；②60s 熔断 probe 健康时回退 ≤8s + 恢复即清
  fail_streak（02:02:19 误诊实锤：probe 两次自证复活，用户裸奔 2.5min）。
- **行为变化**：心爆回执确认/降频；星辰=规则C 优先位；rotator 不再发键；
  keeper 友善目标时等目标清空。
- 部署：两插件已进游戏目录（备份 tools/_bak/bak-20261208-030x/），四 Python
  进程已换新（deploy_prod，日志已备份）。**游戏内 Lua 还是旧版，等 /reload**。

## 当前阻塞点
等用户手动 /reload（合成 reload 已两次证伪勿再试）→ 确认 PBVER=castts-31、
PBRBuild=v16-mbreceipt → 下一场战斗对照验收。

## 下一条具体行动
1. 用户 /reload 后：cd_channel.log 应见 MBFAIL/UIERR/MBCAST 非全 None
2. 下一场战斗对照验收 4 条（下方）；若 MB 仍落空，看 PBUIERR 文本定罪
3. 若 PBMBDUR 导出 6.0 → PB_CD_DUR 与 PBRotate MB.cd=5.5 需同步改
4. （验收后）rotator 只读观测若确认无用 → 停进程 + prod_status 除名

## 验收方法（下一场战斗，看 cd_channel.log + dot_autopress.log）
1. 无 2s 心爆盲重试：按 8 后要么 [OK] 回执要么 [?] 无回执计数，连续 3 次
   才降频 10s；无同秒双按（rotator 已停发键）
2. 星辰不再乱放：只在「就绪 + 插件无技能可打 ≥1.6s」时按 9；填充按 0
3. keeper：友善目标时打 ⏭ 跳过行，不再 5 连败接 60s 退避
4. 灭/星辰/拥抱 CD 倒数平滑，无成对跳满 CD（castts-29 修复持续有效）
- 例行：pytest tests 全绿 / preflight --fast 绿 / prod_status exit 0 /
  verify-longtask.ps1 PASS

## 恢复顺序（新会话照做，勿依赖聊天记忆）
1. `D:\tdsh\wow\AGENTS.md` → 本文件
2. `Get-Content D:\tdsh\wow\.longtask\progress.md -Tail 120`
3. `pwsh -File D:\tdsh\wow\tools\verify-longtask.ps1`（期望 exit 0）
4. 执行「下一条具体行动」
- v1 全文：`.longtask\archive\`（考古；旧「下一步」一概作废）
- 第二大脑交接：`02-Projects/wow-CD真值根因修复-20261207.md`（vault 独立 git，
  改后单独 commit）

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做 Windows 计划任务/启动项/服务/WMI；删除/覆盖前先备份。
- 改插件两步走：repo(game_addons) → 部署 Interface\AddOns（备份 tools/_bak/）
  → 升 PBVER → /reload 验证 PBVER。只改 repo 不部署 = 白改。
- 重启带日志的产线进程：用 tools/deploy_prod.py（已内建备份+防自杀；
  START 已改 CREATE_NO_WINDOW——用户令「不要弹终端」，新脚本一律带
  creationflags=0x08000000）。
- 合成 /reload 已证伪（PostMessage/聊天框通道全死）——必须用户手动敲。
- 键盘注入前必须判前台==Wow；Git Bash 调 send_cmd 需 MSYS_NO_PATHCONV=1。
- 不信交接文字：用 verify 脚本/实测复核；每步 git commit；验收失败也记录。
- 判据口径：灭只看 CD 无血量门；enm 不能当门（用 frd）；键位口径以
  bindings-cache.wtf + 行为实锤为准，注释里的「翻页宏」说法已作废。
