"""目标光环双通道对拍：PBRHarmCount(全表) vs BPState tseen(逐索引)。

目的（2026-12-02）：解开「OOC+有目标+账有痛 → BPState 阶梯 tfilter=0」之谜。
  · harm  = PBRotate tickFunc 用 C_UnitAuras.GetUnitAuras("target",
            "HARMFUL|PLAYER") 数出来的条数（一次取全表, 另一条 API 路径）
  · tseen/tf = BuffProbe 逐索引 GetAuraDataByIndex 的阶梯结果
  · dot   = PBRDotSecs 回执账（SUCCEEDED 即记账, 有幻影可能）
  · tdots = 阶梯派生出的三族在位位（589/2944/15286）

判定表（痛在身且选中目标 ≥10s, 即 dot 非零期间）：
  harm≥1 & tseen 空   → 逐索引 API 被拒而全表可读 → 修 BuffProbe 阶梯
  harm≥1 & tseen 有名 → 阶梯正常, 之前样本是目标已死/无 debuff
  harm=0  & 账有痛   → 本服 OOC 也封 target 光环 → PBRotate:933 前提翻案
  harm=0  & 账为零   → 目标真无 debuff（正常）

已砍掉非判据列（勿加回）：
  · PBRPainSeen 恒 nil（PBRotate.lua:556 v9.6 实测定案：插件侧读痛通道
    全证伪, 能力边界非 bug）
  · PBRPainBeat 全文件零赋值（从未存在）

用法：
    python tools/_aura3.py            # 单拍
    python tools/_aura3.py -w 30      # 连看 30 秒
"""
import argparse
import sys
import time

sys.path.insert(0, r'D:\tdsh\wow\tools')
from bp_tape import wow_pid
from pbread import GlobalReader
from buffprobe_live import parse_bpstate


def snap(gr):
    harm = gr.read_number('PBRHarmCount')
    bp = parse_bpstate(gr.read_string('BPState'))
    dts = gr.read_string('PBRDotSecs')
    out = {'harm': harm, 'dot': dts}
    if bp:
        out.update(combat=bp['combat'], ht=bp['has_target'],
                   tf=bp.get('tfilter'), tseen=bp.get('tseen'),
                   tdots=bp.get('tgtdots'))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-w', '--watch', type=float, default=0)
    args = ap.parse_args()
    pid = wow_pid()
    if not pid:
        print('[FAIL] 未找到 Wow.exe')
        return 1
    gr = GlobalReader(pid)
    print(f'[aura3] pid={pid}')
    t0 = time.time()
    while True:
        s = snap(gr)
        print(f"[{time.strftime('%H:%M:%S')}] harm={s['harm']!s:<5} "
              f"combat={s.get('combat')} ht={s.get('ht')} "
              f"tf={s.get('tf')} tseen={s.get('tseen')!r} "
              f"tdots={s.get('tdots')} dot={s['dot']}")
        if args.watch <= 0 or time.time() - t0 >= args.watch:
            break
        time.sleep(1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
