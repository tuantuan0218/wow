# -*- coding: utf-8 -*-
# verify_chain.py — 08:00 开服后全链自动编排（无人值守）
#   07:50 前：静等（不动用户机器）
#   07:50：boot_once.py 拉客户端到登录界面（用户只需手动输凭证登录，勾记住密码）
#   之后：轮询决策源就位 → unlocker verify → pbrotate_tap check/dry → run --max 1
#         → 收尾 disarm → 汇总写 verify_chain.log
# 用法: python verify_chain.py   （日志: tools/verify_chain.log）
import os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
LOG = os.path.join(HERE, 'verify_chain.log')

BOOT_AT = '07:50:00'      # 拉客户端时刻
GIVEUP_AT = '23:00:00'    # 放弃时刻（2026-11-26 10:00 实测太早：用户晚登录直接被放弃，放宽到 23:00）

def log(m):
    line = f'{time.strftime("%H:%M:%S")} {m}'
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')

def hms():
    return time.strftime('%H:%M:%S')

def in_window(a, b):
    return a <= hms() <= b

def wow_pid_now():
    """枚举现有 Wow.exe pid（不启动新进程）；无则 None"""
    import ctypes, ctypes.wintypes as wt
    k32 = ctypes.WinDLL('kernel32')
    psapi = ctypes.WinDLL('psapi')
    arr = (wt.DWORD * 4096)(); need = wt.DWORD(0)
    psapi.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(need))
    out = []
    for i in range(need.value // ctypes.sizeof(wt.DWORD)):
        p = arr[i]
        if not p:
            continue
        h = k32.OpenProcess(0x1000, False, p)
        if not h:
            continue
        try:
            buf = ctypes.create_unicode_buffer(260)
            ln = wt.DWORD(260)
            if k32.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, buf, ctypes.byref(ln)) \
               and buf.value.lower().endswith('\\wow.exe'):
                out.append(p)
        finally:
            k32.CloseHandle(h)
    return max(out) if out else None


def ensure_client():
    """已有客户端就复用，**完全不调 boot_once**（现客户端已过微码弹窗/适龄屏，
    停在登录界面，再点反而会用旧坐标误点）。没有才跑 boot_once 启动。
    关键：避免与已在登录界面的客户端并发起第二个——两个客户端会互抢前台，
    用户在自己看到的那个里登录时会被另一个抢焦点打断。"""
    have = wow_pid_now()
    if have:
        log(f'[=] 已有客户端 pid={have}，直接复用（不启动、不点击）')
        return have
    log('[=] 无客户端 → boot_once 启动到登录界面')
    subprocess.call([sys.executable, os.path.join(HERE, 'boot_once.py'), '150'],
                    cwd=HERE)
    return wow_pid_now()


def main():
    log('=== verify_chain 编排启动 ===')
    # 阶段 0：启动时就做一次客户端就绪（若此刻已有客户端在登录界面，别让它闲置自退）
    ensure_client()

    # 阶段 1：等到 07:50
    while not in_window(BOOT_AT, '23:59:59'):
        time.sleep(60)
    log('[=] 到 07:50，确认客户端在登录界面')
    ensure_client()

    # 阶段 2：轮询决策源（PBRNextSpellID 出现 = 用户已登录进世界且 PBRotate 活）
    # ⚠ 关键前提（2026-11-26 06:0x 实测）：glue 登录界面下 L 锚已能定位
    #   （check 输出 L=0x1cfef33b208 有效），但三张表里 PBRNextSpellID /
    #   PBRDotSecs / FlashTapDriverDB / PixelBridgeDB 全部 ×0——插件 globals
    #   要进世界后才注入。所以就绪判据必须是「globals 里读到 PBRNextSpellID」，
    #   绝不可改成「L 存在即就绪」，否则在登录界面就会误判并往下跑 verify。
    import pbread
    pid = None
    gr = None
    last_boot = 0.0
    while True:
        if hms() > GIVEUP_AT:
            log('[!!] 10:00 仍无决策源，放弃（服务器没恢复或没人登录）')
            return 3
        pid = wow_pid_now()
        if pid is None:
            # 客户端不在（登录界面闲置自退实测 ~5min）：限频重拉，每 3 分钟一次
            now = time.time()
            if now - last_boot > 180:
                log('[..] Wow 不在 → 重跑 boot_once 拉到登录界面')
                last_boot = now
                ensure_client()
            time.sleep(10)
            continue
        last_boot = time.time()
        try:
            gr = pbread.GlobalReader(pid, verbose=False)
            tt, v = gr.read('PBRNextSpellID')
            if tt is not None:
                log(f'[OK] 决策源就位 pid={pid} tt={tt} v={v!r} L={gr.L:#x}')
                break
        except Exception as e:
            pass
        time.sleep(5)
    else:
        return 3

    # 阶段 3：verify 链
    log('[=] unlocker verify 开始')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'unlocker.py'), str(pid), 'verify'],
                       cwd=ROOT, capture_output=True, text=True, timeout=600)
    log('[verify] rc=%d\n%s%s' % (r.returncode, r.stdout[-2000:], r.stderr[-500:]))
    if r.returncode != 0:
        log('[!!] verify 失败，停止链（不做 run）')
        return 2

    log('[=] pbrotate_tap check')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'pbrotate_tap.py'), str(pid), 'check'],
                       cwd=ROOT, capture_output=True, text=True, timeout=120)
    log('[check] rc=%d\n%s%s' % (r.returncode, r.stdout[-1500:], r.stderr[-300:]))

    log('[=] dry 采样 ×5 拍')
    for i in range(5):
        r = subprocess.run([sys.executable, os.path.join(HERE, 'pbrotate_tap.py'), str(pid), 'dry', '--once'],
                           cwd=ROOT, capture_output=True, text=True, timeout=120)
        log(f'[dry#{i+1}] rc={r.returncode} {r.stdout[-300:]}{r.stderr[-200:]}')
        time.sleep(2)

    log('[=] run --max 1（活体验证，等战斗决策，最长 20 分钟）')
    try:
        r = subprocess.run([sys.executable, os.path.join(HERE, 'pbrotate_tap.py'), str(pid), 'run', '--max', '1'],
                           cwd=ROOT, capture_output=True, text=True, timeout=1200)
        log('[run] rc=%d\n%s%s' % (r.returncode, r.stdout[-3000:], r.stderr[-500:]))
    except subprocess.TimeoutExpired as e:
        log('[run] 20 分钟无战斗决策，超时收尾')
        try:
            subprocess.run([sys.executable, os.path.join(HERE, 'unlocker.py'), str(pid), 'disarm'],
                           cwd=ROOT, capture_output=True, text=True, timeout=120)
            log('[=] 已补 disarm')
        except Exception as ee:
            log(f'[!!] 补 disarm 失败: {ee}')
        return 1


    # 阶段 4b：v4.6 RunScript 通道首验 —— **刻意排在施法链之后**（2026-11-26 定位）：
    # HANDOFF 增量 23 trap 普查把 RunScript 列入"2-4 处陷阱"名单，本次 --force 是打
    # 未验证靶。放前面一旦真炸，check/dry×5/run 全作废、白烧一轮珍贵登录窗口；
    # 放这里失败至多赔一条命令，施法主链成果已落袋。
    log('[=] run 通道首验（RunScript: FTD_TEST=42，--force 因靶未入册）')
    try:
        r = subprocess.run([sys.executable, os.path.join(HERE, 'unlocker.py'), str(pid),
                            'run', 'FTD_TEST=42', '--force'],
                           cwd=ROOT, capture_output=True, text=True, timeout=300)
        log('[run-string] rc=%d\n%s%s' % (r.returncode, r.stdout[-2000:], r.stderr[-500:]))
        # ★判据必须双向：stage=0x21 只证明 shellcode 干净返回；RunScript 内部
        # loadstring 失败会被它自己的 pcall 吞掉，同样干净返回。必须读回副作用。
        # ★数值形态双解释（2026-11-26）：read_number 只认 tt==3 并按 double 解包。
        # 若本 VM 是 5.1 语义（flash_tap 的 `and 0x0F; cmp 4` 掩码、TT 表 20=proto
        # 写法都是 5.1 痕迹），42 与 42.0 同为 tt=3 → 读到 42.0；
        # 若真为 5.4（整数 tt=19），read_number 会返回 None。故用 read() 取原始
        # TValue 双路判：tt=3 按 double 解，tt=19 按 int64 解。两种都认 42，
        # 顺带把真实语义写进日志（这是本轮唯一能确定 VM 数值语义的免费探针）。
        got_raw = None
        try:
            g = pbread.GlobalReader(pid, verbose=False)
            tt, raw = g.read('FTD_TEST')
            log(f'[=] pbread FTD_TEST tt={tt} raw={raw:#x}')
            if tt == 3:
                import struct as _st
                got_raw = _st.unpack('<d', _st.pack('<Q', raw))[0]
                log(f'[=] 解为 double = {got_raw!r}（VM 数值语义 = 5.1 全 double）')
            elif tt == 19:
                got_raw = float(raw if raw < (1 << 63) else raw - (1 << 64))
                log(f'[=] 解为 int64 = {got_raw!r}（VM 数值语义 = 5.4 整数/浮点分离）')
            elif tt is None:
                log('[!] FTD_TEST 不存在（loadstring 失败/赋值未生效）')
            else:
                log(f'[!] FTD_TEST tt={tt} 非数值（预期 3 或 19）')
        except Exception as ee:
            log(f'[!] pbread 读回失败: {ee}')
        clean = r.returncode == 0 and 'stage=0x21' in (r.stdout or '')
        if clean and got_raw == 42.0:
            log('[OK] RunScript string 通道**双向**通过（stage=0x21 + FTD_TEST==42）'
                ' —— v4.6 万能执行原语可用')
        elif clean:
            log('[!] 通道干净返回但副作用未落地（loadstring 被 pcall 吞？）'
                f'—— 不可判 v4.6 已验证（got={got_raw!r}），需人工看 stage/output')
        else:
            log('[!] RunScript 通道未通过（施法链已验完，见上面 stage）')
    except subprocess.TimeoutExpired:
        log('[!!] RunScript 首验超时（300s）')

    # 阶段 4：零残留收尾
    r = subprocess.run([sys.executable, os.path.join(HERE, 'unlocker.py'), str(pid), 'disarm'],
                       cwd=ROOT, capture_output=True, text=True, timeout=120)
    log('[disarm] rc=%d %s' % (r.returncode, r.stdout[-300:]))
    log('=== 链结束 ===')
    return 0

if __name__ == '__main__':
    sys.exit(main())
