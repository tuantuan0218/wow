# tools/ — 解锁器产线与数据层工具

> 2026-11-26 重写（审计 §7.A-3 定案）：本文件是**唯一可信的现役清单**。
> 与 START_HERE.md / HANDOFF 冲突时以本文件 + 代码为准；历史探针在 `../archive/tools_probes/`。

## 现役（8 Python + 2 Lua 插件）

| 文件 | 作用 | 启动 |
|---|---|---|
| `pbread.py` | 内存只读层：直读 `_G` 全局（决策源 PBRNextSpellID），跨 tick 节点缓存 | 库（`from pbread import GlobalReader`） |
| `unlocker.py` | 解锁器 CLI：check/arm/cast/cast-d/**run(v4.6 任意 Lua)**/buff/verify/disarm/session | `python unlocker.py <pid> <cmd>` |
| `pbrotate_tap.py` | 产线主环：轮询决策源 → unlocker cast（GCD 门禁 + 色块反否） | `python pbrotate_tap.py <pid> dry|run` |
| `flash_tap.py` | v4.6 偷梁换柱 shellcode：argmode 0=number/1=keep/2=zero/**3=string**；`call --str` = RunScript 通道 | 由 unlocker 编排，勿直调 |
| `wowtap_precheck.py` | 靶预检：实测白名单为主 + 静态 div 扫描；只有 OK 可进产线 | `python wowtap_precheck.py <pid> <API名>` |
| `keymux.py` | 跨进程发键互斥（库）：pixelbridge ↔ keeper stamp/free | 库 |
| `aura_reader_v11.py` | 光环真值：无状态快照，10Hz 原子写 `aura_data.json` | 常驻 |
| `buff_keeper.py` | 自动补 buff：读 aura_data.json → PostMessage | 常驻 |
| `../game_addons/FlashTapDriver/` | 哨兵驱动 v2.9：每帧 pcall(strfind, SENT, SENT)，驱动 tap 通道 | 游戏内插件 |
| `../game_addons/PBRotate/` | 决策状态机：decide() → `_G.PBRNextSpellID`（v13 冻结区） | 游戏内插件 |

**已失去现役身份（勿再列现役）**：`hp_stream.py`（地址硬编码、pb_data.json 零消费者）、
`lua_probe20`（已被 v4 偷梁换柱取代）、`wait_world.py`（自记"已死勿依赖"，verify_chain 取代）。

## 离线验证器

| 文件 | 作用 |
|---|---|
| `_verify_v46.py` | shellcode v4.6 离线验证（不需游戏进程）：长度/特征/capstone 跳转边界 |
| `selftest_pbrotate_tap.py` | 主环门禁 11 项断言（stub 注入，零进程） |

## 运行时产物（勿手编）

`aura_data.json`、`flash_tap_state.json`、`keymux.json`、`*.log` —
运行时生成/覆盖，进程占用中的日志不要删。

## 已归档

`../archive/tools_probes/` — 历史探针六大类 + 旧 probe dll。
`_exp9_*` 等实验族去向见 `../docs/代码库考古与认知成本审计-20261126.md`（G1-G10）。
