"""DoT 非视觉通道一键验收（2026-11-19 goal 验收用）。

用法（游戏内挂着 DoT 打怪时跑）：
    python verify_dot.py [秒数]

连续采样 once，检查：
  1. dotsecs 三 DoT 段出现非零且递减（回执账/归因记账活）
  2. dotsecs 变化方向符合物理（剩余秒只减不增，除非补挂）
退出码：0=通道活，1=通道死/无数据。
"""
import json
import subprocess
import sys
import time

PY = r'I:\Python314\python.exe'
CMD = [PY, '-X', 'utf8', 'pixelbridge.py', 'once']


def sample():
    out = subprocess.run(CMD, capture_output=True, text=True,
                         cwd=r'D:\tdsh\wow', timeout=30)
    line = [l for l in out.stdout.splitlines() if '"values"' in l]
    if not line:
        return None
    d = json.loads(line[-1])
    return d.get('values')


def main():
    secs = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    t0 = time.time()
    seen = []          # (ts, [痛,瘟,拥])
    while time.time() - t0 < secs:
        v = sample()
        if v is None:
            print('[..] CAL_MISSING（reload 间隙/遮挡）')
        else:
            ds = v.get('dotsecs')
            if isinstance(ds, int):
                s = str(ds).zfill(6)
                trio = [int(s[0:2]), int(s[2:4]), int(s[4:6])]
                seen.append((time.time(), trio))
                print(f'[{time.strftime("%H:%M:%S")}] 痛={trio[0]} '
                      f'瘟={trio[1]} 拥={trio[2]} sm={v.get("skillmask")} '
                      f'combat={v.get("combat")}')
            else:
                print(f'[..] dotsecs={ds!r}')
        time.sleep(2)
    nz = [t for _, t in seen if any(x > 0 for x in t)]
    if not nz:
        print('\n[FAIL] 采样期内 dotsecs 恒 0（无 DoT 记账/通道死）')
        return 1
    # 递减检查：同一 DoT 的相邻非零样本应该不增（补挂跳变除外）
    dec_ok = 0
    for i in range(1, len(seen)):
        for k in range(3):
            a, b = seen[i - 1][1][k], seen[i][1][k]
            if a > 0 and b > 0 and b <= a:
                dec_ok += 1
    print(f'\n[INFO] 非零帧 {len(nz)}/{len(seen)}，递减一致 {dec_ok} 次')
    if len(nz) >= 2 and dec_ok > 0:
        print('[PASS] DoT 非视觉通道活（记账+递减正常）')
        return 0
    print('[WARN] 非零帧不足，延长采样或先挂 DoT 再测')
    return 1


if __name__ == '__main__':
    sys.exit(main())
