# 自动补 buff 系统 V2 —— PostMessage 突破版（2026-11-29）

> 基线：HEAD `5d4d88d`。前作 `HANDOFF_BUFF_KEEPER.md`（d8c8b47，2026-11-29 01:20）。
> 本文档记录 11-29 凌晨到 06:25 的一轮大修：找到并修复「不补/乱补/反应慢」的全部根因。

---

## 0. 一句话

**发键从 SendInput（需抢前台）换成 PostMessage（直接投递窗口消息，与前台无关）。**
三 buff 掉落后实测 **112 / 164 / 191ms 补回**；此前游戏在后台时要 **15 次重试 / 105 秒**。

---

## 1. 这一轮修了什么（按发现顺序）

| # | 症状（用户视角） | 真根因 | 修复 | 提交 |
|---|---|---|---|---|
| 1 | 游戏里心火满值，reader 报 25s，keeper 狂补 | buff 重施后记录搬到新地址，hot 窗口(±32KB)仍指旧残留记录 | reader 见剩余骤降>8s/轮 → 旧地址±2MB 复核重定位 | `b80e637` |
| 2 | 神圣之灵 5 秒「补上」40 次，剩余却没涨 | 确认判据「target not in present」在记录搬家/死亡残留时恒真 | 续期确认改为「剩余必须增加>0.5s」 | `b80e637` |
| 3 | 死了复活不补 / 什么都不补 | 「连续6次失败→全员停300秒」是已证伪的客户端拦截假设遗留 | 删除，单键退避封顶 8s，其余键照常 | `2e3b49c` |
| 4 | 反应太慢 | 确认超时 3s + 退避 2s，失败后干等 5 秒才重试 | 确认 0.8s、退避 0.3s 起 | `3dcdede` |
| 5 | **游戏在后台就补不上（总根）** | SendInput 需抢前台，Windows 前台锁拒绝 → 15 次/105 秒 | **PostMessage 发键，不需前台** | `5d4d88d` |

---

## 2. PostMessage 通道（核心突破）

```python
def post_char(ch):
    vk = _VK[ch]; scan = user32.MapVirtualKeyW(vk, 0)
    lp = 1 | (scan << 16)
    user32.PostMessageW(hwnd, 0x0100, vk, lp)          # WM_KEYDOWN
    time.sleep(0.03)
    user32.PostMessageW(hwnd, 0x0101, vk, lp|0xC0000000)  # WM_KEYUP
```

**要点**：
- `PostMessageW.argtypes` 必须声明 HWND 为 `c_void_p`，否则 64 位指针截断 → 发错窗口。
- `press_char`：PostMessage 优先，SendInput 兜底。
- 真实是否生效仍由 `read_state` 确认（剩余涨没涨），不靠 PostMessage 返回值。

**实测**：
```
06:25:20 神圣之灵缺失 → 112ms 补上
06:25:25 真言术韧缺失 → 164ms 补上
06:25:27 心灵之火缺失 → 191ms 补上
```

---

## 3. 当前参数（tools/buff_keeper.py）

| 参数 | 值 | 依据 |
|---|---|---|
| GCD | 1.6s | 游戏全局冷却 1.5s + 0.1 余量 |
| SCAN_INTERVAL | 50ms | reader 25ms 刷一次 |
| KEY_CD | 180s | 单键补挂冷却 |
| KEY_CD_OK | 60s | 确认成功后冷却 |
| 例行刷新 | 剩余 < 时长×20% | 心火 120s / 灵韧 720s |
| 紧急续期 | 剩余 < 时长×15% | 心火 90s / 灵韧 540s |
| 确认超时 | 0.8s | 施法落地实测 150-200ms |
| 失败退避 | 0.3s 起封顶 8s | 快速重试 |

---

## 4. 已知限制（未解决，慎言"彻底修好"）

1. **只监控 3 个 buff**（心火 8914 / 神圣 2791 / 韧 19852）。内存里还有 9-12 个其它 aura
   记录（未识别施法 id），reader 看不见、掉了不补。用户身上若有其它 buff 掉了，系统无感。
2. **无法区分"你的 buff"和"别人的/环境的"记录**。内存里 15+ 条 aura 记录，只有 3 条被
   白名单认领。要做"完整读所有 buff"需先解决归属判定（当前无可靠字段）。
3. **死亡无门禁**：死亡后残留记录靠"续期剩余不涨→判失败"兜底，不是主动判死。复活后
   能补，但依赖补键成功。
4. **记录搬家复核**（`b80e637`）只在剩余骤降时触发，冷启动锁定错地址需等全堆扫（90s）纠正。

---

## 5. 验证方法（不碰视觉，纯内存）

```bash
# 看 reader 报什么
python -X utf8 -c "import json;[print(a['name'],a['end_left_ms']//1000) for a in json.load(open('tools/aura_data.json'))['auras']]"

# 看补挂耗时（T0检测→T1发键→T2确认）
tail -20 tools/buff_keeper_stdout.log

# 手动验证 PostMessage 发键有效（发 / 看心火剩余是否跳涨）
python -c "import ctypes,time;u=ctypes.WinDLL('user32');h=0x1a0160;v=0xBF;s=u.MapVirtualKeyW(v,0);lp=1|(s<<16);u.PostMessageW(h,0x100,v,lp);time.sleep(0.03);u.PostMessageW(h,0x101,v,lp|0xC0000000)"
```

---

## 6. 三进程

```
I:\Python314\python.exe -u tools/aura_reader_v12.py       # 读内存 → aura_data.json
I:\Python314\python.exe -u tools/buff_keeper.py 1e18      # 轮询 → PostMessage 补键
I:\Python314\python.exe tools/auto_recover.py 30          # 游戏/tap 看门狗
```

自检：`python tools/preflight.py`（31 项 keeper 断言 + 门禁 + shellcode）。
