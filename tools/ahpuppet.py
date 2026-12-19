# -*- coding: utf-8 -*-
# ahpuppet.py — 纯后台控制通道驱动：WriteProcessMemory 写 Lua 全局 _G.AHP_CMD
#
# ══ 原理 ══
#   游戏内插件 AHPuppet（game_addons/AHPuppet/）加载后在 _G 里注册 number 全局：
#     AHP_CMD（命令）/ AHP_ACK（回执码）/ AHP_ERR / AHP_MSG / AHP_SEQ / AHP_VER
#   Python 用 pbread.GlobalReader 定位这些全局在 l_gt 的 node（表槽），
#   用 kernel32!WriteProcessMemory 把 AHP_CMD 的 8 字节 double TValue 原地改写。
#   Lua 侧 GC/类型不变（number 非可回收对象，tt 保持 3）。
#   插件 OnUpdate 每 0.2s 轮询 AHP_CMD 执行动作并写 AHP_ACK 回执。
#
# ══ 铁律 ══
#   · 写前必须先读 node 的 tt，确认 tt==3(number) 且名字键指针一致；不存在/类型
#     不对直接报错，绝不瞎写（写错 TValue 会破坏 Lua 表 → 客户端崩溃）。
#   · 每次写入后立即读回逐字节校验；不等值报错。
#   · 只写插件注册的 AHP_* 全局，默认拒绝写其他名字（allow_any=False）。
#   · 不改现役插件行为；不碰前台/不发键。
#
# ══ 用法 ══
#   from ahpuppet import AHPuppet
#   p = AHPuppet(pid)
#   p.status()                 # 打印/返回 AHP_* 全量状态
#   p.send_cmd(3)              # 写 AHP_CMD=3，等插件执行完（AHP_SEQ 增长）
#   p.read_number('AHP_ACK')
#   CLI: python ahpuppet.py <pid> status
#        python ahpuppet.py <pid> cmd <1|2|3|9> [--wait 2.0]
import ctypes, struct, sys, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from pbread import GlobalReader, TT

# 允许写入的全局白名单（插件注册；其他名字默认拒写）
WRITABLE = ('AHP_CMD',)
KNOWN = ('AHP_CMD', 'AHP_ACK', 'AHP_ERR', 'AHP_MSG', 'AHP_SEQ', 'AHP_VER')

# 命令码与预期回执码（与 AHPuppet.lua 头注释一致）
CMD_TARGET = 1
CMD_INTERACT = 2
CMD_TARGET_INTERACT = 3
CMD_ZONE_PROBE = 4
CMD_TELE = 5
CMD_NPC_ENUM = 6
CMD_NPC_ENUM2 = 6.1
CMD_WALK_FWD = 7
CMD_TURN_L = 7.5
CMD_MACRO_TARGET = 8
CMD_CLEAR = 9
EXPECT_ACK = {
    CMD_TARGET: (10, 11),
    CMD_INTERACT: (20, 21),
    CMD_TARGET_INTERACT: (30, 31, 32),
    CMD_ZONE_PROBE: (40,),
    CMD_TELE: (50, 51),
    CMD_NPC_ENUM: (60,),
    CMD_NPC_ENUM2: (60, 61),
    CMD_MACRO_TARGET: (80, 81),
    CMD_WALK_FWD: (70,),
    CMD_TURN_L: (71,),
    CMD_CLEAR: (90,),
}


class AHPuppet(GlobalReader):
    """在 pbread.GlobalReader（只读）之上增加 WriteProcessMemory 原语。"""

    def __init__(self, pid, verbose=False, allow_any=False):
        super().__init__(pid, verbose=verbose)
        self.allow_any = allow_any
        k32 = self.k32
        k32.WriteProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                                           ctypes.c_void_p, ctypes.c_size_t,
                                           ctypes.POINTER(ctypes.c_size_t)]
        k32.WriteProcessMemory.restype = ctypes.c_int

    # ── 写原语 ───────────────────────────────────────────────
    def write_bytes(self, va, data):
        """→ (ok, written, err)。只做原始写入，不做语义校验。"""
        buf = ctypes.create_string_buffer(data, len(data))
        got = ctypes.c_size_t(0)
        ok = self.k32.WriteProcessMemory(self.h, ctypes.c_void_p(va), buf,
                                         len(data), ctypes.byref(got))
        return bool(ok), got.value, (0 if ok else ctypes.GetLastError())

    def write_number(self, name, value):
        """写 Lua 全局 number（tt 必须为 3）。→ node 地址。
        步骤：找 node → 读 tt 校验 → 记录原值 → 写 8B double → 读回逐字节校验。
        任何一步不符抛 RuntimeError（不写/回滚）。"""
        if not self.allow_any and name not in WRITABLE:
            raise RuntimeError(f'拒绝写入非白名单全局 {name!r}（白名单={WRITABLE}）')
        if not isinstance(value, (int, float)) or value != value or value in (float('inf'), float('-inf')):
            raise RuntimeError(f'非法 number 值 {value!r}')
        hit = self.node_of(name)
        if not hit:
            raise RuntimeError(f'全局 {name} 不存在于 l_gt（插件未加载？需重启游戏或 /reload）')
        tname, nk, kptr = hit
        tt = self.b1(nk, 8)
        if tt != 3:
            raise RuntimeError(f'全局 {name} 类型不是 number：tt={tt}({TT.get(tt, "?")}) @ {nk:#x}，拒绝写入')
        if self.q(nk, 24) != kptr:
            raise RuntimeError(f'全局 {name} 名字键指针在校验期间变化，放弃写入')
        old_raw = self.q(nk)
        new_raw = struct.unpack('<Q', struct.pack('<d', float(value)))[0]
        ok, written, err = self.write_bytes(nk, struct.pack('<Q', new_raw))
        if not ok or written != 8:
            raise RuntimeError(f'WriteProcessMemory 失败 {name} @ {nk:#x}: ok={ok} written={written} err={err}')
        back = self.q(nk)
        if back != new_raw:
            # 尽力回滚
            self.write_bytes(nk, struct.pack('<Q', old_raw))
            raise RuntimeError(f'写入校验失败 {name}: 期望 {new_raw:#x} 读回 {back:#x}（已尝试回滚）')
        if self.b1(nk, 8) != 3:
            self.write_bytes(nk, struct.pack('<Q', old_raw))
            raise RuntimeError(f'写入后 tt 异常 {name}: tt={self.b1(nk, 8)}（已尝试回滚）')
        if self.verbose:
            old_v = struct.unpack('<d', struct.pack('<Q', old_raw))[0]
            print(f'[ahpuppet] {name} @ {nk:#x} ({tname}): {old_v!r} → {value!r} OK')
        return nk

    # ── 语义层 ───────────────────────────────────────────────
    def node_addr(self, name):
        """只查地址不写：找不到 → RuntimeError。"""
        hit = self.node_of(name)
        if not hit:
            raise RuntimeError(f'全局 {name} 不存在（插件未加载？）')
        return hit[1]

    def read_number_strict(self, name):
        v = self.read_number(name)
        if v is None:
            raise RuntimeError(f'全局 {name} 不存在或非 number')
        return v

    def status(self):
        """→ dict：AHP_* 全量状态；缺的键值为 None。"""
        out = {}
        for n in KNOWN:
            tt, _raw = self.read(n)
            if tt is None:
                out[n] = None
            elif tt == 3:
                out[n] = self.read_number(n)
            elif tt == 4:
                out[n] = super().read_string(n)
            else:
                out[n] = f'<tt={tt}>'
        return out

    def send_cmd(self, cmd, wait=2.0, poll=0.05):
        """写 AHP_CMD=cmd 并等插件执行（AHP_SEQ 增长）→ dict(seq_before, seq_after,
        ack, msg, err, executed)。超时不抛错，executed=False 由调用方判。"""
        if cmd not in EXPECT_ACK:
            raise RuntimeError(f'未知命令码 {cmd}（合法：{sorted(EXPECT_ACK)}）')
        seq_before = self.read_number('AHP_SEQ')
        if seq_before is None:
            raise RuntimeError('AHP_SEQ 不存在或非 number（插件未加载？）')
        self.write_number('AHP_CMD', cmd)
        deadline = time.time() + wait
        executed = False
        st = {}
        # 插件同一 OnUpdate 里先 AHP_SEQ+=1 再写 ACK；RPM 异步可能读到「SEQ 已增
        # 但 ACK 还是上一条」的中间态 → 两个条件同时满足才算完成。
        while time.time() < deadline:
            seq_now = self.read_number('AHP_SEQ')
            ack_now = self.read_number('AHP_ACK')
            if seq_now is not None and seq_now > seq_before:
                executed = True
                if ack_now in EXPECT_ACK[cmd]:
                    break
            time.sleep(poll)
        st = self.status()
        return {
            'cmd': cmd,
            'seq_before': seq_before,
            'seq_after': st.get('AHP_SEQ'),
            'ack': st.get('AHP_ACK'),
            'msg': st.get('AHP_MSG'),
            'err': st.get('AHP_ERR'),
            'executed': executed,
            'ack_ok': st.get('AHP_ACK') in EXPECT_ACK[cmd],
        }


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if len(sys.argv) < 3:
        print(__doc__ or '用法: python ahpuppet.py <pid> status | cmd <1|2|3|9> [--wait 2.0]')
        return 2
    pid = int(sys.argv[1])
    sub = sys.argv[2]
    p = AHPuppet(pid, verbose=True)
    if sub == 'status':
        print(f'L={p.L:#x}' if p.L else 'L=None（锚点失效）')
        for k, v in p.status().items():
            print(f'  {k} = {v!r}')
        return 0
    if sub == 'cmd':
        cmd = int(sys.argv[3])
        wait = 2.0
        if '--wait' in sys.argv:
            wait = float(sys.argv[sys.argv.index('--wait') + 1])
        r = p.send_cmd(cmd, wait=wait)
        print(r)
        return 0 if (r['executed'] and r['ack_ok']) else 1
    print(f'未知子命令 {sub}')
    return 2


if __name__ == '__main__':
    sys.exit(main())
