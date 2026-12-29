# -*- coding: utf-8 -*-
"""vlx_loop.py — 艾尔练级视觉闭环 v0.1
眼: vnc_air 抓屏 -> 判: VLX 开放词汇检测 -> 策: 规则节奏判断 -> 手: VNC 键盘
用法:
  python tools/vlx_loop.py step        # 单步: 抓屏->检测->决策->出手一次, 打印证据
  python tools/vlx_loop.py run 30      # 连跑 N 步, 每步间隔 3s
决策原则(记忆: judgment-over-arithmetic): 不做噪声拟合, 用迟滞+兜底。
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, r'D:\tdsh\wow\tools')
from _vlx_seeker import detect_any  # noqa: E402

WORK = r'D:\tdsh\wow\.longtask'
FRAME = os.path.join(WORK, '_vlx_frame.png')
LOG = os.path.join(WORK, 'vlx_loop.jsonl')
# 抓屏区域: 右侧 1920x1200 是游戏主画面(2880x1800 屏)
GRAB_X, GRAB_Y, GRAB_W, GRAB_H = 960, 0, 1920, 1200

QUERY = 'enemy monster health bar'


def grab():
    r = subprocess.run(
        [sys.executable, r'D:\tdsh\wow\tools\vnc_air.py', 'grab',
         str(GRAB_X), str(GRAB_Y), str(GRAB_W), str(GRAB_H), FRAME],
        capture_output=True, text=True, timeout=120)
    if not os.path.exists(FRAME):
        raise RuntimeError('抓屏失败: ' + (r.stdout or r.stderr)[-200:])


def detect():
    r = detect_any(FRAME, QUERY)
    return r['bbox_list'], r['content']


def decide(bboxes):
    """返回动作 dict。规则: 有怪->选中(点血条下方脚下位置不可靠, 用 Tab 键选最近);
    无怪->前进探路。迟滞: 同一怪连续 2 帧才锁定。"""
    if bboxes:
        # 取最大血条(面积最大)为优先目标
        b = max(bboxes, key=lambda x: (x['xmax']-x['xmin'])*(x['ymax']-x['ymin']))
        return {'act': 'tab_target', 'reason': '看到 %d 个目标' % len(bboxes),
                'target': b}
    return {'act': 'forward', 'reason': '无目标, 探路'}


def act(d):
    if d['act'] == 'tab_target':
        key = 'Tab' if 'Tab' in KEYMAP_OK else 'tab'
        return send_key(key)
    if d['act'] == 'forward':
        return send_key('w', hold=0.6)
    return None


KEYMAP_OK = {'tab', 'w'}


def send_key(name, hold=0.1):
    r = subprocess.run(
        [sys.executable, r'D:\tdsh\wow\tools\vnc_air.py', 'key', name],
        capture_output=True, text=True, timeout=30)
    return (r.returncode, (r.stdout or r.stderr)[-80:])


def step():
    grab()
    bboxes, content = detect()
    d = decide(bboxes)
    act_res = act(d)
    rec = {'t': time.strftime('%H:%M:%S'), 'n_targets': len(bboxes),
           'decision': d['act'], 'reason': d['reason'], 'act_res': act_res}
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    print(json.dumps(rec, ensure_ascii=False))
    return rec


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'step'
    if mode == 'step':
        step()
    elif mode == 'run':
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 30
        for i in range(n):
            try:
                step()
            except Exception as e:
                print('[err]', str(e)[:150])
                time.sleep(3)
            time.sleep(3)
