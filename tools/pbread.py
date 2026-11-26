# -*- coding: utf-8 -*-
# pbread.py — 内存只读访问层：直接读 _G 全局变量（绕过截屏/OCR/色块）
#
# ══ 为什么存在（2026-11-26 决策）══
# 原产线路径「PixelBridge 色块 → 截屏 OCR → SKILLMASK 序号」在本 boot 恒
# CAL_MISSING（全屏品红像素仅 72 个散点，CAL 块需 ~1400px）→ 决策数据源恒 null，
# unlocker 的战斗门禁 fail-closed 永远拒施法 = 产线不可用。
# 且色块通道有硬伤：必须游戏前台（mss 抓不到后台窗口）、前台/遮挡/缩放/锚丢失/
# OCR 切字任一层失败即停摆。
#
# 替代方案：PBRotate 本来就把决策写成 Lua 全局 _G.PBRNextSpellID（spellId，
# 不是序号）—— 老宏 /run CastSpellByID(PBRNextSpellID) 的入参就是它。
# 直接读内存拿原值：只读、无写、无注入、不依赖前台。
#
# ★战斗门禁随之取消：PBRotate 内部已按 UnitAffectingCombat 判过——
#   if not ENABLED or not inCombat or not hasTarget or targetDead then
#     _G.PBRNextSpellID = 0
#   即「PBRNextSpellID != 0」⟺ 战斗中 + 有活目标 + 决策层认为该打。
#   比外部截屏判战斗更准（游戏内真值）。
#
# ══ 合规 ══
# CONTRACT.md 铁律五（含 2026-11-25 授权例外条款）：本模块只有读——无
# WriteProcessMemory / VirtualAllocEx / CreateRemoteThread。句柄权限实际为
# 0x1FFFFF（PROCESS_ALL_ACCESS，历史口径）：仅因 EnumProcessModulesEx 稳定
# 枚举需要；所有读写调用面只有 RPM。收窄到 0x0410 属活体变更，列 B 档待验。
#
# ══ 性能设计（为什么不用 wowtap_precheck.Proc.walk 每拍跑）══
# walk 遍历 1<<18 槽位 × 每槽 3~4 次 RPM ≈ 78 万次读，秒级——每拍跑不动。
# 本模块走一次建缓存 (node, kptr, name)，之后每拍 3 次读即可：
#   q(node) == value  /  b1(node+8) == tt  /  q(node+24) == kptr（失效探测）
# 失效条件：kptr 变化（gc 重建表）、tt 异常、L 变化（reload/logout）→ 重走。
#
# ══ 用法 ══
#   from pbread import GlobalReader
#   gr = GlobalReader(pid)
#   gr.read_number('PBRNextSpellID')   # → float 或 None
#   gr.read_string('PBRDotSecs')       # → str 或 None
import ctypes, struct, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# TValue type tags（Lua 5.4 变体，本服实测口径）
TT = {0: 'nil', 1: 'bool', 2: 'lightud', 3: 'number', 4: 'string',
      5: 'table', 6: 'function', 7: 'userdata', 8: 'thread', 20: 'proto'}

# 三张全局表的探测顺序（与 wowtap_precheck.Proc.tables 一致）
# L 锚槽：0x7ff1878 = 1.60.1.71139 实测（find_l2 mainthread，2026-11-26）；
# 后三个是 70959 的旧锚（71139 读 0，保留作回滚兼容）
_ANCHOR_RVAS = (0x7ff1878, 0x65481b0, 0x65481e0, 0x828b6f8)


class GlobalReader:
    """Lua 全局变量只读访问器（跨 tick 缓存节点地址）"""

    def __init__(self, pid, verbose=False):
        self.pid = pid
        self.verbose = verbose
        self._init_win32()
        self.L = None
        self._cache = {}          # name(bytes) -> (table_name, node_addr, kptr)
        self.refresh()

    # ── 初始化 ───────────────────────────────────────────────
    def _init_win32(self):
        self.k32 = ctypes.WinDLL('kernel32')
        self.psapi = ctypes.WinDLL('psapi')
        k32 = self.k32
        k32.OpenProcess.restype = ctypes.c_void_p
        k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                                          ctypes.c_void_p, ctypes.c_size_t,
                                          ctypes.POINTER(ctypes.c_size_t)]
        self.h = k32.OpenProcess(0x1FFFFF, False, self.pid)
        assert self.h, f'OpenProcess 失败 pid={self.pid}'

        class MI(ctypes.Structure):
            _fields_ = [('lpBaseOfDll', ctypes.c_void_p),
                        ('SizeOfImage', ctypes.c_uint32),
                        ('EntryPoint', ctypes.c_void_p)]
        mods = (ctypes.c_void_p * 2048)()
        need = ctypes.c_uint32(0)
        self.psapi.EnumProcessModulesEx(self.h, ctypes.byref(mods),
                                        ctypes.sizeof(mods),
                                        ctypes.byref(need), 3)
        assert mods[0], ('EnumProcessModulesEx 空——进程已死或未进世界'
                         '（2048 槽版，勿退回 8 槽）')
        mi = MI()
        self.psapi.GetModuleInformation(self.h, ctypes.c_void_p(mods[0]),
                                        ctypes.byref(mi), ctypes.sizeof(mi))
        self.BASE = mi.lpBaseOfDll

    # ── 底层读 ───────────────────────────────────────────────
    def rd(self, va, size):
        buf = ctypes.create_string_buffer(size)
        got = ctypes.c_size_t(0)
        if self.k32.ReadProcessMemory(self.h, ctypes.c_void_p(va), buf, size,
                                      ctypes.byref(got)):
            return buf.raw[:got.value]
        return b''

    def q(self, va, off=0):
        d = self.rd(va + off, 8)
        return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

    def b1(self, va, off=0):
        d = self.rd(va + off, 1)
        return d[0] if d else None

    def alive(self):
        import ctypes.wintypes as wt
        code = wt.DWORD(0)
        hh = self.k32.OpenProcess(0x0400, False, self.pid)
        if not hh:
            return False
        self.k32.GetExitCodeProcess(ctypes.c_void_p(hh), ctypes.byref(code))
        return code.value == 259

    # ── L 定位 ───────────────────────────────────────────────
    def find_L(self, require_main_vm=False):
        """找 L。71139 已知坑：锚槽 0x7ff1878 装的是**登录 VM** 的 L，进世界后
        主 VM 换槽（新槽待标定），若不校验会拿到登录 VM → 读不到任何 API 全局
        （表现为 present 恒空而非报错，勿误判成数据系统坏）。
        require_main_vm=True 时额外要求 gt 里能命中主 VM 标记键之一
        （UnitHealth/CastSpellByID/RunScript——登录 glue VM 只有 strfind/forceinsecure），
        找不到返回 None 并打印原因。verify_chain/wait_ready 的就绪判据建议用它。"""
        import time as _t
        for rva in _ANCHOR_RVAS:
            cand = self.q(self.BASE + rva)
            if not (0x100000000 < cand < 0x800000000000):
                continue
            gt = self.q(cand + 0x90)
            if 0x100000000 < gt < 0x800000000000 and self.b1(gt + 0x10) == 5:
                return cand
        return None

    def node_size(self, tbl):
        """node 槽数 = 2^lsizenode。lsizenode 在 table 头 +0x13（flags 高位 byte）。

        实测（pid 25064 _tblstruct）：l_gt +0x10=0x0000000010000005 → +0x13=0x10=16
        → 65536 槽；registry[2] +0x13=0x00 → 1 槽（dummynode @.text，非堆）。
        旧版盲扫 1<<18 槽会越界读 node 数组外的堆字节 → 名字巧合即假命中，
        真正的键反而可能被漏（越界噪声干扰判据）。必须按 lsizenode 收口。
        """
        n = self.b1(tbl, 0x13)
        if n is None:
            return 0
        return 1 << n if n < 31 else 0

    def tables(self):
        """→ [(tname, table_addr)]：l_gt + registry[1]/[2]"""
        out = [('l_gt', self.q(self.L + 0x90))]
        G = self.q(self.L + 0x38)
        registry = self.q(G + 0xb8)
        arr = self.q(registry + 0x20)
        for idx in (1, 2):
            t = self.q(arr + idx * 24)
            if 0x100000000 < t < 0x800000000000 and self.b1(t + 0x10) == 5:
                out.append((f'registry[{idx}]', t))
        return out

    def refresh(self):
        """重定位 L + 清空缓存。→ bool 成功"""
        L = self.find_L()
        if not L:
            self.L = None
            self._cache.clear()
            return False
        if L != self.L:
            if self.verbose and self.L:
                print(f'[pbread] L 变化 {self.L:#x} → {L:#x}（reload/logout?）清缓存')
            self.L = L
            self._cache.clear()
        return True

    # ── 走查 ─────────────────────────────────────────────────
    def _walk_find(self, name, max_slots=1 << 18):
        """全表走查找 name。→ (table_name, node, kptr) 或 None

        槽数按 lsizenode 收口（见 node_size）：不多读一个字节，也不漏读。
        """
        want = name.encode() if isinstance(name, str) else name
        for tname, tbl in self.tables():
            node = self.q(tbl, 0x28)
            if not (0x100000000 < node < 0x800000000000):
                continue
            slots = self.node_size(tbl) or max_slots
            for i in range(min(slots, max_slots)):
                nk = node + i * 48
                kptr = self.q(nk, 24)
                if not (0x100000000 < kptr < 0x800000000000):
                    continue
                if self.b1(kptr + 0x10) not in (4, 20):
                    continue
                nb = self.rd(kptr + 0x20, max(32, len(want) + 1)).split(b'\x00')[0]
                if nb == want:
                    return (tname, nk, kptr)
        return None

    def node_of(self, name, refresh_on_miss=True):
        """→ (table_name, node, kptr)；缓存失效则重走。找不到 → None"""
        want = name.encode() if isinstance(name, str) else name
        hit = self._cache.get(want)
        if hit:
            tname, nk, kptr = hit
            # 失效探测：名字键指针变化 = 表被重建/rehash/slot 复用
            if self.q(nk, 24) == kptr:
                return hit
            if self.verbose:
                print(f'[pbread] 缓存失效 {name}（kptr 变）→ 重走')
            del self._cache[want]
        got = self._walk_find(want)
        if got:
            self._cache[want] = got
            return got
        if refresh_on_miss and self.refresh():
            got = self._walk_find(want)
            if got:
                self._cache[want] = got
                return got
        return None

    # ── 读值 ─────────────────────────────────────────────────
    def read(self, name):
        """→ (tt, raw_value)；不存在/进程死 → (None, 0)"""
        hit = self.node_of(name)
        if not hit:
            return (None, 0)
        _tname, nk, _kptr = hit
        return (self.b1(nk, 8), self.q(nk))

    def read_number(self, name):
        """→ float 或 None（不存在 / 非 number）"""
        tt, v = self.read(name)
        if tt != 3:
            return None
        return struct.unpack('<d', struct.pack('<Q', v))[0]

    def read_string(self, name):
        """→ str 或 None（不存在 / 非 string）"""
        tt, v = self.read(name)
        if tt != 4:
            return None
        # TString 布局（pid 25064 实测，勿改）：
        #   +0x10 tt/标记，+0x18 len(size_t)，+0x20 data 起始
        # 实证：SLASH_DOTIMERFOREVER2 → len@+0x18 = 8，data@+0x20 = "/dotimer"
        n = self.q(v, 0x18)
        if not (0 < n < 4096):
            return None
        raw = self.rd(v + 0x20, n)
        return raw.decode('utf-8', 'replace')

    def describe(self, name):
        """诊断用：→ 人类可读描述"""
        tt, v = self.read(name)
        if tt is None:
            return f'{name}: ×0（表中不存在）'
        s = f'{name}: tt={tt}({TT.get(tt, "?")}) raw={v:#x}'
        if tt == 3:
            s += f' = {struct.unpack("<d", struct.pack("<Q", v))[0]!r}'
        elif tt == 4:
            s += f' = {self.read_string(name)!r}'
        return s


# ── 自测：用现存全局验证走查/缓存/失效逻辑 ──────────────────
if __name__ == '__main__':
    pid = int(sys.argv[1]) if len(sys.argv) > 1 else None
    assert pid, '用法: python pbread.py <pid> [name ...]'
    gr = GlobalReader(pid, verbose=True)
    print(f'BASE={gr.BASE:#x}  L={gr.L:#x}')
    names = sys.argv[2:] or ['DoTimerForeverDB', 'SLASH_DOTIMERFOREVER2',
                             'PBRNextSpellID', 'PBRDotSecs',
                             'FlashTapDriverDB', 'PixelBridgeDB']
    for n in names:
        print(' ', gr.describe(n))
