import json, re
try:
    d = json.load(open('/tmp/vision2.json'))
    s = json.dumps(d)
    print('top:', type(d).__name__, 'len:', len(s))
    for kw in ['battle', 'warcraft', 'blizzard']:
        for m in re.finditer(r'.{0,60}' + kw + r'.{0,140}', s, re.I):
            print(m.group(0)[:210])
            print('---')
except Exception as e:
    print('ERR', e)
    print(open('/tmp/vision2.json').read()[:300])
