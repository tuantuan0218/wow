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
# ══ 分层 ══
# 底层原语（开句柄/模块基址/rd-q-b1/alive）在 luaenv.MemReader，本类继承它，
# 只实现「按名读 Lua 全局」的表走查与节点缓存。上层语义变（L 位置/表布局），
# 底层读口径不变——这正是 luaenv 存在的意义（2026-11-29 复盘 R5）。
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
from luaenv import MemReader          # 句柄/模块基址/rd-q-b1 原语统一在此（见 luaenv.py 头注释）

# TValue type tags（Lua 5.4 变体，本服实测口径）
TT = {0: 'nil', 1: 'bool', 2: 'lightud', 3: 'number', 4: 'string',
      5: 'table', 6: 'function', 7: 'userdata', 8: 'thread', 20: 'proto'}

# ★2026-11-30 定案：Node 步长 = 56 字节（pid 39988 实证，勿改回 48）。
# 旧口径 48 来自 pid 25064 时代的 _tblstruct 考古，在现进程会**系统性漏读**：
# 48 与 56 只在 i%7==0 时对齐 → 小表（如 BuffProbeDB 8 槽）常整体漏读。
# 实证（pid 39988）：stride 48 漏 PBRNextSpellID/SLASH_BUFFPROBE1/FlashTapDriverDB；
# stride 56 在 BuffProbeDB（8 键全中、值自洽）与 DoTimerForeverDB（40+ 配置键全中）
# 两张独立表上完全自洽。
NODE_STRIDE = 56

# 三张全局表的探测顺序（与 wowtap_precheck.Proc.tables 一致）
# L 锚槽：0x81c87b8 = 1.60.1.71542 主 VM 实测（★2026-12-20 pid 14884 在世界；
#   71427 槽 0x817f7b8 按 .data 整体 +0x49000 平移推出，主 VM 标记键
#   UnitHealth/CastSpellByID/RunScript + FAVER='fa-bridge-7'/AHInteractDB 活值验证）；
#   0x817f7b8 = 1.60.1.71427 主 VM 实测（★2026-12-16 06:1x pid 18324 在世界；
#   find_l2 全内存扫描 2 mainthread 交叉 + 13353 .data 槽 → 主 VM 标记键唯一通过；
#   pbread 实测 PBVER/FAVER/PBRNextSpellID/PBRDotSecs/PBRVER 全部可读）；
#   0x7eef978 = 1.60.1.71346 主 VM 实测（★2026-12-10 00:2x pid 24244 在世界；
#   _find_l2_fast 全扫 + 主 VM 对拍（BPState/PBRNextSpellID/PBVER 活值）+
#   .data 单槽回查，三重验证）；0x5f53758 = 同次扫描另一个 mainthread 交叉命中，
#   活体验证为 glue/登录 VM（结构过、产线全局缺读——不烤入，防顺序误命中）；
#   0x80417f8 / 0x60a55f8 = 1.60.1.71309 实测（旧版兼容保留，q=0 自动跳过）；
#   0x7ff1878 = 1.60.1.71139 实测；后三个是 70959 旧锚（保留作回滚兼容）
_ANCHOR_RVAS = (0x81c87b8, 0x817f7b8, 0x7eef978, 0x80417f8, 0x60a55f8, 0x7ff1878, 0x65481b0, 0x65481e0, 0x828b6f8)

# 额外候选 L 槽（仅供外部/新 build 手动探测；find_L 默认不遍历，防误命中）
EXTRA_L_ANCHORS = ()


class GlobalReader(MemReader):
    """Lua 全局变量只读访问器（跨 tick 缓存节点地址）。
    句柄/模块基址/rd-q-b1/alive 继承自 luaenv.MemReader；本类只管 Lua 表语义。"""

    def __init__(self, pid, verbose=False):
        super().__init__(pid)         # 开句柄 + 取 BASE（luaenv）
        self.verbose = verbose
        self.L = None
        self._cache = {}          # name(bytes) -> (table_name, node_addr, kptr)
        self.refresh()

    # ── L 定位 ───────────────────────────────────────────────
    def find_L(self, require_main_vm=True):
        """找 L。71139 已知坑：锚槽 0x7ff1878 装的是**登录 VM** 的 L，进世界后
        主 VM 换槽（新槽待标定），若不校验会拿到登录 VM → 读不到任何 API 全局
        （表现为 present 恒空而非报错，勿误判成数据系统坏）。
        require_main_vm=True 时额外要求 gt 里能命中主 VM 标记键之一
        （UnitHealth/CastSpellByID/RunScript——登录 glue VM 只有 strfind/forceinsecure），
        找不到返回 None 并打印原因。就绪判据建议用它（原 verify_chain 已归档 archive/tools_probes/retired_20261209/）。"""
        import time as _t
        for rva in _ANCHOR_RVAS:
            cand = self.q(self.BASE + rva)
            if not (0x100000000 < cand < 0x800000000000):
                continue
            gt = self.q(cand + 0x90)
            if not (0x100000000 < gt < 0x800000000000) or self.b1(gt + 0x10) != 5:
                continue
            # 71346 实证（2026-12-10 00:3x，pid 24244）：仅结构校验挡不住 glue VM
            #（0x5f53758 结构全过但 UnitHealth/CastSpellByID/RunScript 全缺读）。
            # require_main_vm=True（默认）时临时把 L 指向候选，走查主 VM 标记键；
            # 命中即接受。UnitHealth 首个命中会早停，不必三键全扫。
            if require_main_vm:
                saved_L, saved_cache = self.L, self._cache
                self.L, self._cache = cand, {}
                marked = any(self._walk_find(k.encode()) is not None
                             for k in ('UnitHealth', 'CastSpellByID', 'RunScript'))
                if not marked:
                    self.L, self._cache = saved_L, saved_cache
                    if self.verbose:
                        print(f'[pbread] {rva:#x} 结构过但无主 VM 标记键 → 判 glue，跳过')
                    continue
                # ★2026-12-10 SLOW 实证：命中分支也必须恢复 saved_cache。
                #   旧实现把 self._cache={} 留在原地；refresh() 若发现 L 没变
                #   就不再清缓存（但缓存已被 find_L 清空）→ 任意全局名 miss
                #   都会把整本节点缓存抹掉，后续每个键全表走查（秒级/拍）。
                #   L 是否变化由 refresh() 决定清缓存；这里只恢复候选前的状态。
                self.L, self._cache = saved_L, saved_cache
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
        步长 NODE_STRIDE=56（见顶部定案注释，勿改回 48）。
        """
        want = name.encode() if isinstance(name, str) else name
        for tname, tbl in self.tables():
            node = self.q(tbl, 0x28)
            if not (0x100000000 < node < 0x800000000000):
                continue
            slots = self.node_size(tbl) or max_slots
            for i in range(min(slots, max_slots)):
                nk = node + i * NODE_STRIDE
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

    def read_table_fields(self, name, max_slots=1 << 18):
        """读全局表的所有 string-key 字段 → {key: value}。

        value 类型：number→float / bool→bool / string→str / 其他→None。
        表不存在/非表 → None。
        2026-11-30：供 BuffProbeDB 直读（buff 真值通道）等使用；
        布局与 _walk_find 同口径（value@+0 / tt@+8 / key@+24，步长 NODE_STRIDE）。
        """
        tt, tbl = self.read(name)
        if tt != 5 or not (0x100000000 < tbl < 0x800000000000):
            return None
        node = self.q(tbl, 0x28)
        if not (0x100000000 < node < 0x800000000000):
            return None
        slots = self.node_size(tbl) or max_slots
        out = {}
        for i in range(min(slots, max_slots)):
            nk = node + i * NODE_STRIDE
            kptr = self.q(nk, 24)
            if not (0x100000000 < kptr < 0x800000000000):
                continue
            if self.b1(kptr + 0x10) not in (4, 20):
                continue
            nb = self.rd(kptr + 0x20, max(32, 64)).split(b'\x00')[0]
            if not nb:
                continue
            k = nb.decode('utf-8', 'replace')
            vtt = self.b1(nk, 8)
            v = self.q(nk)
            if vtt == 3:
                out[k] = struct.unpack('<d', struct.pack('<Q', v))[0]
            elif vtt == 1:
                out[k] = bool(v)
            elif vtt == 4:
                ln = self.q(v, 0x18)
                out[k] = self.rd(v + 0x20, min(int(ln), 4096)).decode('utf-8', 'replace') if 0 < ln < 4096 else ''
            else:
                out[k] = None
        return out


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
