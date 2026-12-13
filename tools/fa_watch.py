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
    段语义: 00=不在位/就绪, 01-99=剩余秒, TT=在位但无计时(secretAura),
            SS=机密
    痛/瘟疫/拥抱为 secretAura native 绘制（showAlways 恒显）→ 脱战恒 TT 属正常；
    心爆=spell CD trigger → 脱战 CD 就绪=00，战斗中明文性待实测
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
               "FASTAT2", "FADIAG")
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
            f"diag2={g('FASTAT2')} keys={g('FADIAG')} | "
            f"PBR={g('PBRDotSecs')} why={g('PBRWhy')} "
            f"nxt={g('PBRNextSpellID')} ver={g('PBRVER')}")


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
