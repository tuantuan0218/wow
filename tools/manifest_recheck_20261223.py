#!/usr/bin/env python3
"""manifest_recheck_20261223.py — 2026-12-23 22:0x 备份复检落盘：
1) 批次2 sha256 原表 63 字符（漏一个 f）→ 按今晚实测 64 字符修正
2) 260626 行状态改「误删待重建」
3) 追加全面复检段 + 更新待办（艾尔原件已删的既成事实 + 260626 闭环条件）
原件已备份：.longtask/backups/MANIFEST.md.bak-20261223-*
"""
import sys

P = r"J:\AirBackup\MANIFEST.md"
s = open(P, encoding="utf-8").read()

def sub1(old: str, new: str) -> None:
    global s
    n = s.count(old)
    if n != 1:
        print(f"ASSERT_FAIL count={n} for: {old[:70]}...")
        sys.exit(1)
    s = s.replace(old, new)

# 1) 批次2 sha：63 字符 → 实测 64 字符
sub1(
    "f8b1f3f6daeb582e471f8d0382fa237b3fa817aaf82773d7372282ccb136d69",
    "f8b1f3f6daeb582e471f8d0382fa237b3faf817aaf82773d7372282ccb136d69",
)
# 2) 260626 行状态
sub1(
    "6a26d34496545e22b229eceb71f0b722c42fa4485038e8888d31c4640ce5ebbc | ✓ 落地 |",
    "6a26d34496545e22b229eceb71f0b722c42fa4485038e8888d31c4640ce5ebbc | ✗ 12-22 04:33 误删，待重建 |",
)
# 3) 表头
sub1("## 已验收包裹（sha256 全部与远端基线一致）", "## 已验收包裹（260626 除外，见下）")
# 4) 待办段 → 复检段 + 新待办
old_todo = """## 待办（删远端铁律）
- 删艾尔原件条件：三个包传输完成 + sha256 与基线一致 → 已满足（2026-12-23 核验）。
- 待删远端: ~/.air_backup_staging/ 下对应原件（删前逐字确认路径，防误删重演）。"""
new_tail = """## 2026-12-23 22:0x 全面复检（owner 清理艾尔前令）
- 树林2：sha256 复验 PASS + tar -tzf 全读 62 条 ✓
- 批次2：python tarfile 全读 1661 条（gzip CRC 全程）✓；字节数与 xfer_chain 台账一致（上表 sha 已按实测修正：原表 63 字符漏一个 f）
- 超长12分轨.tar.gz.stream（J:\\Apple Mac Air 的备份\\分轨\\，2,356,110,300B）：sha=5956237a… 与艾尔基线一致 + tar 全读 90 条 ✓（即任务书第 4 项 ~/Desktop/超长12 的压缩包）
- zip残留三件 CRC 全读 ✓：大切口 91 条 / 科幻后摇 58 条 / 超长12 113 条（边车 sha 全 PASS）
- J:\\AirBackup\\超长12_目录.tar.gz（11MB）= 截断残段：艾尔侧曾把分轨包 mv 成同名（同字节），内容已由 分轨.stream 全量覆盖 → 非数据损失，可清
- J:\\Apple Mac Air 的备份\\{260626一个人的宇宙, 工程批次2} = 空占位目录，无内容损失
- 260626 仍双失：重建卡明文（SD 卡 / ZCode 云；Pro 已排除）；值守 shortwork_watch/tail_autovet 已死（sw_status 停 12-23 18:03）
- 艾尔未归档数据（ssh 实测 du）：Downloads/一个人的宇宙(2026.10.03 录音工程) 9.8G、~/Music/Logic 18G、Desktop 33G（pgm 20G/繁星·旷野·暹罗猫 5G）——清理艾尔前需 owner 决断补归档或豁免

## 待办（删远端铁律）
- 艾尔原件（staging tar.gz + Downloads/260626一个人的宇宙）已于 12-22 按铁律删除——重演警示：删远端前双方在本 note 确认，防误删重演。
- 260626 闭环条件：明文到位 → D:\\tdsh\\wow\\tools\\carve_stitch8_auto_260626.py 重建 → sha256=6a26d344… 复验 → 移回 J:\\AirBackup\\260626.tar.gz → 更新本表。"""
sub1(old_todo, new_tail)

open(P, "w", encoding="utf-8", newline="").write(s)
print("MANIFEST_FIXED_OK")
