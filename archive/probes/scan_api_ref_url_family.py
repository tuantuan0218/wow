r"""scan_api_ref_url_family.py — 目标①要求：在 API_REFERENCE.md 里系统搜 socket/HTTP/URL 族，
并对每个候选做二进制存在性核验（区分「真 API」与「FrameXML/插件侧幽灵条目」）。

用法: I:\Python314\python.exe -X utf8 scan_api_ref_url_family.py
"""
import re

REF = r"D:\tdsh\wow\API_REFERENCE.md"
EXE = r"D:\World of Warcraft\_forever_\Wow.exe"

ref = open(REF, encoding="utf-8", errors="replace").read()
d = open(EXE, "rb").read()

names = sorted({m.group(1) for m in re.finditer(r"`([A-Za-z_][A-Za-z0-9_.]*)`", ref)})
fam = [n for n in names if re.search(r"(?i)url|http|socket|browser|upload", n)]

print(f"API_REFERENCE.md 中 URL/HTTP/Socket/Browser/Upload 族: {len(fam)} 个")
print(f"{'名称':<44} {'exe计数':>7}  判定")
print("-" * 78)

real, ghost = [], []
for n in fam:
    c = d.count(n.encode())
    if c:
        verdict = "真 API（二进制存在）"
        real.append(n)
    else:
        verdict = "幽灵条目（仅 FrameXML/插件侧）"
        ghost.append(n)
    print(f"{n:<44} {c:>7}  {verdict}")

print()
print(f"真 API: {len(real)} 个 -> {real}")
print()
print(f"幽灵条目: {len(ghost)} 个（不可据此设计）")
