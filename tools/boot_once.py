# -*- coding: utf-8 -*-
# boot_once.py — 拉起 Wow → 点掉微码弹窗(#32770 WM_CLOSE) → 点适龄确定 → 截图收尾
# 用法: python boot_once.py [阶段秒数=90]
import ctypes, ctypes.wintypes as wt, subprocess, sys, time, os

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
u32 = ctypes.WinDLL('user32')
k32 = ctypes.WinDLL('kernel32')

WOW = r'D:\World of Warcraft\_forever_\Wow.exe'
CWD = r'D:\World of Warcraft\_forever_'
LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 90

def wow_pid():
    pids = wt.DWORD * 4096
    arr = pids(); need = wt.DWORD(0)
    psapi = ctypes.WinDLL('psapi')
    psapi.EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(need))
    out = []
    for i in range(need.value // ctypes.sizeof(wt.DWORD)):
        pid = arr[i]
        if not pid:
            continue
        h = k32.OpenProcess(0x1000, False, pid)
        if not h:
            continue
        try:
            buf = ctypes.create_unicode_buffer(260)
            ln = wt.DWORD(260)
            if k32.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, buf, ctypes.byref(ln)) \
               and buf.value.lower().endswith('\\wow.exe'):
                out.append(pid)
        finally:
            k32.CloseHandle(h)
    return max(out) if out else None

def find_windows(pid):
    """→ [(hwnd, title, class, w, h)]"""
    res = []
    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, lp):
        p = wt.DWORD(0)
        u32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u32.IsWindowVisible(h):
            t = ctypes.create_unicode_buffer(128)
            u32.GetWindowTextW(h, t, 128)
            c = ctypes.create_unicode_buffer(128)
            u32.GetClassNameW(h, c, 128)
            r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
            res.append((h, t.value, c.value, r.right - r.left, r.bottom - r.top))
        return True
    u32.EnumWindows(cb, 0)
    return res

def click(hwnd, rx, ry):
    r = wt.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r))
    x = r.left + int((r.right - r.left) * rx)
    y = r.top + int((r.bottom - r.top) * ry)
    u32.SetForegroundWindow(hwnd)
    time.sleep(0.35)
    u32.SetCursorPos(x, y)
    time.sleep(0.15)
    u32.mouse_event(2, 0, 0, 0, ctypes.c_void_p(0))
    time.sleep(0.06)
    u32.mouse_event(4, 0, 0, 0, ctypes.c_void_p(0))
    print(f'[click] ({x},{y}) rx={rx} ry={ry}', flush=True)

t0 = time.time()
pid = wow_pid()
if not pid:
    if '--no-launch' in sys.argv:
        print('[!!] 无客户端且指定 --no-launch，退出'); sys.exit(2)
    p = subprocess.Popen([WOW], cwd=CWD)
    print(f'[+] 已启动 Wow（子 pid 待稳定）', flush=True)
    time.sleep(10)
    pid = wow_pid()
    if not pid:
        print('[!!] 启动失败'); sys.exit(2)
else:
    print(f'[+] 复用已有客户端（不新启动）', flush=True)
print(f'[+] pid={pid}', flush=True)

age_clicked = False
while time.time() - t0 < LIMIT:
    wins = find_windows(pid)
    if not wins:
        # 窗口切换瞬间（弹窗→游戏窗）EnumWindows 可能短暂为空：只有进程真死才退出
        if wow_pid() is None:
            print(f'[t={time.time()-t0:.0f}s] Wow 进程已死', flush=True)
            break
        print(f'[t={time.time()-t0:.0f}s] 窗口瞬时不可见，继续轮询', flush=True)
        time.sleep(1)
        continue
    dlg = [w for w in wins if w[2] == '#32770' and w[1] == 'World of Warcraft']
    game = [w for w in wins if w[1] == '魔兽世界']
    if dlg:
        h, title, cls, w, hh = dlg[0]
        r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
        print(f'[t={time.time()-t0:.0f}s] 微码弹窗 rect=({r.left},{r.top})-({r.right},{r.bottom}) '
              f'{r.right-r.left}x{r.bottom-r.top}', flush=True)
        # 层1：MessageBox 标准确认（WM_COMMAND IDOK=1）；WM_CLOSE 对单按钮框无效（05:17 定案）
        u32.PostMessageW(h, 0x0111, 1, None)
        time.sleep(2)
        if not [w for w in find_windows(pid) if w[2] == '#32770' and w[1] == 'World of Warcraft']:
            print('[+] 层1 WM_COMMAND IDOK 生效', flush=True)
            continue
        # 层2：UIA 按 Name=确定 精确取 rect 真点击（唯一两次实测成功法）
        try:
            ps = ('Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes,System.Windows.Forms | Out-Null;'
                  f'$root=[System.Windows.Automation.AutomationElement]::RootElement;'
                  f'$cond=New-Object System.Windows.Automation.PropertyCondition('
                  f'[System.Windows.Automation.AutomationElement]::ProcessIdProperty,{pid});'
                  f'$win=$root.FindFirst([System.Windows.Automation.TreeScope]::Children,$cond);'
                  f'$bc=[System.Windows.Automation.AndCondition]::new('
                  f'[System.Windows.Automation.PropertyCondition]::new('
                  f'[System.Windows.Automation.AutomationElement]::ControlTypeProperty,'
                  f'[System.Windows.Automation.ControlType]::Button),'
                  f'[System.Windows.Automation.PropertyCondition]::new('
                  f'[System.Windows.Automation.AutomationElement]::NameProperty,\'确定\'));'
                  f'$b=$win.FindFirst([System.Windows.Automation.TreeScope]::Descendants,$bc);'
                  f'$r=$b.Current.BoundingRectangle;'
                  f'[System.Windows.Forms.Cursor]::Position=New-Object System.Drawing.Point('
                  f'[int]($r.X+$r.Width/2),[int]($r.Y+$r.Height/2));'
                  f'$sig=@"[DllImport(\"user32.dll\")] public static extern void mouse_event(uint f,uint x,uint y,uint d,UIntPtr e);"@;'
                  f'$m=Add-Type -MemberDefinition $sig -Name ME -Namespace U -PassThru;'
                  f'$m::mouse_event(2,0,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 60;'
                  f'$m::mouse_event(4,0,0,0,[UIntPtr]::Zero);'
                  f'Write-Output OK')
            out = subprocess.run(['powershell', '-NoProfile', '-Command', ps],
                                 capture_output=True, text=True, timeout=30)
            print(f'[+] 层2 UIA 真点击: {out.stdout.strip()[:60]}', flush=True)
        except Exception as e:
            print(f'[!] 层2 失败: {e}', flush=True)
        time.sleep(2)
        if not [w for w in find_windows(pid) if w[2] == '#32770' and w[1] == 'World of Warcraft']:
            continue
        # 层3：比例点击兜底
        print('[..] 层2 未生效 → 层3 比例点击', flush=True)
        click(h, 0.875, 0.92)
        time.sleep(3)
        continue
    if game and not age_clicked:
        h, title, cls, w, hh = game[0]
        print(f'[t={time.time()-t0:.0f}s] 游戏窗口 {w}x{hh} → 点适龄确定(0.5,0.946)', flush=True)
        click(h, 0.5, 0.946)
        age_clicked = True
        time.sleep(5)
        continue
    if game and age_clicked:
        print(f'[t={time.time()-t0:.0f}s] 适龄已点，游戏窗口在（登录界面阶段）', flush=True)
        break
    time.sleep(2)

# 收尾截图
pid = wow_pid()
if pid:
    wins = find_windows(pid)
    if wins:
        h = wins[0][0]
        r = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(r))
        W, H = r.right - r.left, r.bottom - r.top
        if W > 0:
            import ctypes.wintypes
            gdi = ctypes.WinDLL('gdi32')
            hdc = u32.GetWindowDC(h)
            mem = gdi.CreateCompatibleDC(hdc)
            bmp = gdi.CreateCompatibleBitmap(hdc, W, H)
            gdi.SelectObject(mem, bmp)
            gdi.BitBlt(mem, 0, 0, W, H, hdc, 0, 0, 0x00CC0020)
            # 保存 bmp 用 PIL 不一定在；直接写 DIB
            class BMIH(ctypes.Structure):
                _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG),
                            ('biPlanes', wt.WORD), ('biBitCount', wt.WORD), ('biCompression', wt.DWORD),
                            ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', wt.LONG), ('biYPelsPerMeter', wt.LONG),
                            ('biClrUsed', wt.DWORD), ('biClrImportant', wt.DWORD)]
            row = ((W * 3 + 3) // 4) * 4
            buf = ctypes.create_string_buffer(row * H)
            bmi = BMIH(ctypes.sizeof(BMIH), W, -H, 1, 24, 0, 0, 0, 0, 0, 0)
            gdi.GetDIBits(mem, bmp, 0, H, buf, ctypes.byref(bmi), 0)
            with open(r'D:\tdsh\wow\_boot_once.png', 'wb') as f:
                off = ctypes.sizeof(BMIH) + 14
                f.write(b'BM' + (off + row * H).to_bytes(4, 'little') + b'\0\0\0\0' + off.to_bytes(4, 'little'))
                f.write(bytes(bmi))  # BITMAPINFOHEADER 40B
                f.write(buf.raw)
            print('[+] 截图 _boot_once.png', flush=True)
print(f'[=] 结束 pid={pid}', flush=True)
