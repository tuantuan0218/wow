# -*- coding: utf-8 -*-
# M5-BG 回合报告器：解析 hangrun jsonl + adapter log → 模式验收判定
# 用法: I:\Python314\python.exe tools\m5_bg_check.py [jsonl路径] [起始HH:MM]
import json, sys, glob, os, base64

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
jsonl = sys.argv[1] if len(sys.argv) > 1 else r"D:\tdsh\lumine2\client\execution_data\hangrun_m5bg.jsonl"
t0 = sys.argv[2] if len(sys.argv) > 2 else None

if not os.path.exists(jsonl):
    cands = sorted(glob.glob(r"D:\tdsh\lumine2\client\execution_data\hangrun_m5*.jsonl"),
                   key=os.path.getmtime)
    cands = [c for c in cands if not c.endswith('.server.jsonl')]
    if cands:
        print("default not found, using:", os.path.basename(cands[-1]))
        jsonl = cands[-1]
    else:
        print("NO_JSONL"); sys.exit(2)

rows = []
for ln in open(jsonl, encoding='utf-8'):
    ln = ln.strip()
    if not ln:
        continue
    try:
        rows.append(json.loads(ln))
    except Exception:
        pass
n = len(rows)
executed = sum(1 for r in rows if r.get('action_status') == 'executed')
sizes = [len(base64.b64decode(r['processed_frame'])) for r in rows if r.get('processed_frame')]
uniq_sizes = len(set(sizes))
zero = 0
for r in rows:
    a = r.get('action_string') or []
    keys = set()
    for sl in a:
        for k in (sl[1] if isinstance(sl, (list, tuple)) and len(sl) > 1 else []):
            keys.add(str(k).lower())
    if not keys:
        zero += 1
# adapter 窗口
ad = r"D:\tdsh\lumine2\tools_stub\tuan_adapter_log.jsonl"
fb_true = fb_total = 0
if t0 and os.path.exists(ad):
    for ln in open(ad, encoding='utf-8'):
        ln = ln.strip()
        if not ln:
            continue
        try:
            r = json.loads(ln)
        except Exception:
            continue
        ts = r.get('ts') or ''
        if ts >= t0 and r.get('fallback') is not None:
            fb_total += 1
            fb_true += 1 if r['fallback'] else 0

print("jsonl=%s" % os.path.basename(jsonl))
print("records=%d executed=%d zero_action=%d (%.0f%%)" % (n, executed, zero, zero * 100 / max(n, 1)))
print("frame_jpeg: sizes=%s uniq=%d" % (sizes[:6], uniq_sizes))
if sizes:
    avg = sum(sizes) / len(sizes)
    print("frame_avg=%dB -> %s" % (int(avg), "BLACK_SUSPECT(过小)" if avg < 20000 else "CONTENT_OK"))
if t0:
    print("adapter: completions=%d fallback_true=%d (%.0f%%)" % (fb_total, fb_true, fb_true * 100 / max(fb_total, 1)))
verdict = ("EXEC_OK" if executed == n and n > 0 else "EXEC_PROBLEM") + " + " + \
          ("CONTENT_OK" if sizes and avg >= 20000 else "BLACK_SUSPECT")
print("VERDICT:", verdict)

