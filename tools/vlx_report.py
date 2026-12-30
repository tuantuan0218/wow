# -*- coding: utf-8 -*-
"""vlx_report.py — vlx_watch.jsonl 告警统计(决策卡数据源)。
用法: python tools/vlx_report.py [hours]   # 默认最近 24h
输出: 各事件计数 + 最近 5 条, 单行 JSON 供 brief/脚本消费。
"""
from __future__ import annotations

import json
import sys
import time

LOG = r'D:\tdsh\wow\.longtask\vlx_watch.jsonl'


def main() -> int:
    hours = float(sys.argv[1]) if len(sys.argv) > 1 else 24.0
    since = time.time() - hours * 3600
    counts: dict = {}
    recent: list = []
    try:
        for line in open(LOG, encoding='utf-8'):
            try:
                rec = json.loads(line)
            except Exception:
                continue
            ev = rec.get('ev', '?')
            if ev in ('tick', 'stage'):
                continue
            for act in rec.get('acts', []) or []:
                name = act.get('act', '?')
                counts[name] = counts.get(name, 0) + 1
                ts = rec.get('t', '')
                recent.append('%s %s' % (ts, name))
    except OSError:
        pass
    out = {'window_hours': hours, 'counts': counts,
           'recent_last5': recent[-5:]}
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
