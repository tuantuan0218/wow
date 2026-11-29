# tools/ — 解锁器产线与数据层工具

> 2026-11-26 重写（审计 §7.A-3 定案），2026-11-29 随二次考古更新（v12 / SendInput / auto_recover）。
> 本文件是**唯一可信的现役清单**。与 START_HERE.md / HANDOFF 冲突时以本文件 + 代码为准；
> 历史探针在 `../archive/tools_probes/`。

## 现役（9 Python + 2 Lua 插件）

| 文件 | 作用 | 启动 |
|---|---|---|
| `luaenv.py` | 内存只读原语层（库，基类）：句柄/模块基址/rd-q-b1/alive，全库唯一实现 | 库（被 pbread/Proc 继承） |
| `pbread.py` | 内存只读层：直读 `_G` 全局（决策源 PBRNextSpellID），跨 tick 节点缓存（继承 luaenv） | 库（`from pbread import GlobalReader`） |
| `unlocker.py` | 解锁器 CLI：check/arm/cast/cast-d/**run(v4.6 任意 Lua)**/buff/verify/disarm/session | `python unlocker.py <pid> <cmd>` |
| `pbrotate_tap.py` | 产线主环：轮询决策源 → unlocker cast（GCD 门禁 + 色块反否） | `python pbrotate_tap.py <pid> dry|run` |
| `flash_tap.py` | v4.6 偷梁换柱 shellcode：argmode 0=number/1=keep/2=zero/**3=string**；`call --str` = RunScript 通道 | 由 unlocker 编排，勿直调 |
| `wowtap_precheck.py` | 靶预检：实测白名单为主 + 静态 div 扫描；只有 OK 可进产线 | `python wowtap_precheck.py <pid> <API名>` |
| `keymux.py` | 跨进程发键互斥（库）：pixelbridge ↔ keeper stamp/free | 库 |
| `wininput.py` | SendInput 硬件级发键共享层（库）：x64 INPUT 结构体 40B + 尺寸自检 + 返回值检查 | 库 |
| `aura_reader_v12.py` | 光环真值：v12 新布局（施法id@dur-0xC、状态位@dur+8、serial 2.8M~4.0M），~25ms 热窗口 + ~90s 全堆扫，原子写 `aura_data.json` | 常驻 |
| `buff_keeper.py` | 自动补 buff：读 aura_data.json → **前台 PostMessage 优先（快、不动焦点）+ SendInput 兑底**；后台先抢前台（33c5d5b 勘误：PostMessage 后台不执行）。2026-11-30 新增：例行刷新走确认窗、地图门禁、双风暴熔断、第4键 ' 暗影防护 | 常驻 |
| `auto_recover.py` | 游戏/tap 看门狗：崩溃→relaunch→盲驱→arm→strlen 复验（不监控 reader/keeper） | 常驻 |
| `../game_addons/FlashTapDriver/` | 哨兵驱动 v2.9：每帧 pcall(strfind, SENT, SENT)，驱动 tap 通道 | 游戏内插件 |
| `../game_addons/PBRotate/` | 决策状态机：decide() → `_G.PBRNextSpellID`（v13 冻结区） | 游戏内插件 |

**已失去现役身份（勿再列现役）**（2026-11-29 已从仓库删除）：
`hp_stream.py`（地址硬编码、pb_data.json 零消费者）、`lua_probe20`（已被 v4 偷梁换柱取代）、
`wait_world.py`/`wait_ready.py`（自记"已死勿依赖"，verify_chain 取代）、`aura_reader.py`/`_v8`/`_v9`/`_v10`（旧代 reader，已删）。
`aura_reader_v11.py` 保留作旧布局回退，v12 稳定后再归档。

## 离线验证器

| 文件 | 作用 |
|---|---|
| `preflight.py` | **产线改动后先跑这个**：串起全部离线自测（语法/结构体/keeper 回归/门禁/shellcode），全绿再上游戏。已挂 pre-commit |
| `selftest_buff_keeper.py` | buff_keeper 回归 16 项（GCD 硬约束/比例顺序/具名返回/轮转/发键/编码） |
| `selftest_pbrotate_tap.py` | 主环门禁 11 项断言（stub 注入，零进程） |
| `_verify_v46.py` | shellcode v4.6 离线验证（不需游戏进程）：长度/特征/capstone 跳转边界 |

## 运行时产物（勿手编）

`aura_data.json`、`flash_tap_state.json`、`keymux.json`、`*.log` —
运行时生成/覆盖，进程占用中的日志不要删。

## 已归档

`../archive/tools_probes/` — 历史探针六大类 + 旧 probe dll。
`_exp9_*` 等实验族去向见 `../docs/代码库考古与认知成本审计-20261126.md`（G1-G10）。
