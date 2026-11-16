"""解析 PE .reloc 重定位表 —— 找到运行时被修正的绝对地址。

背景：API 名字符串在静态字节中无任何指针引用（六种方法穷举全零）。
假设：注册表指针在加载时由 .reloc 修正（即文件中存的是 ImageBase+RVA
的绝对地址，但位置不在预期位置）。解析 .reloc 可列出所有被修正的位置。
"""
import struct
import sys
from pathlib import Path

import pefile

B = Path(r"D:\tdsh\wow")
BIN = Path(r"D:\World of Warcraft\_forever_\Wow.exe")
OUT = B / "reloc_analysis.json"

pe = pefile.PE(str(BIN), fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
data = BIN.read_bytes()

# 节区映射
secs = []
for s in pe.sections:
    nm = s.Name.rstrip(b"\x00").decode("ascii", "replace")
    secs.append({"name": nm, "va": s.VirtualAddress,
                 "vs": s.Misc_VirtualSize, "raw": s.PointerToRawData,
                 "rs": s.SizeOfRawData})
rd = next(s for s in secs if s["name"] == ".rdata")

def va_to_off(va):
    """ImageBase+RVA → 文件偏移"""
    rva = va - ib
    for s in secs:
        if s["va"] <= rva < s["va"] + max(s["vs"], s["rs"]):
            return rva - s["va"] + s["raw"]
    return None

def va_to_sec_name(va):
    rva = va - ib
    for s in secs:
        if s["va"] <= rva < s["va"] + max(s["vs"], s["rs"]):
            return s["name"]
    return "?"


def main():
    # 解析 .reloc
    reloc_off = None
    reloc_size = None
    for s in secs:
        if s["name"] == ".reloc":
            reloc_off = s["raw"]
            reloc_size = s["rs"]
            break

    if reloc_off is None:
        print("未找到 .reloc")
        return

    print(f".reloc @ raw=0x{reloc_off:X} size=0x{reloc_size:X}")

    # 解析重定位块
    pos = reloc_off
    end = reloc_off + reloc_size
    relocs = {}  # target_rva -> [(type, offset_in_page, page_rva)]
    n_entries = 0

    while pos < end - 8:
        page_rva = struct.unpack_from("<I", data, pos)[0]
        block_size = struct.unpack_from("<I", data, pos + 4)[0]
        if block_size == 0 or block_size > 0x1000:
            break

        n_blocks = (block_size - 8) // 2
        for i in range(n_blocks):
            entry = struct.unpack_from("<H", data, pos + 8 + i * 2)[0]
            reloc_type = entry >> 12
            offset = entry & 0x0FFF
            if reloc_type == 0 or offset == 0:
                continue

            target_rva = page_rva + offset
            # 读取该位置的 8 字节值（可能是绝对地址）
            file_off = None
            for s in secs:
                if s["va"] <= target_rva < s["va"] + max(s["vs"], s["rs"]):
                    file_off = target_rva - s["va"] + s["raw"]
                    break

            if file_off is not None and file_off + 8 <= len(data):
                value = struct.unpack_from("<Q", data, file_off)[0]
                # value 可能是 ImageBase + target 的绝对地址
                relocs.setdefault(value, []).append({
                    "patch_rva": hex(target_rva),
                    "patch_sec": next((s["name"] for s in secs
                                       if s["va"] <= target_rva
                                       < s["va"] + max(s["vs"], s["rs"])), "?"),
                    "type": reloc_type,
                })
                n_entries += 1
        pos += block_size

    print(f"重定位条目: {n_entries}")
    print(f"唯一目标值: {len(relocs)}")

    # 现在检查 API 名字符串的 VA 是否出现在重定位修正的值中
    import json
    off_base = json.loads(
        (B / "binary_offsets.json").read_text(encoding="utf-8"))

    api_names = {}
    for key, f in json.loads((B / "apibase_baseline.json").read_text(encoding="utf-8"))["functions"].items():
        api_names[f["name"]] = key

    # 计算每个 API 名的 VA
    hits = {}
    for short, info in off_base["offsets"].items():
        first_off = info["offsets"][0] if info["offsets"] else None
        if first_off is None:
            continue
        # 文件偏移 → VA
        for s in secs:
            if s["raw"] <= first_off < s["raw"] + s["rs"]:
                name_va = ib + s["va"] + (first_off - s["raw"])
                if name_va in relocs:
                    hits[short] = {
                        "va": hex(name_va),
                        "relocs": relocs[name_va][:3],
                        "full": info["fulls"],
                    }
                    break

    print(f"\nAPI 名在 .reloc 中命中的: {len(hits)}")
    for short, info in sorted(hits.items())[:15]:
        print(f"  {short} VA={info['va']}")
        for r in info["relocs"]:
            print(f"    patch@{r['patch_rva']} in {r['patch_sec']} "
                  f"type={r['type']}")

    # 更重要：哪些 .rdata 地址被 .reloc 修正到 .text？
    text_refs = 0
    rdata_ptrs = 0
    for value, patches in relocs.items():
        for p in patches:
            patch_sec = p["patch_sec"]
            if patch_sec == ".rdata":
                rdata_ptrs += 1

    print(f"\n.rdata 中被修正的指针: {rdata_ptrs}")

    # 保存全部重定位值列表（.rdata 内被修正的）
    rdata_relocs = {}
    for value, patches in relocs.items():
        for p in patches:
            if p["patch_sec"] == ".rdata":
                rdata_relocs[hex(value)] = patches

    # 检查：这些值中有多少落在 .rdata 内（字符串地址）？
    rdata_va_start = ib + rd["va"]
    rdata_va_end = rdata_va_start + max(rd["vs"], rd["rs"])
    ptrs_in_rdata = 0
    ptrs_in_text = 0
    for value in relocs:
        if rdata_va_start <= value < rdata_va_end:
            ptrs_in_rdata += 1
        else:
            ptrs_in_text += 1

    print(f"指向 .rdata 的重定位值: {ptrs_in_rdata}")
    print(f"指向其他节的: {ptrs_in_text}")

    data_out = {
        "total_reloc_entries": n_entries,
        "unique_values": len(relocs),
        "api_name_hits": {k: v for k, v in hits.items()},
        "rdata_relocs_count": rdata_ptrs,
    }
    OUT.write_text(json.dumps(data_out, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"\n已写入 {OUT}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
