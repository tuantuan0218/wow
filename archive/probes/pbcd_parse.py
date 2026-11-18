"""PBProbeCD 探针判读 v0.2（Phase 1，2026-11-19 goal）。

流程（游戏内）：
  1. 登录后选中一只怪（任意），截屏：python capture_wow.py probe_name.bmp
     （名字探针渲染在屏幕左上角 24,96 起的 560x120 黑底框）
  2. 战斗中选中怪再截一张：python capture_wow.py probe_name_c.bmp
     —— N1 的关键样本：脱战名多半明文，证明不了机密透传；
     只有战斗内截图能实证 secret string 的 SetText 渲染真伪
  3. 打一场小战斗（或对怪 /pbcd），再脱战对怪 /pbcd，然后 /reload 落盘
  4. 判读：python archive/probes/pbcd_parse.py [probe_name.bmp] [probe_name_c.bmp]

输出判定：
  N1 名字通道   —— UnitName 战斗中 secret？SetText 是否渲染（截图人工+像素辅助）
  C1 槽位 CD    —— GetActionCooldown 明文比例（战斗/脱战分开）
  C2 duration   —— GetSpellCooldownDuration 对象可读性（Musca 配方）
  C3 SWD 1309595 —— v13 冻结嫌疑 ID 的专查
  P1 扫描耗时   —— 132 槽全扫毫秒数（协议吞吐依据）
"""
import re
import sys
from pathlib import Path

import os

SV = Path(os.environ.get(
    "PBPROBECD_SV",
    r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
    r"\SavedVariables\PBProbeCD.lua"))
SHOT = Path(sys.argv[1]) if len(sys.argv) > 1 else None
SHOT_C = Path(sys.argv[2]) if len(sys.argv) > 2 else None   # 战斗内截图
CROP = (24, 96, 584, 216)   # 名字探针区（物理像素，TOPLEFT）


def load_sv():
    if not SV.exists():
        print(f"[FAIL] SV 不存在：{SV}\n       先 /reload 落盘")
        sys.exit(2)
    return SV.read_text(encoding="utf-8", errors="replace")


def extract(text, key, start=0):
    """从 text[start:] 起找 ["key"] = { ... }，按括号深度取块内文。"""
    m = re.compile(r'\["%s"\] = \{' % re.escape(key)).search(text, start)
    if not m:
        return None
    depth, out = 1, []
    for i in range(m.end(), len(text)):
        ch = text[i]
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return ''.join(out)
        out.append(ch)
    return None


def main():
    text = load_sv()
    print("=" * 68)
    print("PBProbeCD 探针判读 v0.2")
    print("=" * 68)

    meta = extract(text, "meta") or ""
    m_iss = re.search(r'\["issGlobal"\] = "([^"]*)"', meta)
    iss_ok = m_iss and m_iss.group(1) == "function"
    print(f"\n[0] issecretvalue 全局 = {m_iss.group(1) if m_iss else '缺失'}"
          + ("" if iss_ok else "  ⚠️ 非.function——iss 判定失效，以下数据不可信"))

    # ── N1 名字通道 ──
    for state, label in (("nameC", "战斗内"), ("nameP", "脱战")):
        nm = extract(text, state)
        if not nm:
            print(f"\n[1] 名字通道[{label}]：无数据（该状态未采到）")
            continue
        flags = {}
        for k in ("unitName", "getUnitName"):
            m = re.search(r'\["%s"\] = "([^"]*)"' % k, nm)
            flags[k] = m.group(1) if m else "?"
        m_idp = re.search(r'\["idP"\] = (-?\d+)', nm)
        n_at = re.search(r'\["at"\] = "([^"]*)"', nm)
        n_text = re.search(r'\["text"\] = "([^"]*)"', nm)
        print(f"\n[1] 名字通道[{label}]（{n_at.group(1) if n_at else '?'}）")
        print(f"    UnitName    = {flags['unitName']}")
        print(f"    GetUnitName = {flags['getUnitName']}")
        print(f"    身份谓词    = {m_idp.group(1) if m_idp else '?'}")
        if n_text:
            print(f"    可读名      = {n_text.group(1)!r}")
    try:
        from PIL import Image
    except ImportError:
        Image = None
        print("\n    [!] 无 PIL，跳过裁切，直接人工看整图")
    for shot, suffix, tagline in ((SHOT, "_p", "脱战"), (SHOT_C, "_c", "战斗内")):
        if Image is None or not (shot and shot.exists()):
            continue
        img = Image.open(shot)
        l, t, r, b = CROP
        out = shot.with_name(f"probe_name_crop{suffix}.png")
        img.crop((l, t, min(r, img.width), min(b, img.height))).save(out)
        print(f"\n    [{tagline}]截图已裁切 → {out.name}"
              f"（人工看渲染的是真名还是乱码/遮罩）")

    # ── C1 槽位 CD ──
    for state, label in (("slotsC", "战斗内"), ("slotsP", "脱战")):
        raw = extract(text, state)
        if raw is None:
            print(f"\n[2] 动作条[{label}]：无数据")
            continue
        n_slot = len(re.findall(r'\[(\d+)\] = \{', raw))
        n_st_sec = len(re.findall(r'\["stSec"\] = 1', raw))
        n_du_sec = len(re.findall(r'\["duSec"\] = 1', raw))
        n_cst_sec = len(re.findall(r'\["cstSec"\] = 1', raw))
        n_info_err = len(re.findall(r'infoErr', raw))
        n_cd_err = len(re.findall(r'cdErr', raw))
        n_pred1 = len(re.findall(r'\["p"\] = 1', raw))
        n_pred0 = len(re.findall(r'\["p"\] = 0', raw))
        n_sp = len(re.findall(r'\["sp"\] = \{', raw))
        n_sp2 = len(re.findall(r'\["sp2"\] = \{', raw))
        verdict = ("明文（可走 GetActionCooldown 直读）"
                   if n_st_sec == 0 and n_du_sec == 0 and n_cd_err == 0
                   else "部分机密（走 duration 对象/谓词混合）")
        print(f"\n[2] 动作条[{label}]（快照 {n_slot} 槽有动作，含法术槽 {n_sp}+宏槽 {n_sp2}）")
        print(f"    GetActionCooldown 机密：st={n_st_sec} du={n_du_sec} "
              f"C_ActionBar.st={n_cst_sec}")
        print(f"    谓词：true={n_pred1} false={n_pred0}；异常：infoErr={n_info_err} cdErr={n_cd_err}")
        print(f"    → C1[{label}]: {verdict}")

    # ── C2/C3 特殊法术 ──
    print(f"\n[3] 特殊法术深查（C=战斗内 P=脱战）")
    for state in ("spellsC", "spellsP"):
        raw = extract(text, state)
        if not raw:
            continue
        print(f"    ── [{state}] ──")
        for sid in ("589", "8092", "2944", "15286", "1309595", "32379"):
            b = extract(raw, sid)
            if b is None:
                continue
            du = re.search(r'\["du"\] = (-?[\d.]+)', b)
            st_sec = '["stSec"] = 1' in b
            du_sec = '["duSec"] = 1' in b
            dur_obj = re.search(r'\["obj"\] = (\d)', b)
            rem = re.search(r'\["rem"\] = (-?[\d.]+)', b)
            rem_sec = '["remSec"] = 1' in b
            zero = re.search(r'\["zero"\] = (true|false)', b)
            expd = re.search(r'\["expired"\] = (true|false)', b)
            print(f"    {sid:>8}: cd.du={du.group(1) if du else '?'}"
                  f"{'(SECRET)' if du_sec else ''}"
                  f"  durObj={dur_obj.group(1) if dur_obj else '-'}"
                  f"  rem={rem.group(1) if rem else '?'}"
                  f"{'(SECRET)' if rem_sec else ''}"
                  f"  zero={zero.group(1) if zero else '?'}"
                  f"  expired={expd.group(1) if expd else '?'}")

    # ── P1 耗时 ──
    perf = extract(text, "perf") or ""
    print(f"\n[4] 扫描耗时")
    for key in ("slotsC", "slotsP"):
        m = re.search(r'\["%s"\] = \{[^}]*\["ms"\] = ([\d.]+)' % key, perf)
        if m:
            print(f"    {key}: {m.group(1)}ms / 132 槽"
                  f"（<2ms 可进独立 OnUpdate；<0.5ms 可考虑更高频）")
    m_max = re.search(r'\["maxMs"\] = ([\d.]+)', perf)
    if m_max:
        print(f"    max={m_max.group(1)}ms")

    # ── 日志尾部 ──
    log_raw = extract(text, "log") or ""
    tags = re.findall(r'\["tag"\] = "([^"]*)"', log_raw)
    print(f"\n[5] 日志尾部 tag：{tags[-8:]}")

    print("\n" + "=" * 68)
    print("判读完成后：把结论写入 archive/probes/PBCD_FINDINGS.md 并推进 Phase 2")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
