#!/usr/bin/env python3
# 读取 ZCode rollout 尾部，打印最近 N 条记录的角色与文本摘要
import json, sys

path = sys.argv[1]
nbytes = int(sys.argv[2]) if len(sys.argv) > 2 else 1_048_576
maxrec = int(sys.argv[3]) if len(sys.argv) > 3 else 6

with open(path, 'rb') as f:
    f.seek(0, 2)
    size = f.tell()
    f.seek(max(0, size - nbytes))
    data = f.read().decode('utf-8', 'replace')

lines = data.split('\n')
if len(lines) > 1:
    lines = lines[1:]  # 丢弃首行残片

def extract(r):
    # 记录形如 {"type":"model_io", "response":{...}} 或直接含 text/toolCalls
    out = []
    def dig(o):
        if isinstance(o, dict):
            if 'text' in o or 'toolCalls' in o:
                t = o.get('text', '')
                for tc in o.get('toolCalls') or []:
                    inp = tc.get('input') or {}
                    out.append(('TOOL', tc.get('name', '?'), str(inp.get('command') or inp.get('description') or json.dumps(inp, ensure_ascii=False))[:300]))
                if t:
                    out.append(('TEXT', '', t))
            for v in o.values():
                dig(v)
        elif isinstance(o, list):
            for v in o:
                dig(v)
    dig(r)
    return out

lines = data.split('\n')
if len(lines) > 1:
    lines = lines[1:]  # 丢弃首行残片

recs = []
for ln in lines:
    ln = ln.strip()
    if not ln:
        continue
    try:
        recs.append(json.loads(ln))
    except Exception:
        pass

print(f'parsed={len(recs)} of lines={len(lines)} tail={size - nbytes}')
shown = 0
for r in reversed(recs):
    for kind, name, txt in extract(r):
        print(f'--- {kind} {name} ---')
        print(txt[:1000])
        print()
        shown += 1
    if shown >= maxrec * 3:
        break
