# -*- coding: utf-8 -*-
# auto_v3.py - full v3 bootstrap: wait game -> inject probe13 -> find VM+env
# (with world-load retry) -> b4_hook arm+call GetTime->UnitHealth('player')
import subprocess, time, json, sys

def run(script, args, timeout=900):
    r = subprocess.run(['python', '-u', script] + args,
                       capture_output=True, text=True, timeout=timeout)
    out = (r.stdout or '') + (r.stderr or '')
    print(out, flush=True)
    return out

def find_game():
    out = subprocess.run(['powershell', '-NoProfile', '-Command',
        "Get-Process Wow -ErrorAction SilentlyContinue | Select-Object Id,WorkingSet64 | ConvertTo-Json"],
        capture_output=True, text=True).stdout
    if not out.strip():
        return None
    procs = json.loads(out)
    if isinstance(procs, dict):
        procs = [procs]
    procs = [p for p in procs if p['WorkingSet64'] > 4_000_000_000]  # fully loaded only
    return max(procs, key=lambda x: x['WorkingSet64'])['Id'] if procs else None

print('[*] waiting for FULLY LOADED game (WS>4GB)...', flush=True)
pid = None
while not pid:
    pid = find_game()
    time.sleep(5)
print('[+] pid', pid, flush=True)

print('[*] injecting probe13...', flush=True)
out = run(r'D:\tdsh\wow\tools\inject12.py', [str(pid), r'D:\tdsh\wow\tools\lua_probe13.dll'])
assert 'STEALTH READY' in out, 'inject failed'

print('[*] locating VM (find_vms single-shot, retries)...', flush=True)
vm = None
for i in range(30):
    out = run(r'D:\tdsh\wow\tools\find_vms.py', [str(pid), '0x7ff7c5a80000'], timeout=300)
    vms = json.load(open(r'D:\tdsh\wow\tools\all_vms.json'))
    if vms:
        # prefer the one with print (secure main VM)
        pick = None
        for v in vms:
            if v.get('print'):
                pick = v
                break
        vm = pick or vms[0]
        break
    time.sleep(10)
assert vm, 'VM not found'
print('[+] VM:', vm, flush=True)
lc = json.load(open(r'D:\tdsh\wow\tools\l_current.json'))
lc.update({'pid': pid, 'L': vm['L'], 'G': vm['G'],
           'lgt': hex(int(vm['L'], 16) + 0x90)})  # will fix below
# read real l_gt pointer
import ctypes, struct
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p
h = k32.OpenProcess(0x0410, False, pid)
buf = ctypes.create_string_buffer(8)
got = ctypes.c_size_t(0)
k32.ReadProcessMemory(h, ctypes.c_void_p(int(vm['L'], 16) + 0x90), buf, 8, ctypes.byref(got))
lgt = struct.unpack('<Q', buf.raw)[0]
lc['lgt'] = hex(lgt)
json.dump(lc, open(r'D:\tdsh\wow\tools\l_current.json', 'w'), indent=1)
print('[+] l_current.json:', lc, flush=True)

print('[*] arming parasite hook + calling UnitHealth...', flush=True)
out = run(r'D:\tdsh\wow\tools\b4_hook.py', [str(pid), 'GetTime', 'UnitHealth', 'player'], timeout=600)
print('[*] done', flush=True)
