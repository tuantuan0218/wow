# 当前长程任务：71346 产线自动循环（CD 真值 → 施法决策 → 零空按）+ Route A 大模型玩魔兽

> 快照式 current.md（v11，2026-12-19 03:5x：**71542 客户端更新反和谐当夜重标闭环**
> （truth 双绿+出生环赢竞速），待用户视觉销账；战斗实弹差分待用户打一场；
> skydive 感知半边（帧哈希校验器）可直接叠进 M4。单活节=本文件；历史见 archive/progress.md。

## 最终目标
① WoW 产线稳定自动循环（CD 真值→PBRotate→dot_autopress→keeper，用户零空按）；
② Route A：大模型（Lumine2 视觉大脑）接管 Wow 角色自主玩（M1✅ M2✅ M3=视觉导航
   简化✅ M4=管线贯通✅/模型能力⏳）。

## 当前状态（2026-12-19 03:5x：71542 重标完成但**视觉销账失败**——内存绿/画面和谐，根因追查中）
- **★71542 重标（机器侧全绿，画面未生效）**：客户端 71427→71542 版本闸自停（设计内）。
  活体双扫描唯一定点：svc=0x862A510 / uncensor=0x862A5C8 / violence=0x85A6F64
  （三偏移相对 71427 统一 +0x49000 交叉自洽）。五文件改毕重编译（csc 零错），
  备份 backups/20261219-71542/。用户 03:38:57 重开 pid=37200 → 闸 PASS → hot 竞速 +
  violence 出生 armed 1→2 → truth exit 0 + pytest 230 绿。
- **★销账失败（用户「还是没有生效」）**：pin 日志时间线——violence t+30s 被钳回再补写
  =用户 ~03:39:2x 已进世界，**当时仍在 60s hot 满速窗内**，byte 全速覆盖下画面仍定格
  和谐 → 「维护档竞速输掉」假说排除。03:41:17 用户退游戏（pin target exited，无残留）。
- 主嫌疑（销账失败期旧嫌疑，后被 05:0x xref 定性裁决，见下节）：出生 759ms 竞速
  真根因。诊断工具：tmp/_svc_dump_71542.py + tmp/_scan_svc_heap_71542.py。
- 欠账：pbread 锚槽/build_anchors.json 仍 71427（产线启用前重标）；exe 路径双视图
  D:\↔J:\（疑 junction，不影响 RVA）。
- **★战斗线解锁（23:0x）**：fa-bridge-7 /reload 成功（会话 1 内注入，用户无感）——
  FAVER=fa-bridge-7 ✓ FAERR=ok ✓（392 secret 雷清零监控端实证，handler 存活）。
  战斗实弹只剩用户打一场 + fa_watch 差分对照。
- **★M4 管线级验收项全过**（hangrun_m4d.jsonl，10:27-10）：步数 12 记录/10 executed；
  Ctrl+F12 干净停机实证；fallback 6/12（全=网关 400 瞬时抖动，adapter 兜底 noop）；
  PBPOS 净位移 ~2.3 单位 + 桥接保持实证（action_input_grace_ms=12015×4）。
- **三根因闭环**：①scancode-only 不可见→windows_input.py 补丁发 wVk；
  ②venv 来源注入被路径级拦截→PYTHONPATH 桥跑 run.py（火绒嫌疑，根因实锤 Low IL）；
  ③run.py grace=0.1s 掐死桥接→补丁 12s + handoff_release_keys=[]。
- **发射模板（M4 所有发射照抄）**：
  `$env:PYTHONPATH='D:\tdsh\lumine2\client;D:\tdsh\lumine2\client\.venv314\Lib\site-packages'`
  + MODEL_API_URL=http://127.0.0.1:8765 + LUMINE_BG_INPUT=0 →
  `I:\Python314\python.exe run.py --game wow_test_cn ...`（Start-Process 分离+日志重定向）。
- 模型层现状：qwen3.8-27b 零动作=场景函数（卡墙 42% 合理放弃），动作组合丰富；
  真短板=速度 1.2-3.2s/步 + 脱困策略弱（提示词已对症）。
  真练级需 Lumine2 官方 server（SM89+/16GB）。
- **M5-B2 双会话：功能达成后按用户裁决收档（22:5x）**——wowbot 会话 logoff+删号、
  rdpwrap 全回滚（ServiceDll 原值、3389 关）、~338MB 释放；纯后台功能验证完成
  （位移+交替脱困+全链自愈）台账在案，重装可按 progress 21:3x-22:0x 复原。
  **M4 前台制（时段制）为现役方案。**
- **skydive 定案（`.longtask\skydive_recon_20261216.md`）**：无现成 OpenSkydive 可后台驱动
  WoW；借 Mars 架构——本地帧哈希/OCR 校验器=压 1.2-3.2s/步延迟的最大杠杆；存档
  `_research\skydive_*.md` ×4。前情：反和谐 71427 全链销账（archive）；fa_watch 实测全通道正常。

## 当前阻塞点（00:0x 刷新：B2 已清空）
1. **M4 直接跑模型**（用户说跑就跑）：驱回世界（_drive_login）→ 发射模板发射。
   约束如实：bot 跑时用户别碰键盘（单键盘互斥，打字会顶掉 bot 按键）。
2. 用户可选（不阻塞）：RTX 40 系 16GB+（Lumine2 server 本机原生部署，
   需求清单见 vault 交接）。
3. 挂起待窗口：战斗实弹差分 / UIERR 归因 / keeper 心火豁免 /
   本地帧哈希校验器（skydive 感知半边，压延迟杠杆，M4 同样适用）。
   【AH 线已单开主线（12-19 20:xx owner 裁决「先工程后买卖」）】：v0.4.0 实测已过
   （12-19 02:01 61 万条零冻结，见 progress 12-18 节）；工程收口中=价格史归档器
   （GUGU.lua scans 源）+ 公平价引擎 + AH 会话编排器（角色常驻拍卖行已授权）+
   GuGuAssistant 兜底（已授权装）。

## 已结案（勿再投入）：网关 400（瞬时抖动，监控）；venv 拦截根因（Low IL 实锤）；
   M5-B2 双会话/FreeRDP（用户裁决收档，功能已验证）；OpenSkydive 框架选型
   （借架构定案，不再调研）；黑帧守卫+帧过期签名+VDD 兜底就绪。

## 71542 反和谐定性（12-19 05:0x，四假说全裁完，只待视觉销账）
- **写通道健康**：04:07/04:27 两局活体复读全绿（byte=00、字符串槽 0x08/0x50/0x118/0x160
  全 '0'、violence=2、+0x158=0），lastErr=0；pin 每局随游戏同秒自动挂环，无需人工。
- **假说清算**：①写集外新位置——xref 静态证明渲染读 byte 全局+对象 +0x14 镜像，
  游戏自身同步各槽，写集不用扩（+0x1B0/+0x1B8 三证据裁决=非状态载体，永不写）；
  ②真对象在堆——堆全扫 5.31GB 仅 1 个服务对象，排除；③出生竞速——**真根因**：
  注册线程 ~759ms `mov [rip+disp32],bl` 盲写 1（STORE_RVA=0x30DA29），71542 收紧竞速窗
  后跨进程写必输；04:18 已实现 NOP 确定性补丁（pin.cs 未提交，见下条行动）。
- **静态资产**：tmp/offset_table_71542_xref.md（活体解密映像 145MB xref 11 条引用
  全落网、svc 对象字段表、三 .data RVA=71427+0x49000）；磁盘 Wow.exe .text 是加密态，
  对盘扫描无效——后续静态分析一律走活体 dump。
- **巡检已升级**：wow线30min巡检 automation（b96338e5）追加第 4 段心跳监控
  （ntfy 播报新鲜度>90min 判断链 + 最新端点 ssh 探测 + 孤儿模式判定；
  两端健康间隔实测 ~60min，12-18 晚 >11h 静默断链实证）。

## pin birth patch 定案（12-19 05:2x，commit cb0d2f1）
- **NOP 路线判死**：VPEx err=87 根因=客户端内核级反篡改锁定整个主映像区
  （探针矩阵实证：0x40/0x04/0x80/0x08/0x02 全拒 0xC0000045，NtProtect 直调同拒，
  自进程/堆页对照全通——非参数 bug、非句柄权限）。STORE_RVA 六字节实测仍=STORE_ORIG。
  附带发现：写 1 的 `bl` 来自 `sete bl` 且同时喂 r8d 注册参数，NOP 亦非充分。
- **已落地替代**（05:27:20 respawn 活体验证无 patch fail）：birth 重试窗（后台
  500ms×40，修掉解包期一次定性放弃缺陷）+ svc 对象通道提速（writer0 每 8 写轮询
  SVC_RVA 指针，改写延迟 2ms→30-60µs=03:39 输掉的量级）+ textLock 行动性诊断。
- 已否决方案：调试器+硬件断点（高危暴露面）、伪造 CVar 对象预占指针（布局未全证）、
  section handle/NTVM（CoW 写不达游戏视图）。

## 优先级重排（12-19 06:0x，owner 明令）
- **唯一主线 = WIN↔MAC(Air) SSH 链路工程**（AI 大脑生命线）；71542 反和谐降级挂起
  （杠杆已全部落盘，等 owner 有空做视觉销账，不再投入新人力）。
- **链路实弹定案（06:0x-06:3x，详见 progress + air_link_sop.md）**：LAN 健康；
  公网健康（此前「挂死」=Windows OpenSSH 包装器污染，探测统一 Git ssh，已立铁律
  commit 0e2d201）。杀测：mac sdk →17s 全自动闭环零人工；基线 LAN 0.30-0.38s×5 /
  公网 3-10s×5 全绿；掉线 ≈1 次/9h、19s 自愈。SOP=`.longtask/air_link_sop.md`。
- **缺口排序（06:3x 定案）**：①keeper 级守护（keeper 死亡无上级守护=12-18 晚
  >11h 静默同款盲区）②消费方 config 自动跟随（`Host air` 陈旧实锤，收口项 a 本体
  =ALIVE 播报→自动更新→echo 验证→失败才告警；tools/link_follow.py 已产出待接线）；
  keeper 双实例归一、mac DNS 间歇故障待复测。

## 下一条具体行动
1. **缺口①落地（链路收口唯一欠账）**：消费方 config 自动更新器（ntfy ALIVE 播报
   → 自动更新 air 等全部消费方 → Git ssh echo 验证 → 失败才告警）+ 巡检第 4 段
   换端到端 ssh echo 探针（Git ssh 姿势）。A 裁定已定：大脑主走 LAN。
2. **71542 反和谐**（挂起等 owner）：owner 重开进世界视觉确认即销账；若仍和谐
  转对象伪造/资源层排查（另行请示）。
3. **M4 前台跑模型（用户令发射即执行）**：`_drive_login` 驱回 → 发射模板
   （PYTHONPATH 桥 + MODEL_API_URL + LUMINE_BG_INPUT=0 → run.py）。
   帧哈希校验器（skydive 感知半边）作延迟优化叠加项。
3. **战斗实弹差分**：fa_watch 挂着，用户打完整一场对照 21:1x 基线读三待验点
   （FATRG do= 明文性 / FASPCD !rS / FADOTSECS 语义）。
4. 模型能力升级线：Lumine2 官方 server（RTX 40 系 16GB+ 原生 Win 可跑，
   精确需求清单见 vault 交接）；输入侧顺带盯正主 openskydive/skydive
   Windows 适配器进展（SendInput 路线）。
5. 挂起欠账：pbread 锚槽/build_anchors.json 71542 重标（补 buff 产线启用前必做，
   derive_anchors 流程）；游戏路径 D:\↔J:\ junction 双视图根因（低优先）。
6. 收工例行：verify-longtask exit 0 + commit。

## 验收方法
- 例行：prod_status.py PASS / verify-longtask.ps1 exit 0（必须 pwsh）/ pytest tests -q 全绿
- Route A M4：hangrun_m4*.jsonl 步数>0 executed / tuan_adapter_log fallback 比例 /
  PBPOS 位移 / Ctrl+F12 可停（均已实测）/ 用户视觉确认（待）
- 反和谐：uncensor_truth.py exit 0（内存）+ _uncensor_check.py violence=2
- FA 桥：/reload 已完成（FAVER=fa-bridge-7 + FAERR=ok 已实测 23:0x）；
  战斗差分验收=fa_watch 抓整场 + 三待验点对照 21:1x 基线

## 恢复顺序（新会话照做，勿依赖聊天记忆）
1. `AGENTS.md` → 本文件 → `progress.md -Tail 150` → `tools\verify-longtask.ps1`
   →「下一条具体行动」。
2. `D:\tdsh\lumine2\.longtask\current.md` 是并行线（Lumine2），游戏窗口冲突由本文件协调。
- 历史全文：`.longtask/archive/`；第二大脑交接 `02-Projects/wow-*.md`（独立 git）。

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做计划任务/启动项/服务/WMI；删除/覆盖前备份到 `tools/_bak/`。
- 改插件两步走：repo(game_addons) → 部署 Interface\AddOns → 升版本串 → /reload。
- 客户端更新 = 全部硬编码偏移失效：pin 三 RVA + pbread 锚槽 + `.data` 偏移都要重标。
- 长命令 Start-Process 分离 + 重定向；前台只跑 ≤10s 短命令轮询产物。
- 战斗中 PBGCD 派生信号不可靠 → CD 以本地回执/拒绝文本/毫秒节拍为真值。
- FABridge 铁律：纯读+导出，绝不施法/改宏/写 SavedVariables，不碰 Private.regions。
- keybd_event 需前台（窗口不能最小化）；Git Bash 发键必须 MSYS_NO_PATHCONV=1。
- **输入判据铁律（今日新增）**：PBPOS 位移判输入必防顶墙混淆，用 turn_w（转身+W）
  免疫墙探针；本客户端 autorepeat 语义，短 hold≈0.1 单位；判位移看 jsonl 的
  action_input_grace_ms + PBPOS 组合，别单看一次读数。
- 每步 commit（含失败记录）；不信交接文字，用 verify 实测复核。

