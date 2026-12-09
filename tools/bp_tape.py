"""BPState 采集磁带 —— 每 0.5s 一拍追加到 jsonl，崩溃/中止不丢帧。

背景（2026-12-02 23:44 教训）：dot_check -w 重定向输出被中止吞掉，
240s 战斗样本只剩最后 1 帧。此记录器独立于 dot_check 常驻，
把「游戏真值(tseen/tfilter/tgtdots) + 回执账(PBRDotSecs)」逐拍落盘。

用法：
    python tools/bp_tape.py            # 常驻追加（Ctrl+C 退出）
    python tools/bp_tape.py -w 300     # 跑 300 秒自动退出
    python tools/bp_tape.py --pid 21996   # 显式指定 Wow PID（覆盖自动探测）

输出：tools/bp_tape.jsonl（20MB 滚动到 .1）
每行：{wall_ts, gt, combat, dead, has_target, tfilter, tseen, tgtdots,
       mana, hp, dotsecs, next, wow_pid}
  · tseen/tgtdots 为 BPState json 原值（保留 [ERR:...] 证据）
  · dotsecs/next 来自 pbread 直读 PBRotate 全局（GlobalReader 跨拍复用，
    失效自动重探 PID 重建；读失败记 null）
去重：wall_ts+gt 相同的拍不重复写（buffprobe 0.5s 节拍）。

2026-12-02 23:5x 修复：
  · psutil 假阴性（偶发空枚举，非提权问题；同刻 Toolhelp 可见）→ wow_pid 改
    Toolhelp 直查（照搬 auto_recover._enum_pys，勿 import——其模块级读 argv）
  · GlobalReader 每拍新建 = 放弃 pbread 节点缓存 → 循环外建一次复用
  · 写后 flush（本机 fsync 全盘 EPERM，不 fsync）
"""
import argparse
import ctypes
import ctypes.wintypes as wt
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
          'tfilter', 'tseen', 'tgtdots',
          'atk', 'enm', 'frd',   # ★v11/v12 旗标（v11 串下 frd 恒 None）
          'mana', 'hp')


def _enum_pys():
    """ctypes Toolhelp 进程枚举 → {pid: exe_name}（照搬 auto_recover._enum_pys）。"""
    TH32CS_SNAPPROCESS = 0x2
    class PE(ctypes.Structure):
        _fields_ = [('dwSize', wt.DWORD), ('cntUsage', wt.DWORD),
                    ('th32ProcessID', wt.DWORD), ('th32DefaultHeapID', ctypes.c_size_t),
                    ('th32ModuleID', wt.DWORD), ('cntThreads', wt.DWORD),
                    ('th32ParentProcessID', wt.DWORD), ('pcPriClassBase', ctypes.c_long),
                    ('dwFlags', wt.DWORD), ('szExeFile', ctypes.c_char * 260)]
    k32 = ctypes.WinDLL('kernel32')
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    pe = PE(); pe.dwSize = ctypes.sizeof(PE)
    out = {}
    ok = k32.Process32First(snap, ctypes.byref(pe))
    while ok:
        out[pe.th32ProcessID] = pe.szExeFile.decode(errors='ignore').lower()
        ok = k32.Process32Next(snap, ctypes.byref(pe))
    k32.CloseHandle(snap)
    return out


def wow_pid():
    """Toolhelp 直查 Wow.exe（不受提权/psutil 假阴性影响）。"""
    for p, exe in _enum_pys().items():
        if exe == 'wow.exe':
            return p
    return 0


def pid_alive(pid):
    return pid in _enum_pys() if pid else False


def rotate():
    if os.path.exists(OUT) and os.path.getsize(OUT) > MAX_BYTES:
        if os.path.exists(OUT + '.1'):
            os.remove(OUT + '.1')
        os.replace(OUT, OUT + '.1')


def read_state():
    """buffprobe_state.json 为原子写（rename 窗口可能短暂不存在）→ 容忍跳过。"""
    try:
        with open(SRC, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def read_ledger(gr_box, override=0):
    """直读 PBRDotSecs(账) / PBRNextSpellID / PBRHarmCount；BPState 由 probe 提供。
    gr_box=[gr, pid] 跨拍复用（pbread 节点缓存），失效/未建才重建。
    任何异常 → (None, None, None)。"""
    gr, pid = gr_box
    if gr is not None and pid and not pid_alive(pid):
        gr = None                      # 游戏重启，旧句柄作废
    if gr is None:
        pid = override if (override and pid_alive(override)) else wow_pid()
        if not pid:
            gr_box[0], gr_box[1] = None, 0
            return None, None, None
        try:
            from pbread import GlobalReader
            gr = GlobalReader(pid)
            gr_box[0], gr_box[1] = gr, pid
        except Exception:
            gr_box[0], gr_box[1] = None, 0
            return None, None, None
    try:
        s = gr.read_string('PBRDotSecs')
        if s is None and gr.__dict__.get('_cache'):
            # ★2026-12-03：/reload 后 L 往往同址，旧缓存(读到 nil)会永久卡住，
            # refresh() 只在 L 变地址才清缓存 → 这里显式清一次再读。
            # ★2026-12-10 SLOW 实证：dot_autopress 与 read_cd_globals 共用本 reader；
            #   PBRDotSecs=None（选人/登录/reload 后未首拍）若每拍清共享缓存，
            #   后续 6 个 CD 键全表走查 → 单拍 3-12s，错过 nxt 窗口。
            #   保留 nil→清缓存重读兜底，但加 5s 退避； fresh VM/热缓存不受影响。
            now = time.time()
            last_clear = getattr(gr, '_dotsecs_nil_clear_ts', 0.0)
            if now - last_clear >= 5.0:
                try:
                    gr._cache.clear()
                    gr._dotsecs_nil_clear_ts = now
                except Exception:
                    pass
                s = gr.read_string('PBRDotSecs')
        return (s,
                gr.read_number('PBRNextSpellID'),
                gr.read_number('PBRHarmCount'))
    except Exception:
        gr_box[0] = None               # 读失败 → 下拍重建
        return None, None, None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-w', '--watch', type=float, default=0,
                    help='运行秒数（默认常驻）')
    ap.add_argument('--pid', type=int, default=0,
                    help='显式指定 Wow PID（默认自动探测）')
    args = ap.parse_args()

    gr_box = [None, args.pid]          # [GlobalReader, pid] 跨拍复用
    t0 = time.time()
    last_key = None
    n_written = 0
    print(f'[bp_tape] OUT={OUT}  pid_override={args.pid or "自动"}'
          f'  wow_pid={gr_box[1] or wow_pid() or "?"}')
    while True:
        if args.watch > 0 and time.time() - t0 > args.watch:
            break
        st = read_state()
        if st and st.get('fresh'):
            key = (st.get('wall_ts'), st.get('gt'))
            if key != last_key:
                last_key = key
                dotsecs, nxt, harm = read_ledger(gr_box, args.pid)
                rec = {k: st.get(k) for k in FIELDS}
                rec['dotsecs'] = dotsecs
                rec['next'] = nxt
                rec['harm'] = harm   # PBRHarmCount：GetUnitAuras(target) 全表条数
                rec['wow_pid'] = gr_box[1] or None
                rec['tape_wall'] = time.time()
                try:
                    rotate()
                    with open(OUT, 'a', encoding='utf-8') as f:
                        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                        # 本机 fsync 全盘 EPERM：只 flush 保进程被硬杀时缓冲不丢
                        f.flush()
                    n_written += 1
                except Exception as e:
                    print(f'[bp_tape] 写入失败: {e}')
        time.sleep(0.3)
    print(f'[bp_tape] 退出，共写 {n_written} 拍 → {OUT}')


if __name__ == '__main__':
    main()
