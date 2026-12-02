"""BPState 采集磁带 —— 每 0.5s 一拍追加到 jsonl，崩溃/中止不丢帧。

背景（2026-12-02 23:44 教训）：dot_check -w 重定向输出被中止吞掉，
240s 战斗样本只剩最后 1 帧。此记录器独立于 dot_check 常驻，
把「游戏真值(tseen/tfilter/tgtdots) + 回执账(PBRDotSecs)」逐拍落盘。

用法：
    python tools/bp_tape.py            # 常驻追加（Ctrl+C 退出）
    python tools/bp_tape.py -w 300     # 跑 300 秒自动退出

输出：tools/bp_tape.jsonl（20MB 滚动到 .1）
每行：{wall_ts, gt, combat, dead, has_target, tfilter, tseen, tgtdots,
       mana, hp, dotsecs, next}
  · tseen/tgtdots 为 BPState 原串（未归一化，保留 [ERR:...] 证据）
  · dotsecs/next 来自 pbread 直读 PBRotate 全局（读失败记 null）
去重：wall_ts+gt 相同的拍不重复写（buffprobe 0.5s 节拍）。
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SRC = os.path.join(HERE, 'buffprobe_state.json')
OUT = os.path.join(HERE, 'bp_tape.jsonl')
MAX_BYTES = 20 * 1024 * 1024

FIELDS = ('wall_ts', 'gt', 'combat', 'dead', 'has_target',
          'tfilter', 'tseen', 'tgtdots', 'mana', 'hp')


def wow_pid():
    try:
        import psutil
    except ImportError:
        return 0
    for p in psutil.process_iter(['name']):
        try:
            if (p.info['name'] or '').lower() == 'wow.exe':
                return p.pid
        except Exception:
            continue
    return 0


def rotate():
    if os.path.exists(OUT) and os.path.getsize(OUT) > MAX_BYTES:
        if os.path.exists(OUT + '.1'):
            os.remove(OUT + '.1')
        os.replace(OUT, OUT + '.1')


def read_state():
    try:
        with open(SRC, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def read_ledger(pid):
    """PBRotate 回执账直读；任何异常 → (None, None)。"""
    if not pid:
        return None, None
    try:
        from pbread import GlobalReader
        gr = GlobalReader(pid)
        return gr.read_string('PBRDotSecs'), gr.read_number('PBRNextSpellID')
    except Exception:
        return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-w', '--watch', type=float, default=0,
                    help='运行秒数（默认常驻）')
    args = ap.parse_args()

    pid = wow_pid()
    t0 = time.time()
    last_key = None
    n_written = 0
    print(f'[bp_tape] OUT={OUT}  wow_pid={pid or "?"}')
    while True:
        if args.watch > 0 and time.time() - t0 > args.watch:
            break
        st = read_state()
        if st and st.get('fresh'):
            key = (st.get('wall_ts'), st.get('gt'))
            if key != last_key:
                last_key = key
                dotsecs, nxt = read_ledger(pid)
                rec = {k: st.get(k) for k in FIELDS}
                rec['dotsecs'] = dotsecs
                rec['next'] = nxt
                rec['tape_wall'] = time.time()
                try:
                    rotate()
                    with open(OUT, 'a', encoding='utf-8') as f:
                        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                        # 本机 fsync 全盘 EPERM：只 flush 保进程被硬杀时
                        # 缓冲不丢（rename 原子写窗口读失败已在 read_state 容忍）
                        f.flush()
                    n_written += 1
                except Exception as e:
                    print(f'[bp_tape] 写入失败: {e}')
        time.sleep(0.3)
    print(f'[bp_tape] 退出，共写 {n_written} 拍 → {OUT}')


if __name__ == '__main__':
    main()
