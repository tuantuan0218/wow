# 当前长程任务：71309 适配 + DoT/CD 真值通道运转

## ★★★ 2026-12-07 07:5x 新增：CD真值根因定案+修复（"还是卡"）
详见 .longtask/cd_truth_fix_20261207.md（commit 6dabfcf）。
四根因四修法：①瘟疫/拥抱CD账改玩家全局cdUntil（目标死亡/切换不再假就绪）
②星辰假000=name键陈旧（取name/sid最新）③PBCT v2槽位+剩余同串原子导出
④cd_channel真值锚合并+rotator删4s TTL veto。GetCooldownTimes口径定案
(start,duration)，剩余Lua侧算 st+du-GetTime()*1000。
**产线已上新**（cd_channel=21788、rotator=29036，兼容旧PBCT格式）；
**游戏内插件待 /reload**（仍是 castts-27/v11-gcd）。验收标准见交接文档：
下一场战斗 raw.PBCT 递减 + 瘟疫/拥抱无假就绪 + 无R空按。
未爆弹：①send_cmd 发键时用户在欧易看盘，需用户自查窗口残留字符，
以后键盘注入前必须判前台==Wow ②deploy_prod.py PowerShell 自匹配自杀
（exit 127），本次用 taskkill//PID+Start-Process 绕过，待修。

## ★★★ 状态：331 已解除（用户已充值），全栈在 71309 上运转（2026-12-06 23:3x）

### 今日战果（2026-12-06 20:0x-23:3x）
1. **331 阻塞解除**：用户在登录界面点 [添加游戏时间] 充值 → 免重启直接登录进世界
   （126fps 实测截图 archive/shots/after_recharge_2018.png）。旧 exe 71309 可用，
   无需回滚/锚点重派生争议——服务端已接受 71309。
2. **帧数问题两连修**：①求解农场 12 进程（3 python + 9 cadical）NtSuspendProcess
   挂起（可逆！**用户收工时要提醒恢复**）②Wow 优先级 High（重启失效，relaunch 未加自动提级——待办）。
3. **71309 锚点派生（大半）**：
   · PE 级：usage_rva=0x55c64e8（活体验证）、castspellbyid_real=0x2ab2a50（pdata 函数起始）、
     lea=0x2ab2f1b、text 0x1000-0x42ce78c（derive_anchors_71139.py build 无关直接可用）
   · GT 走查（_gt_walk_71309.py，pbread 通道）：wrapper=0x694e20（与 CastSpellByName/
     UseAction 共用调度器）、runscript_cf=0x12c11c0、strlen_cf=0x4220360、strfind_cf=0x4220c70
   · **L 锚（find_l2 快速版）**：main_vm=0x80417f8 / login_vm=0x60a55f8
     （_find_l2_fast.py 向量化：mainthread 交叉 g+0xd0==L + .data 裸扫；g=L+0xE8 同构）
   · pbread._ANCHOR_RVAS 已更新（0x80417f8 优先）→ probe/tape/cd_channel 三端全通
   · **缺**：gadget_scan_rva/slot1_rva（冷槽群初扫 11 对 FF25 无一 ret0 桩——口径要换，待办）
   · build_anchors.json 已加 71309 部分条目；check_build=exit 4（只读放行，禁 arm）fail-closed ✓
4. **纪元闸假采纳根治**（cd_mem_dbl）：judge_epoch_jump 加 probe_anchor——probe fresh 时
   任何 adopt 必须 |med−probe_epoch|≤5；gt 死区前移；主循环每拍 probe 真值自愈 epochs。
   （当天实证拦下 +15057s 毒候选）
5. **★CD 真值通道换代：cd_channel.py 取代 cd_mem_dbl 堆扫描**：
   · 发现：插件全家桶在 71309 活着（GT 枚举实证：PBRotateDB/PBRDotSecs/PB*CD/CDVSTATE）
   · 解码（_cdv_sample 1409 拍实弹）：PBSWDCD=灭、PBSTARCD=星辰、PBMBCD=震爆（3 位剩余秒，
     000=可放、998=≥998s 封顶、999=机密；边沿 001→000 落地实证）；PBRDotSecs 6 位=
     痛(589)|瘟疫(2944)|拥抱(15286) 各 2 位剩余秒（PBRotate.lua:842 权威段序）
   · cd_channel.py 0.5s/拍 pbread 直读 → cd_mem.json（spells.left 形状兼容）→ rotator 零改动
   · 堆扫描/冷扫/纪元/rep≥2 整链退役——FPS 卡顿源消失、纪元问题连根消失
6. **补 buff keeper 实战成功**：71309 上 PostMessage 补 buff 路径通（probe seen 六 buff 在身）。

### 当前在跑（23:3x）
| 组件 | 说明 |
|---|---|
| probe (buffprobe_live) | BPState v12 真值，L=主 VM |
| bp_tape | 恢复写帧 |
| cd_channel | ★新：成品串 CD provider，0.5s/拍 → cd_mem.json |
| auto_rotator | 事件驱动翻页（吃 cd_channel 的 cd_mem.json） |
| buff_keeper | 自动补 buff（前台限定） |

### 下一步（具体行动）
1. **真实验收**：用户进战斗放六键 → cd_channel left 跳满值倒数 → 归零瞬间 rotator 翻页。
   （此前那场战斗扫描侧全冻结是 cd_mem_dbl 旧启发式问题，已整链退役，重新验收）
2. gadget/slot1 冷槽重扫（换口径：全量 FF25→任意可写段再交集；或活体 .text 扫描）→
   补齐 build_anchors 6 键 → check_build exit 0 → tap 才能重新 arm。
3. relaunch_game.py 补 Wow 优先级 High（重启失效问题）。
4. rotator 1s 粒度说明：PB*CD 是整秒，翻页最多滞后 ~1s（可接受，别再宣称 0.1s）。
5. ~~用户收工时恢复求解农场~~ ——★2026-12-06 23:5x 用户定案：算力不跑了，农场 7 个（第二批 worker×4 + beatloop×3）已全部 kill 清空；复查零残留。详见事件补记。

### 验收方法
- cd_mem.json ts 新鲜（≤2s）、spells 六键 left 实时
- rotator 日志出现真实 [flip]（进战斗 CD 归零瞬间）
- keeper 日志补 buff 成功且 probe seen 在身
- pytest tests / preflight 全绿（改动后跑）

### 遗留坑（勿重踩）
- bp_tape.jsonl 重启时会抄一条旧 buffprobe_state.json 的假帧（fresh 门待加：wall_ts 距今>60s 不写）
- CDVSTATE 是静态状态串不是活 CD 信道（已除名）
- PBRNextSpellID v11-gcd 语义可能已变（OOC 读到 589 非零）——rotator/keeper 用它做门前先验
- cd_watch.py 还在读旧 cd_mem 字段（dur/start/addr）——下次跑前要适配 cd_channel 形状

---

# 历史：目标 DoT 真值通道收尾（已收官）# 当前长程任务：目标 DoT 真值通道收尾

## ★★★ 状态：**客户端已修好，卡在账号无游戏时间（WOW51900331）**（2026-12-06 06:3x）

### ★终局定案（06:2x-06:3x 二次排查，推翻此前三条 commit 的 331 定性）
**真实阻塞 = 账号没有可用游戏时间，与客户端版本无关。**

**铁证 = 登录界面截图**（`archive/shots/login_check.png`）：
登录界面错误框原文：**“你必需要有可用的游戏时间才能游玩《魔兽世界》：「无限」。**
**[添加游戏时间]（WOW51900331）**”——与日志 331 是同一个错误：

```
06:26:48  Realm connection connected            95-5-1
06:26:50  Authentication response received     result=2147483979 (0x8000016B = 331)
06:26:50  Realm authentication completed       result=" (331)"   ← WOW51900331 = 无游戏时间
```

→ 服务端 realm 认证返回 331 的原因是**账号时长到期**，不是版本门禁。
→ **只有用户能解决**：在登录界面点 [添加游戏时间] 充值，或用其它方式加时长。
→ **绝对不要替用户点那个购买按钮。**

### ★旧结论作废（已进 git，明天别再照走）
以下三条 commit 里的 331 定性与 A/B/C 决策菜单**整体作废**，仅保留过程价值：
- `6cf06b8`「服务端版本校验拒绝 71309」 ← 错，331=无游戏时间
- `8a092c7`「明日接续：版本对齐前置」   ← 前提错了，作废
- `4eff4a5`「禁止去战网点启动」        ← 前提错了，作废

真实情况比之前想的好得多：
- **客户端 71309 完全可用**：渲染 OK（gx.log：DX12 设备创建成功/SM6/RTX 2070）、
  Battle.net 登录 OK（8 个账号）、realm 连接 OK（95-5-1）、登录界面完整显示。
- **无需回滚 71139、无需重派生锚点**——只要加完时长能进世界。
- 若届时出现**新的**版本类错误（不是 331），才轮到锚点重派生议题
  （build_anchors.json 只有 70959/71139，exe 已是 71309）。

### 事故过程（保留，过程价值）
`Wow.exe` 在 **12-05 09:06:59** 被换成了 **1.60.1.71309**，但数据容器没跟着换，
启动即 **ERROR #134 `Invalid schema WOWSTATIC_12_1_7_71067 for Table StartupFiles`**。
12-05 06:5x 我们停机时 exe 还是 **71139**（当时崩溃日志自己写着 build 71139），
所以这是停机后、我们不在场时发生的自动更新半途而废。

**数据层已修好**（清 overlay 残进程 → 战网更新链打通 → 容器重建），#134 彻底消失。

### 已确认的现场证据
| 项 | 值 |
|---|---|
| Wow.exe | 1.60.1.**71309**，mtime 12-05 09:06:59 |
| Wow.exe.bak | 1.60.1.**70707**（11-02 的旧备份，不能用） |
| wow_loader.dll | mtime 12-05 09:06:52（与 71309 exe 同批） |
| .build.info 激活 | Build Key `666c7832…` = **71309**（config 已就位） |
| CDN 当前发布 | **71319**（config `b4ffa2b8…` 内 `build-name = WOW-71319patch12.1.7_Retail`） |
| 崩溃错误文件 | `_forever_\Errors\2026-12-06_05.49.30 / 05.56.02 / 06.02.47` 三份，同为 #134 |
| 票据 | Battle.net 客户端保留在跑（UnifiedAuth 当前值名 **646E32E1** = 262B 非空；旧的 A77D2495 已被本次更新后的登录刷掉——票据会随登录改名，**不要用固定值名判断票据死活**）|
| 认证实测 | 06:17:51 Glues → AccountLogin；06:17:54 `Battle.net logon completed ERROR_OK numGameAccounts=8`；06:17:55.757 subregion list received；06:17:56.308 **realm list ready**；06:17:56.724 **Realm connection connected** 95-5-1；06:17:58.557 **`Authentication response received result="2147483979"`（=0x8000016B = 十进制 331）** → Realm authentication completed (331) → disconnected |

### 今天已做过的尝试（全部记下，别重复踩）
1. **手工补 CDN config**（`Data\config\3c\a5\3ca57fe…`）：Tact.log 仍报
   `Existing file is missing or invalid` → 网易边缘给的是明文而客户端要 BLTE 封装，**此路不通**（MD5 已验证内容自洽，不是下载错）。试验后已删。
2. **CDN 散文件探测**：`/tpr/wow/config/<k>` 可 GET；`/tpr/wow/data/<ckey>` 一律 404——
   但 `/tpr/wow/data/<ekey>.index` **能取**（例：`7f8df49c…index` 531508B 与本地同大小）。
   结论：CDN 数据层走 archive，散 `/data/` 404 是正常行为，**不是断链**。
3. **ckey 解析扫描**（新工具 `tools/_ckey_search.py`，已落盘）：1509 个本地 index、310MB。
   结果：71309/71319/71139 的 **root 与 encoding-1 全部 MISSING**；只有 encoding-2 在
   `7f8df49c…index` 各命中 1 处。→ 三条版本的 root/encoding 都**不在本地**。
  ★注：后测 71139 encoding ekey `a66dd3b4…` 裸取 CDN **200 OK（141285496B，
  与 7a16 config encoding-size 完全一致）**——已推翻“不可重建”推断；
  因本条随 A/B/C 作废仅存档，不再展开。
4. **清 overlay 残进程后重跑战网更新**：bdko 依赖从 `failure updating dependency bdko`
   → 通过；wowf 走到 `tactBuildUpdateAsync` 并在 06:11:10 `OP_UPDATE for 'wowf' completed`。
   副作用：**重写了 6 个 data 容器**（.000/.006/.013/.025/.028/.048，总量 −0.4GB）+ 全部 idx 重建。
5. **更新后启动**：ERROR #134 **不再出现**，进程爬到 2.05GB（无新 Errors 文件、无 dump）——
   **客户端数据层已修好**。登录链路完整走通到 realm，但最终被拒：
   ```
   06:17:54  Battle.net logon completed           ERROR_OK  numGameAccounts=8
   06:17:55  subregion list received              ERROR_OK
   06:17:56  realm list ready                      ERROR_OK
   06:17:56  realmEntry versionBuild = 70399       ← 服务端自报要求版本
   06:17:56  Realm connection connected            95-5-1
   06:17:58  Authentication response received     result=2147483979 (0x8000016B = 331)
   06:17:58  Realm authentication completed       result=" (331)"
   06:17:58  Realm connection disconnected        95-5-1
   ```
   → **服务端拒绝了 71309 客户端的 realm 认证（错码 331）**。
   ★关键修正：**不是 realm list 拿不到**（那是早前的误判）——realm list 早已 ready，
   realm 也连上了，卡在最后一步的 realm 认证。
   ★关键修正：**不是 realm list 拿不到**（那是早前的误判）——realm list 早已 ready，
   realm 也连上了，卡在最后一步的 realm 认证。
   ★★本段「服务端版本校验拒绝」是**错误定性**（已看登录界面截图后推翻）：
   331 = WOW51900331 = **无可用游戏时间**。见顶部终局定案。

### ★真正的阻塞点（一句话）
**账号没有可用游戏时间（WOW51900331）**——登录界面截图铁证。
只有用户能解决：充值/添加游戏时间。与客户端版本无关。

### （已作废）旧 A/B/C 决策菜单——保留痕迹勿再照走
> ⚠ 以下菜单建立在「331=版本门禁」的错误定性上，已作废。保留仅作过程记录。
> （真正待办：用户在登录界面点 [添加游戏时间] 充值 → 重新登录即可）

★~~**第一件事：对着错码 331 查证**~~（已查完：不是版本问题）
可做：找 12-05 之前成功会话的 General.log 对比该行 result 值（成功应该是 0），
或查服务端/私服启动器的版本声明——确认到底是「版本门禁」还是「账号/授权问题」。
高度怀疑版本门禁：服务端 realm entry 自报 `versionBuild=70399`，而 12-05 用 71139 能进。

**A. 确认服务端是否已支持 71309+**（问 GM / 看私服公告 / 看群）
- 现状：**71309 已被服务端认证拒绝（331）**，71139 在 12-05 是能进的。
- 若服务端已升级到接受 71309/71319 → 本地只需把战网更新跑完（bdko 已通），
  然后**重新派生 build_anchors**（71309/71319 现在都无条目）。
- 若服务端仍要 70399/71139 → 走 B。

**B. 找回 71139（或服务端要的版本）的完整客户端**
- 本机 exe 已**不可恢复**（已穷尽：无 VSS 快照、无还原点、回收站无、有界全盘搜无、
  `.bak` 是 70707 不能用、CDN `/data/<ckey>` 散文件全 404）。
- 唯一可行：从私服官方/网盘/群文件重下对应版本客户端（或找别人拷一份 71139）。
- 这条路 **build_anchors.json 的 71139 条目原封不动就能用**，tap/施法链零重derive。

**C. 查私服启动器/服务端有没有版本声明**
- `World of Warcraft Launcher.exe`（06:10:49 被战网更新过，4865656B）、
  `wow_loader.dll`（12-05 09:06:52 与 71309 exe 同批）—— 看看里面有没有写死的版本要求。

### ★绝对不要再做的（已试过，勿重复）
- 不要再试 `Wow.exe.bak`（70707，版本太旧，与服务端差更远）
- 不要再手工往 `Data\config\` 里塞 CDN config（已验证不通）
- relaunch 本身正常（能到登录界面）；331=游戏时间，重试解决不了，**加完时长再跑**
- 不要在锚点缺失的情况下 arm tap（`check_build` 会拒，强跑会写坏内存）

### 已归档的现场（勿删）
`D:\tdsh\wow\archive\client_update_20261206\`
：`.build.info`、`.flavor.info`、四份 build config（4f/66/7a/b4）、
`2026-12-06_05.56.02_Error_32956.txt`、`Tact.log`、`General.log`。
**这四份 config 是全盘唯一副本**（战网再次更新可能覆盖），别清。

### 停机状态（06:3x，用户：先停止游戏；已逐项重验）
- **游戏已停**：Wow=0（用户点登出后自己 Shutdown，无 dump、无新 Errors）✓
- 本项目 python=0 ✓、`Data\config\3c` 手工注入已删 ✓
- `battlenet.overlay.runtime` / `BlizzardError` 当前均为 0 ✓（注：它们是 Battle.net
  客户端的子进程，客户端在跑时可能随时被拉起——残留出现属正常，不算事故）
- **Battle.net 客户端保留**（10 进程：Agent + Battle.net 系列，票据载体）
- 票据：`UnifiedAuth` 当前值名 **646E32E1**，262 字节非空 ✓（旧 A77D2495 已随登录换名）
- 计算集群（J:\p=np cube/sat/hole，10 进程）未动 —— 非本项目
- 测试：`pytest tests` **128 passed**；`preflight` **7 项全绿**（三个缺陷修复已提交）
- 已完成提交：`e806ce3`（冷却三缺陷）→ `facefed`（事故归档）→ `6cf06b8` → `8a092c7`
  → `4eff4a5` → `本次（331 终局更正）`→ `本条（游戏已停）`
- **登录态证据已归档**：`archive/shots/`（login_check.png 截图 + General/gx 日志拷贝）

### 下一步（唯一待办）
**用户在登录界面点 [添加游戏时间] 充值 → 重新登录即可。**
其它什么都不用动。加完时长若进世界：照「历史：明日接续」四步拉产线，
但先跑 `check_build.py`（build_anchors 只有 70959/71139，exe 已是 71309，
门禁会拒——届时才谈锚点重派生）。

### 遗留小 bug（不影响，别花时间）
`tools/relaunch_game.py` 的 `enum_windows` 回调未设 `user32.argtypes`，
HWND > 2^31 时 ctypes 抛 OverflowError（被吞，EnumWindows 可能提前终止）。
Intel 弹窗这次已成功关掉，但哪天 relaunch 卡在登录层找不到弹窗，先查这里。

---

# 历史：目标 DoT 真值通道收尾（已收官）

## ★★ 状态：已停机（2026-12-05 06:5x，用户：今天到这里 关闭所有后台 明天继续推进）
- **停机序列（全净）**：①rotator/cd_mem_dbl 辅助杀 ②watchdog 34192 杀（防拉起）
  ③tap：旧 Wow(3748) 已死随进程消失，state 文件删除（勿 disarm 野地址——12-04 纪律）
  ④reader 3688/keeper 16188/probe 15456/tape 17724 杀 ⑤Wow 先体面后强制（期间
  3748→29196 换代一次，29196 亦杀）⑥清零校验：Wow=0、本项目 python=0 ✓
- **计算集群（J:\p=np cube/sat×21）未动**——非本项目，用户未点名；要停另说。
- Battle.net 客户端保留（票据载体）。

### 明日接续（★先读本文件顶部事故章节：游戏现在进不去，四步产线暂无用）

**前置（第一件事，不做这步后面全白跑）**：
版本对齐——本地已修好（#134 已消失），但服务端 realm 认证拒 71309（错码 **331**）。
需用户拍板 A/B/C（见上方事故章节）：A 确认服务端是否已支持 71309+；
B 找回服务端要的版本完整客户端；C 查私服启动器/wow_loader.dll 的版本声明。
**★版本对齐未完成前，下面步骤 2-4（auto_recover/tap、cd_mem_dbl、auto_rotator）
全部无从执行**——它们是挂在“游戏已进世界”上的；强制启动只会重复 #331。
**确认游戏能进世界（不再 331）之后**，才按下面四步走。

1. 开 Wow：`I:\Python314\python.exe D:\tdsh\wow\tools\relaunch_game.py`
   （★今日卡点**不是**票据：Battle.net logon ERROR_OK、8 个游戏账号全拿到、
   realm list 也 ready，仅 realm 认证被服务端 331 拒——属版本门禁。
   **不要去战网点“启动”**：既修不了 331，还可能顺势把 exe 推到 71319，
   绕过尚未完成的版本对齐决策。）
   ★票据判活：`HKCU\...\Battle.net\UnifiedAuth` 有值且长度非 0 即可。
   值名**会轮换**（今次从 A77D2495 变 646E32E1，均 262B）——
   **切勿按固定值名查**，否则会误判“票据丢失”。
   ★启动后第一步先跑 `check_build.py` 确认实际 build（build_anchors 只有 70959/71139，
   71309/71319 均无条目，门禁会拒）。
2. `I:\Python314\python.exe -X utf8 -u D:\tdsh\wow\tools\auto_recover.py 30`
   （watchdog 最后起：拉 reader/keeper/probe + arm tap + 周期复验）
3. `I:\Python314\python.exe -X utf8 -u D:\tdsh\wow\tools\cd_mem_dbl.py watch 21600`
   （CD 真值产线。★12-06 新增两道闸：fmt 门（ds+~30s=拥抱 / se+~30s=星辰）
     和 judge_epoch_jump 纪元闸；日志多 drop= 与「纪元噪声已拦」）
4. `I:\Python314\python.exe -X utf8 -u D:\tdsh\wow\tools\auto_rotator.py`
   （自动翻页：**事件驱动**——只在 CD 转好瞬间翻；进战斗首拍只 seed 不翻。
     战斗态主信号=Wow CPU>40% 单核；帧活跃辅助窗已降 12s）
5. 验收（盯四个数，别盯旧口径）：
   · `cd_watch.py` 战斗中六键全真值，**拥抱有值**（不是只剩灭/瘟疫/震爆/星辰）
   · 产线日志 `drop=` 不持续增长（涨 = 纪元被污染）
   · 出现「纪元噪声已拦」是闸门在工作（好事）；异常只有两种：gt 持续缩水、
     drop 不停涨。**重启后首轮若 med 与种子差 >3000 会以「GetTime 归零/重启式
     跳变」采纳一次，属预期，勿当事故。**
   · rotator 只在「刚转好」那一下翻一次，同技能不来回刷屏
   ★已知降级（advisor 06:5x 指出，勿回头改 rotator）：rotator 看的是
     cd_mem.json，而冷扫 90/300s 期间 hits 来自上一轮 known；进战斗头 1-2
     分钟可能静默漏 1-2 个翻页事件。若实弹发现「头两分钟不翻页」→ 查这里。
6. bp_tape.py 可选（证据链；tape 同时是纪元闸的复核锚，建议一起跑）

### 今日成品（提交至 946c9e4 + b802c0c + 3938da5 + 0f0bc6a + d130cb1）
| 项 | 内容 |
|---|---|
| 六键战斗中全真值 | 灭 27.97(学习表) 瘟疫 24.0 拥抱 30.1 震爆 8.0-8.5 星辰 30.012 鞭子 GCD |
| 双格式定案 | PBRotate 内部 (dur,start)【账链】+ UI 按钮帧 (start,end)【×1 位点】 |
| tape 账自动锚定 | 瘟疫 ds 最新 start ↔ tape 回执墙钟；12-06 起**必须过
judge_epoch_jump 闸**（tape 复核 / >3000s 大跳变），纯共识不再作为采纳依据 |
| 二层轻架构 | 热层=已知地址 16B 直读（1 拍/秒，CPU 1%）+ 冷层全扫 90/300s；duration 指纹门 |
| auto_rotator | **事件驱动**翻页（CD 转好瞬间；进战斗首拍只 seed），R 用户自按；
战斗主信号=Wow CPU，帧活跃辅助窗 12s；急停文件 |

### 硬教训（新增）
1. 多纪元污染时算术锚全不可信——唯一硬锚=受控单施放双快照差分。
2. 评估必须两段式（纪元裁定先于 left 计算），否则施放撞跳变时候选被吞。
3. unknown 分格式截断（ds 在前把 SE 候选挤出 cap）。
4. probe 假阴性（战斗中报不在战斗）——rotator 门已解耦（CPU+帧活跃）。
5. 常驻全堆扫=帧率杀手；热直读+冷扫二层是唯一正确形态。

### ★硬教训（2026-12-06 复盘，三个已在 12-05 生产中出现但未察觉的缺陷）
1. **事件语义的判定顺序**：`pick_event` 必须用**上一拍**的 prev_left 判、
   判完再写；先写后判 → was==now → 事件永不成立 → rotator 永远不翻页。
   另：inactive→active 第一拍只能 seed，否则脱战残留值撞上早已转好的
   left 会放一发假翻页（12-05 未提交版本两个坑都在）。
2. **duration 同窗歧义靠格式消歧**：拥抱 ds 对 30.0~30.1 与星辰 se 帧
   30.012 同窗；05:02 `learn 星辰碎片 30.0` 后，ds 帧被判成星辰再被
   调用端 continue 丢弃 → 拥抱真值整批消失（watchB-H 拥抱计数全 0，
   rotator 只翻震爆/瘟疫正是此果）。定案：**ds 格式 + ~30s = 拥抱，
   se 格式 + ~30s = 星辰碎片**（spell_for(dur, fmt)）。
3. **纪元跳变采纳必须有闸**：watchH 14 次「纪元跳变采纳」，每次 +90~300s
   （冷扫周期驱动），采纳后 gt_now 一路缩水 → 真帧 left>dur+3 被丢、
   known 被短 gt 清窗 → 关机产物 `cd_mem.json` = `spells={}` `pairs=0`。
   现闸门 judge_epoch_jump：只认「tape 瘟疫回执复核」或「>3000s 大跳变
   （/reload GetTime 归零 / 重启）」，小幅连续漂移一律判噪声丢弃；
   另加 gt_latch（gt_now 只升不降）防假纪元清窗。

## ★★ 已完结：战斗中 CD 六键全真值（2026-12-05 05:29 ★收官）
- **六键全通**：5灭(SE 27.97) 6瘟疫(账+SE 24.0) 7拥抱(账+SE 30.1) 8震爆(SE 8.0-8.5)
  9星辰碎片(SE **30.012**，用户报30秒 Δ0.012) 0鞭子(GCD)。
- **格式终案**：双格式并存——PBRotate 内部 (dur,start)【账回执链：瘟疫/拥抱/震爆】
  + UI 按钮冷却帧 (start,end)【×1 位点：灭/星辰】。Secret 只封 Lua API 读，
  不封任何内存存储。
- **产线终态**：cd_mem_dbl watch（pwsh-662，21600s 窗）= ds 宽扫 + SE 定向（numpy 内
  duration 过滤，全纪元 v1∈[100,70000]）+ 窄窗发现网 + tape 账自动锚定
  （瘟疫 ds 最新 start ↔ tape 回执墙钟；今晚全部「纪元跳变」= 表噪声误触发，
  实际零 reload）→ cd_mem.json → cd_watch 覆盖灭/震爆/星辰（max_age 30）。
- **验收**：cd_watch 实弹 «9 星辰碎片 剩 6s 内存冷却帧(30.012s)»（施放 24s 后
  实时显示 6s）；105 测试全绿；学习表 震爆 8.172/灭 27.97/星辰碎片 30.0。
- 维护：`learn <名> <秒>`（热生效）；日志 _cd_mem_dbl_watchD.log；
  诊断：cd_mem_scan.py / cd_mem_analyze.py / _se_*.py / _tape_events.py。
- 硬教训：①多纪元污染时算术锚全不可信，唯一硬锚=受控单施放的双快照差分
  ②(0.0,X) 零表海洋需 floor≥5+命中硬顶 ③评估必须两段式（纪元裁定先于 left）
  ④unknown 分格式截断（ds 在前会把 SE 候选挤出 cap）。

## ★★ 新会话接续入口（2026-12-05 01:4x 已上线）
按 AGENTS.md 协议恢复现场，依次读：
1. 本文件（`.longtask/current.md`）——现状/接续命令/硬教训
2. `.longtask/progress.md` ——完整过程与验证命令
3. 第二大脑 `02-Projects/wow-交接-20261205-新窗口接续.md`（同内容速览）
4. 需要架构背景再读 `CLIENT_BYPASS_STACK.md`

## ★ 状态：全链已上线（2026-12-05 01:41，用户：开启游戏 开启自动补buff 把空闲后台关一下）
- **在跑**：Wow=3748（战网票据 F227C13F 有效，relaunch 一次成功免密进世界）、
  auto_recover watchdog=34192、reader=3688、keeper=16188、probe=15456、bp_tape=17724。
- **tap 已挂**：01:38:11 arm 完成，01:38:24 strlen 复验 errcode=0x0 stage=0x21
  （L=0x1e9082b02c8，closure=0x1e9791a9a38，build 1.60.1.71139）。
- **补 buff 正常**：四 buff 全在身（心火 530s/韧 2949s/神圣之灵 3536s/防护暗影 533s），
  probe src=BPState ver=12 fresh+healthy，tape 落盘含 wow_pid=3748。
- **验收全绿**：`pytest tests` **100 passed**（5.60s）；`cd_watch.py` 六键全出值
  （脱战全可放，通道标注正确：灭=PBSWDCD 1309633、瘟疫/拥抱=账等价、
  震爆=PBMBCD 10945、星辰=PBSTARCD 19303、鞭子=GCD）。
- **空闲后台已清（12s CPU 增量采样定案）**：杀 beatloop×2（1324/2364，CPU≈0 空转，
  12-04 已定案同类无效）+ 卡死 pip×3（26364/16536/20604，h3超分 会话残留，
  --only-binary 不该有编译却烧 80% CPU 达 3h=代理重试风暴，释放 ~230% CPU）；
  保留活跃计算 cube790×10/cube17022×4/sat×2/mk450/find（各 80%+）+ watchdog541 守护
  + Hearthstone（175% 活跃）+ fatal_loop_watchdog + Battle.net 客户端（票据依赖）。
- **下次停机顺序**（照 12-04 停机纪律）：①先杀 watchdog（防拉起）②`flash_tap.py disarm`
  ③杀 Wow→reader/keeper/probe/tape 全停 ④校验 Wow+本项目 python 清零。
- **待办（「明天再优化」延续，今日未动）**：
  · 战斗中法术层 999 实测（PBMBCD/PBSTARCD/PBSWDCD 战斗中 SEC → ready=None
    诚实降级；若需要战斗中真值，评估本地记忆回退）
  · cd_watch 观测 R 键当前页语义（PBPAGE 导出未做——已论证价值，未实施）

### 本日成品（提交至 81fd57a + 停机前补丁）
| 项 | 内容 |
|---|---|
| 六键 CD 全通道 | 灭=PBSWDCD(1309633) 瘟疫=账 拥抱=账 震爆=PBMBCD(10945) 星辰=PBSTARCD(19303) 鞭子=GCD |
| 键位真相 | 键 5-0=翻页宏(/changeactionbar N)，R=ACTIONBUTTON7 施放页内 pos7 |
| spellID 换代 | 灭 1309595→1309633（假可放毒通道已除）；星辰=19303、瘟疫=19278、震爆=10945、鞭子=17313 |
| 插件 | PixelBridge(+PBSTARCD/PBSTARID/PBMBCD/通用 spell_cd_str)、SlotDump v3(全 192 槽+映射探针) |
| auto_recover | 过期 state 盲区修复（pid/L 校验 + verified_at TTL 600s + 周期 strlen 复验） |
| 事故修复 | ★import auto_recover 起双 watchdog → main() 守卫 + 11 项单测（tests 100 绿）★flash_tap STATE 相对路径 → 绝对路径 |

### 硬教训（新增，勿重蹈）
1. **import auto_recover 曾直接启动 watchdog 循环**——「import 做测试」= 起第二个
   watchdog。已修（main() + `__main__` 守卫）；今后模块顶层禁止起循环/线程。
2. **flash_tap.py STATE 曾是相对路径**——从仓库根目录跑会读写错 state 文件
   （disarm 对死地址 WPM，靠 WPM 硬拒侥幸未腐蚀）。已修为绝对路径。
3. patched 检查判 tap 死活是**错的**（call finally 还原 c.f = 正常终态）——
   判活只能靠 pid/L 校验 + 周期 strlen 复验。
4. /reload 后 L 恒定但**闭包地址变**（0x26148cd2958→0x2617ff78840）——
   L 比对检测不到 reload，只有 strlen 复验能探测。

## ★ 历史状态：CD 判断问题定案（2026-12-04 07:2x）
- **六键 CD 全通道**：5灭=PBSWDCD(1309633) / 6瘟疫=账seg1(19278) / 7拥抱=账seg2(15286)
  / 8震爆=PBMBCD(10945) / 9星辰碎片=PBSTARCD+PBSTARID(19303) / 0鞭子=GCD。
  cd_watch 实弹六键全出值；tests 89 项全绿（cd_watch 28 项重写）。
- **键位真相**（SLOTDUMP v3 全 192 槽 + SLOTBARS frame 探针 + 宏缓存）：
  键 5-0 = 翻页宏（/changeactionbar N，槽 157-162），翻页后 **R=ACTIONBUTTON7**
  施放该页 pos7 旋转技能。服务端换过 spellID（灭 1309595→1309633 实证）。
- **插件增量**：PixelBridge 加 PBSTARCD/PBSTARID（星辰碎片运行期名字+动作条解析）、
  PBMBCD（震爆）、SWD ID 修正 1309633、通用 spell_cd_str 重构；SlotDump 升 v3
  （全 192 槽 + 按钮映射探针 + 绑定反查）。经 3 次 /reload 生效。
- **auto_recover 盲区修复**：过期 state（reload 换闭包而 L/pid 不变）曾让 watchdog
  永远静默；新增 tap_state_ok(pid/L 只读校验) + verified_at TTL(600s) + 周期
  strlen 复验（复用 code page 零新分配）。watchdog 已重启 pid 34652，周期复验通过。
  ★教训：patched 检查是错的（call finally 还原 c.f 是正常终态）——曾致 30s 重挂
  循环泄漏 code page（~5 轮已止）。
- 待用户：无。下次进战斗后看 cd_watch 战斗中表现（法术层 999→ready=None 的诚实降级）。

## ★ 历史状态：文档轮完成（2026-12-04 06:3x）
- 新增 CLIENT_BYPASS_STACK.md：四通道绕过架构文档（写/读/输入/韧性）。

## ★ 状态：全链已重启上线（2026-12-04 04:30）
- Wow pid 23088（用户从战网客户端点启动，tap armed）
- **在跑**：auto_recover=19856，reader=15112，keeper=21660，probe=14708，bp_tape=9248
- **已停**：dot_autopress（用户定案：不再由外部脚本判定/施放 DoT）
  · 停前已验全链路成功：04:26:27-34 痛23s→瘟23s→拥29s→心爆 四键均落地
  · 规则C（按 9）实际是死代码（nxt==0+三DoT在位 run 最长 0.3s）
- BPState=v12（frd 字段活）；补 buff（心火/韧/神戴/暗防）产线正常
- ★待用户拍板：29 个外部 python 中已清掉无效心跳；剩余 cube/sat 三个活跃计算保留

## 历史状态：维护停机（已解除）

### ★ 2026-12-04 02:4x 重启被阻：缺战网免密票据
- relaunch 拉起 Wow 后停在登录层：`Launcher login failed; missing WEB_TOKEN`（General.log 02:44:32），
  02:48:33 游戏干净退出；`HKCU\...\Battle.net\UnifiedAuth` 已空（票据被清/过期）。
- **需要用户**：在已运行的战网客户端里点 wowf「启动」（或先登录客户端），
  客户端重写票据后，接续下述重启顺序即可（无需改任何代码）。

### 重启顺序（下次接手照此执行）
1. 开 Wow（手动或 `I:\Python314\python.exe D:\tdsh\wow\tools\relaunch_game.py`）
2. 等 36s 自动登录
3. `I:\Python314\python.exe -u D:\tdsh\wow\tools\auto_recover.py 30`（watchdog 最后起，
   它负责拉 reader/keeper/probe）
4. `I:\Python314\python.exe -X utf8 -u D:\tdsh\wow\tools\bp_tape.py`（tape 单独起）
5. `I:\Python314\python.exe -X utf8 -u D:\tdsh\wow\tools\dot_autopress.py`（补痛守护）
6. 若 BPState 串不是 v12：聊天框 `/reload`

### 本日成品（增量 61-86，全部提交）
| 组件 | 作用 |
|---|---|
| BuffProbe.lua **v12** | BPState 第 20 段 frd=UnitIsFriend；门判据 `frd!='1'` 即非友善全判断 |
| **dot_autopress.py** | 战斗中+非友善+账无痛+PBRNextSpellID=0 → **按 5**（实战首验通过 04:14:26） |
| buffprobe_live.py | 换代自愈：连5拍非BPState源→清缓存+refresh→连2轮失败→gr=None 整轮重建 |
| bp_tape.py | 每拍全字段落盘；read_ledger 读 None 时清缓存重读 |
| tests/test_dot_autopress.py | 19 项判据单测（含假阳性地雷专测） |

### 三条硬结论（勿推翻已实证的）
1. **目标光环通道双向失效，不得当目标 DoT 真值**：战斗中全 ERR；对野怪 OOC
   也 harm=None 抛错+tfilter=0；gt13315 假阳性（把「你收到的痛」置 589=True，
   打暗影牧师型怪会误报痛已在身→跳过施痛=产线地雷）。
2. **真值=PBRDotSecs 回执账**（SUCCEEDED记账/FAILED清账/oocVerify校正），
   按目标隔离（PLAYER_TARGET_CHANGED 换账，dotStateBy 名字键），战斗中唯一可靠。
3. **enm 不能当门**（活跃战斗也见 enm='0'，reaction 语义）；用 frd。

### 待办（下次接手）
- 重启后确认 BPState 是 v12（若不是则 /reload）
- 污染行：tape 行号 26435-26564（gt20576.8-20619.1）dotsecs 列是整串 v12|...，
  parse_dotsecs 返 None 走不可判，判读安全
- 待验证：probe 自愈「连2轮 refresh 失败→整轮重建」的首次真机 /reload 考场
- 未来可立项：目标对象 AuraContainer 内存直读（战斗真值另一条路）

---

## 历史过程（本轮完整证据链，按时间）

## ★ 状态：GOAL 已达成（2026-12-03 04:0x）

### 验收逐项
| 要求 | 结果 | 证据 |
|---|---|---|
| 阶梯在 DoT 在场时验证 | ⚠️ **机制工作但语义双向失效** | 见下“假阳/假阴”定案；不能当目标 DoT 真值 |
| tgtdots 三族真值 | ❌ **不可用（假阳性地雷）** | gt13315 置 589=True 的是「你**收到的**痛」而非你的目标 |
| dot_check 对拍一致 | ✅ | 实时显示账三族+目标门，tests 7 项过 |
| 提交 | ✅ | 增量 61-79（v11/v12、换代修复、门判据、交叉表重审） |
| 接通自动补 DoT 产线 | ✅ 设计定型 | 门=frd!=1；真值=PBRDotSecs 账 |

### 本轮三条硬结论（经 harm 交叉表 + 假阳辨析重审）
1. ★**阶梯真值语义双向失效（不是“编码正常”）**：
   · **假阳性**：gt13315 的 tseen=['强化休息','暗言术：痛','精神鞭笞'] 中，
     痛与鞭笞**不可能是你对自己施的**（有害法术不能上自身）→ 它们是
     **暗影牧师型怪打在你身上的 debuff**；同列混着「强化休息」（POSITIVE、
     玩家专属）⟹ 读到的是玩家侧光环（**两种假设仍同容：自选 target / unit 参数失效读 player**）→ 置位的 589=True
     是「你**收到的**痛」。**产线地雷**：打会施痛/鞭笞的怪时会误报
     “痛已在身”→ 机器跳过施痛。
   · **假阴性**：风筝窗口（真野怪 target）全空（harm=None 抛错 + tfilter=0）。
   ⟹ **别名映射机制工作，但真值语义双向失效，不能当目标 DoT 真值**。
   这反而让「真值走回执账」的定案更硬。
2. **对野怪 target，OOC 也读不到光环**（风筝 26 帧）：
   harm=None（GetUnitAuras 抛错）+ tfilter=0（阶梯全空）。
   PBRotate:933「脱战明文可读」对**野怪** target 翻案。
3. **活怪+DoT 可以 OOC**（26 帧 combat=False+账非零）——★需重核：
   窗口 3 出现 atk='0'（死亡玩家 UnitCanAttack=false），待用户确认风筝时死没死。

### harm × tfilter 交叉表（OOC+有目标，6084 帧）
| tfilter | harm=0 | harm=None(抛错) | harm≥1 |
|---|---|---|---|
| 0 | **2188** | 1317 | 0 |
| 1 | 0 | 978 | **45** |
| 2 | **548** | 1011 | 0 |

→ harm≥1 的 45 帧全 tfilter=1 且 tseen 全「强化休息」：**GetUnitAuras 与逐索引完全一致**
（不是“全表可读、逐索引被拒”）→ 判读表 row 2 不适用。
→ harm=None 广泛存在且与 tfilter 无关 = pcall 抛错，**不能当 falsy 证据**。


### 产线定案（自动补 DoT 接通口径）
- **真值通道**：PBRDotSecs 回执账（战斗/OOC 均活，三族三段式可解码）；
  ★这也是**唯一**可用真值——光环阶梯双向失效（假阴性+假阳性）已实证。
- **门判据**：`frd != '1'`（v12，"除了友善都需要判断"）；
  `atk` 辅助；**`enm` 不能当门**（活跃战斗中也见 enm=0，reaction 语义）；
- **光环通道**：战斗中 ERR、对野怪 OOC 静默 0 条 → 仅诊断用；
- **待立项**：目标对象 AuraContainer 内存直读（战斗真值的另一条路）。

### 待用户：一次 `/reload` 让 v12 生效
tape 当前 `frd: null` = 游戏内还是 v11 串。`/reload` 后 `frd` 应变为 '0'/'1'。

---

## 历史过程（本轮完整证据链，按时间）

## 当前状态（2026-12-03 00:22 更新）
**已推进到"一次实验即可定案"**：所有采集/判读工具就绪，只差用户施放一发痛。

### 本次采样已捕获的证据（tape 2547→2854 帧）
- 三段账脉冲（dotsecs 非零），全部 OOC：
  - [681-682] gt8462: 痛17→16s，**has_target=true**，tf=0，tseen=None
  - [1449-1475] gt8978: 痛17→1s，has_target=false
  - [2482-2516] gt9546: 痛18→0s，has_target=false
- **零 ERR 帧**：所有 has_target 帧 tfilter 均为 '0'、tseen 为 None
  → 说明 `[ERR:...]` 只在**战斗中**出现（23:39/23:44 两帧），OOC 是"读 0 条"。
- gt 断档仅 1 次（3609→8144，为上次会话重启）；Wow 23:50:04 重启零丢帧
  （buffprobe_live.log 同刻 attach pid=21996）。

### 三通道现状
| 通道 | 实测 |
|---|---|
| PBRHarmCount（GetUnitAuras 全表） | 活着，当前 harm=0.0（目标无 debuff） |
| BPState tseen（逐索引阶梯） | 活着，OOC 有目标时读到 0 条 |
| PBRDotSecs（SUCCEEDED 回执账） | 活着，三段脉冲递减正常 |

## 已确认完成
- **BPState v11 敌对旗标（增量 61，bd4ce8d）**：第 18/19 段 atk(UnitCanAttack)/enm(UnitIsEnemy)，
  秘密值 pcall 内包比较（失败写 "?"），无目标写 "-"；v9/v10 向后兼容已验；
  游戏侧已部署（备份 .longtask/backups/BuffProbe.lua.bak-20261203-v10）。
  生效：用户在场时 /reload（仓库惯例：dot_check.py.bak:143、PUSH_CHANNEL.md:336
  聊天注入 /reload 实测成功；旧「禁 /reload」无出处已撤销——tap 已退役，
  GlobalReader 有失效重建，/reload 后 _G 重建属正常换代）。
- ★新发现（tape 3240 帧 tfilter=1 分析）：非 ERR 的可读帧 tseen 全是
  玩家典型光环（强化休息/复活虚弱/虚弱灵魂）→ 两种假设**并存待澄清**：
  (a) 用户当时主动自选（F1/头像，Esc 是清目标不是自选）；
  (b) **阶梯 unit="target" 参数被服务端忽略、实际读的是 player**——
  若如此，之前全部 tseen 数据都不反映 target，判读表需重写。
  已请用户澄清 01:20 脉冲实况（丢的是谁/选中谁/图标在否）。
  另：POSITIVE（强化休息）混入 HARMFUL|PLAYER 阶梯 → **filter 参数失效**
  （或读的就是 player 全部光环，同容）。
  对野怪 target OOC 可读性仍待丢痛实验定性。

### ★★★goal 达成+结论修正（2026-12-03 03:5x，全库 tape 扫描）
**tgtdots 三族真值已在 DoT 真实在场时读到过**（之前说「从未读到」是局限于
近 50 分钟窗口的错误断言）：gt 13315.9-13319.9（OOC，自选 target）：
tseen=['强化休息','暗言术：痛','精神鞭笞'] → **tgtdots={589:True,2944:False,15286:False}**
——痛识别正确、映射正确。**阶梯逻辑与 tgtdots 编码均工作正常。**

**但 target 光环到底是「本服封读」还是「读的另一个单位」——新证据指向后者**：
- 全部非 ERR 可读帧（2555 帧，全 OOC）名字分布：强化休息 2145 / 虚弱灵魂 357 /
  复活虚弱 175 / 破甲攻击 152 / 挫志怒吼 78 / 致命毒药 54 / 重伤锁喉 54 /
  毒蛇钉刺 39 / 鬼魂 25 / 精神鞭笞 10 / 暗言术：痛 9；
- **每一个可读帧都混着「强化休息」（体憩区光环，只在玩家身上）**；
- 所有破甲/毒药/钉刺帧 tgtdots 全 False、账全 0；
- 9 帧痛命中样本伴随「精神鞭笞」（自己的技能）+ dotsecs=0。
⟹ 这些帧的 target **都是玩家自己或体憩区 NPC/演员**（用户在主城选目标），
**不是风筝实验的那只怪**。因此它们不能用来判单位参数。

**风筝实验的 26 帧 OOC 窗口（gt 18047/18441/18705）才真值负结果**：
combat=False + 账非零（痛 17→13）+ has_target=True + **tfilter=0、tseen=None
（连 ERR 都没有，阶梯两轮 filter 均空）** ⟹ 对**真正野怪 target**，
本服 OOC 也读不到光环（静默 0 条）。**PBRotate:933「脱战明文可读」前提对
野怪 target 翻案**（对玩家自选/NPC 则仍成立）。

**战斗中 DoT 判断的最终答案**：
1. **PBRDotSecs 回执账 = 唯一可靠真值**（战斗/OOC 均活，三族三段式可解码）；
2. **门判据 = frd != '1'（非友善即判，v12）**；`atk` 为辅助。
   ★enm 不能当门：活跃战斗中也可能 enm=0（reaction 语义，中立怪被攻击
   未必翻敌对）——history 里 enm=1 只在部分样本；产线用 frd。
3. 目标光环通道：**战斗中 ERR，对野怪 OOC 也静默 0 条**，仅保留诊断用途；
4. 战斗中内存真值（目标对象 AuraContainer）= 另一工程，待立项。

### 判读表 v4（已定测，历史存档）
前提：用户丢痛后**保持选中野怪 ≥10s**（Esc 是清目标≠自选；自选是 F1）。
| 观测 | 结论 | 动作 |
|---|---|---|
| 图标在 + 痛进 tseen + harm≥1 | OOC target 全光环可读，阶梯正常 | 直接定案提交 |
| 图标在 + 痛不进 tseen + harm≥1 | 逐索引被拒而全表可读 | 阶梯改走 GetUnitAuras |
| 图标在 + 痛不进 tseen + **tseen 冒玩家光环（强化休息/复活虚弱/虚弱灵魂——敌对单位不可能有）** | **阶梯 unit 参数失效读 player**（与 harm 值无关，勿按 harm 路由——假设(b)下 harm 语义未定标） | 修 BuffProbe unit 通道（GetUnitAuras 同险，先用自选帧标定 unit 是否生效） |
| 图标在 + 痛不进 tseen + harm=0 + tseen 空（且无玩家光环） | 本服 OOC 封野怪 target 光环 | PBRotate:933 前提翻案，改走 harm 计数 |
| 图标从未出现 | miss/幻影账 | 重丢再测 |
| **combat=True（任何行前）** | 样本不可判（通道全 ERR） | 换 OOC 通路或改用账 |
| **活怪+痛在身（零施法下）** | **已实证：可以 OOC**（18 帧 combat=False+账非零） | 但 target 光环 OOC 也读 0 条 → 只能走账 | 
- `tools/bp_tape.py`：常驻（pid 23440），每拍含 tseen/tfilter/tgtdots/dotsecs/next/harm/atk/enm/wow_pid。
- `tools/_aura3.py`：harm vs tseen 双通道对拍探针（已砍 painSeen/PBRPainBeat 两列——
  painSeen 恒 nil 是 :556 定案的能力边界，PBRPainBeat 从未存在）。
- `dot_check.py` NameError 修复 + wow_pid 改 Toolhelp；tests 7 项通过。
- 7 个 12-01 死探针归档至 `archive/tools_probes/g_pain_family/`
  （aura_enum/dot_mem/hunt_pain_str/pain_now/pain_ok/watch_pain_drop/watch_failed）。
- `buffprobe_live.find_wow_pid` 改 Toolhelp（活产线）。

## 当前阻塞点
缺"痛在身 + 选中目标保持 ≥10s"的样本——需一次决定性实验。

## 下一条具体行动（一次实验定案）
用户对**暴风城木桩**丢一发暗言术：痛，**保持选中该木桩 ≥10s**；
## 下一条具体行动（定案后）
★实验已结束（02:4x 样本采集完毕，但定案**降级为工作假设**，见上方★定案节）：
gt 17267-17275 样本被连续施法污染，「DoT tick 维持战斗」未验证；
**待清白实验**（丢痛→零施法→看combat）或 **/tar 训练假人**（5秒，若存在则OOC通路复活）。
1. ~~丢痛实验~~ → 样本已收，定案待清白实验 earned；
2. **接通自动补 DoT 产线**：决策层用账（PBRDotSecs 三段式）+ atk/enm 门，
   PBRotate 现有架构已具备（decide 读账），待验收的是 Python 侧 dot_check
   已同步口径（02:26 实跑通过）；
3. 战斗中内存真值（目标对象 AuraContainer）= 可后续立项，非本轮范围。

## 验收方法（已完成部分标注结果）
- ~~_aura3.py harm/tseen 对拍定案~~ → 无样本环境，已由账通道定案替代；
- ~~tape 交叉验证~~ → 三段账脉冲+combat 轨迹+怪死骤清全落盘；
- ✅ dot_check 渲染一致（账口径+敌对门展示，2026-12-03 02:26 实跑通过）；
- ✅ preflight 全绿（增量 61-65 连续通过）；tests 7 项通过；
- ✅ v11 生效验收：BPState v11|…|atk=1|enm=1 实战帧落盘（gt 17267-17274）；
- 提交仅含相关工具与任务记录。


## ★事件补记（2026-12-06 23:5x：游戏冻结一次，已自愈）
- 战斗后 Wow 冻结（Not Responding，WS 5→8GB），挂起新冒出的农场进程后 20s 内自愈（Responding=True，无 dump 无新 Errors——非客户端崩溃）。
- 因果未证实（24 线程仅被占 4 核，机制上不该饿死游戏；只有一次先后相关），复发再查。
- **挂起清单（NtSuspendProcess，可 NtResumeProcess 恢复）**：
  第一批 worker：python 19504/22020/22204 + cadical 15976/17828/20660/20760/21440/21448/21460/21480/21500 ——★已死（被 beatloop 替换消亡，内存进度已丢；勿再列恢复清单）
  第二批 worker（真挂起，可恢复）：python 26552(hinted165)/30068(forcing27690b) + cadical 21424/25660
  supervisor：beatloop 15344/26636/17536（12-05 已定性无效空转；不挂起会无休止给挂起 worker 拉替身）
  ↑三个 beatloop 是防复发的关键。用户要用 J 盘算力时恢复第二批+beatloop×3（NtResumeProcess）。★23:5x 复查：挂起后 5+ 分钟零新增，beatloop 父 shell 均退出；launcher pwsh 27948 仍活着（观察项）。※12-05 曾 kill 过 beatloop 仍会再生——彻底清除需用户拍板。
- 产线五件套复核存活：probe 14644 / tape 32036 / keeper 28896 / rotator 17364 / cd_channel 7860 ✓



## ★★★ 2026-12-07 02:2x：CD 通道 71309 适配完成（战斗免疫 CD 实弹通过）
- **根因链（四层叠加，逐层击破）**：
  ① 客户端 71309 把 GetSpellCooldown 战斗中机密遮罩（恒 998）——12-05 六键方案的地基（战斗中直读 API）被拆；
  ② 灭 spellID 再换代 1309633→1309635（SLOTDUMP 实证；星辰 19303→19304）；
  ③ 本客户端 CLEU 整个被屏蔽（PBCLUEVT=0 实锤；历史注释「logn 恒 0」佐证）——战斗日志类钩子全灭；
  ④ ★流程根因：改了 repo 源码 game_addons\ 却从未部署到游戏在线目录 Interface\AddOns\（live 副本停在 12-04）——前几轮「改了没用」的真实原因。今后改插件必须两步：改 repo + Copy 到在线目录（备份先行）。
- **终案机制（PixelBridge castts-4）**：CLEU 已死 → 用 UNIT_SPELLCAST_SUCCEEDED（unit=player，
  3 参签名 arg3=spellID，PBRotate.lua:140 同款）记施放时间戳（spellId+名字双键，全 pcall）→
  CD = 已知时长 − 流逝时间（灭 28.007 / 星辰 24 待校 / 震爆无真 CD 不参与）→ SWDCD cell 逐拍覆盖 _G.PB*CD。
- **实弹验收**：PBCASTN=7、PBCASTDBG=uscs id=5019、PBSWDCD 015→012 真实倒数（战斗+脱战都活）。
- 插件部署状态：repo 与 live 已同步（BuffProbe/CDVProbe 的 12-04 诊断增强也一并补部署）。
- 待办：星辰时长 24 vs 旧 30.012 待校准（观测首值 24）；rotator 端到端翻页节奏待一场完整战斗验收。

## ★2026-12-07 03:0x：六键通道全部实弹验证通过（71309 终态）
- 灭 021→015 战斗中真实倒数（用户实弹）、心爆 008→004、星辰/瘟疫/拥抱正常、鞭子兜底翻页正常。
- rotator 已换代状态驱动：每拍读全部 CD → 谁就绪翻谁那页（瘟疫>拥抱>灭>震爆>星辰，全冷却兜底鞭子页键0；1.5s 节奏限制；战斗起始沿重置页记忆）。
- ★非 bug 预期（用户已知）：每次 /reload 清空施放时间戳 → reload 后首施放前 998/不翻页属正常。
- ★铁律：改插件 = 改 repo(game_addons) + 部署 Interface\AddOns + 升 PBVER + /reload 验证 PBVER 变化。今晚 9 个补丁迭代全走此流程。
- 待办：拥抱症状用户未再报（02:58:55 翻页正常）；星辰时长 24 待校准。

## ★2026-12-07 03:1x：用户定案优先级 A（现状序），今晚正式收官
- 用户确认优先级序 A：瘟疫 > 拥抱 > 灭 > 震爆 > 星辰（12-05 口径延续），鞭子=全冷却兜底页（键0）。
- 机制全链实弹闭环：施放→倒数（星辰 016→013）→归零→翻页（03:02:59 星辰页）→循环。
- 「灭坏了/星辰坏了」两轮报障定性：/reload 清空施放时间戳的非 bug 状态（reload 后首施放前 998/不翻页属正常）+ 短战斗未及施放；非通道缺陷（反证：星辰 016→013、灭 021→015 战斗中真实倒数）。
- 判定器工具：tools/_pb_instrument.py（PBVER/PBCASTN/PBCASTDBG/PBCLUEVT/PBUSCSN）。
- 遗留小项：星辰时长 24 待长战斗校准；拥抱症状用户未再报（翻页日志正常）。

## ★2026-12-07 03:2x：MB 到期失联修复（castts-7 实弹通过）
- 根因：MB 8s CD 到期后 MBCD 消费端回退法术层 → 战斗中=998 遮罩 → cd_channel 判 None → 心爆打完第一发整场不再就绪 → rotator 不翻。
- 修复：mbCastT 存在时到期锁定 000（绝不回退遮罩层）。实弹：03:19:41 战斗中到期 → 000 保持 ✓，rotator 按优先级正确响应（瘟疫就绪压过心爆属设计）。
- 六键通道终态：灭 021→015/心爆 008→004/星辰 016→013 均有战斗中真实倒数实证；但灭在 castts-7 的 03:19-03:20 两场复检全程 998（未施放或事件未记录，待灭收尾采样定案）。版本戳现值 castts-8（GCD 导出已加，rotator 不消费）。


## ★2026-12-07 03:5x：CD 时长表用户实测定案（castts-12）
- 用户报实值：灭 18（旧 28 是 12-05 学习值，服务器已改）、星辰 30（确认 castts-11 正确）、心爆 5.5（旧 8 猜值）、瘟疫 24/拥抱 30 与 PBRotate 一致、鞭子 0。
- 长期根因定案：时长表是猜值/旧值 → 覆盖层倒数比游戏 CD 短 → 游戏 CD 未走完就翻页 → 用户按 R 空按（「明明在冷却还在打」的完整解释）。
- 铁律：改时长 = PB_CD_DUR 一行 + 升 PBVER + 部署 + /reload。

## ★2026-12-07 04:0x：全链闭环终验通过（用户手动施放全程在案）
- PBLOG 实证：用户一场手动施放 14 发全部正确记录（灭1309635×2、星辰19304×1、痛/瘟疫/拥抱/心爆/鞭子/盾）。
- 灭 18s 实锤依据（比 018 起步更强）：04:01:58 与 04:02:19 两次成功施放仅隔 ~21s（PBLOG entry-7/14 + cd_channel 000→018）——若真 CD=28 第二发会被按钮挡下，USCS 不触发；触发即真值 ≤21，28 被游戏行为否证。星辰倒数流动（14→10）。rotator 跟手（灭就绪翻灭页→施放→翻震爆页）。
- 终态：castts-12 + 状态驱动 rotator + 鞭子兜底。时长表=用户实值（灭18/星30/心爆5.5）。本场未见故障；但 rotator→星辰页的端到端路径尚未被自然战斗验证过（本场星辰施放在先、翻页在后），待下场自然确认后再言「无遗留」。
- 用户须知（唯一非 bug 行为）：/reload 后各技能需首施放一次才恢复跟踪。


## ★2026-12-07 04:5x：v3 自然战斗判别通过（PBLOG 双灭实证）
- 04:48:00 灭页翻转 = 预读灭的 18s CD 真实到期（非假可放）；新战斗中用户再放灭（PBLOG 实录）→ 018 倒数正常。
- PBLOG 实证两场全部施放在案（鞭子/心爆/灭×2/防护暗影/痛/瘟疫/拥抱/星辰/心灵之火），USCS 通道稳定。
- v3 行为定案：不施放时页面定住；连续施放时页面每 1-2s 跟翻（by design，永远显示下一个该按的）。
- 版本戳 castts-12；全部组件 castts 体系+状态驱动 rotator v3+鞭子兜底。

## ★流程铁律（2026-12-07 04:5x 三连教训）
- ★重启任何带日志的产线进程前，必须先 Copy-Item 日志到 .longtask\backups\（带时间戳）——
  今晚三次重启截断抹掉证据窗口（05:3x rotator flip 窗口、05:47 cd_channel 复现窗口）。
- cd_channel 现状：last_sig/last_cb 分离去重已上线（138f1b2），combat 沿独立入账（0.25s 分辨率）。
- 用户复现窗口若丢失 → 诚实告知重跑，不装没事。

## ★工具：deploy_prod.py（2026-12-07 产线重启模板）
- 用法：python tools\deploy_prod.py cd_channel auto_rotator ...（支持 cd_channel/auto_rotator/bp_tape/buffprobe/keeper）
- 内建铁律四步：①备份日志→.longtask\backups\（时间戳）②Stop ③Start ④验活
- 今晚四次重启截断日志的永久解；以后重启产线一律走它。

## ★版本勘误（2026-12-07 06:1x）
- 插件当前实跑版本 = **castts-16**（补丁 19：PBSWDHIT 灭命中判定 + UNIT_SPELLCAST_FAILED 入 PBLOG，随 castts-16 上线并经 Select-String 部署验证）。此前汇总表误写 castts-15+FAILED 插桩（错位组合），以本条为准。
- 判定器读数口径：PBVER=castts-16 / PBCASTN / PBCASTDBG / PBCLUEVT / PBUSCSN / PBSWDHIT / PBLOG（施放历史环）。

## ★勘误（2026-12-07 06:5x）：灭无血量门（用户实测纠正）
- 旧 v11 记录的「灭走血量/35% 斩杀线」在本服不成立——用户实测 CD 好了随时可放。
- 后续所有灭的判据只看 CD，不看目标血量。

## ★★★ 2026-12-07 07:1x：CD 判定架构终审定案（本服物理极限）
- SLOTDUMP 复核：布局未变（灭7/瘫19/拥31/爆43/星55+179），静态多边条冷却框确认不带真 CD（三发施放实测框架恒 0）。
- **真值唯一来源 = ActionButton7Cooldown（当前显示页的 pos7 框架）**——毫秒级、战斗中不遮罩、已实证（18/24/30/5.5 全对）。
- **最终架构 = 混合双层**：
  · 当前页技能 → 帧真值直读（权威，外推漂移自动否决纠正）
  · 其他页技能 → 施放时间戳外推（实值时长校准，误差 ≤1s 显示粒度）
  · rotator 翻页后帧真值自动接管验证
- 这是本服封印（法术层战斗遮罩+槽层 du=GCD+CLEU 屏蔽+多边条框无 CD）下的物理最优解。
- 六键时长终值：灭18 瘫痪24 拥抱30 心爆5.5 星辰30 鞭子0（channel）。
