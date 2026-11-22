# -*- coding: utf-8 -*-
# buff_keeper.py - 自动补 buff（pixelbridge 复活版，独立轻量）
# 检测：tools\aura_data.json（aura_reader 内存真值，10Hz）
# 补挂：PostMessage WM_CHAR（绕 IME；参照 pixelbridge L980 WoWKeys）
# 键位（2026-11-17 用户定案）：/=心灵之火 ,=神圣之灵 .=真言术：韧（暗影形态用户自管）
# 优先序：心火 > 神圣 > 韧；每键补挂冷却 10s，全局 GCD 2s；中文 IME 时跳过并提示
import ctypes, ctypes.wintypes as wt, json, time, sys, os

PID = 22312
AURA = r"D:\tdsh\wow\tools\aura_data.json"
LOG = r"D:\tdsh\wow\tools\buff_keeper.log"

# buff spellId -> (字符键, 名字)
KEYMAP = {
    1006: ('/', '心灵之火'),
    14818: (',', '神圣之灵'),
    2791: ('.', '真言术：韧'),
}
ORDER = [1006, 14818, 2791]          # 补挂优先序：心火 > 神圣 > 韧
KEY_CD = 180.0                       # 单键补挂冷却 3 分钟（防无限补：误判最坏 3 分钟一次）
KEY_CD_OK = 900.0                    # 确认成功后 15 分钟内不碰该键
GCD = 2.0                            # 全局施法间隔
SCAN_INTERVAL = 2.0                  # 检测周期

user32 = ctypes.WinDLL('user32')

hwnds = []
@ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
def _cb(hwnd, lparam):
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == PID and user32.IsWindowVisible(hwnd):
        buf = ctypes.create_unicode_buffer(64)
        user32.GetWindowTextW(hwnd, buf, 64)
        if buf.value:
            hwnds.append(hwnd)
    return True

def find_hwnd():
    hwnds.clear()
    user32.EnumWindows(_cb, 0)
    return hwnds[0] if hwnds else None

def kb_layout_en():
    """游戏快捷键走虚拟键，不吃 IME——恒返回可用"""
    return True, 'n/a'

_VK = {'/': 0xBF, ',': 0xBC, '.': 0xBE}
_SC = {'/': 0x35, ',': 0x33, '.': 0x34}   # 扫描码（OEM 键）

def press_char(ch):
    """PostMessage WM_KEYDOWN/UP 发虚拟键（B 键背包测试验证过的同款格式）"""
    vk = _VK[ch]
    sc = _SC[ch] << 16
    user32.PostMessageW(hwnd, 0x0100, vk, 1 | sc | (1 << 30))          # KEYDOWN
    time.sleep(0.06)
    user32.PostMessageW(hwnd, 0x0101, vk, 1 | sc | (1 << 30) | (1 << 31))  # KEYUP

def read_missing():
    """读 aura_data，返回缺失 buff 的 spellId 列表（按优先序）
    返回 None = 数据不可信（陈旧/stale），不动作"""
    try:
        d = json.load(open(AURA, encoding='utf-8'))
        if time.time() - d['ts'] > 5:
            return None      # 数据陈旧（aura_reader 死了），不动作
        if d.get('stale'):
            return None      # reader 定位失败，数据不可信，不动作
        # 空列表且 pool 刚被重定位过 → 也可能是漂移中；连续空 2 次以上才信
        have = {a['spellId'] for a in d['auras']}
        return [sid for sid in ORDER if sid not in have]
    except Exception:
        return None

def log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass

def main():
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 1e18
    global hwnd
    hwnd = find_hwnd()
    if not hwnd:
        print('game window not found'); return
    log(f'buff_keeper start hwnd={hwnd:#x}')
    key_last = {sid: 0.0 for sid in ORDER}
    last_press = 0.0
    t0 = time.time()
    fail_streak = 0       # 连续确认失败计数（防死循环：2 次失败 → 指数退避）
    backoff_until = 0.0
    empty_streak = 0      # 连续空读计数（空可能=漂移中，≥3 次才信真空）
    while time.time() - t0 < dur:
        missing = read_missing()
        now = time.time()
        if missing is None:
            empty_streak = 0
            time.sleep(SCAN_INTERVAL)
            continue
        if not missing:
            empty_streak += 1
            if empty_streak < 3:
                # 短暂空：可能是池漂移中，等下一次确认
                time.sleep(SCAN_INTERVAL)
                continue
            # 连续 3 次空 → 真空（用户 buff 真没了）→ 全部视为缺失
            missing = list(ORDER)
            fail_streak = 0
        else:
            empty_streak = 0
        if now < backoff_until:
            time.sleep(1)
            continue
        if now - last_press < GCD:
            time.sleep(0.2)
            continue
        target = None
        for sid in missing:
            if now - key_last[sid] >= KEY_CD:
                target = sid
                break
        if target is None:
            time.sleep(SCAN_INTERVAL)
            continue
        ch, name = KEYMAP[target]
        press_char(ch)
        key_last[target] = now
        last_press = now
        log(f'补 {name}（按 {ch}）→ 等待确认')
        ok = False
        for _ in range(8):
            time.sleep(0.5)
            m2 = read_missing()
            if m2 is not None and target not in m2:
                ok = True
                break
        if ok:
            log(f'✓ {name}（{KEY_CD_OK/60:.0f} 分钟内不再补）')
            key_last[target] = time.time() + KEY_CD_OK - KEY_CD   # 成功后长冷却
            fail_streak = 0
        else:
            fail_streak += 1
            wait = min(30 * (2 ** (fail_streak - 1)), 600)
            backoff_until = time.time() + wait
            log(f'✗ {name} 未确认（连续{fail_streak}次），退避 {wait}s（可能你在打字/按键失效）')
        time.sleep(GCD)
    log('buff_keeper exit')

if __name__ == '__main__':
    main()
