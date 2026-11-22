# tools/ — 内存数据层与探针工具库

> 2026-11-23 立。本目录 140+ 文件，大部分是历史探针/一次性脚本/运行日志，
> **现役的只有 4 个**。历史探针已归档至 `../archive/tools_probes/`。

## 现役（4 个）

| 文件 | 作用 | 启动 |
|---|---|---|
| `aura_reader_v11.py` | 光环真值：无状态快照扫热点窗口，10Hz 原子写 `aura_data.json` | `python aura_reader_v11.py`（常驻，自动探 PID） |
| `buff_keeper.py` | 自动补 buff：读 `aura_data.json` → PostMessage 按键 | `python buff_keeper.py [duration_s]` |
| `hp_stream.py` | 血量数据层：10Hz 写 `pb_data.json` | `python hp_stream.py <pid> [duration_s]` |
| `lua_probe20.c/.dll` | 现役进程内探针（校验器旁路 tap v3，解锁器链路） | 由注入器加载，非独立运行 |

另有 `keymux.py`（库，非进程）：pixelbridge ↔ keeper 跨进程发键协调。
双方发键后 `stamp()` 登记，keeper 发键前 `free()` 让路 1.4s（GCD），
避免两个注入器互吞键。`keymux.json` 为运行时产物。

注意事项：
- **hp_stream 地址表硬编码**（2026-11-22 锁定），游戏重启后需 `hp_lock.py` 重锁。
- **buff_keeper 四层机制**（键位 / 冷却 / 退避 / 熔断）的演进史见 HANDOFF 增量 24-26；
  客户端对合成按键有按量软拦截，不要盲目提高重试频率。

## 已淘汰（保留作回滚基线，v11 稳定后归档）

- `aura_reader.py`（初代，硬编码死 PID）、`aura_reader_v8.py`、`aura_reader_v9.py`、
  `aura_reader_v10.py` — 见各文件头横幅。

## 一次性 / 方法论脚本（按用途分组）

| 组 | 代表文件 | 说明 |
|---|---|---|
| Lua VM 定位 | `find_vms.py`、`scan_L.py`、`frame_walk.py`、`env_walk.py` | L 定位 / VM 布局（路 B，多数依赖被剥的 GetThreadContext，空转） |
| B2 指针狩猎 | `b2_*.py`、`lua_recon.py` | 活体指针狩猎（.text 全加密，静态反查不可行） |
| B4 死路线 | `gadget_arm*.py`、`gadget_hunt.py`、`trap_scan.json` | 直调 VM API 的死路线（三次崩溃归一，见 HANDOFF 增量 22） |
| GTC 空转 | `burst_*.py`、`rt_scan.py` | GetThreadContext 被剥后实为空转的扫描器 |
| CD 通道探针 | `pb_stream.py`、`verify_ci.py` | CD 通道早期探证（结论入 CD_CHANNEL_SPEC.md） |
| 血量锁定 | `hp_lock.py`、`hp_track.py`、`maxhp_cross.py` | hp_stream 的地址锁定向导与交叉验证 |
| 注入/守护 | `inject_dll.py`、`inject12.py`、`spawn_watch_v2/v3.py`、`hook_inject*.py` | DLL 注入器与出生守护器 |
| 解锁器逆向 | `validator_disasm.py`、`validator_recon.py`、`b2_disasm_fn.py` | 校验器反汇编（增量 22 突破） |
| 发键实验 | `send_chat.py`、`send_chat2.py`、`key_probe.py` | 聊天框注入通道实验（结论：剪贴板+Ctrl+V 唯一可靠） |

## 运行时产物（勿手编）

`aura_data.json`、`pb_data.json`、`last_pool.json`、`*.log`、`*.err.log` —
各脚本运行时生成/覆盖，进程占用中的日志不要删。

## 已归档

`../archive/tools_probes/` — 6 大类历史探针（L环境62 / b2指针狩猎16 / b4死路线26 / GTC空转 / CD通道7 / 截图18）+ 旧 probe dll 17。
