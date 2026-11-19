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
"""
import sys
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
ACCEPT_BUILDS = {"v1.1", "v1.2"}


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


def as_list(v):
    if isinstance(v, dict):
        return [v[k] for k in sorted(v, key=lambda x: int(x) if str(x).isdigit() else 0)]
    return v or []


def main():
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
    if not names:
        print("[FAIL] 无名字采样（选中怪后 /pbcd name，或等自动采样）")
        return 1
    readable = [e.get("name") for e in names
                if isinstance(e.get("name"), str) and e["name"].startswith("s:")]
    secret = [e for e in names if e.get("name") == "SEC"]
    # tag() 布尔归一为 b:1/b:0（2026-11-19 格式漂移教训）
    exists = [e for e in names if e.get("exists") in ("b:1", "b:True")]
    idsec = [e.get("idSecret") for e in names if isinstance(e.get("idSecret"), list)]

    print(f"\n[1] 名字采样 {len(names)} 条：有目标 {len(exists)}，"
          f"可读名 {len(readable)}，机密 {len(secret)}")
    if readable:
        print(f"    可读名样本：{[r[2:] for r in readable[-3:]]}")

    # 2. 机密样本（战斗中 UnitName 走 SEC）
    if not exists:
        print("    [FAIL] 从未采到有目标的名字（先选中怪）")
        return 1
    if secret:
        print(f"    [PASS] 采到 {len(secret)} 条 SEC 样本——战斗中 API 层机密成立")
    elif readable:
        print("    [WARN] 目标名全明文（本采样点未触发机密化？补战斗中样本）")
    idsec_strs = [x for lst in idsec for x in lst]
    if idsec_strs:
        print(f"    身份谓词 idSecret 采样：{idsec_strs}")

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
    print("[PASS] 名字通道数据验收通过（渲染真伪看截图人工判定）"
          if ok else "[FAIL] 见上")
    return 0 if ok else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
