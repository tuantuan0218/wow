"""PBProbeCD 探针取证：解析 SavedVariables/PBProbeCDDB.lua → 报告 + JSON 归档。

用法（游戏内打完一场仗、/reload 之后）：
    python tools/probe_cd_parse.py            # 解析 + 打印 + 归档
    python tools/probe_cd_parse.py --no-archive   # 只打印不归档

输出：
    1. 各扫描段（login/combat_start/combat_end/manual）全量 CD 状态表
    2. 战斗中滚动采样：灭(1309595) CD 是否递减（v13 冻结复检）、GCD 见证
    3. 名字采样：secret 状态 + 渲染判定数据
    归档到 archive/probes/probe_cd_<ts>.json
"""
import json
import re
import sys
from pathlib import Path

SV = Path(r"D:\World of Warcraft\_forever_\WTF\Account\155878451#2"
          r"\SavedVariables\PBProbeCD.lua")   # SV 文件名 = 插件名（内存全局是 PBProbeCDDB）
ARCHIVE = Path(r"D:\tdsh\wow\archive\probes")


# ── 极简 Lua 值解析器（SV 子集：table/string/number/boolean/nil） ─────
class Parser:
    def __init__(self, text):
        self.s = text
        self.i = 0

    def parse(self):
        self._ws()
        if self.s[self.i] != '{':
            raise ValueError('expected {')
        return self._table()

    def _ws(self):
        while self.i < len(self.s) and self.s[self.i] in ' \t\r\n,':
            self.i += 1

    def _table(self):
        out = {}
        arr_i = 0          # 无键数组项计数（贴近 Lua #t+1 语义）
        self.i += 1
        while True:
            self._ws()
            if self.i >= len(self.s):
                break
            c = self.s[self.i]
            if c == '}':
                self.i += 1
                break
            if c == '[':                      # 键
                j = self.s.index(']', self.i)
                raw = self.s[self.i + 1:j]
                self.i = j + 1
                self._ws()
                assert self.s[self.i] == '='
                self.i += 1
                key = (int(raw) if re.fullmatch(r'-?\d+', raw)
                       else raw.strip('"').replace('\\"', '"'))
                out[key] = self._value()
            elif c in '"{tfn-0123456789':
                arr_i += 1
                out[arr_i] = self._value()
            else:
                self.i += 1
        return out

    def _value(self):
        self._ws()
        c = self.s[self.i]
        if c == '{':
            return self._table()
        if c == '"':
            j = self.i + 1
            buf = []
            while self.s[j] != '"':
                if self.s[j] == '\\':
                    nxt = self.s[j + 1]
                    buf.append({'n': '\n', 't': '\t', '"': '"',
                                '\\': '\\'}.get(nxt, nxt))
                    j += 2
                else:
                    buf.append(self.s[j])
                    j += 1
            self.i = j + 1
            return ''.join(buf)
        m = re.match(r'true|false|nil', self.s[self.i:])
        if m:
            self.i += len(m.group(0))
            return {'true': True, 'false': False, 'nil': None}[m.group(0)]
        m = re.match(r'[-+0-9.eE]+', self.s[self.i:])
        if m:
            self.i += len(m.group(0))
            t = m.group(0)
            return float(t) if '.' in t or 'e' in t.lower() else int(t)
        raise ValueError(f'unparsed value at {self.i}: {self.s[self.i:self.i+40]!r}')


def parse_sv(path):
    if not path.exists():
        print(f'[FAIL] {path} 不存在（插件还没落盘：先 /reload）')
        sys.exit(2)
    text = path.read_text(encoding='utf-8', errors='replace')
    # 找到顶级 PBProbeCDDB = { ... }（只此一个赋值）
    start = text.index('{')
    return Parser(text[start:]).parse()


def fmt_val(v):
    if isinstance(v, list):
        return '/'.join(str(x) for x in v)
    return str(v)


def report_scan(tag, entry):
    print(f"\n{'=' * 70}\n扫描段: {tag}  (耗时 {entry.get('ms')}ms, "
          f"CD-secret 谓词={fmt_val(entry.get('gcdSecret'))})")
    print(f"{'=' * 70}")
    for row in entry.get('rows', {}).values():
        if row.get('has') != 'b:1':
            continue
        slot = row.get('slot')
        print(f"\n  槽 {slot:>3}  info={row.get('info')}")
        print(f"    acd={fmt_val(row.get('acd'))}"
              f"  acdSecret={fmt_val(row.get('acdSecret', '-'))}"
              f"  acd2={fmt_val(row.get('acd2', '-'))}")
        if 'sp_cd' in row:
            print(f"    spell_cd={fmt_val(row['sp_cd'])}"
                  f"  cdSecret={fmt_val(row.get('sp_cdSecret', '-'))}"
                  f"  dobj={fmt_val(row.get('sp_dobj'))}"
                  f"  dz={fmt_val(row.get('sp_dz'))}")
    special = entry.get('special') or {}
    if special:
        print(f"\n  -- 特定 ID --")
        for row in special.values():
            print(f"    {row.get('id'):>8}: cd={fmt_val(row.get('p_cd'))}"
                  f"  dobj={fmt_val(row.get('p_dobj'))}"
                  f"  dz={fmt_val(row.get('p_dz'))}"
                  f"  inBook={fmt_val(row.get('inBook'))}"
                  f"  known={fmt_val(row.get('known'))}")


def main():
    archive = '--no-archive' not in sys.argv
    db = parse_sv(SV)

    print(f"build={db.get('build')}  buildAt={db.get('buildAt')}")

    scans = db.get('scans') or {}
    if isinstance(scans, dict):
        scans = list(scans.values())
    for entry in scans:
        report_scan(entry.get('tag', '?'), entry)

    mid = db.get('mid') or {}
    print(f"\n{'=' * 70}\n战斗中滚动采样 ({len(mid)} 份)")
    print(f"{'=' * 70}")
    for snap in (mid.values() if isinstance(mid, dict) else mid):
        print(f"  t={snap.get('t')} 活CD槽={snap.get('actives')} "
              f"swd={fmt_val(snap.get('swd'))} gcd589={fmt_val(snap.get('gcd589'))}")
        slots = snap.get('slots') or []
        if slots:
            print(f"    {' '.join(str(s) for s in slots)}")

    names = db.get('names') or {}
    print(f"\n{'=' * 70}\n名字采样 ({len(names)} 份)")
    print(f"{'=' * 70}")
    for e in (names.values() if isinstance(names, dict) else names):
        print(f"  t={e.get('t')} exists={fmt_val(e.get('exists'))} "
              f"name={fmt_val(e.get('name'))} gname={fmt_val(e.get('gname'))} "
              f"idSecret={fmt_val(e.get('idSecret'))}")

    if archive:
        ts = re.sub(r'[:T]', '-', __import__('datetime').datetime.now()
                    .isoformat()[:19])
        out = ARCHIVE / f'probe_cd_{ts}.json'
        out.write_text(json.dumps(db, ensure_ascii=False, indent=1),
                       encoding='utf-8')
        print(f"\n[OK] 已归档 → {out}")


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    main()
