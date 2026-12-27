> STATUS: DESIGN-SNAPSHOT(2026-12-27 · 基于 main@a38d373 · 现役状态以 tools/README.md + .longtask/current.md 为准)
> OWNER: tuantuan0218
> DATE: 2026-12-27

# WOW 产线纯视觉重构 · 方案总纲（Plan）v1.1

> 2026-12-27 · lead 整合七线研究（vision-arch⏳ / cu-bridge / keymux-unify / acceptance / repo-sync / red-team / lumine-m4）。
> 证据底账：evidence.md（行号铁证）。研究附件 7 份见 方案工作区。
> 配套：PRD-v2.md（需求条目）/ acceptance.md（验收规则全集）/ repo-sync.md（仓库同步执行）。
> 状态：v1.2——七线全部定稿（vision-arch 落地：TruthPanel 新帧 + 色块协议 v2 + TruthBus + M0-M3）。

---

## 0. 一句话结论

产线当前是「决策层能用、执行层靠人补位」的半自动：真值层死于 RVA 失效、computer use 桥十处违铁律、五个发键方三个裸奔。重构方案 = **插件+色块网格读层重构（条件 GO，过 E1/E2 两道前置实验即开工）+ pbread 对拍审计层（必选项）+ 桥 v2 按已验证配方重写 + keymux 注册表化统一五方 + 八层机检验收**，写层（flash_tap 等）本期不动，每线独立可回滚。

**红队总裁决先行**（red-team.md）：
- 历史证伪的是三个子路线，不是「视觉」：①纯外识别（永久 NO-GO，secret 机制锁死）②色块网格决策链（**条件翻案**，死因全部有工程对策）③色格门禁层（全史拦截 0 次，重做必须过错读率门槛 E5）
- 色块网格的唯一结构性价值 = **secret 机制下机密真值经 SetText 透传上屏的唯一合法管道**（PixelBridge.lua:2-7）
- 纯视觉失效模式=静默错读（错值当真值），RVA 失效=读不到（fail-closed）——**视觉路线必须自带 pbread 对拍审计层**，这是 RVA 路线不需要的额外税，也是必选项的原因
- 「纯视觉=降封号风险」论点废弃：封号主轴=服务端行为模式判定，风险预算投发键侧（聊天闸/前台策略/节流）

## 1. 问题总清单（证据见 evidence.md）

| # | 问题 | 严重度 | 现状证据 |
|---|---|---|---|
| P1 | 71542 客户端更新 → pbread 8 硬编码 RVA 全失效，活体读停摆，产线 DEAD | P0 | pbread.py L71 _ANCHOR_RVAS，锚对应 70959-71427 |
| P2 | computer use 桥（bridge.ps1 104 行）十处漏洞 | P0 | C1-C10 全证实（cu-bridge.md §一） |
| P3 | 五个发键方三个裸奔（AHDriver 真钱/bridge/ah_interact），互吞键互占 GCD | P0 | keymux-unify.md §0 实锤表 |
| P4 | 「全自动」实为半自动：施法键 R 由用户手按 | P0 | pixelbridge.py:1660-1666 自证 |
| P5 | 安全门名存实亡：COMBAT 门禁双 bug 恒失效；色格门禁全史拦截 0 次 | P1 | 审计 0b-A-0；ledger:1502 |
| P6 | 协作互踩 + 会话注入前科 + 三份现役清单互斥 | P1 | 系统体检 §7；repo-sync.md §2 |
| P7 | 返工率 26%，根因「缺乏快速本地验证回环」 | P1 | 三分类 §6.2 |
| P8 | 模型层慢（1.2-3.2s/步，fallback 40s/步）脱困弱 | P2 | current.md:48；progress.md:3538-3551 |
| P9 | 文档铁律与产线代码打架（CONTRACT:217 要求 PrintWindow，grab() 实用 mss） | P1 | red-team D2 澄清 |

## 2. 总架构（四件套关系）

```
                    ┌────────────────────────────────────────────┐
                    │  真值层（纯视觉主读 + pbread 对拍审计）        │
                    │  PixelBridge.lua(游戏内) ──编码──> 屏幕色块区  │
                    │  PrintWindow/ddagrab/WGC 三通道截屏 → 解码    │
                    │  E1 战斗可读白名单 + 校验和格 + 心跳格          │
                    │  fail-closed：读不到→拒发不猜；错读→pbread 抓   │
                    └──────────────┬─────────────────────────────┘
                                   │ buff/CD/坐标/聊天框/战斗态/HP
              ┌────────────────────┼──────────────────────┐
              ▼                    ▼                      ▼
   ┌─────────────────┐   ┌──────────────────┐   ┌─────────────────┐
   │ 快脑 auto 循环    │   │ 慢脑 Lumine2 模型  │   │ keeper/AH 线     │
   │ 毫秒战斗循环      │   │ 秒级语义/导航/脱困  │   │ ah_session 等    │
   │ prio=1           │   │ prio=3            │   │ AH 独占 prio=0   │
   └────────┬────────┘   └────────┬─────────┘   └────────┬────────┘
            └───────────────┬─────┴──────────────────────┘
                            ▼
              ┌──────────────────────────────────┐
              │ keymux v2 注册表（prio 0-3 分级）   │
              │ 战斗不让模型插手=互斥层天然实现      │
              │ 聊天框污染闸 + AH 真钱独占窗        │
              └───────────────┬──────────────────┘
                              ▼
              SendInput/PostSender（扫描码+返回值必查）
                              ▼
                        WoW 客户端
   ─────────────────────────────────────────────────
   验收：preflight v2 八层（acceptance.md）+ CI 每日 L2/L3
```

**设计公理**（继承既有铁律 + 红队修正）：
1. 截屏必须 PrintWindow(PW_RENDERFULLCONTENT) 主 + ddagrab/WGC 备，**禁 mss/CopyFromScreen**（CONTRACT §7；先修复文档与代码打架——grab() 换通道，E2 矩阵先行）
2. 注入按键前判前台==Wow，fail-closed（AGENTS.md:21）
3. 协调层（keymux/账本/闸）只记账不持锁，永不拖垮主流程
4. 真值读不到 → 拒发不猜；0/--/999 不得当有效值（secret 三态白名单，E1 产出）
5. 每个动作一行结构化回执 + jsonl 账本，回执必须被消费（latency_goal「拒绝原因通道从未被消费」教训的制度性修复）
6. 视觉值只做重同步源，本地推定保留仲裁（CONTRACT:152-157 既有语义）
7. 模型（VisionLM）永不进 150ms 产线控制回路；模型是秒级慢脑（M5 线）

## 3. 各线方案要点（详情见各自附件）

### 线 A · 真值层纯视觉化（vision-arch.md 定稿 + red-team.md 裁决）
- 核心回路：**游戏内插件编码 → 屏幕色块区 → Python 截屏解码**。不走「识别游戏画面」：新建 `TruthPanel.lua`（TOOLTIP 层、SetIgnoreParentScale 固定物理像素、常显不可拖），线性包 4×5=20 数字格（1 CAL + 12 控制 + 5 直通 + 2 备用）+ 参考色卡行 + 四角 fiducial
- 协议 v2：定长数字帧 + 帧序号 seq + t_game_ms + **CRC16** + 三态（VALUE/UNAVAILABLE(MISSING)）+ 每字段年龄 TTL（控制类 250ms 过期 fail-closed）；0 只有显式数字 0 才有效；`--` 永不换算 0
- 抗漂移：参考色卡（黑/灰阶/白/三原色）逐通道拟合 + LUT + 运行期每 10s 复验；夜间模式/HDR/ICC 实测为 M0 必过门
- 抗遮挡：每格背景色门 + 关键字段双份 + 50Hz 时间多数投票
- 三通道采集：PrintWindow(PW_RENDERFULLCONTENT) 主 → PW_CLIENTONLY → 兜底并标 source；50Hz 单线程；稳态只 BitBlt 面板 ROI（276×146）
- 延迟预算：渲染≤25ms + 采集 p95 15ms + ROI 0.5ms + 解码 2ms + 总线 0.3ms ≈ p95≤43ms，硬顶 150ms
- 带宽：19 格 ≈ 379 bit/帧 × 50Hz = 18.9 kbit/s，决策 4Hz 有效 1.5 kbit/s——**带宽不是瓶颈，可靠性才是**；20 格够用（12/13 格不够装）
- 对接：grab()/decode_screen()/run_auto 签名不变（legacy_vals 适配器零改动可读）；新 tools/vision/ 包 9 模块 + truthd 守护进程 + truth_calibrate/truth_selftest
- 失效检测：health.py 矛盾检测（动作后果 vs 解码真值：NO_ACK 连续 3 次→SUSPECT_SENSOR 先怀疑解码/遮挡）；降级阶梯 A 主路→B 字段级→C 整层 fail-closed 停手→D pbread 只读备胎（需重标）
- 覆盖不了（保留内存/shellcode）：<20ms 时序通道（flash_tap 21ms 窗口）、反和谐真值、无 API 表面的服务端真值——**secret 运算不是障碍**（数值原样上屏，Python 侧做运算）
- 里程碑：M0 校准台（纯观察零按键）→ M1 静态真值（脱战对拍 100%）→ M2 动态真值（战斗 0.25s 拍全字段）→ M3 闭环（30 分钟 soak，nxt→键 p95≤150ms）
- 附录 B：M0 必须先现场验证 6 个假设（PrintWindow 遮挡态真内容 / SetIgnoreParentScale 物理像素 / _G.PBR* 71542 语义 / GetCooldownTimes 明文 / TOOLTIP 不被盖 / 50Hz CPU <10%）
- 红队前置实验（开工门槛）：**E1 战斗可读真值白名单** + **E2 截屏四通道×五场景矩阵** + **E12 CONTRACT 视觉重启版重写**（文档铁律与 grab() 打架先裁决）
- pbread 对拍审计层：重标锚槽恢复（工具链当夜闭环先例），专职抓静默错读，不做主读层

### 线 B · bridge v2（cu-bridge.md，定稿）
- C1-C10 全证实；v2 = PrintWindow 眼 + SendInput 手 + PID 锚定 + 前台判据链（默认拒绝，-fg 显式抢+复核）+ keymux 接入 + jsonl 账本 + 剪贴板中文 + DryRun 套件进 preflight
- 向后兼容全保留，输出默认 JSON + BRIDGE_V1_OUT=1 灰度双读
- 残余风险三条已列对策（单键盘共享/黑帧/来源二进制拦截换宿主预案）

### 线 C · keymux v2（keymux-unify.md，定稿）
- 注册表 entries[] + prio 0-3（真钱独占/战斗/buff/工具）+ 兼容镜像（v1 读者零影响）
- 聊天框污染闸：真值 A=插件 CHAT 格（纯视觉，与线 A 共用基础设施）/ B=像素特征回退；fail-closed
- AH 真钱独占窗：ExclusiveSession+心跳+hard_cap 三层防忘关；构造性无死锁（账本非锁）
- 迁移 Phase 0-3 各自可回滚（KEYMUX_V2=0 一键回退）
- 与 red-team D10 的关系：keymux 是**闸口记账**不是发键配方重构，flash_tap/PostSender 配方原样保留——不冲突

### 线 D · 验收体系（acceptance.md，定稿）
- 八层验收 × 五条设计原则；13 个新命令；preflight v2 L0-L4 分层；GitHub Actions（ubuntu 离线 + self-hosted windows 每日 L2/L3）
- 三大风险内建对策（名义绿→故障注入孪生/标定漂移→drill fixture/回执伪造面→世界状态证据链）
- 每条规则必须附「验证命令 + 期望退出码」（repo-sync 落位要求）

### 线 E · 模型侧配套（lumine-m4.md，定稿）
- 现状：1.2-3.2s/步 + fallback 40s/步（HTTP 400 兜底）+ 脱困弱七模式；真实瓶颈范式迁移自快脑 L4：拒绝原因通道从未被消费 → 回执强制消费制度
- wow.obs.v1（帧+真值混合观测：像素管世界、真值管状态、5Hz 快照、帧哈希 prev_same 跳步、gaps/stale/事件流）
- wow.act.v1（11 意图枚举 + V1-V7 前置校验全部下沉桥 + 禁用清单：点击世界坐标/宏注入/不可逆动作）
- 延迟预算 ≤1.5s：感知 105ms（ROI+JPEG q80+下采样）/上传 150ms/推理 1000ms（跳步+短输出+修 400）/动作 50ms
- 脱困 L0-L5 分级（L0/L1 桥自动不占模型步；L4 回城二次确认；L5 停机告警）
- M5 评测：5 场景×N=5、成功率 ≥60%、连续 ≥10min、p50 ≤1.5s、脱困恢复 ≥70%、合规 0 透传
- 慢脑×快脑仲裁：combat=true+tgtexist → auto 全权（模型 cast 被 KEYMUX_BUSY 天然拒绝）；takeover/yield 显式切换，抖动 ≤2 次/分钟
- 落地顺序 M5.0-M5.5（M5.0=依赖桥 v2+keymux v2+门禁接入）

### 线 F · 仓库同步（repo-sync.md，定稿+实测）
- 落位：`docs/plan/2026-12-27-纯视觉重构/` 6 件（README/PRD/vision-arch/cu-bridge/keymux-unify/ACCEPTANCE）+ 根 README「方案档案区」+ current.md 顶部点名
- 三清单收敛裁决：tools/README=组件现役唯一 / current.md=任务快照唯一 / 三分类审计降级 ARCHIVED；根目录封禁新增真相类 md
- 防债：STATUS/OWNER/DATE/LAST-REVIEW 元数据 + 每月对账 7 项 + check_doc_debt 机检伪代码
- 通道：A(clone push，dry-run 实测当前 SSL timeout)→ **B(Contents API，当前唯一可靠)** → C(Git Data API 批量原子)；S0 隐私红线 6 类 grep 机检；凭据只走环境变量/gh keychain
- 同步后：issue #3 广播 + 三张任务卡（cu-bridge 评审/keymux 落地/ACCEPTANCE 逐条跑）

## 4. 执行路线图（依赖排序，红队前置实验插队）

```
Phase -1（开工前置，1-2 天）★红队门槛
 ├─ E1 战斗可读白名单实验（木桩插桩全 API 探测）
 ├─ E2 截屏四通道×五场景矩阵（tools/_cap_matrix.py）
 └─ E12 CONTRACT 视觉重启版重写（文档第 0 步，三侧同 commit）
Phase 0（零行为变更，全部可并行）
 ├─ B: bridge v2 重写 + DryRun 套件 → preflight 挂 bridge 段
 ├─ C: keymux.py v2 注册表（兼容壳）+ kmcli + 竞态自测
 ├─ A: M0 校准台（capture-check/calibrate verify 工具链）
 └─ D: preflight v2 分层 + doc_gate + CI workflow 落地
Phase 1（闸与标签）
 ├─ C: keeper 聊天闸+降级策略；pixelbridge prio 标签+prio0 拦截
 ├─ A: M1 静态真值（E1 白名单驱动的格位表落 CONTRACT）
 └─ D: gate_liveness 门禁自证活 + receipt_audit 回执账本
Phase 2（桥切换 + AH 独占窗）
 ├─ B: bridge v2 真机验收 7 项 → 旧 bridge 下线进 _bak
 ├─ C: ah_session ExclusiveSession + 插件 CHAT 格实弹
 └─ A: M2 动态真值（战斗态/CD/buff 全格）+ E3/E5 场景实测
Phase 3（闭环）
 ├─ A: M3 纯视觉闭环跑通 + pbread 对拍审计层上线
 ├─ E: M5.1 观测协议 + M5.2 动作收紧
 └─ D: 每日 L2/L3 CI 定时 + 发版门禁生效
Phase 4（模型达标）
 ├─ E: M5.3 延迟达标（p50≤1.5s×30min）+ M5.4 脱困库（置墙 10 恢复 7）
 └─ E: M5.5 全场景评测 + 脱敏回帖协作中心
Phase 5（仓库与协作固化）
 ├─ F: S0 → 通道 B → issue 广播 → 三张任务卡
 └─ G: 协作纪律升级（文件写入锁/机型断言/Issue 模板强制字段）
```

## 5. 验收总则（摘要，全集见 acceptance.md）

- 每次代码改动：`python tools/acceptance_run.py --tier L1` 60s 内红/绿；绿才碰游戏
- 产线启动前：last_run.json ≤24h 且 tier≥L3 绿
- 每场战斗后：e2e_battle_check（零空按/零双按/p50≤400ms/p90≤900ms）
- 客户端更新日：client_update_drill（DPI/主题/分辨率三变体）绿才恢复产线
- 门禁必须「自证活」：故障注入证明门禁能变红，否则视为门禁不存在
- 视觉层专项：E5 错读率 <0.1% 单独计量（错读比失败更毒）；E6 插件失联 3 拍内 fail-closed 零盲按

## 6. 风险登记册

| 风险 | 等级 | 对策 | 状态 |
|---|---|---|---|
| secret 机制锁死视觉真值上限（D1） | P0 | E1 白名单先行；三态标注；999/-- 拒绝消费 | 前置实验排程 |
| 截屏通道历史事故最密集（D2/D3） | P0 | E2 矩阵先行；三通道分层+黑帧守卫+VDD 兜底；窗口禁最小化用遮挡 | 前置实验排程 |
| 静默错读（视觉特有失效模式，D9） | P1 | 校验和格+pbread 对拍审计层+E5 错读率门槛 | 已入设计基线 |
| 插件单点依赖（D7） | P1 | 心跳格 fail-closed+grid-retire-2 恢复机制+明文降级声明 | 已入设计基线 |
| 标定漂移=纯视觉命门 | P1 | client_update_drill fixture+CAL_MISSING 语义区分 | 已内建 |
| PrintWindow 黑帧/来源二进制拦截 | P1 | 显式报错+换宿主预案（cu-bridge §9） | 已内建 |
| 模型 fallback 40s/步（HTTP 400） | P1 | M5.3 修 400 形态+跳步+ROI | 已排程 |
| 网络不稳（clone/api 间歇 reset） | 环境 | repo-sync 三通道降级矩阵+幂等重放 | 已实测（通道 B 唯一可靠） |

## 7. 仓库同步（执行方案见 repo-sync.md）

- 文档落位：docs/plan/2026-12-27-纯视觉重构/（6 件）+ README 方案档案区 + current.md 点名
- 通道：S0 隐私扫描 → A(clone，当前不可达) → **B(Contents API，主路)** → C(Git Data API，兜底原子)
- 同步后动作：issue #3 广播 + 三张任务卡 + 三分类审计档案化 + progress 账目

---
*v1.1 变更：吸收 red-team（三子路线拆解/E1-E7 前置实验/pbread 对拍必选/写层不动裁决）+ lumine-m4（M5 全套）+ repo-sync（通道实测）。vision-arch 落地后升 v1.2。*
