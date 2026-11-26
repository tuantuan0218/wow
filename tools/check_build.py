# -*- coding: utf-8 -*-
# check_build.py — build 门禁：Wow.exe FileVersion 必须在 build_anchors.json 里且锚点已派生齐
# 用法:
#   python check_build.py                # 检查磁盘 exe
#   python check_build.py --pid 22496    # 顺带校验活体 BASE + usage 串
#   被 unlocker.py 以 check_build.main(pid=...) 方式硬门禁调用
# 退出码 0 = 可继续；非 0 = 禁止 arm/call/run
import ctypes, ctypes.wintypes as wt, struct, sys, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
EXE = r'D:\World of Warcraft\_forever_\Wow.exe'
ANCHORS_F = os.path.join(HERE, 'build_anchors.json')


def exe_version():
    """直接解析 exe PE 头里的 VS_VERSIONINFO 不可靠（需解析资源树），
    改用 PowerShell 但对空/BOM 输出做显式失败，避免空版本被误报成「build 未知」"""
    import subprocess
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        '(Get-Item "%s").VersionInfo.FileVersion' % EXE],
                       capture_output=True, text=True, encoding='utf-8')
    ver = (r.stdout or '').strip().lstrip('\ufeff').strip()
    if not ver:
        print(f'[!!] 无法读取 {EXE} 的 FileVersion（PowerShell 输出为空）——'
              f'先人工确认 exe 再跑门禁，勿猜 build')
        return None  # 由 main() 统一走退出码路径，不用异常/exit
    return ver


def main(pid=None):
    """返回 0=可写入；2/3/4/5/6/7=禁止（原因见打印）。读路径不应调用本门禁。
    pid：可选活体校验目标（不传则只查磁盘 exe；绝不读 sys.argv——被
    unlocker import 时 argv 是 unlocker 的，会误解析）。"""
    try:
        anchors = json.load(open(ANCHORS_F, encoding='utf-8'))
    except Exception as ee:
        print(f'[!!] 锚点档案读取失败: {ee} → 禁止写入')
        return 7
    try:
        ver = exe_version()
    except SystemExit:
        raise
    except Exception as ee:
        print(f'[!!] 版本读取异常: {ee} → 禁止写入')
        return 6
    if ver is None:
        return 6
    print(f'Wow.exe FileVersion = {ver}')
    entry = anchors.get(ver)
    if entry is None:
        print(f'[!!] build {ver} 不在锚点档案里 → 禁止 arm/call/run')
        print('     处置：重跑 derive_anchors / _gen_pdata / find_l2 派生后更新 build_anchors.json')
        return 2
    if entry.get('status', '').startswith('作废'):
        print(f'[!!] build {ver} 锚点已标作废 → 禁止 arm/call/run')
        return 3

    # 关键锚点完整性 = 产线写入路径（flash_tap v4 偷梁换柱 + unlocker cast/run）
    # 真依赖集。validator_rva / lua_d_call_rva / setjmp_rva 是 v3 legacy（v4 不依赖：
    # 无嵌套 luaD_call、无手工 setjmp、校验器规则仅逆向参考），缺了只警告不拦。
    # fail-closed 原则不变：产线真依赖缺一即拒写。
    need = ['castspellbyid_real', 'castspellbyid_wrapper', 'runscript_cf',
            'strlen_cf', 'gadget_scan_rva', 'slot1_rva']
    legacy = ['validator_rva', 'lua_d_call_rva', 'setjmp_rva']
    missing = [k for k in need if not entry.get(k)]
    if missing:
        print(f'[!] build {ver} 锚点未派生齐，缺: {missing}')
        print('    允许只读操作（pbread/aura_reader/precheck），禁止 arm/call/run')
        return 4
    legacy_missing = [k for k in legacy if not entry.get(k)]
    if legacy_missing:
        print(f'[~] v3 legacy 锚点未定位（v4 路径不依赖，不拦）: {legacy_missing}')

    print(f'[OK] build {ver} 锚点齐备，可继续产线流程')

    if pid is not None:
        k32 = ctypes.WinDLL('kernel32')
        psapi = ctypes.WinDLL('psapi')
        k32.OpenProcess.restype = ctypes.c_void_p
        h = k32.OpenProcess(0x0410, False, pid)
        assert h, f'OpenProcess fail pid={pid}'
        class MI(ctypes.Structure):
            _fields_ = [("lpBaseOfDll", ctypes.c_void_p), ("SizeOfImage", ctypes.c_uint32),
                        ("EntryPoint", ctypes.c_void_p)]
        mods = (ctypes.c_void_p * 2048)(); need_ = wt.DWORD(0)
        psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods),
                                   ctypes.byref(need_), 3)
        mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]),
                                              ctypes.byref(mi), ctypes.sizeof(mi))
        BASE = mi.lpBaseOfDll
        def rd(va, n):
            buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t(0)
            if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, n, ctypes.byref(got)):
                return buf.raw[:got.value]
            return b''
        usage_rva = int(entry['usage_rva'], 16)
        expect = b'Usage: CastSpellByID(spellID[, target])'
        s = rd(BASE + usage_rva, len(expect))
        ok = s == expect
        print(f'[{"OK" if ok else "!!"}] 活体 usage 串 @BASE+{usage_rva:#x}: '
              f'{"验证通过" if ok else "不匹配（活体与档案不一致）"}')
        return 0 if ok else 5
    return 0


if __name__ == '__main__':
    sys.exit(main())
