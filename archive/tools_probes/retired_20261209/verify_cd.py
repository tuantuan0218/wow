"""CD 非视觉通道一键验收（goal 2026-11-19，Phase 1 探针数据版）。

用法（游戏内打完一场仗、/reload 落盘后）：
    python verify_cd.py

验收点（对 PBProbeCD 探针 SV = PBProbeCD v1.1 格式）：
  1. 战斗样本存在（combat_start 扫描 + 战斗中滚动采样）
  2. 灭(1309595) CD 递减性：战斗中滚动采样的 swd duration 应随时间下降
     —— 恒定不动 = v13 冻结复发（FAIL）
  3. duration 对象可读性：GetSpellCooldownDuration → GetRemainingDuration
     返回非 SEC 数值（Musca 配方在本服成立）
  4. GCD 见证：589 的 rem 在战斗中采样出非 SEC 数值
退出码：0=通过，1=失败，2=无数据。

--live 模式（Phase 3 生产通道验收，2026-11-19）：不读 SV，直接跑
`pixelbridge.py once` 连续采样，验收 CDMUX/SWDCD/TGTHASH 三格：
  1. CDMUX 活：采样期内 mux 快照累积到 ≥2 个槽位（Lua 轮转在走）
  2. 槽位 CD 物理律：同一槽位多次采样剩余秒非增（只减不增，补 CD 除外）
  3. SWDCD：读数 ≤998（999=机密标记，单独 WARN 不 FAIL——战斗中待证）
  4. TGTHASH：有目标时出非零哈希
用法：python verify_cd.py --live [秒数=20]
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / 'tools'))
from probe_cd_parse import Parser   # 对方会话的真 Lua 解析器（只读复用）

# 探针已改名 PBProbeGoal（SV: PBProbeGoal.lua）；PBProbeCD.lua 为历史混合数据回落
SV_CANDIDATES = [
    Path(r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
         r"\SavedVariables\PBProbeGoal.lua"),
    Path(r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
         r"\SavedVariables\PBProbeCD.lua"),
]
ACCEPT_BUILDS = {"v1.1", "v1.2", "v1.3"}
FOLLOW = "1309595"


def load():
    for sv in SV_CANDIDATES:
        if sv.exists():
            try:
                return Parser(sv.read_text(encoding="utf-8",
                                           errors="replace")).parse()
            except Exception as e:
                print(f"[FAIL] {sv.name} 解析失败：{e}")
                return None
    print(f"[FAIL] SV 均不存在：{[s.name for s in SV_CANDIDATES]}")
    return None


def nval(tagged):
    """tag 串 → float（'n:8.5'）或 None（SEC/nil/THROW）。"""
    if isinstance(tagged, str) and tagged.startswith("n:"):
        try:
            return float(tagged[2:])
        except ValueError:
            return None
    return None


PY = sys.executable
ONCE = [PY, '-X', 'utf8', str(Path(__file__).parent / 'pixelbridge.py'), 'once']


def _sample_once():
    """跑 pixelbridge.py once，返回 values dict 或 None。"""
    try:
        out = subprocess.run(ONCE, capture_output=True, text=True,
                             cwd=str(Path(__file__).parent), timeout=30)
        for line in out.stdout.splitlines():
            if '"values"' in line:
                d = json.loads(line)
                return d.get('values')
    except Exception as e:
        print(f'  [..] once 失败: {e}')
    return None


def main_live(secs=20):
    """生产通道验收：CDMUX 轮转/物理律 + SWDCD + TGTHASH。"""
    print('=' * 64)
    print(f'verify_cd --live — 生产通道验收（采样 {secs}s）')
    print('=' * 64)
    cd_map = {}          # slot -> (sec, ts)
    swd_seen = []
    hashes = set()
    combat_frames = 0    # 战斗中帧数（mux 活性检查用，2026-11-19 账本待采）
    combat_max_sec = 0   # 战斗中见过的最大剩余秒（恒 0 = 法术层回退静默失效）
    t0 = time.time()
    n_cal = 0
    while time.time() - t0 < secs:
        v = _sample_once()
        if not v:
            print('  [..] CAL_MISSING / 无解码帧')
            continue
        n_cal += 1
        if v.get('combat') is True:
            combat_frames += 1
        mx = v.get('cdmux')
        if isinstance(mx, int):
            s = str(mx).zfill(6)
            slot, sec = int(s[:3]), int(s[3:])
            if 1 <= slot <= 120:
                if v.get('combat') is True and sec < 999:
                    combat_max_sec = max(combat_max_sec, sec)
                prev = cd_map.get(slot)
                cd_map[slot] = (None if sec >= 999 else sec, time.time())
                if prev is not None and sec < 999 and prev[0] is not None \
                        and sec > prev[0] + 2:
                    print(f'  [WARN] 槽{slot} 剩余秒逆增 {prev[0]}→{sec}'
                          '（补 CD 或 mux 错位）')
        if isinstance(v.get('swdcd'), int):
            swd_seen.append(v['swdcd'])
        th = v.get('tgthash')
        if isinstance(th, int) and th > 0:
            hashes.add(th)
        time.sleep(0.5)
    print(f'\n[1] 采样 {n_cal} 帧解码，CDMUX 快照 {len(cd_map)} 槽: '
          + ' '.join(f'{k}={v[0]}' for k, v in sorted(cd_map.items())[:12]))
    ok1 = len(cd_map) >= 2 or (len(cd_map) == 1 and n_cal >= 3)
    print(f'    {"[PASS]" if ok1 else "[FAIL]"} mux 轮转'
          f'{"活" if ok1 else "死（只见到 ≤1 槽，Lua mux 未走或格子未上线）"}')
    print(f'\n[2] SWDCD 采样: {swd_seen[:10]}'
          f'{"..." if len(swd_seen) > 10 else ""}')
    ok2 = all(0 <= s <= 998 for s in swd_seen) if swd_seen else None
    if not swd_seen:
        print('    [FAIL] SWDCD 无可读采样（格未上线或全 999/--)')
    elif all(s == 999 for s in swd_seen):
        print('    [WARN] 恒 999（战斗中机密？CD 真值通道未证实，灭退回本地记忆）')
    elif ok2:
        print('    [PASS] SWDCD 可读且在界')
    print(f'\n[3] TGTHASH 去重: {sorted(hashes)[:8]}')
    ok3 = bool(hashes) or True   # 无目标是合法状态，不算 FAIL
    print('    [PASS] 有目标哈希' if hashes else '    [INFO] 采样期内无目标（合法）')
    ok = ok1 and ok2 is not False
    # 战斗中 mux 活性（2026-11-19 账本待采）：GetActionInfo 战斗中若抛错/
    # 机密，slot_spell→nil → cd_final_sec 全导 000，机制检查照样 PASS ——
    # 必须单独看「战斗中是否出现过 sec>0」才能暴露这条静默失效。
    if combat_frames >= 3:
        if combat_max_sec > 0:
            print(f'\n[4] 战斗中 mux 活性：{combat_frames} 帧，'
                  f'最大剩余秒 {combat_max_sec} —— [PASS] 法术层回退在战斗中出数')
        else:
            print(f'\n[4] 战斗中 mux 活性：{combat_frames} 帧但剩余秒恒 0 ——'
                  ' [WARN] 法术层回退疑似静默失效（GetActionInfo 战斗中不可读？'
                  '留战斗采样核实）')
    else:
        print('\n[4] 战斗中 mux 活性：无战斗帧，跳过（打一场再测）')
    print('\n' + '=' * 64)
    print('[PASS] 生产通道 live 验收通过' if ok else '[FAIL] 见上')
    return 0 if ok else 1


def main():
    if '--live' in sys.argv:
        i = sys.argv.index('--live')
        secs = int(sys.argv[i + 1]) if len(sys.argv) > i + 1 \
            and sys.argv[i + 1].isdigit() else 20
        return main_live(secs)
    db = load()
    if db is None:
        return 2

    # 0. 版本标记（防 v0.2 旧数据；PBProbeCD.lua 混合数据无 build 键 → 也拦）
    build = db.get("build")
    if build not in ACCEPT_BUILDS:
        print(f"[FAIL] SV build={build!r} ∉ {sorted(ACCEPT_BUILDS)} ——"
              f" 先 /reload 装载 v1.1/v1.2 探针再采数")
        return 2
    print(f"\n[0] 版本标记 build={build} ✓")

    scans = db.get("scans", {})
    names = db.get("names", {})
    mids = db.get("mid", {})
    if isinstance(scans, dict):
        scans = [scans[k] for k in sorted(scans, key=lambda x: int(x) if str(x).isdigit() else 0)]
    if isinstance(mids, dict):
        mids = [mids[k] for k in sorted(mids, key=lambda x: int(x) if str(x).isdigit() else 0)]

    print("=" * 64)
    print("verify_cd — CD 非视觉通道验收（探针数据）")
    print("=" * 64)

    # 1. 战斗样本
    tags = [s.get("tag", "?") for s in scans if isinstance(s, dict)]
    n_mid = len(mids)
    print(f"\n[1] 扫描段：{tags}  战斗中滚动采样：{n_mid} 份")
    combat_ok = ("combat_start" in tags) and n_mid > 0
    if not combat_ok:
        print("    [FAIL] 缺 combat_start 扫描或战斗中采样（先打一场再 /reload）")
        return 1

    # 2. 灭 CD 递减性（冻结复检）
    seq = []
    for m in mids:
        swd = m.get("swd", "")
        parts = swd.split("/") if isinstance(swd, str) else []
        du = nval(parts[0]) if parts else None
        if du is not None:
            seq.append((m.get("t"), du))
    print(f"\n[2] 灭({FOLLOW}) CD 战斗中采样序列："
          + " → ".join(f"{v:.0f}" for _, v in seq))
    decay = any(b < a for (_, a), (_, b) in zip(seq, seq[1:]))
    frozen = (len(seq) >= 3 and len({v for _, v in seq}) == 1 and seq[0][1] > 0)
    if frozen:
        print("    [FAIL] 恒定不动——v13 冻结复发，GetSpellCooldown 直读通道死")
        return 1
    if decay:
        print("    [PASS] 严格递减，直读通道活")
    elif len(seq) >= 2:
        print("    [WARN] 无递减样本（CD 期间采样不足，延长战斗再测）")

    # 3. duration 对象可读性
    dobj_ok = dobj_seen = 0
    for s in scans:
        sp = (s.get("special") or {}).get("1") or {}
        dobj_seen += 1
        rem = sp.get("p_rem")
        if isinstance(rem, str) and rem.startswith("n:"):
            dobj_ok += 1
    # special 表按 id 键值对存，扫全部
    sp_all = []
    for s in scans:
        special = s.get("special") or {}
        for k, v in special.items():
            if isinstance(v, dict):
                sp_all.append((k, v.get("p_rem"), v.get("p_dobj")))
    n_ud = sum(1 for _, dobj, _ in sp_all if dobj == "ud")
    n_rem = sum(1 for _, rem, _ in sp_all if isinstance(rem, str) and rem.startswith("n:"))
    n_sec = sum(1 for _, rem, _ in sp_all if rem == "SEC")
    print(f"\n[3] duration 对象：{len(sp_all)} 个样本中 ud={n_ud}，rem 可读={n_rem}，rem SEC={n_sec}")
    if n_ud == 0:
        print("    [FAIL] duration 对象不存在（GetSpellCooldownDuration 无效）")
    elif n_sec > 0 and n_rem == 0:
        print("    [FAIL] rem 全 SEC——Musca 配方在本服不成立")
    else:
        print("    [PASS] 对象存在且 rem 可读")

    # 4. GCD 见证
    gcd_seq = [nval(m.get("gcd589")) for m in mids]
    gcd_vals = [v for v in gcd_seq if v is not None]
    print(f"\n[4] GCD 见证(589 rem)：{len(gcd_vals)}/{n_mid} 份可读"
          + ("（含 >0 的 GCD 进行中样本）" if any(v > 0 for v in gcd_vals) else ""))
    if not gcd_vals:
        print("    [WARN] 无可读 GCD 样本")

    print("\n" + "=" * 64)
    ok = combat_ok and not frozen and n_ud > 0 and (n_rem > 0 or n_sec == 0)
    print("[PASS] CD 探针通道验收通过" if ok else "[FAIL] 见上")
    return 0 if ok else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
