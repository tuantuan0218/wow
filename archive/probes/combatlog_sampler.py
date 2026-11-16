# -*- coding: utf-8 -*-
"""combatlog_sampler.py — 后台采样战斗日志尺寸，2 秒/次，持续 4 分钟"""
import time, glob, os, io
out = r"D:\tdsh\wow\combatlog_growth.log"
end = time.time() + 240
with io.open(out, "w") as f:
    f.write("epoch,size\n")
    while time.time() < end:
        cands = glob.glob(r"D:\World of Warcraft\_forever_\Logs\WoWCombatLog*.txt")
        size = max((os.path.getsize(c) for c in cands), default=-1)
        f.write(f"{time.time():.0f},{size}\n")
        f.flush()
        time.sleep(2)
