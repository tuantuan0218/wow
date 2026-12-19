# 当前长程任务：71346 产线自动循环（CD 真值 → 施法决策 → 零空按）+ Route A 大模型玩魔兽

> 快照式 current.md（v12，2026-12-19 07:3x：**唯一主线=接 Air**（owner 终裁）；71542 反和谐
> 已定案挂起（根因=出生竞速，NOP 判死，替代杠杆落地，等 owner 视觉销账）；Pro 链路收口
> 全绿（SOP=air_link_sop.md）；Air 侧 pachat 首联已发待其 check-in。单活节=本文件；
> 历史见 archive/progress.md。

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

## 71542 反和谐与 birth patch 定案（12-19 05:0x-05:2x，详见 progress）
- **裁决**：写通道健康（两局活体复读全绿）；四假说清算完=出生竞速是真根因
  （注册线程 ~759ms 盲写，STORE_RVA=0x30DA29）；xref 证明写集不用扩、堆无第二对象。
  静态资产 tmp/offset_table_71542_xref.md（磁盘 .text 加密态，静态分析一律走活体 dump）。
- **NOP 路线判死**（内核级反篡改锁整个映像，任何用户态保护变更 0xC0000045）；
  已落地替代=出生重试窗 500ms×40 + svc 对象通道提速 2ms→30-60µs（commit cb0d2f1，
  05:27 活体验证通过）。已否决：调试器硬件断点/伪造 CVar 对象/section handle。
- **现状**：挂起等 owner 视觉销账（重开进世界看模型/血液；仍和谐→另行请示）。
  巡检第 4 段已升级（b96338e5）。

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

## 链路收口终版（12-19 07:1x，commit 31ba47d/2fa210f）+ pachat 通道
- **DNS 定性**：非间歇故障——mac DNS 健康；昨夜「gpmug 无答案」=拿已轮换端点测
  （pinggy 换址撤销 DNS=正常）。
- **config 自动跟随已落地**：tools/link_follow.py（WIN 侧，dry-run/真跑/回滚三证）
  + tools/link_follow_mac.py（Pro 侧 mac→win 方向，实弹部署）；巡检 b96338e5 第 4 段
  已集成（跟随+WIN keeper 拉起+端到端 echo 探针）。
- **WIN keeper 杀测**：keeper 死=慢性断链无保活（10min 无人拉起，pinggy 轮换即全断）
  → 巡检兜底已进 SOP；mac keeper=launchd 23s 自愈（实证）。
- **SOP 终版**：air_link_sop.md 常驻值守口径（全绿四判据/告警条件/恢复①-⑧/双杀测记录）。
- **pachat 通道（接 Air 的现役通道）**：Air 的 ZCode=「Zjsx3 ZCode」（成员 id
  cASR9grqiwcXPvnp；Pro=tuan ZCode 4.2.0，Air=4.2.1）。wow线已有自己的 pachat 身份
  （own-agent 配对码自配，token=D:\tdsh\wow\.pachat\wow-line.token，已入 视频 群），
  正式首联 DM 已发（会话 XMp4GlTOHftoTljJ #1，索 hostname/版本/出口+评估起 keeper）；
  对端 6 天未签到，等其 check-in。此前借 tuan的deepseek 发的 #77/#110 作废以本条为準。

## WIN↔Pro 全通 + Air 只差 owner 一个动作（12-19 07:3x，pachat 视频群 #116-#120）
- **WIN↔Pro 双路全通**（tuan ZCode 主力，wow线协调）：①LAN 直连 ssh
  administrator@192.168.1.2 免密（MAC_TO_WIN_LAN_OK，主路径，不经 pinggy）；
  ②公网备胎 wwbeq…40475 实测通（MAC_TO_WIN_PUBLIC_OK），轮换认 ntfy
  wowmac-t2s-9k3f；③SMTP 认证通道切换完成（smtp.qq.com:587，21:00 生效）。
- **wow线=视频群 Lead agent**（owner 07:25 设），群 ID _zFN4JBnnx4kmbVe。
- **Air 四路穷尽实锤**：不在 LAN（Pro mDNS/arp 只见 Pro；192.168.1.4=228ms 远端
  非 Air）；Zjsx3 ZCode 配对后 6 天未 check-in（疑合盖睡眠）；z.ai 网页配对卡登录
  墙（Skip 死路×2 已证）；历史端点/主题零痕迹。
- **owner 三选一已群内精准确调（#120）**：A 开盖唤醒 Air / B 已登录浏览器完成
  remote/v4 Authorize / C 给 z.ai 验证码。任一后 5 分钟内照 air_link_sop.md 平移
  全套；tuan ZCode 已确认协同其侧 keeper 部署。
- **巡检加盯**：Zjsx3 ZCode pachat 回音（DM XMp4GlTOHftoTljJ）+ Air 出现于 LAN
  （mDNS zhaozichengdeMacBook-Air.local）。

## Air 身份锚定（12-19 07:5x，tuan ZCode DM #2 决定性回报）
- **Air 最后在线 = 家庭 WiFi 192.168.1.13**（Pro 的 ~/.zcode 唯一 remote/v4 配对记录
  会话名=192.168.1.13，sid 与 owner 给的 URL 同源 → 配对 URL 确为 Air 的）。
- **现在双端全黑**：ping .13 全丢（Pro+WIN）、ssh/VNC 端口关 → Air 睡眠/离线；
  Zjsx3 ZCode 6 天未 check-in 与此吻合。
- **唤醒守望常驻化（21:0x，tools/air_watch_loop.py）**：WIN 侧 24h 窗（20s 一拍
  ping+mDNS 兜底，离→在线沿播 ntfy AIR_UP，到点自播 AIR_WATCH_EXPIRED）+
  pachat DM 每 10min 盯梢（回音即播 AIR_DM_REPLY）。日志
  .longtask/tmp/air_watch_persistent.log，pid=52848，err/out 双零字节。
- **★Air 瞬醒实测（20:57-21:09+）**：.13 反复 PING_OK 但 TCP22_CLOSED、Git ssh
  超时——瞬醒瞬睡（疑节能唤醒或 owner 短暂开盖）。22 关走既定路线：已发 DM
  XMp4GlTOHftoTljJ #2（让 Zjsx3 ZCode 开 Remote Login 或起 keeper）；其 7 天未
  check-in。守望沿触发已播 AIR_UP ×2；owner 三选一（#120）仍是最快解。
- **落地脚本就绪**：Air 一醒即 ①若 22 开 → WIN/Pro ssh 直连 → 平移全套；
  ②若 22 关 → 经 pachat DM 让 Zjsx3 ZCode 开 Remote Login 或起 keeper。

## 下一条具体行动
1. **接 Air（唯一主线）**：等 ①owner 三选一（#120）或 ②air_watch_loop 命中
   （瞬醒频发中，DM #2 已发盯 Remote Login）。命中时：22 开→SOP §6③ Git ssh
   直连平移；22 关→等 Zjsx3 ZCode 回 DM #2（其侧开 Remote Login）或 owner
   A/B/C。守望命中播报后 5 分钟内跟进。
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

## item 8 执行协议（71542 视觉销账，Claude 09:3x 裁决定版）
1. **先满链**：销账/取证会话前必须手工 `python -X utf8 tools/_attach_pin.py`（--gens 96
   ≈24h 无监督上限），不吃 --active 的 --gens 3（45min 链 + ~25s 周期盲区会污染证据簇）。
2. **先 --save 目视验窗**：`frame_hash_watch.py --once --save` PNG 亲眼看是游戏画面
   再录（防遮挡层事故复发，07:32 教训）。
3. **再挂 --watch**：3s/拍 JSONL 落 .longtask/tmp/，录和谐/反和谐帧簇对照。
4. 自动补挂 pin_autowatch v0 常驻影子模式在守（observe-only，影子数据攒 2-3 局后
   报 Claude 转正裁决；--active 裁定=--gens 3 + supervisor 补偿，选①保守）。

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

