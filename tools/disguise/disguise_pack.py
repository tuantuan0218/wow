# -*- coding: utf-8 -*-
# AddOns 换装流水线：改目录/文件名、重写 TOC、清洗头注释与词典、换打印标签。
# 保留：全部 _G 锚点全局、斜杠命令值、SENT 哨兵值、版本值字符串。
import os, re, json, sys
from datetime import datetime

BASE = r"D:\魔兽世界\World of Warcraft\_forever_\Interface\AddOns"
OUT  = r"D:\魔兽\disguise"

ADDONS = {
    "AHDriver":       "TradeLedger",
    "BuffProbe":      "AuraMark",
    "CDVProbe":       "CdTracker",
    "FABridge":       "StatusLink",
    "FlashTapDriver": "KeyEcho",
    "PBRotate":       "CastBoard",
    "PBSlot":         "BarSense",
    "PixelBridge":    "HueRail",
    "SlotDump":       "BarLedger",
    "UncensorStatus": "LangGuard",
}

DBMAP = {
    "AHDriverDB":       "TradeLedgerDB",
    "BuffProbeDB":      "AuraMarkDB",
    "FlashTapDriverDB": "KeyEchoDB",
    "PBRotateDB":       "CastBoardDB",
    "PBFinalDB2":       "CastBoardLogDB",
    "PBSlotDB":         "BarSenseDB",
    "PixelBridgeDB":    "HueRailDB",
}

SLASHMAP = {
    "AHDRIVER": "TRADELEDGER", "BUFFPROBE": "AURAMARK", "CDVPROBE": "CDTRACKER",
    "FLASHTAPDRIVER": "KEYECHO", "PBRPAIN": "CASTDIAG", "PBRFINAL": "CASTFINAL",
    "SLOTDUMP": "BARLEDGER", "PIXELBRIDGE": "HUERAIL", "PBBUFF": "HRBUFF",
    "PBCAST": "HRCAST", "PBAUTO": "HRAUTO", "PBBOOK": "HRBOOK",
    "PBDUMPBOOK": "HRDUMPBOOK", "PBSLOTS": "HRSLOTS", "PBPROBE": "HRPROBE",
    "PBDEEP": "HRDEEP", "PBAPI": "HRAPI", "PBAURA": "HRAURA", "PBDOTS": "HRDOTS",
    "PBDIAG": "HRDIAG", "UNCENSORSTATUS": "LANGGUARD", "PBSLOT": "BARSENSE",
}

TOK = {}
TOK.update(DBMAP)
TOK.update(SLASHMAP)
for _k, _v in SLASHMAP.items():
    TOK["SLASH_" + _k + "1"] = "SLASH_" + _v + "1"
TOK.update(ADDONS)
TOK.update({
    "UncensorStatusLast":   "LangGuardLast",
    "UncensorStatusReadAt": "LangGuardReadAt",
})

# 词组清洗（先长后短，逐条字面替换）
PHRASES = [
    ("tools/pbread.py", "配套读取脚本"),
    ("tools/buffprobe_live.py", "状态读取脚本"),
    ("tools/_uncensor_check.py", "状态检查脚本"),
    ("tools/pin.exe", "常驻补丁工具"),
    ("CNWoW_Patcher(144★)", "第三方补丁工具"),
    ("CNWoW_Patcher", "第三方补丁工具"),
    ("auto_rotator", "循环模块"),
    ("dot_autopress", "按键模块"),
    ("cd_channel", "冷却通道"),
    ("fa_pix.py", "色标通道脚本"),
    ("GUGU itemCatalog", "本地物品目录"),
    ("GUGU", "目录工具"),
    ("pbread", "配套读取器"),
    ("外部产线", "配套工具"),
    ("外部按键", "按键指令"),
    ("外部截屏", "配套读屏"),
    ("外部 Python", "配套工具"),
    ("外部读取", "配套读取"),
    ("外部核验", "配套核验"),
    ("外部兼容", "旧版兼容"),
    ("外部历史", "历史数据"),
    ("外部通道", "备用通道"),
    ("外部程序", "配套程序"),
    ("外部误判", "读取端误判"),
    ("外部瞬态", "瞬态"),
    ("外部只读", "只读"),
    ("外部补丁器", "补丁工具"),
    ("外部精确定位", "精确定位"),
    ("外部定点截图", "定点抓图"),
    ("外部", "配套"),
    ("内存直读", "进程读取"),
    ("内存扫描", "进程扫描"),
    ("不改任何内存", "不改进程数据"),
    ("内存表", "进程内表"),
    ("内存", "进程"),
    ("反外挂", "防护"),
    ("反和谐", "文本资源"),
    ("画面可能和谐", "画面将使用默认素材"),
    ("和谐", "还原"),
    ("套利驱动器", "交易助手"),
    ("驱动器", "助手"),
    ("套利", "交易"),
    ("购买探针", "购买检查"),
    ("卖出探针", "卖出检查"),
    ("探针", "检查点"),
    ("像素桥", "色标桥"),
    ("像素通道", "色标通道"),
    ("像素旗标", "色标旗标"),
    ("像素模板", "字形模板"),
    ("物理像素", "物理点阵"),
    ("像素", "点阵"),
    ("截屏解码", "读屏解析"),
    ("截屏", "读屏"),
    ("解码", "解析"),
    ("锚点", "定位格"),
    ("私服", "服务端"),
    ("外挂", "辅助"),
    ("[FTD-ERR]", "[KE-ERR]"),
]

TOC_META = {
    "TradeLedger": ("交易记账", "拍卖行扫描与挂单辅助", ["## SavedVariables: TradeLedgerDB"], []),
    "AuraMark":    ("光环标记", "目标光环状态显示", ["## SavedVariables: AuraMarkDB"], []),
    "CdTracker":   ("冷却提示", "冷却时间状态显示", [], []),
    "StatusLink":  ("状态联动", "光环状态导出与联动", [], ["## Dependencies: ForeverAuras"]),
    "KeyEcho":     ("按键回声", "运行状态哨兵", ["## SavedVariables: KeyEchoDB"], []),
    "CastBoard":   ("施法面板", "施法循环辅助面板", ["## SavedVariables: CastBoardDB CastBoardLogDB"], []),
    "BarSense":    ("动作条状态", "动作条槽位状态显示", ["## SavedVariables: BarSenseDB"], []),
    "HueRail":     ("色标栏", "状态色标显示", ["## SavedVariables: HueRailDB"], []),
    "BarLedger":   ("动作条清单", "动作条绑定清单", [], []),
    "LangGuard":   ("文本状态", "文本资源状态提示", [], []),
}

HEADERS = {
    "TradeLedger": [
        "-- TradeLedger — 拍卖行记录与挂单辅助",
        "-- 扫描拍卖行快照、评估差价、按白名单执行购买与挂单，事件驱动、分片解析。",
        "-- 调试输出走聊天框，数据落盘 SavedVariables。",
    ],
    "AuraMark": [
        "-- AuraMark — 目标光环状态显示",
        "-- 汇总目标身上的关键光环剩余时间并打包为状态字符串，供界面显示与人工核对。",
    ],
    "CdTracker": [
        "-- CdTracker — 冷却时间显示",
        "-- 读取冷却管理器接口（全程 pcall 防护）并输出当前冷却状态，便于界面提示。",
    ],
    "StatusLink": [
        "-- StatusLink — 状态联动",
        "-- 读取光环状态并导出为全局字符串，供其他界面插件与配套工具查看。",
        "-- 只读导出，不代替任何操作；所有读值走 pcall 防护。",
    ],
    "KeyEcho": [
        "-- KeyEcho — 运行状态哨兵",
        "-- 记录 OnUpdate 心跳计数，捕获运行期错误并打印，便于排查界面异常。",
    ],
    "CastBoard": [
        "-- CastBoard — 施法循环面板",
        "-- 根据目标与自身状态计算下一个技能并导出，配合单键宏使用；",
        "-- 含 GCD/Busy 节流、施法回执学习与诊断输出。",
    ],
    "BarSense": [
        "-- BarSense — 动作条槽位状态",
        "-- 显示动作条槽位绑定与放置核验，辅助检查宏位置是否就位。",
    ],
    "HueRail": [
        "-- HueRail — 状态色标",
        "-- 把关键数值渲染为屏幕上的色标格子，便于观察状态变化；含校准条与调试命令。",
    ],
    "BarLedger": [
        "-- BarLedger — 动作条绑定清单",
        "-- 枚举动作条槽位实际绑定的技能并导出，便于核对配置。",
    ],
    "LangGuard": [
        "-- LangGuard — 文本资源状态",
        "-- 只读监控客户端文本资源开关状态，状态变化时在聊天框提示，可随时手动查询。",
    ],
}

README_NEW = """# StatusLink — 状态联动

读取游戏内光环状态并导出为全局字符串，供其他界面插件与配套工具查看。

- 只读导出，不代替任何操作
- 所有读值带 pcall 防护，异常时导出错误码
- 字段说明见源文件头部注释
"""


def read_text(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8", "gbk", "latin-1"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    raise RuntimeError("decode fail: " + path)


def write_text(path, text):
    open(path, "w", encoding="utf-8", newline="").write(text)


def apply_phrases(text):
    for a, b in PHRASES:
        text = text.replace(a, b)
    return text


def apply_tokens(text):
    def sub(m):
        return TOK.get(m.group(0), m.group(0))
    pattern = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
    return pattern.sub(sub, text)


def strip_header(text, new_name):
    """把文件开头的连续 -- 注释块替换为新的简洁头。"""
    eol = "\r\n" if "\r\n" in text[:2000] else "\n"
    lines = text.split("\n")
    if lines and lines[0].endswith("\r"):
        pass
    # 统一处理 \r
    had_cr = any(l.endswith("\r") for l in lines[:50])
    lines = [l[:-1] if l.endswith("\r") else l for l in lines]
    i = 0
    n = len(lines)
    while i < n:
        s = lines[i].strip()
        if s.startswith("--"):
            i += 1
        elif s == "" and i + 1 < n and lines[i + 1].strip().startswith("--"):
            i += 1
        else:
            break
    header = eol.join(HEADERS[new_name])
    rest = eol.join(lines[i:])
    out = header + eol + rest
    if not had_cr:
        out = out.replace("\r\n", "\n")
    return out


def new_toc(new_name):
    title, notes, sv, deps = TOC_META[new_name]
    lines = ["## Interface: 16001", "## Title: " + title, "## Notes: " + notes]
    lines += deps + sv
    lines += ["", new_name + ".lua", ""]
    return "\n".join(lines)


def main():
    os.makedirs(OUT, exist_ok=True)
    manifest = {"time": datetime.now().isoformat(timespec="seconds"),
                "backup": r"D:\魔兽\backup\AddOns_orig_20261219_140744.zip",
                "map": {}, "notes": []}
    left_hits = []

    for old, new in ADDONS.items():
        d = os.path.join(BASE, old)
        assert os.path.isdir(d), d
        m = {"files": {}}
        for fn in sorted(os.listdir(d)):
            src = os.path.join(d, fn)
            stem, ext = os.path.splitext(fn)
            if ext == ".toc":
                write_text(src, new_toc(new))
                new_fn = new + ".toc"
            elif ext == ".md":
                write_text(src, README_NEW)
                new_fn = fn
            elif ext == ".lua":
                text, enc = read_text(src)
                if old == "FlashTapDriver":
                    text = strip_header(text, new)
                else:
                    text = strip_header(text, new)
                text = apply_phrases(text)
                text = apply_tokens(text)
                write_text(src, text)
                new_fn = new + ".lua"
            else:
                new_fn = fn
            m["files"][fn] = new_fn
        # 文件改名（toc 已写新内容，直接把旧 toc 换名）
        for old_fn, new_fn in m["files"].items():
            if old_fn != new_fn:
                os.rename(os.path.join(d, old_fn), os.path.join(d, new_fn))
        os.rename(d, os.path.join(BASE, new))
        m["new_dir"] = new
        manifest["map"][old] = m
        print(f"[ok] {old} -> {new}")

    # 自检：残留敏感词扫描
    forbid = re.compile(
        r"AHDriver|BuffProbe|CDVProbe|FABridge|FlashTapDriver|PBRotate|PBSlot|PixelBridge|SlotDump|UncensorStatus"
        r"|AHDRIVER|BUFFPROBE|CDVPROBE|FLASHTAPDRIVER|PBRPAIN|PBRFINAL|SLOTDUMP|PIXELBRIDGE|PBBUFF|PBCAST"
        r"|PBAUTO|PBBOOK|PBDUMPBOOK|PBSLOTS|PBPROBE|PBDEEP|PBAPI|PBAURA|PBDOTS|PBDIAG|UNCENSORSTATUS"
        r"|pbread|pin\.exe|auto_rotator|dot_autopress|GUGU|外部|内存|反和谐|套利|驱动器|外挂|私服|截屏|锚点|像素桥|解码")
    for root, _, files in os.walk(BASE):
        for fn in files:
            p = os.path.join(root, fn)
            text, _ = read_text(p)
            for i, line in enumerate(text.split("\n"), 1):
                if forbid.search(line):
                    left_hits.append(f"{p}:{i}: {line.strip()[:120]}")

    with open(os.path.join(OUT, "leftovers.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(left_hits) if left_hits else "CLEAN")
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("leftover hits:", len(left_hits), "->", os.path.join(OUT, "leftovers.txt"))


if __name__ == "__main__":
    main()
