# -*- coding: utf-8 -*-
# _gate_verify.py v3 — 复核门2 结论（活体 dump 字节；容错反汇编穿混淆区）
import json, struct, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

FUNC_RVA = 0x12fd970
JUMP_SITES = (0x12fdbf0, 0x12fdbf9, 0x12fdd07)
DIV_SITES = (0x12fde9a, 0x12fdfce)

def load(path):
    with open(path, 'rb') as f:
        meta = json.loads(f.readline().decode('utf-8'))
        body = f.read()
    return meta, body

meta_t, text = load(r'D:\tdsh\wow\tools\_runscript_text.bin')
lo_t = meta_t['lo']
print(f'[text.bin] pid={meta_t.get("pid")} base={meta_t.get("base"):#x} rva[{lo_t:#x},{lo_t+len(text):#x}) len={len(text)}')

def tread(rva, n):
    off = rva - lo_t
    if off < 0 or off + n > len(text):
        raise KeyError(f'{rva:#x} 超出 text dump')
    return text[off:off+n]

md = Cs(CS_ARCH_X86, CS_MODE_64)

def dis(rva_lo, rva_hi, label):
    print(f'\n== {label} [{rva_lo:#x}-{rva_hi:#x}) ==')
    rva = rva_lo
    while rva < rva_hi:
        try:
            code = tread(rva, min(16, rva_hi - rva))
        except KeyError:
            print(f'  {rva:#x}: (dump 外)')
            break
        try:
            ins = next(md.disasm(code, rva))
        except StopIteration:
            print(f'  {rva:#x}: ?? {tread(rva,1).hex()}（坏字节+1）')
            rva += 1
            continue
        extra = ''
        if 'rip' in ins.op_str:
            import re as _re
            m = _re.search(r'\[rip ([+-]) (0x[0-9a-f]+)\]', ins.op_str)
            if m:
                d = int(m.group(2), 16) * (1 if m.group(1) == '+' else -1)
                extra = f'   ; -> {ins.address + ins.size + d:#x}'
        mark = ''
        if ins.address in JUMP_SITES: mark = '  <<<< 跳源'
        elif ins.address in DIV_SITES: mark = '  <<<< DIV'
        print(f'  {ins.address:#x}: {ins.bytes.hex():<22s} {ins.mnemonic:<7s} {ins.op_str}{extra}{mark}')
        rva += ins.size

dis(0x12fdbed, 0x12fdc08, 'gate1 范围校验 + trap 块头')
dis(0x12fdfc7, 0x12fdfe0, 'trap 块尾：xor rdx,[r8-8] / div rsi / mov [r8],rdx')
dis(0x12fdc58, 0x12fdd10, 'gate2a 调用者字节扫描（pass 路径落点 0x12fdc58）')
dis(0x12fdd07, 0x12fdd66, '跳源3 je 之后')
dis(0x12fdd66, 0x12fde10, 'gate2b 表走查')
dis(0x12fde00, 0x12fe060, 'gate2b fail 落点 → div rcx 0x12fde9a')

# ── extra.bin：处理表 / 白名单 ───────────────────────────────────
import os
EXTRA = r'D:\tdsh\wow\tools\_runscript_extra.bin'
if os.path.exists(EXTRA):
    meta_e, extra = load(EXTRA)
    print(f'\n[extra.bin] meta 原文={meta_e} len={len(extra)}')
    lo_e = None
    for k in ('lo', 'rva', 'start', 'addr', 'rva_lo'):
        if isinstance(meta_e.get(k), int):
            lo_e = meta_e[k]; break
    base_t = meta_t['base']
    if lo_e is None:
        # meta 无区间键：尝试从 qword 内容反推（是否 VA 形态）
        v0 = struct.unpack_from('<Q', extra, 0)[0]
        if v0 > base_t:
            print(f'[extra.bin] meta 无 rva 键；首 qword={v0:#x}（VA 形态，base 差={v0-base_t:#x}）')
        lo_e = 0
    def eread(rva, n):
        off = rva - lo_e
        if off < 0 or off + n > len(extra):
            raise KeyError(f'{rva:#x} 超出 extra dump [{lo_e:#x},{lo_e+len(extra):#x})')
        return extra[off:off+n]
    # 打印头 32 qword / 32 dword 供结构判读
    print('头 32 qword（rva: 值 [VA 形态 rva]）:')
    for i in range(min(32, len(extra)//8)):
        v = struct.unpack_from('<Q', extra, i*8)[0]
        if v:
            va_form = f' (rva {v-base_t:#x})' if v > base_t else ''
            print(f'  {lo_e+i*8:#x}: {v:#018x}{va_form}')
    print('头 32 dword（非零）:')
    shown = 0
    for i in range(min(256, len(extra)//4)):
        v = struct.unpack_from('<I', extra, i*4)[0]
        if v and shown < 32:
            print(f'  {lo_e+i*4:#x}: {v:#010x}')
            shown += 1
else:
    print('\n[extra.bin] 不存在')
