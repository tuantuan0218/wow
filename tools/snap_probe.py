# -*- coding: utf-8 -*-
# snap_probe.py — 战斗瞬间快照器（用户复现「该放没放」时对账用）
# 用法：python -X utf8 tools/snap_probe.py [pid]  → 10 分钟自停，写 snap_probe.jsonl
import sys, time, json, os

PID = int(sys.argv[1]) if len(sys.argv) > 1 else 40192
sys.path.insert(0, r'D:\tdsh\wow\tools')
from pbread import GlobalReader

gr = GlobalReader(PID)
out = open(r'D:\tdsh\wow\tools\snap_probe.jsonl', 'w', encoding='utf-8')
t0 = time.time()
NL = '\n'
while time.time() - t0 < 600:
    try:
        rec = {
            't': round(time.time() - t0, 1),
            'nxt': gr.read_number('PBRNextSpellID'),
            'why': gr.read_string('PBRWhy'),
            'mbcd': gr.read_string('PBMBCD'),
            'starcd': gr.read_string('PBSTARCD'),
            'swdcd': gr.read_string('PBSWDCD'),
            'gcd': gr.read_string('PBGCD'),
            'gcdleft': gr.read_string('PBRGCDLEFT'),
            'mbcast': gr.read_number('PBRMBCAST'),
        }
        out.write(json.dumps(rec, ensure_ascii=False) + NL)
        out.flush()
    except Exception as e:
        out.write(json.dumps({'err': repr(e)}) + NL)
        out.flush()
    time.sleep(1)
out.close()
print('snap done')
