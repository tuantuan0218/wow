> STATUS: DESIGN-SNAPSHOT(2026-12-27 · 基于 main@a38d373 · 现役状态以 tools/README.md + .longtask/current.md 为准)
> OWNER: tuantuan0218
> DATE: 2026-12-27

# 纯视觉重构方案组（2026-12-27）

只读全面审查 → 七线并行深研（lead + 6 研究员）→ 方案/PRD/验收规则三件套。全部结论带行号证据；设计时点快照，非现役状态。

## 文件清单

| 文件 | 一句话定位 |
|---|---|
| `PLAN.md` | 方案总纲 v1.2：四件套关系、四线要点、Phase -1~5 路线图、风险登记册 |
| `PRD.md` | PRD v2.1：需求条目 A0-A10/B1-B9/C1-C6/D1-D8/E1'-E6'/F1-F6 + 里程碑 + S1-S8 顶层判据 |
| `ACCEPTANCE.md` | 验收规则体系 v1：八层 × exit code 契约，13 个新命令 + preflight v2 L0-L4 + CI 编排 |
| `vision-arch.md` | 线 A 定稿：TruthPanel 新帧 + 色块协议 v2（CRC16/三态/色卡）+ TruthBus + M0-M3，p95≤43ms |
| `cu-bridge.md` | 线 B 定稿：bridge.ps1 十条指控 C1-C10 全证实 + bridge v2 重写规格 |
| `keymux-unify.md` | 线 C 定稿：五发键方注册表 v2（prio 0-3）+ 聊天框污染闸 + AH 真钱独占窗 + Phase 0-3 迁移 |
| `red-team.md` | 线 G 对抗审查：三子路线拆解、15 死穴、E1-E12 前置实验、go/no-go 分级（条件 GO） |
| `lumine-m4.md` | 线 E 定稿：wow.obs.v1/wow.act.v1 schema、V1-V7 校验、脱困 L0-L5、M5 评测、慢脑×快脑仲裁 |
| `repo-sync.md` | 线 F 定稿：文档落位、三清单收敛裁决、三通道同步矩阵、防文档债机制、隐私红线 |
| `evidence.md` | 行号铁证底账：C1-C10/发键五方/pbread RVA/tap_skill 自证/COMBAT 门禁 |

## 一句话结论

产线当前是「决策层能用、执行层靠人补位」的半自动：真值层死于 RVA 失效、computer use 桥十处违铁律、五个发键方三个裸奔。重构 = 插件+色块网格读层重构（条件 GO，过 E1/E2 前置实验即开工）+ pbread 对拍审计层（必选）+ 桥 v2 按已验证配方重写 + keymux 注册表化统一五方 + 八层机检验收；写层（flash_tap 等）本期不动，每线独立可回滚。

## 开工门槛（红队裁决）

E1 战斗可读真值白名单 + E2 截屏四通道×五场景矩阵 + E12 CONTRACT 视觉重启版重写——三实验绿才动产线代码。
