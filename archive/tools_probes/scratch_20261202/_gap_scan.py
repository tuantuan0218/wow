"""检查 bp_tape 的 gt 断档（Wow 重启窗口 buffprobe_live 是否写过 no_game）。"""
import json

rows = [json.loads(l) for l in open('tools/bp_tape.jsonl', encoding='utf-8')]
ng = [r for r in rows if r.get('gt') in (None, 0)]
print('no_game/gt0 帧:', len(ng))
for r in ng[:8]:
    print('  ', {k: r.get(k) for k in ('wall_ts', 'gt', 'src', 'fresh', 'err')})
prev = None
gaps = 0
for r in rows:
    g = r.get('gt')
    if g and prev and g - prev > 30:
        print(f'gt 断档: {prev:.1f} -> {g:.1f}')
        gaps += 1
    if g:
        prev = g
print('断档次数:', gaps, ' 总帧:', len(rows))
