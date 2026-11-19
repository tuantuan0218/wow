"""目标名字非视觉通道一键验收（goal 2026-11-19，Phase 1 探针数据版）。

用法（游戏内选中怪、/reload 落盘后）：
    python verify_tgtname.py [截图.bmp]

验收点（对 PBProbeCD v1.1 探针 SV）：
  0. 版本标记 build=v1.1（防旧数据误判）
  1. 名字采样存在，且至少一条 name 为可读字符串（s:...）
  2. 战斗机密样本：至少一条 name=SEC 且 idSecret 可用
     —— SEC 只证明 API 层机密，渲染真伪必须靠截图人工判读
  3. 有截图时：裁切底部中央 overlay（v1.1 anchor：BOTTOM,0,240，700x190）
     供人工确认 SetText 渲染的是真名还是遮罩/乱码
退出码：0=通道成立（含渲染待人工确认），1=失败，2=无数据。

--live 模式（H3 残留复检，2026-11-20）：不读 SV，跑 `pixelbridge.py once`
连续采样，按帧关联 combat/tgtexist/tgthash，判定战斗中 UnitName 是否 SEC：
  - 战斗中(tgtexist=True)帧 tgthash 出非零 int → 名字明文（SEC 记载改判）
  - 战斗中帧 tgthash=None(--) → SEC 实锤（维持判死，仅保留脱战通道）
用法：python verify_tgtname.py --live [秒数=60]
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / 'tools'))
from probe_cd_parse import Parser

# 探针已改名 PBProbeGoal（SV: PBProbeGoal.lua）；PBProbeCD.lua 为历史混合数据回落
SV_CANDIDATES = [
    Path(r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
         r"\SavedVariables\PBProbeGoal.lua"),
    Path(r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
         r"\SavedVariables\PBProbeCD.lua"),
]
ACCEPT_BUILDS = {"v1.1", "v1.2", "v1.3"}


def load():
    for sv in SV_CANDIDATES:
        if sv.exists():
            try:
                text = sv.read_text(encoding="utf-8", errors="replace")
                # Parser 只认顶级 table：从首个 '{' 起切（同 probe_cd_parse.parse_sv）
                return Parser(text[text.index("{"):]).parse()
            except Exception as e:
                print(f"[FAIL] {sv.name} 解析失败：{e}")
                return None
    print(f"[FAIL] SV 均不存在：{[s.name for s in SV_CANDIDATES]}")
    return None


def as_list(v):
    if isinstance(v, dict):
        return [v[k] for k in sorted(v, key=lambda x: int(x) if str(x).isdigit() else 0)]
    return v or []


PY = sys.executable
ONCE = [PY, '-X', 'utf8', str(Path(__file__).parent / 'pixelbridge.py'), 'once']


def _sample_once():
    try:
        out = subprocess.run(ONCE, capture_output=True, text=True,
                             cwd=str(Path(__file__).parent), timeout=30)
        for line in out.stdout.splitlines():
            if '"values"' in line:
                return json.loads(line).get('values')
    except Exception as e:
        print(f'  [..] once 失败: {e}')
    return None


def main_live(secs=60):
    """战斗中 UnitName SEC 复检：按帧关联 combat/tgtexist/tgthash。"""
    print('=' * 64)
    print(f'verify_tgtname --live — 战斗中名字 SEC 复检（采样 {secs}s）')
    print('  操作：选中怪开打，保持目标不断，游戏窗口勿遮挡')
    print('=' * 64)
    n = combat_tgt = 0
    h_in = h_out = sec_in = combat_none = 0
    hashes_in = set()
    frames = []   # 逐帧落盘（2026-11-20 教训：600s 采样只存汇总，边缘/中段无法回溯）
    t0 = time.time()
    while time.time() - t0 < secs:
        v = _sample_once()
        ts = time.strftime("%H:%M:%S")
        if not v:
            frames.append({"t": ts, "values": None})
            time.sleep(0.4)
            continue
        n += 1
        combat = v.get('combat') is True
        tgt = v.get('tgtexist') is True
        th = v.get('tgthash')
        readable = isinstance(th, int) and th > 0
        frames.append({"t": ts, "combat": combat, "tgt": tgt,
                       "tgthash": th if readable else None})
        if tgt and readable:
            h_out += 1
            if combat:
                h_in += 1
                hashes_in.add(th)
            elif not combat and v.get('combat') is None:
                combat_none += 1   # COMBAT 格没解出，不能算脱战
        elif tgt and combat:
            combat_tgt += 1
            if not readable:
                sec_in += 1
                print(f'  [{time.strftime("%H:%M:%S")}] 战斗中帧: tgthash'
                      f'={th!r}（--/无哈希）')
        time.sleep(0.4)
    # 逐帧时间线落盘（非视觉消费：仅供事后按 t 切边缘/中段）
    fpath = Path('_h3_live_frames.json')
    fpath.write_text(json.dumps(frames, ensure_ascii=False), encoding='utf-8')
    print(f'\n[0] 逐帧时间线已落盘 → {fpath.name}（{len(frames)} 条）')
    print(f'\n[1] 解码 {n} 帧；战斗中+有目标帧 {combat_tgt + h_in}（含哈希帧 {h_in}）；'
          f'有目标但 combat 格未解出 {combat_none} 帧（不计入脱战）')
    print(f'[2] 战斗中哈希去重: {sorted(hashes_in)[:8]}')
    in_tgt = combat_tgt + h_in
    if h_in > 0 and sec_in == 0:
        print('    [改判] 战斗中 UnitName 明文可读——SEC 记载不成立，'
              '名字通道战斗中可用（仍不入控制流）')
    elif sec_in > 0 and h_in == 0:
        print('    [实锤] 战斗中 UnitName SEC——维持判死：战斗部分不可用，'
              '仅保留脱战明文哈希通道（日志用途）')
    elif h_in > 0 and sec_in > 0:
        print(f'    [混合] 明文 {h_in} 帧 / SEC {sec_in} 帧——需看时间线，'
              '可能采到 combat 边缘（开/脱战瞬间明文）')
    else:
        print('    [无样本] 战斗中未采到有目标帧——再打一场重测')
    print('\n' + '=' * 64)
    ok = in_tgt >= 3 and (h_in > 0 or sec_in > 0)
    print('[PASS] H3 战斗中名字复检采到证据' if ok
          else '[FAIL] 证据不足（战斗中帧 ' + str(in_tgt) + '，需 ≥3）')
    return 0 if ok else 1


def main():
    if '--live' in sys.argv:
        i = sys.argv.index('--live')
        secs = int(sys.argv[i + 1]) if len(sys.argv) > i + 1 \
            and sys.argv[i + 1].isdigit() else 60
        return main_live(secs)
    db = load()
    if db is None:
        return 2

    print("=" * 64)
    print("verify_tgtname — 目标名字非视觉通道验收")
    print("=" * 64)

    build = db.get("build")
    if build not in ACCEPT_BUILDS:
        print(f"[FAIL] SV build={build!r} ∉ {sorted(ACCEPT_BUILDS)} ——"
              f" 先 /reload 装载 v1.1/v1.2 探针")
        return 2
    print(f"\n[0] 版本标记 build={build} ✓")

    names = as_list(db.get("names"))
    readable = [e.get("name") for e in names
                if isinstance(e.get("name"), str) and e["name"].startswith("s:")]
    secret = [e for e in names if e.get("name") == "SEC"]
    # tag() 布尔归一为 b:1/b:0（2026-11-19 格式漂移教训）
    exists = [e for e in names if e.get("exists") in ("b:1", "b:True")]
    idsec = [e.get("idSecret") for e in names
             if isinstance(e.get("idSecret"), list)]

    if not names:
        # 不早退（2026-11-20）：names 只在切目标时写且上限 20 条滚动淘汰，
        # mid 里可能仍有 v1.3 战斗中名字证据——降级提示，让 [2.5] 有机会出结论
        print("[WARN] 无 names 采样（切目标即写，滚动上限 20 条）"
              "——看 [2.5] mid 战斗中证据")

    print(f"\n[1] 名字采样 {len(names)} 条：有目标 {len(exists)}，"
          f"可读名 {len(readable)}，机密 {len(secret)}")
    if readable:
        print(f"    可读名样本：{[r[2:] for r in readable[-3:]]}")

    # 2. 机密样本（战斗中 UnitName 走 SEC）
    if names and not exists:
        print("    [FAIL] names 采样从未有目标（先选中怪）——看 [2.5] mid 证据")
    if secret:
        print(f"    [PASS] 采到 {len(secret)} 条 SEC 样本——战斗中 API 层机密成立")
    elif readable:
        print("    [WARN] 目标名全明文（本采样点未触发机密化？补战斗中样本）")
    idsec_strs = [x for lst in idsec for x in lst]
    if idsec_strs:
        print(f"    身份谓词 idSecret 采样：{idsec_strs}")

    # 2.5 战斗中名字复检（H3，探针 v1.3 mid 字段：nm/nm_g/nmSec）
    mids = as_list(db.get("mid"))
    mid_nm = [m for m in mids
              if isinstance(m, dict) and isinstance(m.get("nm"), str)]
    m_sec, m_ok = [], []
    if mid_nm:
        m_sec = [m for m in mid_nm if m["nm"] == "SEC"]
        m_ok = [m for m in mid_nm if m["nm"].startswith("s:")]
        print(f"\n[2.5] 战斗中名字采样（mid，探针 v1.3）："
              f"{len(mid_nm)} 份，SEC {len(m_sec)}，明文 {len(m_ok)}")
        if len(mid_nm) >= 3:
            if m_sec and not m_ok:
                print("    [实锤] 战斗中 UnitName SEC——维持判死：战斗部分不可用，"
                      "仅保留脱战明文哈希通道")
            elif m_ok and not m_sec:
                print(f"    [改判] 战斗中明文可读："
                      f"{[m['nm'][2:] for m in m_ok[-3:]]}"
                      "——SEC 记载不成立")
            else:
                print("    [混合] 明文/SEC 并存——需对时间线（可能采到 combat 边缘）")
            secs = {m.get("nmSec") for m in mid_nm}
            print(f"    nmSec 谓词采样：{sorted(str(x) for x in secs)}")
        else:
            print("    [无样本] mid 名字采样不足 3 份——再打一场重测")
    else:
        print("\n[2.5] 无 mid 名字采样（探针 <v1.3 或未打战斗）")

    # 3. 截图裁切（渲染真伪最终判定）
    shot = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if shot and shot.exists():
        try:
            from PIL import Image
            img = Image.open(shot)
            w, h = img.size
            l, r = max(0, w // 2 - 350), min(w, w // 2 + 350)
            t, b = max(0, h - 700), min(h, h - 230)   # 覆盖新 overlay 位 +460 与旧位 +240
            out = shot.with_name("tgtname_crop.png")
            img.crop((l, t, r, b)).save(out)
            print(f"\n[3] overlay 已裁切 → {out.name}")
            print("    人工判定：显示的是真名 = 透传通道成立；遮罩/乱码 = 通道死")
        except ImportError:
            print("    [!] 无 PIL，人工看整图底部中央")
    else:
        print("\n[3] 未提供截图——渲染真伪未验证（脱战名明文证明不了机密透传）")
        if secret:
            print("    补：战斗中选中怪 → python capture_wow.py probe_c.bmp → 重跑本脚本")

    print("\n" + "=" * 64)
    ok = bool(exists) and (bool(readable) or bool(secret))
    mid_ok = len(mid_nm) >= 3 and (bool(m_sec) or bool(m_ok))
    ok = ok or mid_ok
    verdict = ""
    if mid_ok:
        if m_sec and not m_ok:
            verdict = "；H3：战斗中 UnitName SEC 实锤（仅保留脱战通道）"
        elif m_ok and not m_sec:
            verdict = "；H3：战斗中 UnitName 明文可读（SEC 记载改判）"
        else:
            verdict = "；H3：明文/SEC 混合（需对时间线）"
    print("[PASS] 名字通道数据验收通过（渲染真伪看截图人工判定）" + verdict
          if ok else "[FAIL] 见上")
    return 0 if ok else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
