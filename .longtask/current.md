# 当前长程任务：71309 产线自动循环（CD 真值 → 施法决策 → 零空按）

> 快照式 current.md（v2.2，2026-12-08 23:0x 重写）。单活节=本文件全部；
> 历史见 `.longtask/archive/` 与 progress.md——旧节指令一概作废勿照走。

## 最终目标
WoW 71309 客户端自动循环产线稳定：CD 真值 → PBRotate 决策 → dot_autopress
施法 → keeper 补 buff，用户零空按；全流程可由磁盘文件恢复现场。

## 当前状态（2026-12-08 23:0x：反和谐「又掉了」根因已修，等用户重登验收）
- **反和谐又掉了的根因（已实锤，非写不进）**：21:12:25 游戏 21968 启动时
  watcher/pin 全死（21:03 那只 pin 挂的是已死的 21616）→ **启动窗口期裸奔**；
  21:15 才手动补挂（晚 161s，早过「启动 1-2µs 读走并固化」点）。
  overrideArchive 只在启动瞬间被读一次 → **事后写 0 不回滚已加载画面，必须重登**。
- **结构性缺口已堵（commit 517d8fa）**：①watcher 新增 `--attach <pid>` 常驻守护
  + pin 840s 预换岗（不留 1s 空窗）+ 收养外部 pin + 出生台账判启动覆盖；
  ②`prod_status` 新增 uncensor 项（此前死掉只能等用户肉眼发现）；
  ③`deploy_prod` 支持 uncensor（游戏在跑自动 --attach）。
- **实测**：`_uncensor_check.py` exit 0（字节 00 + 4 槽位全 "0"，写入通道 err=0，
  12s 采样无重设）；pytest 136 绿 / preflight 6 绿 / prod_status uncensor **如实红**
  （startup_covered=False → 画面仍需一次重登才恢复，红是对的，别当失败）。
- **CD 真值主线（上一批次成果，仍在效）**：帧通道结构性缺个人 CD（OOC 实证）+
  战斗中全通道断供 → 唯一真值=施法回执账；心爆已接 v17-mblearn 自标定；
  灭已接入自动循环（规则C v3，[键=VK 0xDB 用户拖定）。
- **已知遗留（未修）**：战斗中补 buff 瞎——reader sweep 签名对不上 reload 后 Lua 态，
  probe 战斗中 GetAuraDataByIndex 被封锁 → 需专门内存考古会话（castts-38 批次待办）。

## 当前阻塞点
**等用户重登**（登出到选人界面 → 再进世界）。写环已常驻守护，重登时的登录重设会被覆盖。
重登=reload，会打瞎 probe/reader，事后必须复查产线。

## 下一条具体行动
1. 用户重登后：`python tools/_uncensor_check.py` 应 exit 0，且
   `tools/uncensor_state.json` 的 `startup_covered` 转 True
2. 用户视觉确认画面不和谐恢复 → `python tools/uncensor_watch.py --confirm 21968` 销红
3. 重登打瞎 probe/reader → `python tools/deploy_prod.py buffprobe reader` +
   `prod_status.py` 复查（按 06:4x 先例）
4. 若重登后画面仍和谐 → escalation：`tools/launch_game_safe.py`（无 watcher！
   旧 relaunch_game.py 已删）→ 到选人界面手动 `pin.exe --any <pid>`
   （15 分钟窗口内进世界）→ 产线重建

## 验收方法
- 反和谐：`_uncensor_check.py` exit 0 + `uncensor_state.json.screen_ok=true` + 用户视觉确认
- 例行：`pytest tests` 全绿 / `tools/preflight.py --fast` 绿 / `prod_status.py` exit 0 /
  `verify-longtask.ps1` PASS
- CD 真值（下一场战斗对照，看 cd_channel.log + dot_autopress.log）：无 2s 心爆盲重试、
  星辰只在就绪+插件无技能≥1.6s 时按、keeper 友善目标打 ⏭ 跳过、CD 倒数无成对跳满

## 恢复顺序（新会话照做，勿依赖聊天记忆）
1. `D:\tdsh\wow\AGENTS.md` → 本文件
2. `Get-Content D:\tdsh\wow\.longtask\progress.md -Tail 120`
3. `pwsh -File D:\tdsh\wow\tools\verify-longtask.ps1`（期望 exit 0）
4. 执行「下一条具体行动」
- v1 全文：`.longtask/archive/`（考古；旧「下一步」一概作废）
- 第二大脑交接：`02-Projects/wow-CD真值根因修复-20261207.md`（vault 独立 git，改后单独 commit）

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做 Windows 计划任务/启动项/服务/WMI；删除/覆盖前先备份。
- 改插件两步走：repo(game_addons) → 部署 Interface\AddOns（备份 tools/_bak/）
  → 升 PBVER → /reload 验证 PBVER。只改 repo 不部署 = 白改。
- 重启带日志的产线进程：用 tools/deploy_prod.py（已内建备份+防自杀+不弹终端）。
- 合成 /reload 已证伪（PostMessage/聊天框通道全死）——必须用户手动敲。
- 键盘注入前必须判前台==Wow；Git Bash 调 send_cmd 需 MSYS_NO_PATHCONV=1。
- 反和谐：**启动窗口期必须有 pin**（事后补挂救不回画面）；已跑进程要守就 --attach；
  别对已进世界的进程裸写（缺材质风险）；画面判据看 startup_covered 不只看字节。
- 不信交接文字：用 verify 脚本/实测复核；每步 git commit；验收失败也记录。
- 判据口径：灭只看 CD 无血量门；enm 不能当门（用 frd）；键位口径以
  bindings-cache.wtf + 行为实锤为准，注释里的「翻页宏」说法已作废。
