# 当前长程任务：71346 产线自动循环（CD 真值 → 施法决策 → 零空按）+ Route A 大模型玩魔兽

> 快照式 current.md（v13.1，2026-12-19 21:4x：**唯一主线=接 Air**——「瞬醒」实锤
> 为 ping 假象已定案，WoL 已撤，机器侧无解；守望 24h 在守真上线，唯一解锁=
> owner 三选一 A/B/C。71542 反和谐挂起等 owner 视觉销账。历史见 archive/progress.md。

## 最终目标
① WoW 产线稳定自动循环（CD 真值→PBRotate→dot_autopress→keeper，用户零空按）；
② Route A：大模型（Lumine2 视觉大脑）接管 Wow 角色自主玩（M1✅ M2✅ M3 简化✅
   M4 管线✅/模型能力⏳）。

## 当前状态（2026-12-19 21:2x）
- **★接 Air 进攻记录（21:1x-21:4x，已定案收档）**：owner 催令后主动出击三路，
  全部收敛为「机器侧无解」：①「瞬醒」实锤=Windows ping self-unreachable 假 rc=0
  （AIR_UP×2 作废，判据已修验 TTL=），**Air 19:52 起未醒过，MAC 不可得**；
  ②tuan ZCode WoL 任务已派即撤（DM #3→#4）；③Zjsx3 ZCode DM #2/#3 催开
  Remote Login 已发但其收不到（Air 合盖=pachat 进程冻结，7 天未 check-in）。
  守望（修后 pid=54916）继续 24h 盯真上线（TTL= 判据）。
- **★21:4x-21:5x Bonjour 定案（owner 报「开好了」后五路侦察全负）**：全网段 22 口
  扫描仅 .2(WIN)/.3(Pro)；Pro 侧**名字无关** dns-sd 浏览（_ssh+_companion-link，
  主机名是假设值从未确认，故此判据为准）全网段仅 Pro 自己；Pro arp 无 Air。
  **定性=Air 未连上家庭 WiFi**（开盖≠入网；开盖≠ZCode 自启，DM 收不到属预期）。
  双保险在守：WIN 守望 + Pro 猎手（tuan DM #5，发现 Air 任意 IP 即报）。
  等待中：owner 在 Air 终端跑 `ipconfig getifaddr en0` 回报 IP（有 IP 我直连平移，
  空输出=Wi-Fi 没连上）。产线 bot 全 DEAD=游戏未开维护期预期，与本线无关。
- **守望常驻**：tools/air_watch_loop.py（24h 窗，20s 拍 ping+mDNS 兜底，离→在线
  沿触发 ntfy AIR_UP，DM 每 10min 盯梢回音即播 AIR_DM_REPLY，到点自播
  AIR_WATCH_EXPIRED），日志 .longtask/tmp/air_watch_persistent.log。
- **★21:3x 实锤：「Air 瞬醒」全是假象（已更正，群 #124/ntfy/tuan 三通道）**：
  Windows ping 把自身「无法访问目标主机」计入已接收 → rc=0 假上线；AIR_UP×2
  （20:57/21:01）作废；-n 2 的第二包恰吃 self-unreachable，「忽通忽断」=ARP 竞态。
  判据已修（`rc==0 and b"TTL=" in stdout`，真回显才有 TTL=）并重启（pid=54916）。
  **Air 从 19:52 起没醒过；唯一解锁=owner 物理动作 A/B/C（#120）。**
- **★71542 重标（机器侧全绿，视觉销账失败）**：客户端 71427→71542 版本闸自停
  （设计内）。活体双扫描唯一定点：svc=0x862A510 / uncensor=0x862A5C8 /
  violence=0x85A6F64（统一 +0x49000 交叉自洽）。五文件改毕重编译零错，备份
  backups/20261219-71542/。销账失败定案=出生 759ms 竞速真根因（STORE_RVA=
  0x30DA29，写集不扩、堆无第二对象，xref 实证）；NOP 判死（内核反篡改锁
  0xC0000045）；替代已落地=出生重试窗 500ms×40 + svc 通道 2ms→30-60µs
  （commit cb0d2f1）。挂起等 owner 视觉销账。
- **★战斗线解锁（23:0x）**：fa-bridge-7 /reload 成功（FAVER✓ FAERR=ok✓，392
  secret 雷清零）。战斗实弹只剩用户打一场 + fa_watch 差分对照。
- **★M4 管线级验收全过**（hangrun_m4d.jsonl）：12 记录/10 executed；Ctrl+F12
  干净停机；fallback 6/12 全=网关 400 兜底；PBPOS 净位移 ~2.3 + 桥接保持实证。
  三根因闭环：scancode 不可见→补 wVk；venv 被拦→PYTHONPATH 桥跑 run.py；
  grace 掐死→补丁 12s + handoff_release_keys=[]。
- **发射模板（M4 所有发射照抄）**：
  `$env:PYTHONPATH='D:\tdsh\lumine2\client;D:\tdsh\lumine2\client\.venv314\Lib\site-packages'`
  + MODEL_API_URL=http://127.0.0.1:8765 + LUMINE_BG_INPUT=0 →
  `I:\Python314\python.exe run.py --game wow_test_cn ...`（Start-Process 分离+重定向）。
  模型短板=速度 1.2-3.2s/步 + 脱困弱（提示词已对症）；真练级需 Lumine2 官方 server。
- M5-B2 双会话按用户裁决收档（wowbot 删号、rdpwrap 回滚）；M4 前台制=现役。
- skydive 定案：借 Mars 架构，本地帧哈希/OCR 校验器=压延迟最大杠杆
  （_research/skydive_*.md ×4）。

## 当前阻塞点
1. **M4 直接跑模型**（用户说跑就跑）：驱回世界（_drive_login）→ 发射模板发射。
   约束：bot 跑时用户别碰键盘（单键盘互斥，打字顶掉 bot 按键）。
2. 用户可选（不阻塞）：RTX 40 系 16GB+（Lumine2 server 本机部署，清单见 vault）。
3. 挂起待窗口：战斗差分 / UIERR 归因 / keeper 心火豁免 / 帧哈希校验器。
   AH 线单开（owner 裁「先工程后买卖」）：v0.4.0 实测已过；工程收口=价格史归档器
   +公平价引擎+AH 会话编排器（角色常驻拍卖行已授权）+GuGuAssistant（便携版就绪，
   登录等 owner；GUGU 饿死=与 AHDriver 共享 15min CD，修复二选一待定）。

## 已结案（勿再投入）：网关 400；venv 拦截（Low IL 实锤）；M5-B2/FreeRDP；
   OpenSkydive 选型；黑帧守卫+VDD 兜底；71542 四假说（出生竞速定案）。

## 接 Air 链路（唯一主线，SOP=.longtask/air_link_sop.md）
- **链路实弹全绿**：LAN 0.30-0.38s×5 / 公网 3-10s×5；掉线 ≈1 次/9h、19s 自愈。
- **WIN↔Pro 双路全通**：LAN ssh administrator@192.168.1.2 免密 + 公网备胎（认 ntfy
  wowmac-t2s-9k3f）+ SMTP。wow线=视频群 Lead（_zFN4JBnnx4kmbVe），DM
  XMp4GlTOHftoTljJ=对 Zjsx3 ZCode 的正式通道。
- **Air 四路穷尽实锤**：不在 LAN 常驻（Pro mDNS/arp 只见 Pro）；Zjsx3 ZCode 配对
  7 天未 check-in；z.ai 网页配对 Skip 死路×2；历史端点零痕迹。
- **Air 身份**：最后在线=家庭 WiFi 192.168.1.13（Pro ~/.zcode 配对记录 sid 同源实锤）。
- **owner 三选一（#120，仍是最快解）**：A 开盖唤醒 / B 浏览器 remote/v4 Authorize /
  C 给 z.ai 验证码。任一后 5 分钟内按 SOP §6 平移全套。
- **probe 姿势**：ssh 一律 Git ssh（/d/Git/usr/bin/ssh.exe，stdin 重定向+accept-new，
  Windows OpenSSH 拉黑）；Air 侧用户 zhaozicheng@192.168.1.13 显式写（Host air
  别名指向死隧道域名）。

## 下一条具体行动
1. **接 Air（唯一主线，已定案）**：无瞬醒、MAC 不可得、WoL 已撤——行动=①守望
   TTL= 判据盯真上线（命中即 ntfy AIR_UP，20s 内）；②Zjsx3 醒后回 DM #2/#3
   即照 SOP §6 平移（22 开→Git ssh 直连；22 关→其侧开 Remote Login）；③**owner
   三选一（#120：A 开盖/B Authorize/C 验证码）仍是唯一主动解锁，催而不代**。
2. **71542 反和谐**（挂起等 owner）：视觉确认即销账；仍和谐→另行请示。
3. **M4 前台跑模型（用户令发射即执行）**：_drive_login 驱回 → 发射模板。
4. **战斗实弹差分**：fa_watch 挂着，用户打完整一场对照 21:1x 基线读三待验点
   （FATRG do= 明文性 / FASPCD !rS / FADOTSECS 语义）。
5. 模型升级线：Lumine2 官方 server；盯 skydive Windows 适配器（SendInput 路线）。
6. 挂起欠账：pbread 锚槽/build_anchors.json 71542 重标（产线启用前必做）；
   D:\↔J:\ junction 双视图根因（低优）。
7. 收工例行：verify-longtask exit 0 + commit。

## 验收方法
- 例行：prod_status.py PASS / verify-longtask.ps1 exit 0（必须 pwsh）/ pytest tests -q 全绿
- Route A M4：hangrun_m4*.jsonl 步数>0 / fallback 比例 / PBPOS 位移 / Ctrl+F12 可停
- 反和谐：uncensor_truth.py exit 0（内存）+ _uncensor_check.py violence=2
- FA 桥：战斗差分=fa_watch 抓整场 + 三待验点对照 21:1x 基线

## item 8 执行协议（71542 销账会话照抄）
手工 `python -X utf8 tools/_attach_pin.py`（--gens 96，防 45min 链污染证据簇）→
`frame_hash_watch.py --once --save` 目视验窗 → `--watch` 3s/拍落 JSONL 对照 →
pin_autowatch v0 影子在守（observe-only，攒 2-3 局报 Claude 转正）。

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
- 输入判据铁律：PBPOS 位移判输入必防顶墙混淆，用 turn_w 免疫墙探针；判位移看
  jsonl 的 action_input_grace_ms + PBPOS 组合，别单看一次读数。
- ssh 探测统一 Git ssh：`/d/Git/usr/bin/ssh.exe -T -o BatchMode=yes -o
  ConnectTimeout=15 -o StrictHostKeyChecking=accept-new -i ~/.ssh/id_ed25519
  -p <PORT> <user>@<host> '<echo>' </dev/null`（必带 stdin 重定向）。
- 每步 commit（含失败记录）；不信交接文字，用 verify 实测复核。
