# -*- coding: utf-8 -*-
# _disasm_probe8.py — 收尾核实：CastSpellByID 全长真实体 + 19 个候选 stub 逐一反汇编
import ctypes, ctypes.wintypes as wt, struct, sys, os, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import capstone
PID = int(sys.argv[1]) if len(sys.argv) > 1 else 28148
HERE = os.path.dirname(os.path.abspath(__file__))
k32 = ctypes.WinDLL('kernel32', use_last_error=True); psapi = ctypes.WinDLL('psapi', use_last_error=True)
k32.OpenProcess.restype = ctypes.c_void_p
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.ReadProcessMemory.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
h = k32.OpenProcess(0x0410, False, PID); assert h
class MI(ctypes.Structure):
    _fields_ = [('lpBaseOfDll', ctypes.c_void_p), ('SizeOfImage', ctypes.c_uint32), ('EntryPoint', ctypes.c_void_p)]
mods = (ctypes.c_void_p * 64)(); need = ctypes.c_uint32(0)
psapi.EnumProcessModulesEx(h, ctypes.byref(mods), ctypes.sizeof(mods), ctypes.byref(need), 3)
mi = MI(); psapi.GetModuleInformation(h, ctypes.c_void_p(mods[0]), ctypes.byref(mi), ctypes.sizeof(mi))
BASE = mi.lpBaseOfDll
def rd(va, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(va), buf, size, ctypes.byref(got)):
        return buf.raw[:got.value]
    return b''
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); md.detail = True
md.syntax = capstone.CS_OPT_SYNTAX_INTEL
X = capstone.x86

print('BASE=0x%x' % BASE)
print('\n=== CastSpellByID 0x6965e0 精确反汇编（线性 0x300，跳过 +0x82..+0xd5 junk）===')
st = BASE + 0x6965e0
for i in md.disasm(rd(st, 0x300), st):
    off = i.address - st
    skip = 0x82 <= off < 0xd5
    mk = ''
    if i.mnemonic.startswith('ret'): mk = '   <== RET'
    elif i.mnemonic == 'call' and i.operands and i.operands[0].type == X.X86_OP_IMM:
        mk = '   ; ->RVA 0x%x' % (i.operands[0].imm - BASE)
    print('  +0x%03x  %-20s %s%s%s' % (off, i.mnemonic, i.op_str,
                                       '   [JUNK 不可达]' if skip else '', mk))

print('\n=== 19 个候选 stub 的实际反汇编 ===')
API = json.load(open(os.path.join(HERE, 'api_full_map.json'), encoding='utf-8'))
CAND = ['GetNumQuestLogRewardFactions', 'ClearAchievementComparisonUnit', 'GetNumScenarios',
        'QuestChooseRewardError', 'PetDefensiveMode', 'GetCurrentBindingSet',
        'GetTabardCreationCost', 'QuestIsWeekly', 'BattlefieldMgrQueueInviteRespons',
        'GuildControlGetNumRanks', 'GetNumRaidProfiles', 'DeclineQuest', 'GetNumRFDungeons',
        'HasLoadedCUFProfiles', 'GetNumArenaOpponentSpecs', 'GetNumPetitionNames',
        'GetNumGuildBankTabs', 'GetNumSavedInstances', 'GetNumBattlegroundTypes']
for n in CAND:
    rva = int(API[n], 16); va = BASE + rva
    seq = []
    for i in md.disasm(rd(va, 0x30), va):
        seq.append('%s %s' % (i.mnemonic, i.op_str))
        if i.mnemonic.startswith('ret') or i.mnemonic == 'int3': break
    print('\n  %-38s RVA=0x%-9x (%d 条)' % (n, rva, len(seq)))
    for k, s in enumerate(seq):
        print('      %d) %s' % (k + 1, s))
