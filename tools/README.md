# tools/ — 解锁器产线与数据层工具

> 2026-11-26 重写（审计 §7.A-3 定案），2026-12-11 随 reader 退役更新。
> 本文件是**唯一可信的现役清单**。与 HANDOFF 冲突时以本文件 + 代码为准；
> 历史探针在 `../archive/tools_probes/`。

## 现役（8 Python + 2 Lua 插件）

| 文件 | 作用 | 启动 |
|---|---|---|
| `luaenv.py` | 内存只读原语层（库，基类）：句柄/模块基址/rd-q-b1/alive，全库唯一实现 | 库（被 pbread/Proc 继承） |
| `pbread.py` | 内存只读层：直读 `_G` 全局（决策源 PBRNextSpellID/BPState），跨 tick 节点缓存（继承 luaenv） | 库（`from pbread import GlobalReader`） |
| `unlocker.py` | 解锁器 CLI：check/arm/cast/cast-d/**run(v4.6 任意 Lua)**/buff/verify/disarm/session | `python unlocker.py <pid> <cmd>` |
| `flash_tap.py` | v4.6 偷梁换柱 shellcode：argmode 0=number/1=keep/2=zero/**3=string**；`call --str` = RunScript 通道 | 由 unlocker 编排，勿直调 |
| `wowtap_precheck.py` | 靶预检：实测白名单为主 + 静态 div 扫描；只有 OK 可进产线 | `python wowtap_precheck.py <pid> <API名>` |
| `keymux.py` | 跨进程发键互斥（库）：pixelbridge ↔ keeper stamp/free | 库 |
| `wininput.py` | SendInput 硬件级发键共享层（库）：x64 INPUT 结构体 40B + 尺寸自检 + 返回值检查 | 库 |
| `buff_keeper.py` | 自动补 buff：**唯一真值 = buffprobe_state.json（BPState v9）**，probe 不可用即静默（reader 兜底已退役）。死亡/蓝量门禁同源 BPState（色格退役，2026-12-11）。前台 PostMessage 优先 + SendInput 兑底；只在游戏前台发键。地图门禁、双风暴熔断、第4键 ' 暗影防护 | 常驻 |
| `auto_recover.py` | 游戏/tap 看门狗：崩溃→relaunch→盲驱→arm→strlen 复验；看护 keeper/probe | 常驻 |
| `../game_addons/FlashTapDriver/` | 哨兵驱动 v2.9：每帧 pcall(strfind, SENT, SENT)，驱动 tap 通道 | 游戏内插件 |
| `../game_addons/PBRotate/` | 决策状态机：decide() → `_G.PBRNextSpellID`（v13 冻结区） | 游戏内插件 |

**已失去现役身份（勿再列现役）**（2026-11-29 已从仓库删除）：
`hp_stream.py`（地址硬编码、pb_data.json 零消费者）、`lua_probe20`（已被 v4 偷梁换柱取代）、
`wait_world.py`/`wait_ready.py`（自记"已死勿依赖"，verify_chain 取代）、`aura_reader.py`/`_v8`/`_v9`/`_v10`（旧代 reader，已删）。

**★2026-12-11 退役（档2-2，移 `../archive/tools_probes/retired_20261209/`）**：
`aura_reader_v12.py`（熔断实证：sweep 连续 0 命中 47 次、12-11 全天零供数；probe 供数比 1417:35）——
keeper 的 reader 兜底分支、auto_recover 看护、deploy_prod/prod_status 席位同日移除；
`cd_mem_dbl.py`（已被 cd_channel 整链取代，堆扫描 FPS 卡顿源）随之退役。

## 协作交付区（2026-12-19 入库，双人协作）

产线现役之外，为「魔兽双人协作」（见 `../docs/双人协作说明.md` 与根目录「魔兽协作中心.html」）新入三组交付物：

| 目录 | 内容 | 说明 |
|---|---|---|
| `ahk/` | KeyRepeat（单键连发，源码+exe+构建脚本）+ 暗牧色块循环骨架/原理（协作者向移植指引见 `ahk/README.md`） | toolchain 不入库：`build.ps1` 用环境变量 `AHK_TOOLCHAIN` 指向第三方 AHK 便携目录 |
| `bridge/` | `bridge.ps1`（模型-游戏桥：截屏/键鼠注入）、`lua_check.py`（Lua 块平衡粗检） | 独立小工具，无产线依赖 |
| `disguise/` | AddOns 换装流水线 + 换装报告（账号目录名已脱敏）+ 监控地图与加固 | 本机驱动清单与残留扫描原始输出不入库 |

## 离线验证器

| 文件 | 作用 |
|---|---|
| `preflight.py` | **产线改动后先跑这个**：串起全部离线自测（语法/结构体/keeper 回归/shellcode），全绿再上游戏。已挂 pre-commit |
| `selftest_buff_keeper.py` | buff_keeper 回归 82 项断言（GCD 硬约束/真值两层/门禁/发键/编码） |
| `_verify_v46.py` | shellcode v4.6 离线验证（不需游戏进程）：长度/特征/capstone 跳转边界 |

## 运行时产物（勿手编）

`buffprobe_state.json`、`cd_mem.json`、`flash_tap_state.json`、`keymux.json`、`*.log` —
运行时生成/覆盖，进程占用中的日志不要删。
（`aura_data.json` 随 reader 退役不再产出，历史副本可删。
  色格截屏解码随档2-1 退役（2026-12-11）：网格默认不上屏，`pixelbridge.py once/contract` 仅存档备用。）

## 已归档

`../archive/tools_probes/` — 历史探针 + 退役产线组件（retired_20261209/）。
`_exp9_*` 等实验族去向见 `../docs/代码库考古与认知成本审计-20261126.md`（G1-G10）。
