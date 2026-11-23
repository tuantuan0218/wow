# RXP 汉化整合包 v4.11.37 验证+安装一键脚本
# 用法:
#   python tools\install_rxp_41137.py <RXPGuides.zip路径>          # 只验证（不改动游戏目录）
#   python tools\install_rxp_41137.py <RXPGuides.zip路径> --apply  # 验证通过后备份+替换
# 验证链（来源: 魔兽无限服_RXP插件安装记录_20261105.md 末节）:
#   ① zip 大小 = 25,004,317 B（警告级，不阻断）
#   ② toc: Version >= v4.11.37 且 Interface 列表含 16001
#   ③ 指南为中文（Guides/forever 抽样含 CJK）
#   ④ DB/forever 8 件 SHA256 vs official_41137_db 基准（硬门槛：不一致即 ABORT）
#   ⑤ vs NGA 汉化 4.11.29 对比确认整合有效（共同文件计数 + 中文保留抽查）
import hashlib, pathlib, shutil, sys, zipfile, re, tempfile

BASE = pathlib.Path(r"D:\tdsh\wow\archive\_incoming_rxp\nga_rxp\official_41137_db")
HANHUA = pathlib.Path(r"D:\tdsh\wow\archive\_incoming_rxp\nga_rxp\hanhua_41129\RXPGuides")
ADDONS = pathlib.Path(r"D:\World of Warcraft\_forever_\Interface\AddOns")
CUR = ADDONS / "RXPGuides"
EXPECT_ZIP_SIZE = 25004317
DB_FILES = ["dangerousMobs.lua", "db.lua", "flightData.lua", "quest.lua",
            "rares.lua", "spells.lua", "SpiritHealerDB.lua", "StatWeights.lua"]
CJK = re.compile(r"[\u4e00-\u9fff]")

def sha256(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def die(msg):
    print(f"[ABORT] {msg}"); sys.exit(1)

def main():
    if len(sys.argv) < 2: die("用法: python install_rxp_41137.py <zip路径> [--apply]")
    apply_mode = "--apply" in sys.argv
    zip_path = pathlib.Path(sys.argv[1])
    if not zip_path.exists(): die(f"zip 不存在: {zip_path}")
    print(f"[1] zip: {zip_path} {zip_path.stat().st_size}B", end=" ")
    print("✓大小匹配" if zip_path.stat().st_size == EXPECT_ZIP_SIZE else "⚠大小不符(继续,以内容验证为准)")

    stage = pathlib.Path(tempfile.mkdtemp(prefix="rxp41137_", dir=r"D:\tdsh\wow\_incoming"))
    with zipfile.ZipFile(zip_path) as z: z.extractall(stage)
    # 定位 RXPGuides 根（zip 可能带或不带顶层目录）
    roots = [p for p in stage.rglob("RXPGuides.toc") if "DB" not in str(p.relative_to(stage))]
    if not roots: die("zip 内找不到 RXPGuides.toc")
    src = roots[0].parent
    print(f"[2] 解压: {src} ({sum(1 for _ in src.rglob('*') if _.is_file())} 文件)")

    toc = (src / "RXPGuides.toc").read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"^##\s*Version:\s*(\S+)", toc, re.M)
    ver = m.group(1) if m else "?"
    iface = re.search(r"^##\s*Interface:\s*(.+)$", toc, re.M)
    iface_ok = iface and "16001" in iface.group(1)
    ver_ok = re.match(r"v?4\.11\.(\d+)", ver) and int(re.match(r"v?4\.11\.(\d+)", ver).group(1)) >= 37
    print(f"[3] toc: Version={ver} ({'✓' if ver_ok else '✗≥4.11.37'})  Interface16001={'✓' if iface_ok else '✗'}")
    if not (ver_ok and iface_ok): die("toc 版本/客户端不达标")

    guides = list((src / "Guides" / "forever").glob("*.lua")) if (src / "Guides" / "forever").exists() else []
    zh = sum(1 for g in guides if CJK.search(g.read_text(encoding="utf-8", errors="ignore")))
    print(f"[4] 中文指南: {zh}/{len(guides)} 含中文 {'✓' if len(guides) and zh == len(guides) else '✗'}")
    if not guides or zh != len(guides): die("forever 指南非全中文，疑似英文官方版")

    print("[5] DB/forever 8 件哈希 vs 官方 4.11.37 基准（硬门槛）:")
    bad = []
    for f in DB_FILES:
        got, want = src / "DB" / "forever" / f, BASE / f
        if not got.exists(): bad.append(f"{f}: 新包缺失!"); continue
        same = sha256(got) == sha256(want)
        print(f"    {f}: {'✓' if same else '✗ ' + sha256(got)[:12] + ' vs ' + sha256(want)[:12]}")
        if not same: bad.append(f)
    if bad: die(f"forever DB 与官方 4.11.37 不一致: {bad} → 新代码配旧坐标风险，拒绝安装")

    if HANHUA.exists():
        old = {str(p.relative_to(HANHUA)) for p in HANHUA.rglob("*") if p.is_file()}
        new = {str(p.relative_to(src)) for p in src.rglob("*") if p.is_file()}
        common = old & new
        print(f"[6] vs 汉化4.11.29: 旧{len(old)}文件 新{len(new)}文件 共同{len(common)} 新增{len(new-old)} 缺失{len(old-new)}")
        sample = [f for f in sorted(common) if f.replace('\\', '/').startswith("Guides/")][:5]
        keep = sum(1 for f in sample if CJK.search((src / f).read_text(encoding="utf-8", errors="ignore")))
        print(f"    中文保留抽查: {keep}/{len(sample)}")

    if not apply_mode:
        print(f"\n[DRY-RUN] 全部验证通过。确认无误后执行:")
        print(f"  python tools\\install_rxp_41137.py \"{zip_path}\" --apply")
        print(f"  （临时解压目录: {stage}，可手动删）")
        return

    if not CUR.exists(): die("现装 RXPGuides 不存在?")
    bak = ADDONS / f"RXPGuides.bak.{__import__('time').strftime('%Y%m%d_%H%M')}_v41129"
    CUR.rename(bak)
    print(f"[7] 已备份现装 → {bak.name}")
    shutil.copytree(src, CUR)
    n = sum(1 for _ in CUR.rglob("*") if _.is_file())
    print(f"[8] 已安装 v{ver}: {n} 文件 → {CUR}")
    print("[9] 完成。请进游戏 /reload 后 /rxp 验证指南为中文、版本 4.11.37")
    shutil.rmtree(stage, ignore_errors=True)

if __name__ == "__main__":
    main()
