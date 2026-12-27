> STATUS: DESIGN-SNAPSHOT(2026-12-27 · 基于 main@a38d373 · 现役状态以 tools/README.md + .longtask/current.md 为准)
> OWNER: tuantuan0218
> DATE: 2026-12-27

# ACCEPTANCE — 纯视觉重构验收规则体系 v1（2026-12-27）

> 依据：AGENTS.md 验收段 / .longtask_current.md 验收方法 / CONTRACT.md §7 /
> tools_preflight.py 现有门禁 / 系统体检 §0+§9 / 三分类 §6.2 返工根因表 / tools_README 离线验证器。
> 目标：把"80% 返工来自缺乏快速本地验证回环"与"日志 ✓/✗ 不可信""COMBAT 门禁双 bug 恒失效"
> 三条历史教训，固化为**可机检、exit code 化、失败必留痕**的八层验收。

## 0. 总则（全部层共用）

**五条设计原则**
1. **快速回环**：任何代码改动，60s 内离线给出红/绿，绿了才准碰游戏（preflight 哲学扩容）。
2. **门禁自证活**：每条门禁必须配一条"故障注入孪生测试"——注入 bug 后门禁必须变红。
   名义活、实际死（COMBAT 双 bug 教训）视为门禁不存在。
3. **证据 > 日志字样**：✓/✗ 仅供参考；判据一律来自结构化产物（jsonl 回执、解码值、exit code），
   交叉核对口径照抄体检 §1（end_left_ms 反推施法时刻）。
4. **事实源唯一 + 机检**：文档不是"写给人看的"，是门禁输入；过时 = 红（12/13 格三度过时的终结手段）。
5. **失败也留痕**：红绿都写机器可读结果文件，多会话/协作场景只认文件，不认聊天转述。

**exit code 契约（全层统一）**
| code | 含义 | 处置 |
|---|---|---|
| 0 | 绿 | 放行 |
| 1 | 验收项失败 | 阻断（pre-commit 拒绝 / 产线禁启 / 禁发版） |
| 2 | 环境不适用 | **必须**在 gate 清单里显式声明；未声明的 2 视同 1（防"跳过=通过"） |
| 3 | runner 自身故障 | 该次运行任何项不得算绿，先修 runner |

---

## 1. 视觉采集层（截屏质量 / PrintWindow 后台 / 遮挡）

| # | 验收项 | 命令（机检） | 判据 | 时机 | 失败处置 |
|---|---|---|---|---|---|
| 1.1 | 非黑帧/非错窗/分辨率/DPI | `python -X utf8 pixelbridge.py capture-check --require-window Wow` | 退出 0；stdout `[PASS] capture ok: hwnd=0x… scale≈1.25 CAL@(x,y) bright=112 std=41`；亮度 5≤mean≤250、std>8（黑帧/纯色桌面的 std<8 判废）；窗口 class/title 含 Wow；DPI 缩放落在 ANCHOR_W/H 覆盖域（照抄 selftest 1.0~2.0 断言） | 每次采集/解码代码改动 + 产线每次启动前 + 每日 | fail-closed：产线自停（沿用 CAL_MISSING 语义），禁止换窗口猜；查 DPI 感知声明与多显示器后重跑 |
| 1.2 | PrintWindow 后台截屏（前台不抢） | `python -X utf8 pixelbridge.py capture-check --background` | 退出 0；且后台截屏与前台截屏各自 `decode_screen` 结果逐格相等（12 格全等）；采样用 `PrintWindow(PW_RENDERFULLCONTENT)`（CONTRACT §7 铁律，禁 mss） | 每次采集代码改动 + 每日 + 客户端更新 | 结果不等 → 先排除自己 bug（DPI/分层窗口），再谈"客户端变了"；红线：**禁止**为过验收改用抢前台截屏 |
| 1.3 | 遮挡场景 | `python -X utf8 pixelbridge.py capture-check --occluded` | 测试窗盖住网格区后：后台 PrintWindow 仍 12 格解码成功（遮挡不失效=后台路径健康）；若真被遮挡，必须 CAL_MISSING（fail-closed），退出 0 且 note=CAL_MISSING_BLOCKED | 每次采集改动 + 发版前 | 后台被遮挡即解不出且非 CAL_MISSING（解出脏值）→ 判 P0，停用采集层 |
| 1.4 | 采集帧留证 | 上述命令加 `--save .longtask/tmp/acceptance/capture_last.png` | PNG 落盘 + 末次解码 JSON 可复查（体检纪律：探针产物落 D:\agents\tmp 同级约定目录，不进 git） | 每次运行 1.1–1.3 | 留证失败按 code 3 处理 |

## 2. 解码层（标定 / 锚劫持 / 每格精度 / secret 降级）

| # | 验收项 | 命令（机检） | 判据 | 时机 | 失败处置 |
|---|---|---|---|---|---|
| 2.1 | 标定验收（CAL 自检） | `python -X utf8 tools/calibrate.py verify --calib config/calib.json` | 退出 0；`CALIB VERIFY PASS (12/12 cells, max dist 3)`：F10 取色得到的调色板与 CELLS bg 色距 ≤ 容差；CAL 校验格解码必得 `"0123456789"`；calib.json 带版本+哈希入库 | 每次 F10 取色后 + 产线启动前 + 每日 | 失配 → 重取色；取色三次仍红 → 走 7.2 客户端更新演练 |
| 2.2 | 合成帧全格对拍 | `python -X utf8 pixelbridge.py test` | 退出 0；`[PASS] n/n fields all decoded correctly`（synth_image 真值逐格相等）；附带三段既有断言全过：decoy 诱饵品红块（像素数>CAL）不漂移、纯诱饵帧仍 CAL_MISSING（fail-closed）、字形≠10 不误判 | 每次解码/标定改动，挂 pre-commit | 任何一格 mismatch → 回滚或修复后才准 commit；禁止调容差糊弄 |
| 2.3 | 锚劫持回归（合成劫持图） | `python -X utf8 pixelbridge.py test --hijack`（在 cmd_test 基础上扩展：动作条区 2000px 品红图标 + CAL 同 y 带 + 同形干扰块批量生成 10 变体） | 10/10 变体解码不变；`[PASS] hijack suite 10/10`；多候选 find_cal_candidates 全部选中真 CAL | 每次改动 find_cal_candidates/decode_screen + 每日 | 修复多候选评分；历史上两次 once 复现的劫持样例图固化为 fixture 永久回归 |
| 2.4 | secret 场景降级 | `python -X utf8 pixelbridge.py selftest --secret`（合成 `--`/999/000000 帧：COMBAT/TGTHP 机密、CDMUX 999、TGTHASH 机密名） | 退出 0；`[PASS] secret degrade 6/6`：机密格判 None 且**决策层禁按**（0 不得当有效值——CONTRACT §3 教训：0 当有效 → 1.6s 重按死循环） | 每次解码+决策改动 | 降级语义错 → 阻断；新格上线必带 secret 变体用例 |

## 3. 决策层（PBRotate / PBRNextSpellID 视觉化 / 回执账）

| # | 验收项 | 命令（机检） | 判据 | 时机 | 失败处置 |
|---|---|---|---|---|---|
| 3.1 | PBRNextSpellID 语义（纯视觉源） | `python -X utf8 pixelbridge.py selftest --decision-source vision` | 退出 0；`[PASS] vision decision 8/8`：SKILLMASK 合成帧 0–7 逐个渲染 → 解码 → PB_SKILL_MAP → 期望键逐一相等；**断言产线路径零内存读** | 每次 PBRotate/PB_SKILL_MAP/格语义改动 | 映射两侧不同步 → 两侧同改 + `pixelbridge.py contract`；禁止只改一侧（AUTO_BUFF 双开关事故同型） |
| 3.2 | 内存读清零门禁 | `rg -l "ReadProcessMemory|WriteProcessMemory|OpenProcess" tools/ *.py` 记入 preflight v2 项（白名单=体检/诊断目录，产线文件命中即红） | 产线文件 0 命中；`[PASS] prod mem-read clean` | 每次改动（pre-commit）+ 发版前 | 命中 → 该文件移出产线白名单或删除引用 |
| 3.3 | 回执账完整性 | `python -X utf8 tools/receipt_audit.py --jsonl .longtask/tmp/receipts.jsonl --strict` | 退出 0；`RECEIPTS OK: 128 presses / 128 receipts / max gap 4.1s`：JSONL 逐行可解析、ts 单调、press↔receipt 1:1（≤3s）、心跳间隔 ≤10s、schema 版本一致 | 每次决策/发键改动（离线 fixture）+ 每日 + 每场战斗后 | 缺回执 ≥1 → 判发键链死，产线停；首错行号打印定位 |

## 4. 发键层（keymux / SendInput / 前台判据 / 账本）

| # | 验收项 | 命令（机检） | 判据 | 时机 | 失败处置 |
|---|---|---|---|---|---|
| 4.1 | SendInput 结构体自检 | `python -X utf8 -c "import sys; sys.path.insert(0,'tools'); import wininput; n=wininput.ensure_input_size(); print('INPUT=',n); assert n==40"` | 退出 0 且 `INPUT= 40`（x64=40B；32B 静默失败史） | 每次改动（已在 preflight，保留） | 红 = 停，禁止任何绕过 |
| 4.2 | keymux 协议一致性 | `python -X utf8 tools/keymux_contract.py` | 退出 0；`KEYMUX CONTRACT PASS (yield 1.4s, atomic, postmsg guarded)`：① 双假 pid 并发 stamp → free() 1.4s 窗内让路；② 并发 stamp 下 keymux.json 无损坏（原子写）；③ PostMessage 旁路要么纳入 keymux 要么有显式 guard（三分类 §6.1 缺口 2 的收口） | 每次发键/keymux 改动 + 每日 | 红 → 键一律不发；PostMessage 无 guard 视同 P0 |
| 4.3 | 前台判据（门禁自证活样例） | `python -X utf8 tools/gate_liveness.py --manifest tools/gates.yaml` | 退出 0；`GATE LIVENESS 9/9`：对每个声明门禁（前台==Wow、COMBAT、死亡、GCD 锁、keymux 让路…）注入故障（合成前台≠Wow / COMBAT=1），断言输出按键被真实扣下；**扣不下 = 该门禁恒失效，红** | 门禁清单变更 + 每日 + 发版前 | 红 = 名义活实际死（COMBAT 双 bug 同型）→ 门禁修复前产线禁启 |
| 4.4 | 回执账本落盘 | `python -X utf8 tools/receipt_audit.py --ledger-check` | 退出 0；账本文件存在、可追加、无半行（崩溃截断检测）、单文件 ≤ 上限并轮转 | 每日 | 半行 → 截断标记后新开账本，旧账只读 |

## 5. 端到端（真机战斗 / AH dry-run）

| # | 验收项 | 命令（机检） | 判据 | 时机 | 失败处置 |
|---|---|---|---|---|---|
| 5.1 | 真机一场战斗断言 | `python -X utf8 tools/e2e_battle_check.py --session <battle.jsonl> --max-empty 0 --max-double 0 --p50 400 --p90 900` | 退出 0；`E2E PASS: 87 presses, empty=0, double=0, p50=212ms p90=486ms`：空按=按键无回执且无状态变化；双按=同键间隔 < GCD(1.5s)；延迟分层取自 latency_audit 口径 | 每场真机战斗后（自动收尾）+ 发版前 | empty/double >0 → 禁发版并回滚最近决策/发键 commit；p90 超标 → 先查采集延迟再查发键链 |
| 5.2 | 战斗延迟审计 | `python -X utf8 tools/latency_audit.py --log tools/latency_press.jsonl --tail 4000` | 输出 A/B/C/D 四层分位数；127ms 连击证据必须为 0；p50/p90 写入 5.1 同一报告 | 每场战斗后 + 每日 | 连击>0 → 查 GCD 锁（4.3 已注入过此故障，应被拦） |
| 5.3 | AH 会话 dry-run | `python -X utf8 tools/ah_session.py --dry-run` | 退出 0；`dry-run 结论：全过`（零游戏依赖：前置校验/依赖满足清单逐步打印，不落日志） | 每次 AH 链改动 + 发版前 | 任何 FAIL → AH 产线禁启；真钱购买路径改动必须附 dry-run 输出 |
| 5.4 | 例行四件套回归 | `pwsh -File tools/verify-longtask.ps1`（期望 exit 0）+ `python tools/prod_status.py`（期望 PASS）+ `pytest tests -q`（16 文件全绿）+ `python tools/selftest_buff_keeper.py`（82 项全过） | 四命令全 exit 0 | 每次改动（pytest/preflight）+ 收工例行（AGENTS.md 恢复顺序第 4 步） | 任一红 → 按 AGENTS.md：修复 + progress.md 记失败路线 |

## 6. 文档一致性门禁（唯一事实源）

| # | 验收项 | 命令（机检） | 判据 | 时机 | 失败处置 |
|---|---|---|---|---|---|
| 6.1 | 现役清单唯一事实源 | `python -X utf8 tools/doc_gate.py --check readme` | 退出 0；`DOC GATE PASS (readme 12 rows)`：tools_README「现役」表行集合 == tools/ 实际产线文件集合（白名单 diff），退役文件必须标注退役日期 | 每次 commit（pre-commit，秒级）+ 发版前 | 清单缺行/多行 → 红；修 README 而非改代码迁就文档 |
| 6.2 | CONTRACT 格位数一致 | `python -X utf8 pixelbridge.py contract` + doc_gate --check contract | 退出 0；`[PASS] contract consistent: 12 cells · geometry 64x22/4 · ROWS=3`；且 CONTRACT.md §2 表行数 == 两侧 CELLS 长度（正则抽表）；AUTO_BUFF 双开关两侧同值（2026-11-19 事故回归） | 每次格位/颜色/编码改动（CONTRACT.md 头部铁律）+ pre-commit + 发版前 | 红 → 两侧代码 + CONTRACT 三处同改后再 commit；**12/13 格三度过时的终局**：改格必带 contract 红→绿证据贴 progress |
| 6.3 | PRD 与实现同步 | `python -X utf8 tools/doc_gate.py --check prd` | 退出 0；`DOC GATE PASS (prd 14/14)`：PRD 需求条目关键字在代码/测试中命中（关键字表由 PRD 自动抽取），未实现条目必须标 ⏳ | 发版前 + 每日 | 命中 0 的条目 → 该条目要么补实现要么改状态，禁止静默漂移 |

## 7. 纯视觉特有（标定流程 / 客户端更新演练）

| # | 验收项 | 命令（机检） | 判据 | 时机 | 失败处置 |
|---|---|---|---|---|---|
| 7.1 | F10 取色后自动校验 | F10 取色落盘 → `python -X utf8 tools/calibrate.py verify --calib config/calib.json && python -X utf8 pixelbridge.py test --calib config/calib.json` | 两命令均 exit 0（2.1 + 2.2 联跑，防止"标定过了但解码端没吃新标定"）；`--calib` 变体让 synth_image 按当前调色板渲染 | 每次 F10 取色后（强制，取色工具尾调） | 红 → 重取色；标定工具自动把 verify 命令拼进取色完成提示 |
| 7.2 | 客户端更新演练 | `python -X utf8 tools/client_update_drill.py --dpi 1.5 --theme dark --resize 1280x720` | 退出 0；`DRILL PASS (dpi=1.5 theme=dark resize=1280x720 → decode 12/12)`：改窗口尺寸/主题/字体缩放后重跑 contract+test+capture-check 全绿 | 每次客户端更新/补丁日 + 换显示器/DPI + 发版前 | 红 = 标定/几何漂移（"客户端更新=全部偏移失效"教训的视觉版）→ 全量重标定，产线禁启直至绿 |
| 7.3 | 演练 fixture 沉淀 | `python -X utf8 tools/client_update_drill.py --save-fixture` | fixture 入库（合成图，不含真实截图），下次直接 `--use-fixture` 离线跑 | 每次 7.2 通过后 | 无 fixture → 7.2 必须真机跑 |

## 8. 门禁编排（preflight v2 / pre-commit / CI / 失败写盘）

**preflight v2 分层与执行顺序**（`python -X utf8 tools/preflight.py --tier L1` 形态；每层内并行，层间串行）：

| 层 | 内容 | 并行度 | 耗时目标 | 触发时机 |
|---|---|---|---|---|
| L0 | 语法编译（py_compile 全 tools/*.py） | 4 workers | ≤5s | 每次 pre-commit |
| L1 | 纯离线自检：contract / test(+--hijack/--secret) / selftest(--decision-source vision) / selftest_buff_keeper / pytest tests / keymux_contract / wininput 40B / receipt_audit(fixture) / doc_gate / 内存读清零门禁 | 4 workers（pytest-xdist 同池） | ≤60s | 每次 pre-commit + pre-push |
| L2 | 采集层（capture-check 普通/后台/遮挡，Windows 需 GDI，**串行**） | 1 | ≤20s | 采集/解码代码改动 + 每日 |
| L3 | 标定层（calibrate verify，需游戏窗口或已入库 calib） | 1 | ≤10s | F10 后 + 每日 |
| L4 | 端到端（gate_liveness / e2e_battle_check / AH dry-run / verify-longtask） | 1 | 按战斗时长 | 每日 + 发版前 + 每场战斗 |

**pre-commit（本地）**：`preflight.py --tier L0,L1`（挂 .git/hooks/pre-commit，现状已挂 preflight，v2 换 tier 版；目标 ≤60s，超时先优化自检本身，禁止砍门禁）。
**CI（GitHub Actions，`.github/workflows/acceptance.yml`）**：
- `ubuntu-latest` on push/PR + `schedule: 每日`：`pip install numpy pillow` → `pytest tests -q && python pixelbridge.py contract && python pixelbridge.py test && python pixelbridge.py selftest && python tools/doc_gate.py`（纯离线子集，wininput 等.windll 依赖项用 pytest skipif+gate 清单声明 code 2）。
- `self-hosted windows`（游戏机）每日定时：`preflight.py --tier L0,L1,L2,L3` + `capture-check --occluded` + `gate_liveness`。
- CI 红 = 禁 merge（branch protection）。

**验收失败写盘格式（多会话/协作消费）**：runner `tools/acceptance_run.py --tier all` 每次运行原子写两处：
1. `.longtask/tmp/acceptance/last_run.json`（机器读，覆盖）与 `20261227-2255_fail.json`（append 留档）：
```json
{"ts":"2026-12-27T22:55:00+08:00","commit":"<sha>","tier":"L1","verdict":"FAIL","code":1,
 "failed":["pixelbridge.py test"],
 "items":[{"name":"decode","cmd":"python pixelbridge.py test","exit":1,"ms":812,
           "evidence":".longtask/tmp/acceptance/20261227-2255/test_stderr.txt"}],
 "next":"修复后重跑 python tools/acceptance_run.py --tier L1"}
```
2. `.longtask/progress.md` 追加一行（人读）：`[ACCEPT][FAIL] tier=L1 item=pixelbridge.py test exit=1 evidence=…json`。
规则：文件由 runner 写（禁手编）；exit code 原样保存；每项带可复现 cmd + evidence 路径；写盘失败则 stdout 兜底全量打印（体检 §9 副作用如实申报纪律的推广）。

**失败处置通用序**：红 → 读 last_run.json 定位 → 修复 → 重跑同 tier → 绿才 commit/启产线；禁止 `--force` 绕过；疑似 flaky → 复跑 1 次，仍红按真红处理并开 Issue（双人协作走 Issues 账本）。

---

## 9. 新增命令清单（相对现状）

| 新命令 | 替代/补位 | 一句话 |
|---|---|---|
| `pixelbridge.py capture-check [--background/--occluded/--save]` | 新增 | 采集层质量门：黑帧/错窗/DPI/后台 PrintWindow/遮挡 |
| `tools/calibrate.py verify --calib …`（+ `pixelbridge.py test --calib …`） | 新增 | F10 取色自动校验 + 解码端吃标定对拍 |
| `pixelbridge.py test --hijack` | 扩展现有 test | 锚劫持 10 变体回归套件 |
| `pixelbridge.py selftest --secret` | 扩展现有 selftest | secret 降级 6 场景 |
| `pixelbridge.py selftest --decision-source vision` | 扩展现有 selftest | PBRNextSpellID 视觉源 0–7 全映射 |
| `tools/gate_liveness.py --manifest tools/gates.yaml` | 新增 | 门禁自证活（故障注入孪生） |
| `tools/receipt_audit.py [--jsonl/--ledger-check/--strict]` | 新增 | 回执账本完整性 |
| `tools/keymux_contract.py` | 新增 | keymux 协议矩阵 + PostMessage guard |
| `tools/e2e_battle_check.py --session …` | 新增 | 真机战斗零空按/零双按/p50/p90 |
| `tools/doc_gate.py --check readme/contract/prd` | 新增 | 文档=门禁输入 |
| `tools/client_update_drill.py [--dpi/--theme/--resize/--save-fixture]` | 新增 | 客户端更新演练 |
| `tools/preflight.py --tier L0…L4`（v2） | 重构现有 preflight | 分层并行编排 |
| `tools/acceptance_run.py --tier all` | 新增 | 统一 runner + 失败写盘 |

## 10. 最大风险 3 条

1. **门禁仍可能"名义绿"**：L1 离线绿 ≠ 活体可用——采集层 L2 依赖真机窗口，若每日 L2/L3 不跑，回到"上游戏才见效"的老路（80% 返工根因复活）。对策：CI self-hosted 每日定时 L2/L3 强制跑 + last_run.json 日期门禁（产线启动前校验 last_run ≤24h 且 tier≥L3 绿）。
2. **标定漂移是纯视觉的单点命门**：客户端更新/主题/DPI 一变，CAL 几何与颜色全漂，而 fail-closed 会表现为"全线 CAL_MISSING"——产线全瘫且症状与"插件没加载"难区分。对策：7.2 演练 fixture 化 + capture-check 的 note 区分 CAL_MISSING(未加载) vs CAL_MISSING_BLOCKED(遮挡/漂移)。
3. **回执账成为新的伪造面**：✓/✗ 曾被证伪，若回执由发键方自写自审（receipt_audit 与发键同进程/同来源），账本完整≠账本为真。对策：回执必须含"发键后世界状态证据"（PBPOS 位移/解码值快照，照抄 turn_w 免疫墙探针与 end_left_ms 反推口径），audit 校验证据链而非仅行数配平。
