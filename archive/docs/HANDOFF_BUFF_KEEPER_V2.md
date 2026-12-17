# 自动补 buff 系统 — 可复审交接（2026-11-29 终版；★2026-11-30 增量 47 三层真值改造，见文末）

> HEAD 基线：`64cef47`。前作 `HANDOFF_BUFF_KEEPER.md`（d8c8b47，01:20）。
> **本文档每个结论都附「证据 + 复现命令」，复审者应能逐条独立验证。**
> ⚠ 本文档包含一次我的误判订正（PostMessage），请重点看 §3。

---

## 0. 系统一句话

`aura_reader_v12.py` 读游戏内存 → 写 `tools/aura_data.json` → `buff_keeper.py` 轮询 →
发键补 4 个 buff（心火/神圣之灵/真言术韧/暗影防护，2026-11-30 起第4键='）→ 下一轮 reader 确认剩余时间真的涨了。

---

## 1. 这一轮（11-29 01:20 → 07:10）的 6 次修复

| # | 症状（用户原话） | 真根因 | 修复 | 提交 | 复审方法 |
|---|---|---|---|---|---|
| 1 | 反复补、心火满值却报 25s | buff 重施后记录搬家，hot 窗口指旧残留记录 | 剩余骤降>8s/轮 → ±2MB 复核取最长 | `b80e637` | 看 reader 日志 `auras` 数与 json 是否一致 |
| 2 | 神圣之灵 5 秒「补上」40 次 | 确认判据「present 即成功」在残留记录下恒真 | 续期须验证剩余增加>0.5s | `b80e637` | grep 日志有无同一 buff 短时间多次「✓」 |
| 3 | 死了复活不补 / 都不补 | 「6次失败停300秒」是已证伪的客户端拦截假设 | 删，单键退避封顶 8s | `2e3b49c` | grep `wait = 300` 应为空 |
| 4 | 反应太慢 | 确认超时3s + 退避2s，失败干等5秒 | 确认0.8s、退避0.3s起 | `3dcdede` | 看日志 T0→T2 差值 |
| 5 | （我误判，见§3） | PostMessage 后台无效 | 后台仍须抢前台 + 抢后轮询确认 | `33c5d5b` | 见 §3 |
| 6 | **过地图开始反复补** | 过地图 aura 池搬远+碎片化(hot 2→20)，±2MB 复核覆盖不到 | 复核 ±16MB + 失败触发全堆扫 | `64cef47` | 过地图后看 reader `auras` 是否掉到 2 |

---

## 2. 当前参数（`tools/buff_keeper.py` 顶部常量）

| 参数 | 值 | 行号/依据 |
|---|---|---|
| GCD | 1.6s | 游戏全局冷却 ~1.5s + 0.1 余量 |
| SCAN_INTERVAL | 0.05s | reader 25ms 写一次 |
| KEY_CD | 180s | 单键补挂冷却 |
| KEY_CD_OK | 60s | 确认成功后冷却 |
| REFRESH_RATIO | 0.20 | 例行刷新：剩余<时长×20% |
| URGENT_RATIO | 0.15 | 紧急续期：剩余<时长×15% |
| 确认超时 | 0.8s | `while time.time() - t_ok0 < 0.8` |
| 失败退避 | 0.3s 起封顶 8s | `min(0.3 * (2**(min(fail_streak,6)-1)), 8)` |

**复审**：`grep -nE 'GCD =|SCAN_INTERVAL =|REFRESH_RATIO =|URGENT_RATIO =' tools/buff_keeper.py`

---

## 3. ★我的误判订正（必读）

**我曾提交 `5d4d88d` 称「PostMessage 发键绕开前台锁」——这是错的。**

- **误判依据**：06:21 用 PostMessage 发 `/`，心火 146s→598s，成功。
- **但当时游戏恰好在前台**（`GetForegroundWindow pid=40700`，我没注意这个变量）。
- **反证**（07:00 实测，游戏在后台 fg=Edge/31876）：
  ```
  PostMessage 发 / 连 5 次 → 心火 present 仍缺，剩余不涨
  ```
- **结论**：PostMessage 后台时消息入队但游戏不执行。它**不等于**绕开前台锁。
- **已修**（`33c5d5b`）：`press_char` 先判是否已前台；后台必须抢前台。
- **复审命令**（需游戏在后台时跑）：
  ```bash
  python -c "import ctypes,time,json;u=ctypes.WinDLL('user32');u.PostMessageW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_size_t,ctypes.c_void_p];h=0x1a0160;s=u.MapVirtualKeyW(0xBF,0);lp=1|(s<<16);[u.PostMessageW(h,0x100,0xBF,lp) or u.PostMessageW(h,0x101,0xBF,lp|0xC0000000) for _ in range(5)]"
  # 然后看 tools/aura_data.json 心火剩余是否跳涨；后台时应 NO
  ```

> **教训（对应记忆 [[judgment-over-arithmetic]]）**：单次成功不能定论，必须控住「前台/后台」这个变量做对照。我这次没控，误判又浪费了一小时。

---

## 4. 仍然存在的限制（复审请重点质疑这里）

1. **只监控 4 个 buff**（2026-11-30 起；此前 3 个）。内存实测有 **13-15 个 aura 施法 id**，reader 白名单只认
   1006/2791/14818。其它（10156/1297774/416221/19857… 等）掉了**不补、可能无感**。
   - 复现：`PYTHONIOENCODING=utf-8 python <枚举脚本>` 见 §6。

2. **无法区分「你的 buff」和「别人的/环境的/残留」记录**。内存里大量未识别 id，
   归属不明（试过 serial 区间、地址区，都不能可靠区分）。

3. **后台补键依赖抢前台，抢前台在用户主动操作别的窗口时可能失败**
   （Windows 前台锁）。已改为轮询确认+快速重试，但**不保证 100% 成功**。

4. **死亡无主动门禁**。死亡后 buff 记录残留、剩余照常递减，纯内存判不了死活
   （插件全局外部读不到：`pbread.describe('BPDead')` → 「表中不存在」）。
   ★2026-11-30 更新：保守已从单靠「续期剩余不涨」进化为四道护栏（数值以
   `buff_keeper.py` 实际代码为准，勿凭记忆转写）：
   ①短退避 0.3s 起指数、封顶 8s（前 3 次失败）；
   ②震荡熔断（d8cd620）：补上后 10s 内又缺失×3（OSCTT/OSCHIT=10/3）→ 停 120s；
   ③未确认风暴熔断（3211478）：连续 4 次未确认（键发出但未落地）→ 60s；
   ④地图门禁（3211478）：≥2 同时真缺失 → 10s 不发键。
   根治仍需在场验证（死亡判据考古）：本地已有 v3 UnitFields 布局
   （UNIT_FIELD_HEALTH=OBJECT_END+0x12，.tmp_v3_cm_uf.h），按 71139 铁律地址须
   动态锚定；probe4 进程内探针可做但需用户知情同意（挂起全线程，有 #132 崩溃前科）。
   实测：被移除 buff 的僵尸卡照常递减，到期自愈（暗影防护 02:14 实弹 111s→600s
   确认成功），自愈延迟=僵尸剩余时间，不承诺秒级发现。

5. **过地图碎片化**：hot 窗口会从 2 个涨到 14-20 个，扫描变重，已有全堆扫合并但不保证即时。

---

## 5. 验证清单（复审者逐条跑）

```bash
# 1. 进程
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ? { $_.CommandLine -match 'aura_reader|buff_keeper|auto_recover' }"

# 2. reader 读数 vs 全堆扫一致性（§6 脚本）
python -X utf8 -c "import json;[print(a['name'],a['end_left_ms']//1000) for a in json.load(open('tools/aura_data.json'))['auras']]"

# 3. 补挂耗时（应 <300ms）
tail -20 tools/buff_keeper_stdout.log | grep -E 'T0|T1|T2'

# 4. 离线自测（32 项）
python tools/selftest_buff_keeper.py
python tools/preflight.py
```

---

## 6. 附：内存全枚举脚本（区分 reader 白名单内外）

```python
# 用途：列出内存里所有活 aura 记录，标出 reader 认不认识的
import sys; sys.path.insert(0,'tools')
import struct, numpy as np
import aura_reader_v12 as R
now=R.k32.GetTickCount()
from collections import defaultdict
g=defaultdict(lambda:{'n':0,'max':0})
for base,size in R.regions_all():
    off=0
    while off<size:
        n=min(16*1024*1024,size-off); data=R.rd(base+off,n)
        if not data: off+=n; continue
        usable=(len(data)//4)*4-8
        if usable<=24: off+=n; continue
        arr=np.frombuffer(data[:usable],dtype='<u4'); gg=arr.astype(np.int64)
        dur=gg[:-7]; end=gg[1:-6]; st=gg[2:-5]; ser=gg[3:-4]
        m=(dur>=R.DUR_LO)&(dur<=R.DUR_HI)&(end>now)&(end<=now+dur+R.END_SLACK)&(st==1)&(ser>=R.SERIAL_LO)&(ser<=R.SERIAL_HI)
        for i in np.nonzero(m)[0]:
            va=base+off+int(i)*4; cb=R.rd(va-0x0C,4)
            if len(cb)!=4: continue
            cid=struct.unpack('<I',cb)[0]; left=(int(end[i])-now)//1000
            g[cid]['n']+=1; g[cid]['max']=max(g[cid]['max'],left)
        off+=n
for cid in sorted(g):
    print('%-10d count=%-3d max_left=%-6ds %s'%(cid,g[cid]['n'],g[cid]['max'], R.CASTER_NAME.get(cid,'<<未识别>>')))
```

**当前实测输出**（07:00）：13 个 id，只有 3 个有名字，其余 10 个 `<<未识别>>`。
这就是限制第 1、2 条的实证。

---

## 7. 三进程启动命令

```
I:\Python314\python.exe -u tools/aura_reader_v12.py
I:\Python314\python.exe -u tools/buff_keeper.py 1e18
I:\Python314\python.exe tools/auto_recover.py 30
```

---

## 8. 我没有把握的地方（诚实清单）

- 过地图修复（`64cef47`）**没有经过你二次实测**，只验证了「reader 三 buff 读数正常」。
  ★2026-11-30：新地图门禁（`3211478`）同样待实弹验收——下次过图看日志应有
  `⚡ …门禁 10s` 且不连环补。
- 后台抢前台的**长期成功率**没统计（只在个体时刻测过）。
- 你反复说的「点掉后不补」，**目前 4 个 buff（心火/灵/韧/暗影防护）能被补**；如果你点掉的是白名单外的，系统确实无感——这不是 bug 而是当前能力边界。
  ★2026-11-30 实弹语义：白名单内点掉 → 僵尸卡残留 → 剩余走完才自愈（02:14 暗影防护
  111s→600s 确认成功），**不秒级发现**；白名单外仍无感（能力边界未变）。

**结论**：这一轮修了 6 个具体 bug（证据见 §1），但「完整读取并判断你身上所有 buff」这个能力**尚不存在**（§4 限制 1&2）。不要宣称彻底修好。

---

## 9. ★增量 47（2026-11-30 04:xx）——三层真值改造（接手者先读这段，上文部分结论已被本轮推翻）

**本轮之后的数据源优先级变了**：

1. **BuffProbe（UnitAura 游戏真值）赢**：`tools/buffprobe_live.py` 长驻轮询（经 pbread
   内存只读，**免 /reload**——插件已随 auto_recover 重启自动加载）→
   `tools/buffprobe_state.json`。实测内存 reader 的剩余时间失真严重
   （心火 590s vs 真值 597s、神圣之灵 2332s vs 真值 1438s）——§1/§4 的
   「记录搬家/残留」问题在 probe 通道下不存在。
2. **reader 退居二线**：probe 过期/不健康时才用；新增 `blind` 旗标（aura 池迁移
   时整份置疑）+ 复核梯 ±16/±64/±192MB + probe 门控盲区触发全堆扫。
3. **keeper read_state 重写**：probe 健康→赢；probe noAPI（无光环/读图/死亡）→
   静默 ≤120s；两源打架→2s 宽限后信 probe；`blind`→静默。蓝量门禁（v9 BPState
   才有数据）+ 死亡真值（只认 `src=='BPState'`，**BuffProbeDB.dead 是脏数据恒 True**）。

**★pbread Node 步长定案 56（勿改回 48）**：pid 39988 双表实证；48 会系统性漏读
（PBRNextSpellID 曾因此读不到，修复后产线 PBRotate 通道恢复）。详见 HANDOFF.md 增量 47。

**★增量 48（2026-11-30 05:xx）蓝量门禁双源落地**：网格 MANA 格已接入（PixelBridge
Lua slot13 + pixelbridge CELLS + ANCHOR_H 240 + synth 实字形 + contract/test/selftest
全绿），keeper grid_dead_check 子进程顺手带回（10s 缓存）+ v9 BPState 双源；
都无数据 → dormant fail-open（/reload 前旧布局不误拦）。实弹 05:03-05:19 假缺失
风暴消失（T0 仅 2 次且均秒级闭环）。详见 HANDOFF.md 增量 48。

**★增量 49（2026-11-30 06:1x）删 20% 例行刷新**：用户定案「20% 到点续（无论
掉没掉都补一次）」删除，补 buff 只剩 probe 真值判定——真缺失补、快到期（在身
且剩<15%）续、在身不到期不碰。连根清理 REFRESH_RATIO/REFRESH_AT/SKIP_RETRY/
KEY_CD/KEY_CD_OK/key_last（只服务 20% 档），防连按靠 URGENT_CD=5s+震荡熔断+
退避三道。实弹 06:15-06:21 例行刷新残留 0，真缺失补挂 1050/1008ms，暗影防护
剩 67s 触发续期。详见 HANDOFF.md 增量 49。

**新进程**：buffprobe_live（auto_recover 已看护，buffprobe.pid）。
**v9 插件已部署未激活**：mana/dead/防护暗影（游戏内真名）剩余要等 /reload 或重启。
**离线护栏**：selftest 101 项（增量 49 改写后）。
**仍不彻底**：白名单外无感、地图门禁未实弹、v9 未激活——勿对用户宣称「彻底修好」。
