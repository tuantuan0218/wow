# -*- coding: utf-8 -*-
"""fa_watch.py — FABridge 通道快照：ForeverAuras(眼睛) vs PBRotate(回执账) 对照读口。

用法:
    python -X utf8 tools/fa_watch.py            # 单拍快照
    python -X utf8 tools/fa_watch.py -w 60      # 跟 60 秒，每秒一拍

读全局（tools/pbread.py 全表走查，无需注册）:
    FAVER / FALINK / FADOTSECS / FAMBCD / FASTAT / FABEAT
对照 PBRotate: PBRDotSecs / PBRWhy / PBRNextSpellID / PBRVER

判读:
    FAVER 为 None  → FABridge 未加载（需 /reload；依赖 ForeverAuras 已装）
    FALINK on:0    → FA 在但暗牧包未导入（aura 数 0）
    段语义（★2026-12-14 源码定案修正）: 00=显示未激活, 01-99=剩余秒,
            TT=「显示激活/unit 在」（secretAura st.show 恒真语义——show 与
            光环在位无关，SecretAuraTrigger.lua 146-187，纯 Lua 布尔）, SS=机密
    ★TT/00 不是 DoT 在位信号！在位/计时真值 = FAPROBE(listSignature 尾段
            remaining/expirationTime/duration) + FATRG(durationObject do=) +
            战斗实弹；脱战像素通道 fa_pix.py。
    FAMAP=全 aura 触发器类型普查（fam:type@listkey; . =未映射, sa=secretAura,
            sp=spell, cv=cooldownViewer）；FAERR=探针错误口（ok=无错）
    fa-bridge-4：战斗中 st.show 可能变机密值 → pcall+isSecret 先验后比，
    机密导出 SS（绝不冒充 TT/00）；FASTAT sec= 已修复计数。
    FADOTSECS vs PBRDotSecs 差异 → FA 眼睛 vs 回执账的校正线索
"""
import argparse
import sys
import time

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from pbread import GlobalReader  # noqa: E402

BRIDGE_KEYS = ("FAVER", "FALINK", "FADOTSECS", "FAMBCD", "FASTAT",
               "FASTAT2", "FADIAG", "FAERR", "FASPCD")
PROBE_KEYS = ("FAPROBE", "FATRG", "FALIST", "FAMAP")
PBROTATE_KEYS = ("PBRDotSecs", "PBRWhy", "PBRNextSpellID", "PBRVER")


def find_wow_pid() -> int:
    import psutil
    for p in psutil.process_iter(["name"]):
        if (p.info["name"] or "").lower() == "wow.exe":
            return p.pid
    raise SystemExit("[fa_watch] 没找到 Wow.exe 进程")


def snapshot(r: GlobalReader) -> dict:
    out = {}
    for k in BRIDGE_KEYS:
        out[k] = r.read_string(k)
    for k in PROBE_KEYS:
        v = r.read_string(k)
        out[k] = (v[:120] + "..") if v and len(v) > 120 else v
    out["FABEAT_n"] = r.read_number("FABEAT")
    for k in PBROTATE_KEYS:
        v = r.read_string(k)
        if v is None:
            v = r.read_number(k)
        out[k] = v
    return out


def show(s: dict) -> str:
    def g(k, d="-"):
        v = s.get(k)
        return d if v is None else v

    return (f"FA={g('FADOTSECS')} MB={g('FAMBCD')} link={g('FALINK')} "
            f"stat={g('FASTAT')} beat={g('FABEAT_n', 'x')} | "
            f"diag2={g('FASTAT2')} keys={g('FADIAG')} err={g('FAERR')} spcd={g('FASPCD')} | "
            f"PBR={g('PBRDotSecs')} why={g('PBRWhy')} "
            f"nxt={g('PBRNextSpellID')} ver={g('PBRVER')}\n"
            f"    probe={g('FAPROBE')}\n"
            f"    trigs={g('FATRG')}\n"
            f"    list={g('FALIST')} map={g('FAMAP')}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-w", type=float, default=0.0, help="跟拍秒数（0=单拍）")
    args = ap.parse_args()

    r = GlobalReader(find_wow_pid())
    if not r.L:
        print("[fa_watch] Lua 主 VM 未定位（角色不在世界？锚槽失效？）")
        return 2
    fa = r.read_string("FAVER")
    if fa is None:
        print("[fa_watch] FABridge 未加载：先确认游戏内 /reload（依赖 ForeverAuras）")
        return 3

    t0 = time.time()
    end = t0 + args.w
    while True:
        s = snapshot(r)
        print(f"[{time.strftime('%H:%M:%S')}] {show(s)}")
        if args.w <= 0 or time.time() >= end:
            break
        time.sleep(1.0)
    return 0


if __name__ == "__main__":
    sys.exit(main())
