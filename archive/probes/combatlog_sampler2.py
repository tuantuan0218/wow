# -*- coding: utf-8 -*-
"""combatlog_sampler2.py — 接力采样，6 分钟"""
import time, glob, os, io
out = r"D:\tdsh\wow\combatlog_growth.log"
end = time.time() + 360
with io.open(out, "a") as f:
    while time.time() < end:
        cands = glob.glob(r"D:\World of Warcraft\_forever_\Logs\WoWCombatLog*.txt")
        size = max((os.path.getsize(c) for c in cands), default=-1)
        f.write(f"{time.time():.0f},{size}\n")
        f.flush()
        time.sleep(2)
