> STATUS: DESIGN-SNAPSHOT(2026-12-27 · 基于 main@a38d373 · 现役状态以 tools/README.md + .longtask/current.md 为准)
> OWNER: tuantuan0218
> DATE: 2026-12-27

# WOW 项目 PRD v2 · 纯视觉重构（2026-12-27）

> 版本链：PRD v1（只读全面审查，桌面版）→ **PRD v2.1（本文）**。
> v1 回答「现在到底是什么问题」；v2 回答「要什么、怎么验收、什么顺序」。
> 配套：PLAN.md（方案总纲 v1.1）/ acceptance.md（验收规则全集）/ evidence.md（行号铁证）/ 7 份研究附件。
> 仓库同步落位：docs/plan/2026-12-27-纯视觉重构/PRD.md（STATUS: DESIGN-SNAPSHOT）。

---

## 0. 产品定位与目标（不变项）

**产品**：WoW 无限私服（build 71542）自动化产线 + Route A 大模型自主游戏。
**本期总目标**：真值层换纯视觉主读（摆脱硬编码 RVA 对客户端版本的依赖）+ pbread 对拍审计、computer use 桥换可验收实现、五发键方统一互斥、验收规则机检化——完成后产线从「半自动（人补位按 R）」迈向「可无人值守长跑」。

**成功判据（顶层，全部可机检）**：
| # | 判据 | 目标值 | 验证命令 |
|---|---|---|---|
| S1 | 真值链对客户端更新免疫 | 更新日仅重标定（≤30min）恢复产线 | client_update_drill 绿 |
| S2 | computer use 桥零铁律违反 | preflight bridge 段绿（C1-C10 断言全过） | acceptance L1 |
| S3 | 五发键方零互踩 | 并发对撞 10 分钟零吞键零死锁 | keymux_contract + 对撞 pytest |
| S4 | 战斗闭环零人补位 | 真机连续 10 场，R 键 100% 自动，零空按零双按 | e2e_battle_check |
| S5 | 改动验证回环 ≤60s | 任何提交 60s 内红/绿 | acceptance L1 计时 |
| S6 | 文档=门禁输入 | 清单收敛唯一事实源，过时即红 | doc_gate |
| S7 | 视觉错读率（red-team 门槛） | <0.1%（错读≠解码失败，单独计量） | E5 场景实测 |
| S8 | 模型步延迟与脱困 | p50 ≤1.5s；脱困恢复 ≥70% | M5 评测集 |

## 1. 需求条目（P0>P1>P2；✅=研究定稿）

### A 线 · 纯视觉真值层（red-team 裁决 + vision-arch ⏳）
| ID | 需求 | 优先级 | 验收 |
|---|---|---|---|
| A0 | **前置实验 E1**：战斗可读真值白名单（木桩插桩全 API pcall 探测→三态表） | P0 ★开工门槛 | 白名单表产出+评审 |
| A0' | **前置实验 E2**：截屏四通道×五场景矩阵（PrintWindow/BitBlt/ddagrab/WGC × 前台/遮挡/最小化/断连/拔显示器） | P0 ★开工门槛 | 每格 60 帧 mean>10 且 CAL 命中 |
| A0'' | **前置 E12**：CONTRACT 视觉重启版重写（文档第 0 步，三侧同 commit，修复铁律与 grab() 打架） | P0 | contract/selftest/pytest 三绿 |
| A1 | 插件编码→屏幕色块区→Python 截屏解码回路（secret 值 SetText 透传=唯一合法管道） | P0 | acceptance 2.2 + 1.2 |
| A2 | 色块协议 v2：CAL 独占色+色距检查+机密格 fail-closed+诱饵抗劫持+校验和格+心跳格 | P0 | 2.3 锚劫持 10 变体 + 2.4 secret 6 场景 + 校验和错读拒收 |
| A3 | 开机校准+运行时失效检测（CAL_MISSING 三态区分：未加载/遮挡/漂移） | P0 | 2.1 + 1.1/1.3 |
| A4 | 真值事件总线对接 pixelbridge auto（签名兼容） | P0 | 3.1 decision-source vision 8/8 |
| A5 | 客户端更新演练工具（DPI/主题/分辨率 + fixture） | P1 | 7.2/7.3 |
| A6 | 延迟预算：布尔/门禁量 0.2s 拍 GO；数值量降级 250ms+ 节流（不硬塞） | P1 | E4 编码预算表 + 5.2 |
| A7 | ✅ 纯视觉覆盖边界（red-team 矩阵定稿）：可行域=战斗门禁/TGTHP 斩杀/脱战 buff 缺位/PBCT 战斗 CD/心跳校验和；不可行域=部分机密 CD(999)/目标 DoT 战斗真值(需恢复 PBRTGTPAIN 类格)/坐标/失败码/反和谐 | P1 | 矩阵入 CONTRACT 附录 |
| A8 | pbread 对拍审计层（重标锚槽恢复，专职抓静默错读） | P1 | 对拍 500 拍分歧率报告 |
| A9 | ✅ TruthPanel 新帧（TOOLTIP 层常显不可拖、4×5=20 数字格+参考色卡行+四角 fiducial）+ 色块协议 v2（定长帧+seq+CRC16+三态+字段 TTL）+ TruthBus 事件总线 + health 矛盾检测 + 降级阶梯 A→D | P0 | vision-arch.md M0/M1/M2/M3 四段验收（p95≤43ms 端到端） |
| A10 | 单采集服务：truthd 守护 + 跨进程发布（UDP/mmap），替代 unlocker/keeper 各自 subprocess 截屏 | P1 | 进程表+日志核查 |

### B 线 · computer use 桥 v2（cu-bridge 定稿）
| ID | 需求 | 优先级 | 验收 |
|---|---|---|---|
| B1 | PrintWindow 截屏+黑帧检测+PMv2 线程 DPI | P0 | preflight 静态断言+真机①② |
| B2 | SendInput 40B+扫描码双填+返回值必查 | P0 | 4.1 + AST 断言 |
| B3 | 前台判据链（默认拒绝；-fg 抢+450ms 复核） | P0 | 4.3 + 真机③ |
| B4 | PID 锚定（-pid；多开 AMBIGUOUS 拒绝） | P0 | DryRun 触发 |
| B5 | keymux 接入（前 free/后 stamp） | P0 | 4.2 |
| B6 | type 中文剪贴板+双 ESC+skipped>0 判 FAIL | P0 | 真机⑤ |
| B7 | 单行 JSON 回执+jsonl 账本+BRIDGE_V1_OUT 灰度 | P1 | 账本断言 |
| B8 | DryRun 套件进 preflight | P0 | L1 |
| B9 | IsIconic+try/finally 键位保护+光标还原 | P1 | 真机④ |

### C 线 · keymux v2（keymux-unify 定稿）
| ID | 需求 | 优先级 | 验收 |
|---|---|---|---|
| C1 | 注册表 schema v2+兼容镜像（v1 零改动可用） | P0 | 10 进程并发竞态自测 |
| C2 | AH 真钱独占窗（ExclusiveSession+心跳+hard_cap） | P0 | 独占窗专项 |
| C3 | 聊天框污染闸（真值 A 插件格/B 像素回退，fail-closed） | P0 | 实弹开/关各 10 次 |
| C4 | 五方全接入（含 bridge/AHK 经 kmcli） | P0 | 各方改造清单逐项 |
| C5 | 防饿死降级+构造性无死锁 | P1 | 降级路径测试 |
| C6 | 回滚开关（KEYMUX_V2/CHAT_FAIL_OPEN） | P1 | 翻转行为断言 |

### D 线 · 验收体系（acceptance 定稿）
| ID | 需求 | 优先级 | 验收 |
|---|---|---|---|
| D1 | preflight v2 分层 L0-L4 + acceptance_run + 失败写盘 | P0 | 分层计时 |
| D2 | 门禁自证活（故障注入孪生） | P0 | 9/9 |
| D3 | 内存读清零门禁（产线文件） | P0 | 3.2 |
| D4 | 回执账本审计+世界状态证据链 | P1 | 3.3+4.4 |
| D5 | GitHub Actions CI（ubuntu+windows 每日） | P1 | workflow 绿 |
| D6 | doc_gate 三向机检 | P0 | 6.1-6.3 |
| D7 | e2e_battle_check | P0 | 5.1 |
| D8 | E5 场景错读率门（<0.1%）+ E6 插件失联 fail-closed（3 拍内停按零盲按） | P0 | red-team 门槛 |

### E 线 · 模型侧配套（lumine-m4 定稿）
| ID | 需求 | 优先级 | 验收 |
|---|---|---|---|
| E1' | wow.obs.v1 混合观测协议（5Hz 真值快照+帧哈希跳步+gaps/stale/事件流+回执强制消费） | P1 | obs 新鲜度 p95<200ms，gaps 误报<1% |
| E2' | wow.act.v1 动作收紧（11 意图+V1-V7 校验下沉桥+禁用清单） | P1 | 故障注入孪生测试 |
| E3' | 延迟达标 ≤1.5s（ROI/JPEG/流水/修 HTTP 400/跳步） | P1 | p50≤1.5s 连续 30min |
| E4' | 脱困库 L0-L5（stuck 检测+turn_w 探针+L4 二次确认+L5 停机） | P1 | 置墙 10 次恢复 ≥7 |
| E5' | M5 评测集（5 场景×N=5+成功率≥60%+连续≥10min+合规 0 透传） | P1 | report.json 全绿 |
| E6' | 慢脑×快脑仲裁（keymux prio 天然实现；takeover/yield 显式切换） | P2 | 抖动 ≤2 次/分钟 |

### F 线 · 仓库同步与协作固化（repo-sync 定稿）
| ID | 需求 | 优先级 | 验收 |
|---|---|---|---|
| F1 | docs/plan/2026-12-27-纯视觉重构/ 6 件 + README 方案档案区 + current.md 点名 | P0 | 提交后 GET 校验 sha |
| F2 | 三清单收敛（tools/README 组件唯一/current.md 任务唯一/三分类 ARCHIVED） | P0 | doc_gate 6.1 |
| F3 | 文档元数据规范+每月对账+check_doc_debt 机检 | P1 | 检查器伪代码落地 |
| F4 | 协作纪律升级（写入锁/机型断言/Issue 强制字段） | P2 | 双人协作说明 v2 |
| F5 | 同步脚本三通道（A→B→C）+S0 隐私红线 6 类+凭据不落盘 | P0 | dry-run 实测（已做：B 为当前唯一可靠通道） |
| F6 | 同步后：issue #3 广播+三张任务卡+progress 账目 | P1 | 回帖与卡可见 |

## 2. 里程碑（依赖排序，与 PLAN.md Phase 对齐）

| 里程碑 | 内容 | 出口判据 |
|---|---|---|
| **Phase -1 前置门槛** | E1 白名单 + E2 截屏矩阵 + E12 CONTRACT 重写 | 三实验绿 → 视觉线正式开工 |
| M0 校准台 | A3 + D1 分层 + B8 DryRun + C1 注册表（零行为变更） | L0/L1 绿 |
| M1 静态真值 | A1/A2 格位表（E1 驱动）+ D2/D6 门禁 | L1 全绿 + 真机静帧 12/12 |
| M2 动态真值+桥切换 | B1-B9 真机 7 项 + C2/C3 + E3/E5 场景实测 | 旧桥下线 _bak；闸实弹过 |
| M3 闭环 | A4 事件总线 + C4 五方全接 + D7/D8 + A8 对拍层 | 真机 10 场零空按零双按（S4/S7） |
| M4.5→M5 | E1'-E6' 分五步（M5.1-M5.5） | S8 达标 |
| 收尾 | F1-F6 + 每日 CI 定时 | doc_gate 绿 + push 完成 + 广播 |

## 3. 与 v1 结论的对应关系（不变，略——见 v1 §3 与 PLAN.md §1）

## 4. 风险与开放问题

| # | 风险/开放问题 | 处置 | 状态 |
|---|---|---|---|
| R1 | ✅ 纯视觉历史死穴（S1-S3） | red-team 定稿：三子路线拆解，条件 GO+前置实验 | 已裁决 |
| R2 | ✅ 真值边界 | red-team 矩阵定稿（A7） | 已裁决 |
| R3 | 标定漂移=纯视觉命门 | drill fixture+CAL_MISSING 语义区分 | 已内建 |
| R4 | PrintWindow 黑帧/来源二进制拦截 | 显式报错+换宿主预案 | 已内建 |
| R5 | ✅ 模型侧方案 | lumine-m4 定稿（E 线） | 已定稿 |
| R6 | vision-arch 未产出（线 A 细节设计） | 红队裁决已给边界；落地后升 v1.2 | ⏳ |
| R7 | 网络间歇（clone/api reset） | 三通道降级+幂等重放（B 当前唯一可靠） | 已实测 |
| R8 | HTTP 400 触发形态未定案（progress:3552） | M5.3 修前抓真/假 fallback 步 content 对比 | ⏳ 开放 |
| R9 | PBPOS 朝向通道（facing_deg）未标定 | M5.1 实弹标定 | ⏳ 开放 |

---
*状态：v2.1——A/B/C/D/E/F 六线全部定稿，仅 A 线架构细节（vision-arch）与两个开放问题待收口。*
