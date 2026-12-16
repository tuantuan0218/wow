# 当前长程任务：71346 产线自动循环（CD 真值 → 施法决策 → 零空按）+ Route A 大模型玩魔兽

> 快照式 current.md（v6，2026-12-16 08:2x：**M1/M2 销账**——pbread 71427 重标 +
> 键盘移动 PBPOS 位移铁证；主线切换=**大模型端到端实测（M4）**进行中。
> 单活节=本文件；历史见 `.longtask/archive/` 与 progress.md。

## 最终目标
① WoW 产线稳定自动循环（CD 真值→PBRotate→dot_autopress→keeper，用户零空按）；
② Route A：大模型（Lumine2 视觉大脑）接管 Wow 角色自主玩（M1✅ M2✅ M3=视觉导航
   简化✅ M4 端到端）。

## 当前状态（2026-12-16 08:2x：pid=17160 在世界；Lumine2 管线全通，待发射）
- **★M1 ✅（06:1x，progress.md 详录）**：pbread 重标 71427——L 主 VM 槽=0x817f7b8
  （find_l2 全内存扫描 6.63GB/27s 实证）；usage=0x57059c0 / lea=0x2be6c07 /
  real=0x2be66f0；build_anchors.json 新增 1.60.1.71427 节（备份
  tools/_bak/anchors_20261216_061314）；PBVER=v10.9-succt2 / FAVER=fa-bridge-6 /
  PBPOS 坐标全可读。**API=read_string(name)，无 read_global。**
- **★M2 ✅（07:5x）**：keybd_event W 1.5s → PBPOS X 2302.50→2311.70（+9.2 单位
  ≈步行速度）。「键盘被屏蔽」系显示拓扑抖动误判；稳定拓扑 keybd_event 完美工作。
  移动通道=keybd_event（无需 CTM/Detour）；**M3 简化为视觉导航**（模型看画面→按键）。
- **Lumine2 管线全通（02:4x，D:\tdsh\lumine2\.longtask\current.md）**：
  stub e2e GREEN；真大脑在环 GREEN（tuan_adapter→网关 qwen3.8-27b 视觉模型，
  SEND_IMAGE=1 passthrough，真实 46KB 帧上送，模型自主出合法动作块，3 步全
  executed）。本机三坑已修（WGC→GDI/mss 回退/进程枚举窗口优先+pid 点查/前台锁
  ALT 回退）。适配层三修（图必须带 text 分片/max_tokens 1600/降级去图）。
- **发射台就绪（08:2x 实测）**：client/prompts/games/wow_test_cn.txt（含按键
  说明+卡住脱困守则）；tools_stub/start_agent.cmd（adapter:127.0.0.1:8765
  assisted 监工 + run.py --game wow_test_cn --start-delay 10 --max-steps 0）；
  tools_stub/.env=网关+sk+qwen3.8-27b。8765 端口空闲、无旧 adapter 进程。
- 前情（反和谐 71427 全链已销账，12-16 00:5x）：pin 双断链修复（WriteViolence2
  VPEx 重写 + --handle 继承链 + _attach_pin.py），自接力 27472 实证存活+用户
  「好用的」视觉确认。桌面入口日常双击即用；再失效先看 _pin_cs.log 尾部
  （err=5/998 即客户端又更新或保护加码，按 12-15/12-16 流程重标）。
- FABridge fa-bridge-6 已生效（PBPOS 坐标导出）；FA 桥待验点见 progress.md。
- 终端弹窗已修（12-15 04:16 实证）；SIO 线已终结（用户裁定不买卡密）。
- 历史关键结论（仍有效）：CD 真值=ActionButton7Cooldown 帧直读+施法回执账
  （infer_cd_left）；DoT 真值=PBRDotSecs 回执账；键 5=灭翻页宏；出生期挂 pin
  必崩；cd_channel 负缓存 TTL 脱战 60s/战斗 10s 战斗边沿清。

## 当前阻塞点（需用户在场/实弹）
1. **大模型端到端（进行中）**：run.py 前台模式会真操作角色（键盘注入）。
   发射后验证：execution_data\hangrun_*.jsonl 步数增长 + tuan_adapter_log.jsonl
   fallback 比例 + PBPOS 位移 + 用户视觉确认。Ctrl+F12 全局热键可停。
2. 模型天花板已知：qwen3.8-27b 通用 VL 慢动作（1.2~3.2s/步 vs 200ms 要求），
   单步决策可看，连续战斗操作受限；真练级需 Lumine2 官方 server（待 SM89+/16GB
   GPU 硬件信息）。
3. 战斗实弹（旧产线）：用户打一场→combat_acceptance.py + fa_watch 战斗实测
   （fa-bridge-6 待验点：FATRG do= 明文性/FASPCD !rS/FADOTSECS 语义）。
4. UIERR 归因提案 / keeper 心火豁免前台复现 / AHDriver v0.4.0 实测——挂起待窗口。

## 下一条具体行动
1. ★大模型玩魔兽端到端（goal-7f7885b9）：pbread read_string 验证 PBPOS →
   分离启动 adapter + run.py（复刻 start_agent.cmd 环境变量，日志重定向
   tools_stub\e2e_*.log）→ 轮询 jsonl/adapter log → PBPOS 位移对比 →
   回写 progress.md + commit。
2. 战斗实弹与 fa-bridge-6 待验点：等大模型实测告一段落再排。
3. 收工：verify-longtask exit 0 + commit。

## 验收方法
- 例行：prod_status.py PASS / verify-longtask.ps1 exit 0（**必须 pwsh 跑**，
  PS 5.1 中文判据假红）/ pytest tests -q（当前 230）全绿 + preflight 绿
- Route A M4：execution_data jsonl 步数>0 且 executed；tuan_adapter_log.jsonl
  fallback 比例；PBPOS 前后位移；Ctrl+F12 可停
- 反和谐：uncensor_truth.py exit 0（内存）+ _uncensor_check.py violence=2
- FA 桥：fa_watch.py（FAVER=fa-bridge-6）；/reload 后必须验版本串
- 终验：用户体感「模型在操作角色」

## 恢复顺序（新会话照做，勿依赖聊天记忆）
1. `AGENTS.md` → 本文件 → `progress.md -Tail 150` → `tools\verify-longtask.ps1`
   →「下一条具体行动」。
2. `D:\tdsh\lumine2\.longtask\current.md` 是并行线（Lumine2），游戏窗口冲突
   由本文件协调。
- 历史全文：`.longtask/archive/`；第二大脑交接 `02-Projects/wow-*.md`（独立 git）。

## 硬约束/铁律（违者返工）
- 不写 C 盘；不做计划任务/启动项/服务/WMI；删除/覆盖前备份到 `tools/_bak/`。
- 改插件两步走：repo(game_addons) → 部署 Interface\AddOns → 升版本串 → /reload。
- 客户端更新 = 全部硬编码偏移失效：pin 三 RVA + pbread 锚槽 + `.data` 偏移都要重标。
- 长命令 Start-Process 分离 + 重定向；前台只跑 ≤10s 短命令轮询产物。
- 战斗中 PBGCD 派生信号不可靠 → CD 以本地回执/拒绝文本/毫秒节拍为真值。
- FABridge 铁律：纯读+导出，绝不施法/改宏/写 SavedVariables，不碰 Private.regions。
- keybd_event 需前台（窗口不能最小化）；Git Bash 发键必须 MSYS_NO_PATHCONV=1。
- 每步 commit（含失败记录）；不信交接文字，用 verify 实测复核。
