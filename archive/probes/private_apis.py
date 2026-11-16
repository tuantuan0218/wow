"""分析私服插件的 API 使用密度 —— 提取所有私服代码中的 C_* API 调用。

目的：确定私服自己的代码依赖哪些 API。这些是"私服确认可用"的 API 清单，
比暴雪文档更权威——因为私服代码在此环境运行 = 实战验证过的 API。
"""
import re
import sys
from collections import Counter
from pathlib import Path

ADDONS = Path(r"D:\World of Warcraft\_forever_\Interface\AddOns")
OUT = Path(r"D:\tdsh\wow\private_server_apis.json")

# 只看私服自己的插件（非暴雪、非第三方）
PRIVATE = ["DungeonsForever", "!ForeverHub", "KrrlXPBar", "GUGU"]
# 第三方（RXP 等）
THIRD_PARTY = ["RXPGuides", "RXPGuides_Custom", "Scrap", "Scrap_Config",
               "Scrap_Merchant"]
# 我们自己的探针
OURS = ["PBFinal", "PBRotate", "PBAPI", "PBChan", "PBDebug", "PBLog",
        "PBProbe", "PBReader", "PBStatus", "PixelBridge", "PureApiTest"]

C_API = re.compile(r'\b(C_[A-Z][A-Za-z0-9]*)\.([A-Za-z_][A-Za-z0-9_]*)')
GLOBAL_API = re.compile(r'\b(Get[A-Z]\w+|Set[A-Z]\w+|Is[A-Z]\w+|Unit[A-Z]\w+|'
                        r'Cast[A-Z]\w*|Create[A-Z]\w+|Has[A-Z]\w+|Use[A-Z]\w*)\s*\(')


def scan(addon_list, label):
    """扫描插件列表，返回所有 API 调用。"""
    apis = Counter()
    files_scanned = 0
    for addon in addon_list:
        path = ADDONS / addon
        if not path.exists():
            continue
        for f in path.rglob("*.lua"):
            if ".bak" in str(f):
                continue
            try:
                text = f.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            files_scanned += 1
            # C_ 命名空间调用
            for m in C_API.finditer(text):
                apis[f"{m.group(1)}.{m.group(2)}"] += 1
            # 全局函数调用
            for m in GLOBAL_API.finditer(text):
                name = m.group(0).rstrip("(")
                if not name.startswith("C_"):
                    apis[f"_G.{name}"] += 1
    return apis, files_scanned


def main():
    print("=== 私服插件 API 使用 ===\n")
    private_apis, private_files = scan(PRIVATE, "私服")
    print(f"  文件: {private_files}, API 调用: {len(private_apis)} unique")

    print("\n  私服插件使用的 C_* API（前 30）:")
    c_apis = {k: v for k, v in private_apis.items() if k.startswith("C_")}
    for api, cnt in sorted(c_apis.items(), key=lambda kv: -kv[1])[:30]:
        print(f"    {api:<44} {cnt}")

    print(f"\n  私服使用的全局 API（前 20）:")
    g_apis = {k: v for k, v in private_apis.items()
              if k.startswith("_G.")}
    for api, cnt in sorted(g_apis.items(), key=lambda kv: -kv[1])[:20]:
        print(f"    {api:<44} {cnt}")

    # 第三方对比
    print("\n=== 第三方插件 API 使用（对比）===\n")
    tp_apis, tp_files = scan(THIRD_PARTY, "第三方")
    print(f"  文件: {tp_files}, API 调用: {len(tp_apis)} unique")

    # 找私服用但第三方不用的（可能揭示私服特有 API）
    print("\n=== 私服独有 API（第三方不用但私服用）===")
    private_unique = set(private_apis) - set(tp_apis)
    for api in sorted(private_unique):
        print(f"    {api:<44} {private_apis[api]}")

    # 交集（最可信的 API —— 两方都在用）
    both = set(private_apis) & set(tp_apis)
    print(f"\n=== 双方都在用的 API（{len(both)} 个，最可信）===")
    for api in sorted(both)[:30]:
        print(f"    {api:<44} 私服:{private_apis[api]:3d} 第三方:{tp_apis[api]:3d}")

    data = {
        "private_apis": dict(private_apis.most_common()),
        "third_party_apis": dict(tp_apis.most_common()),
        "private_unique": sorted(private_unique),
        "both": sorted(both),
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"\n已写入 {OUT}")


if __name__ == "__main__":
    import json
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
