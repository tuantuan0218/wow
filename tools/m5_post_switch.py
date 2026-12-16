# -*- coding: utf-8 -*-
# M5-B2 切换后一键：三腿验证 → 通过则自动发射 BG_CAPTURE 模式 bot（8 步自停）
# 用法: I:\Python314\python.exe D:\tdsh\wow\tools\m5_post_switch.py
import subprocess, sys, os

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
WOW = r"D:\tdsh\wow"

r = subprocess.run([sys.executable, os.path.join(WOW, "tools", "m5_three_legs.py")],
                   capture_output=True)
out = r.stdout.decode('utf-8', errors='replace')
print(out)
ok_capture = 'CAPTURE_OK' in out
ok_inject = 'INJECT_OK' in out
skipped = 'INJECT_SKIPPED' in out

if not ok_capture:
    print("[ABORT] 抓帧腿失败（黑帧/窗口无效）——不发射。")
    sys.exit(3)
if skipped:
    print("[HOLD] 用户仍在 Active 会话（联锁跳过注入）——先完成切换再跑本脚本。")
    sys.exit(4)
if not ok_inject:
    print("[WARN] 注入腿未位移（顶墙或断连输入失效）——不发射，人工判读三腿输出。")
    sys.exit(5)

print("[OK] 三腿全绿 → 发射 BG_CAPTURE 模式 bot（8 步自停）")
env = dict(os.environ)
env.update({
    "MODEL_API_URL": "http://127.0.0.1:8765",
    "LUMINE_BG_CAPTURE": "1",
    "LUMINE_BG_INPUT": "0",
    "LUMINE_BG_BACKEND": "printwindow",
    "PYTHONPATH": r"D:\tdsh\lumine2\client;D:\tdsh\lumine2\client\.venv314\Lib\site-packages",
})
cmd = [r"I:\Python314\python.exe", "run.py", "--process-name", "Wow.exe",
       "--game", "wow_test_cn", "--start-delay", "5", "--max-steps", "8",
       "--execution-data-path", r"execution_data\hangrun_m5bg.jsonl"]

def read_pbpos():
    r = subprocess.run([r"I:\Python314\python.exe", r"D:\tdsh\wow\tools\pbread.py",
                        "32344", "PBPOS"], capture_output=True)
    for ln in r.stdout.decode('utf-8', errors='replace').splitlines():
        if 'PBPOS' in ln and '=' in ln:
            return ln.split('=')[-1].strip().strip("'")
    return None

pos_pre = read_pbpos()
print("[PBPOS] pre=%s" % pos_pre)
p = subprocess.Popen(cmd, cwd=r"D:\tdsh\lumine2\client", env=env,
                     stdout=open(r"D:\tdsh\lumine2\tools_stub\m5bg_client_out.log", "wb"),
                     stderr=open(r"D:\tdsh\lumine2\tools_stub\m5bg_client_err.log", "wb"))
print("[LAUNCHED] client pid=%d （8 步自停；日志 tools_stub\\m5bg_client_*.log）" % p.pid)
print("[WAIT] 等待客户端退出（上限 420s）后自动出报告...")
try:
    rc = p.wait(timeout=420)
    print("[EXIT] client rc=%s" % rc)
except subprocess.TimeoutExpired:
    print("[TIMEOUT] 420s 未退出（可能长推理）——报告器仍可手动跑")
rpt = subprocess.run([sys.executable, os.path.join(WOW, "tools", "m5_bg_check.py"),
                      os.path.join(r"D:\tdsh\lumine2\client\execution_data", "hangrun_m5bg.jsonl")],
                     capture_output=True)
print(rpt.stdout.decode('utf-8', errors='replace'))
pos_post = read_pbpos()
print("[PBPOS] post=%s  (pre=%s)  moved=%s" % (pos_post, pos_pre, pos_post != pos_pre and pos_pre is not None))

