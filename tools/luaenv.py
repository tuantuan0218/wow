# -*- coding: utf-8 -*-
# luaenv.py — 进程内存只读访问层（基类）：句柄 / 模块基址 / rd-q-b1 原语
#
# 为什么存在（2026-11-29 复盘 R5「重复实现导致修复无法传播」）：
#   全库曾有 164 份 `rd()`、40 份 `module_base`、多种 OpenProcess 权限口径。
#   pbread.GlobalReader 与 wowtap_precheck.Proc 里的 `rd/q/b1` 逐字同构，
#   GetModuleInformation 的 2048 槽版也是各写一份。修一处不修全部 → 同一个坑各踩一次。
#   本文件把「开句柄 + 取模块基址 + 读字节/8字节/1字节」抽成唯一实现；
#   GlobalReader / Proc 继承它，上层 Lua 语义逻辑（表走查/节点缓存）各自保留不动。
#
# ★这是「只读原语层」，不是「Lua 语义层」：
#   它不假设 L 在哪、怎么走表——那些因客户端版本而变的东西留在上层。
#   本层只保证「同样的 pid 读同样的字节，口径一致」。
#
# ══ 合规 ══
#   只有 ReadProcessMemory，无 WriteProcessMemory/VirtualAllocEx/CreateRemoteThread。
#   CONTRACT.md 铁律五 + 2026-11-25 授权例外条款。
#
# ══ 历史血泪（写进本层，避免上层各踩一次）══
#   · EnumProcessModulesEx 必须 2048 槽：8 槽版会漏枚举 → 拿错模块/空。
#   · OpenProcess 权限 0x1FFFFF（PROCESS_ALL_ACCESS）是历史口径：EnumProcessModulesEx
#     稳定枚举需要；所有读写面仍只有 RPM。收窄到 0x0410 属活体变更，未验证前勿改。
#   · rd() 允许部分读：跨度边界返回 got < size 时返回实际读到的前缀，不整段丢弃
#     （2026-11-23 坑：跨区读返回 False 但实读 745KB 被整段丢 → 热点扫描全空）。
#
# ══ 用法 ══
#   from luaenv import MemReader
#   m = MemReader(pid)                 # 开句柄 + 取 BASE
#   m.rd(va, n)  m.q(va, off)  m.b1(va, off)
#   m.alive()                          # 进程是否还活着
import ctypes
import ctypes.wintypes as wt
import struct

PROCESS_ALL_ACCESS = 0x1FFFFF
PROCESS_QUERY_LIMITED = 0x1000


class _MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p),
                ('SizeOfImage', ctypes.c_uint32),
                ('EntryPoint', ctypes.c_void_p)]


class MemReader:
    """进程只读内存访问器基类。子类在此之上加 Lua 表走查逻辑。"""

    def __init__(self, pid, access=PROCESS_ALL_ACCESS):
        self.pid = pid
        self.k32 = ctypes.WinDLL('kernel32')
        self.psapi = ctypes.WinDLL('psapi')
        k32 = self.k32
        k32.OpenProcess.restype = ctypes.c_void_p
        k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                                          ctypes.c_void_p, ctypes.c_size_t,
                                          ctypes.POINTER(ctypes.c_size_t)]
        self.h = k32.OpenProcess(access, False, pid)
        assert self.h, f'OpenProcess 失败 pid={pid}'
        self.BASE = 0
        self.SizeOfImage = 0
        self._load_module()

    def _load_module(self):
        """取主模块基址。2048 槽版——8 槽会漏枚举（实测坑，勿退）。"""
        mods = (ctypes.c_void_p * 2048)()
        need = ctypes.c_uint32(0)
        self.psapi.EnumProcessModulesEx(self.h, ctypes.byref(mods),
                                        ctypes.sizeof(mods), ctypes.byref(need), 3)
        assert mods[0], ('EnumProcessModulesEx 空——进程已死或未进世界'
                         '（2048 槽版，勿退回 8 槽）')
        mi = _MI()
        self.psapi.GetModuleInformation(self.h, ctypes.c_void_p(mods[0]),
                                        ctypes.byref(mi), ctypes.sizeof(mi))
        self.BASE = mi.lpBaseOfDll
        self.SizeOfImage = mi.SizeOfImage

    # ── 底层读原语（全库唯一实现）──────────────────────────────
    def rd(self, va, size):
        """读 size 字节。允许部分读：返回实际读到的前缀（可能短于 size）。
        失败返回 b''。调用方用 len() 判完整与否——不要假定量足够。"""
        buf = ctypes.create_string_buffer(size)
        got = ctypes.c_size_t(0)
        if self.k32.ReadProcessMemory(self.h, ctypes.c_void_p(va), buf, size,
                                      ctypes.byref(got)):
            return buf.raw[:got.value]
        return b''

    def q(self, va, off=0):
        """读 8 字节小端无符号；短读返回 0。"""
        d = self.rd(va + off, 8)
        return struct.unpack('<Q', d)[0] if len(d) == 8 else 0

    def b1(self, va, off=0):
        """读 1 字节；失败返回 None（注意返回 None 而非 0，调用方据此区分）。"""
        d = self.rd(va + off, 1)
        return d[0] if d else None

    def u32(self, va, off=0):
        """读 4 字节小端无符号；短读返回 None。"""
        d = self.rd(va + off, 4)
        return struct.unpack('<I', d)[0] if len(d) == 4 else None

    def ptr_valid(self, v):
        """通用指针值域判断（用户态 64 位地址的粗过滤）。
        注意：这只是粗筛，命中后仍需 b1(tt) 等结构校验，别单独依赖它。"""
        return 0x100000000 < v < 0x800000000000

    # ── 进程存活 ─────────────────────────────────────────────
    def alive(self):
        code = wt.DWORD(0)
        hh = self.k32.OpenProcess(PROCESS_QUERY_LIMITED, False, self.pid)
        if not hh:
            return False
        try:
            self.k32.GetExitCodeProcess(ctypes.c_void_p(hh), ctypes.byref(code))
            return code.value == 259          # STILL_ACTIVE
        finally:
            self.k32.CloseHandle(ctypes.c_void_p(hh))
