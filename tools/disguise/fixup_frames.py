# -*- coding: utf-8 -*-
# 框架名同步换名：跨插件按名引用的 Frame 名称两侧一致替换。
import os, re

BASE = r"D:\魔兽世界\World of Warcraft\_forever_\Interface\AddOns"
MAP = {
    "PixelBridgeHost":  "HueRailHost",
    "PixelBridgeCell_": "HueRailCell_",
    "PixelBridgeDebug": "HueRailDebug",
    "PBRotateHUDF":     "CastBoardHUDF",
    "FABridgeFrame":    "StatusLinkFrame",
}
pat = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

def sub_text(t):
    return pat.sub(lambda m: MAP.get(m.group(0), m.group(0)), t)

changed = 0
for root, _, files in os.walk(BASE):
    for fn in files:
        if not fn.endswith((".lua", ".toc", ".md")):
            continue
        p = os.path.join(root, fn)
        raw = open(p, "rb").read()
        try:
            t = raw.decode("utf-8")
        except UnicodeDecodeError:
            t = raw.decode("gbk")
        nt = sub_text(t)
        if nt != t:
            open(p, "w", encoding="utf-8", newline="").write(nt)
            changed += 1
            print("fixed:", fn)
print("files changed:", changed)

# 复扫（白名单：故意保留的 pbread 锚点全局）
keep = {"PBCASTN", "PBCASTDBG", "PBAPINAMES"}
forbid = re.compile(
    r"AHDriver|BuffProbe|CDVProbe|FABridge|FlashTapDriver|PBRotate|PBSlot|PixelBridge|SlotDump|UncensorStatus"
    r"|AHDRIVER|BUFFPROBE|CDVPROBE|FLASHTAPDRIVER|PBRPAIN|PBRFINAL|SLOTDUMP|PIXELBRIDGE|PBBUFF|PBCAST"
    r"|PBAUTO|PBBOOK|PBDUMPBOOK|PBSLOTS|PBPROBE|PBDEEP|PBAPI|PBAURA|PBDOTS|PBDIAG|UNCENSORSTATUS"
    r"|pbread|pin\.exe|auto_rotator|dot_autopress|GUGU|外部|内存|反和谐|套利|驱动器|外挂|私服|截屏|锚点|像素桥|解码")
hits = []
for root, _, files in os.walk(BASE):
    for fn in files:
        p = os.path.join(root, fn)
        t = open(p, "rb").read().decode("utf-8", "replace")
        for i, line in enumerate(t.split("\n"), 1):
            if forbid.search(line):
                # 放行被白名单整体包含的锚点 token
                toks = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", line))
                if toks & keep and not any(x in line for x in
                        ("PixelBridge","PBRotate","FABridge","AHDriver","UncensorStatus","SlotDump","BuffProbe","FlashTapDriver","CDVProbe","外部","内存","反和谐","套利","驱动器","外挂","私服","截屏","锚点","像素桥","解码")):
                    continue
                hits.append(f"{fn}:{i}: {line.strip()[:130]}")
print("residual:", len(hits))
for h in hits:
    print(" ", h)
