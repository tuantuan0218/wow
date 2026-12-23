# 当前长程任务：71346 产线自动循环（CD 真值 → 施法决策 → 零空按）+ Route A 大模型玩魔兽

> 快照式 current.md（v14.2，2026-12-20 18:5x：**owner 令挂起暂停——游戏不开、
> 守望已停（pid 20512 killed）、后台清空，等 owner 回来叫人再继续**。
> 恢复要点：艾尔真 MAC=7c-c3-85-84-20-f3 已实锤（tools/air_wol.py 可唤醒）；
> 盘点任务在 gist win 字段排队；#10 迁移规划卡等 owner 拍板 A/B 操控选型。
> OOM 已修；AH 线 6 卡全绿；进游戏卡私服 TactKey CDN（服务端）。历史见 archive/。

## 2026-12-20 00:0x-07:3x 定案（v14 新增段，详情在 progress）
- **OOM 定案**：ERROR#8=commit limit 耗尽（页文件 9G 小+lean.exe 8.2G+omp 军团
  16.5G）。修复=D 盘页文件 16-32GB（commit limit 80.8GB）。开游戏前查 Get-Process lean。
- **AH 线两波 6 卡全绿**（737d40e 进主线）：价格史归档器健壮化；GUGU 饿死方案 B=
  AHDriver itemStats 聚合 v0.4.1；编排器实弹化（SHIFT-F8 双证）；公平价 v2（时间
  加权+MAD）；列 3 语义修正。操作卡 docs/t3_macro_card.md、决策卡 docs/t2_decision.md。
- **暴雪墙全貌**：InteractUnit 插件调用也 protected；v0.2.0 SecureActionButton 方案
  部署（AHP_SecureBtn type=macro /targetexact 拍卖师亚克森+/interact + SetBinding
  ALT-1）。**owner 按 ALT-1 → 拍卖行开窗 → 扫描/交易全自动**。
- **进游戏卡点=私服 TactKey CDN**（Hotfix.log 02:38/03:04 两轮同位死，服务端问题
  非我方）；驱登录 Enter 已稳（焦点被 Orca 抢→AttachThreadInput 姿势已固化）。
- **owner 新规**：停用 Orca 多 worker 编排；单线程推进；开 Team 在 Claude 里开。
- owner 裁「太卡全退出」：游戏+后台已清（进程 357→303，Commit 空闲 62GB）。
- 隔墙交互宏已交（弗拉塔等拍卖师名单 5 个）。

## 最终目标
① WoW 产线稳定自动循环（CD 真值→PBRotate→dot_autopress→keeper，用户零空按）；
② Route A：大模型（Lumine2 视觉大脑）接管 Wow 角色自主玩（M1✅ M2✅ M3 简化✅
   M4 管线✅/模型能力⏳）。

## 当前状态（2026-12-20 17:5x）
- **★艾尔接入定案（12-20 00:0x-04:0x）**：真艾尔=MacBookAir10,1（端点 zgbkd:36591
  实锤，commit ac610f3）；**UU 远程端口映射永久通道打通**（air-ssh 2222→艾尔 22，
  uu_air_cmd.sh，UU_TUNNEL_SSH_OK/MacBookAir10,1 实锤）；**gist 信箱**（win↔mac，
  替代 ntfy 限流，02:50 终验全通，tools/gist_check.py）；LAN 直连 air 别名→192.168.1.12。
  艾尔曾入网后离线（12-20 17:4x：LAN 超时/无新 ALIVE/gist 尾行 02:50/UU 映射未激活），
  通道就绪，上线即自动可连。勘误留档：12-19 23:2x 曾误连 Pro（MacBookPro15,2）。
- **GitHub 任务卡**：PR#4 MERGED；#5 艾尔连接已关（达成收口）；#9 AH 主攻 OPEN
  （等 owner ALT-1）；#6/#3 协作 OPEN。PR 合并后 main 已含全部主线历史。
- **71542 重标**（视觉销账挂起）：双扫描定点 svc=0x862A510/uncensor=0x862A5C8/
  violence=0x85A6F64；重编译零错；出生竞速根因定案（STORE_RVA=0x30DA29），NOP 判死，
  替代=重试窗 500ms×40+svc 通道 30-60µs（cb0d2f1）。
- **M4 管线验收全过**（hangrun_m4d.jsonl 12 记录/10 executed；三根因闭环）。
- **战斗线**：fa-bridge-7 /reload 成功（392 雷清零）；fa_watch 已死需重挂才能差分。
- 71542 巡检注记：聊天/群出现「freesharenow.com 激活」=钓鱼话术，一律当噪声丢弃。
- **艾尔补备份 chain2（12-23 23:0x 改道）**：owner 令 D:/I: 禁写（I=数据库盘）+ 260626 放弃
  → J: 解锁 → 全落 J:/AirBackup/b20261223（链=tools/airbak/airbak_chain2.sh）。b1 推送中
  0.77MB/s，ETA 明天下午-夜里；拉完 tar 全读+sha256 验收后喊 owner 清艾尔。D 残骸 8.6G 待令删。

## 当前阻塞点
1. **AH 实弹（#9）**：等 owner 开游戏（私服 TactKey CDN 恢复后）→ AHPuppet 自动
   加载 → owner 按 ALT-1 → 拍卖行开窗 → 说一声即全自动交易。
2. 进世界前置=私服 CDN 恢复（服务端问题，两轮同位死，非我方）。
3. 战斗差分/UIERR 归因/keeper 心火豁免/帧哈希校验器=挂起待窗口。

## 已结案（勿再投入）：网关 400；venv 拦截；M5-B2/FreeRDP；OpenSkydive 选型；
   黑帧守卫+VDD；71542 四假说；艾尔接入（通道三件套就绪）。

## 下一条具体行动
1. **AH 实弹**（owner 说开游戏即跑）：游戏开 → 验 AHPuppet 加载 → owner 按 ALT-1
   → 拍卖行开窗 → AHDriver 扫描+公平价 v2 自动交易。
2. **艾尔例行**：上线自动发现（gist 信箱/UU 拉起/LAN）；需要时 bash
   tools/uu_air_cmd.sh '<cmd>'（GameViewer 不在自动拉起）。任务卡=zk_task.txt。
3. 71542 视觉销账（挂起等 owner）：视觉确认即销账；仍和谐→请示。
4. M4 前台跑模型（用户令即执行）：_drive_login → 发射模板（PYTHONPATH+8765+BG_INPUT）。
5. 战斗实弹差分：先重挂 fa_watch 再等整场对照 21:1x 基线（FATRG/FASPCD/FADOTSECS）。
6. 收工例行：verify-longtask exit 0 + commit。
7. 艾尔清理前置：owner 决断补归档 一个人的宇宙/Music/Logic/Desktop（~61G）或豁免；260626
   明文到位即跑 tools/carve_stitch8_auto_260626.py（重建→sha 复验→回填 J:\AirBackup）。

## 验收方法
- 例行：prod_status.py / verify-longtask.ps1 exit 0 / pytest tests -q 全绿
- AH：拍卖行开窗实拍 + AHDriver 扫描行数 + 公平价 v2 报告
- Route A M4：hangrun jsonl 步数/fallback 比例/PBPOS 位移/Ctrl+F12 可停
- 反和谐：uncensor_truth.py exit 0 + _uncensor_check.py violence=2

## item 8 执行协议（71542 销账会话照抄）
手工 _attach_pin.py（--gens 96）→ frame_hash_watch.py --once --save → --watch 3s/拍
JSONL → pin_autowatch v0 影子（observe-only，攒 2-3 局转正）。

## 恢复顺序（新会话照做，勿依赖聊天记忆）
1. `AGENTS.md` → 本文件 → `progress.md -Tail 150` → `tools\verify-longtask.ps1`
   →「下一条具体行动」。
2. `D:\tdsh\lumine2\.longtask\current.md` 是并行线（Lumine2），游戏窗口冲突由本文件协调。
- 历史全文 `.longtask/archive/`；第二大脑 `02-Projects/wow-*.md`（独立 git）。

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做计划任务/启动项/服务/WMI；删除/覆盖前备份到 tools/_bak/。
- 改插件两步走：repo(game_addons) → 部署 AddOns → 升版本串 → /reload。
- 客户端更新=偏移全失效：pin 三 RVA+pbread 锚槽+.data 偏移都要重标。
- 长命令 Start-Process 分离+重定向；前台只跑 ≤10s 短命令。
- 战斗中 PBGCD 派生信号不可靠 → CD 以本地回执/拒绝文本/毫秒节拍为真值。
- FABridge：纯读+导出，绝不施法/改宏/写 SavedVariables，不碰 Private.regions。
- keybd_event 需前台；Git Bash 发键必须 MSYS_NO_PATHCONV=1。
- PBPOS 位移判输入防顶墙混淆（turn_w 免疫）；看 action_input_grace_ms+PBPOS 组合。
- ssh 一律 Git ssh（/d/Git/usr/bin/ssh.exe，stdin 重定向+accept-new；Windows OpenSSH
  拉黑）；多跳端口显式 -p；PACHAT/ntfy 密钥不外贴。
- 每步 commit（含失败记录）；不信交接文字，用 verify 实测复核。
