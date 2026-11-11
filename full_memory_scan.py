"""全量进程内存扫描 —— 覆盖全部 2212 MB 可读区域。"""
import ctypes
import json
import sys
from ctypes import wintypes
from pathlib import Path

B = Path(r"D:\tdsh\wow")
OUT = B / "full_memory_scan.json"

kernel32 = ctypes.windll.kernel32
pid = 74436

PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400


def main():
    h = kernel32.OpenProcess(
        PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, pid)
    if not h:
        print("OpenProcess 失败")
        return

    print(f"句柄: {h}")

    class MBI(ctypes.Structure):
        _fields_ = [
            ("BaseAddress", ctypes.c_void_p),
            ("AllocationBase", ctypes.c_void_p),
            ("AllocationProtect", wintypes.DWORD),
            ("RegionSize", ctypes.c_size_t),
            ("State", wintypes.DWORD),
            ("Protect", wintypes.DWORD),
            ("Type", wintypes.DWORD),
        ]

    # 枚举全部可读区域
    mbi = MBI()
    addr = 0x10000
    regions = []
    total = 0
    while addr < 0x7FFFFFFEFFFF:
        r = kernel32.VirtualQueryEx(
            h, ctypes.c_void_p(addr), ctypes.byref(mbi),
            ctypes.sizeof(mbi))
        if r == 0:
            addr += 0x10000
            continue
        if mbi.State == 0x1000:  # MEM_COMMIT
            if mbi.Protect in (0x02, 0x04, 0x20, 0x40):
                sz = min(mbi.RegionSize, 100 * 1024 * 1024)
                regions.append((mbi.BaseAddress, sz))
                total += sz
        addr = mbi.BaseAddress + mbi.RegionSize
        if addr <= 0:
            break

    print(f"可读区域: {len(regions)}, 总计 {total/1024/1024:.0f} MB")

    # 搜索目标
    terms = [
        b"GetSpellCooldown",
        b"GetNextCastSpell",
        b"UnitAffectingCombat",
        b"GetAuraDataByIndex",
        b"IsSpellAutoCastEnabled",
        b"C_AssistedCombat",
        b"GetSpellName",
        b"UnitCanAttack",
        b"GetSpellInfo",
        b"C_Secrets",
        b"ShouldAurasBeSecret",
        b"PBRNEXT",
        b"UnitHealth",
        b"UnitCanAssist",
        b"UnitThreatSituation",
        b"IsSpellInRange",
        b"GetSpellAutoCast",
        b"SetSpellAutoCastEnabled",
        b"GetSpellCharges",
        b"GetSpellPowerCost",
    ]

    hits = {}
    bytes_read = ctypes.c_size_t()
    scanned = 0
    errors = 0

    for base, size in regions:
        try:
            buf = (ctypes.c_char * size)()
            r = kernel32.ReadProcessMemory(
                h, ctypes.c_void_p(base), buf, size,
                ctypes.byref(bytes_read))
            if not r:
                errors += 1
                continue
            chunk = bytes(buf[:bytes_read.value])
            scanned += bytes_read.value

            for term in terms:
                pos = 0
                count = 0
                while True:
                    k = chunk.find(term, pos)
                    if k < 0:
                        break
                    count += 1
                    addr_hex = hex(base + k)
                    if count <= 3:
                        hits.setdefault(term.decode(), []).append(addr_hex)
                    pos = k + 1
                if count > 0:
                    hits.setdefault(term.decode() + "_count", []).append(
                        str(count))
        except Exception:
            errors += 1
            continue

    kernel32.CloseHandle(h)

    print(f"\n扫描 {scanned/1024/1024:.0f} MB, 读取错误 {errors} 个区域")
    print(f"\n=== API 名在进程内存中 ===")
    for term in terms:
        t = term.decode()
        addrs = hits.get(t, [])
        cnt = hits.get(t + "_count", ["0"])
        if addrs:
            print(f"  {t:<28} {cnt[0]:>5} 处: {addrs[:3]}")
        else:
            print(f"  {t:<28} 0 处")

    data = {
        "pid": pid,
        "scanned_mb": round(scanned / 1024 / 1024, 1),
        "regions": len(regions),
        "errors": errors,
        "api_hits": {k: v for k, v in hits.items()
                     if not k.endswith("_count")},
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"\n已写入 {OUT}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
