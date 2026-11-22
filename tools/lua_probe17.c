// lua_probe17.c - 校验器旁路版 tap：gadget 槽位双路 orig
// 背景：c.f 只能指 .text（校验器 rva 0x4402f0 验 fn-base<=.text大小）。
// 用 .text 里现成 jmp [rip->.data槽] gadget 当跳板：c.f=gadget(过检) →
// [.data槽]=T#i。槽位可能有两类调用者：
//   VM(经 c.f, rcx=L)  → 链 orig_vm(真 API c.f)
//   游戏(经 thunk, rcx=任意) → 链 orig_plain(槽位原值) —— 完全透明
// 判据 = verify_L(rcx)：[rcx+0x38]=G 合法指针、[G+0xb8] registry TValue tt==5、
//        base<=top 且跨距 <0x400000、ci.func 邻近栈
// shm 布局（槽 i 基址 0x400+i*0x100）：
//   +0x00 slot  +0x08 orig_plain  +0x10 count  +0x18 ret  +0x20 n
//   +0x28 curtop  +0x30..0xA7 收割 TValues  +0xB0 vm_count  +0xB8 orig_vm
#include <windows.h>
#include <string.h>

#define SHM_SIZE 0x100000
static void *shm = NULL;
typedef unsigned long long u64;
typedef unsigned int u32;
typedef int (*cfn_t)(u64 L);
typedef u64 (*cfn64_t)(u64 L);   // 透传用：保 64 位返回值（截断会毁指针返回）

static int safe_read(u64 addr, void *buf, u64 size) {
    SIZE_T got = 0;
    if (!ReadProcessMemory(GetCurrentProcess(), (LPCVOID)addr, buf, size, &got)) return 0;
    return got == size;
}
static int safe_q(u64 addr, u64 *out) { return safe_read(addr, out, 8); }
static int in_range(u64 v) { return v > 0x10000 && v < 0x800000000000; }

static int verify_L(u64 L) {
    // ci/func 链验证（watch_loop 实证版，不依赖 G+0xb8 registry——该锚本启动已失效）
    u64 top = 0, base = 0, g = 0, ci = 0, func = 0, ttv = 0;
    if (!in_range(L)) return 0;
    if (!safe_q(L + 0x28, &top) || !in_range(top)) return 0;       // top
    if (!safe_q(L + 0x30, &base) || !in_range(base)) return 0;     // base
    if (!safe_q(L + 0x38, &g) || !in_range(g)) return 0;           // l_G
    if (!safe_q(L + 0x40, &ci) || !in_range(ci)) return 0;         // ci
    if (base > top || top - base > 0x400000) return 0;
    if (!safe_q(ci + 8, &func)) return 0;                          // CallInfo.func = 栈上 TValue 地址
    if (func + 0x3000 < base || func > top + 0x3000) return 0;     // 须邻近栈区
    if (!safe_q(func + 8, &ttv)) return 0;                         // TValue tt 字节 @+8
    if ((ttv & 0xFF) != 6) return 0;                               // 6 = function
    return 1;
}

static u64 hook64(int idx, u64 L) {
    // 透传专用：保 64 位返回值。仅游戏路径用（VM 路径走 hook_common 的 int 语义）
    char *m = (char *)shm + 0x400 + idx * 0x100;
    u64 orig_plain = *(u64 *)(m + 0x08);
    if (!orig_plain) return 0;
    return ((cfn64_t)orig_plain)(L);
}

static int hook_common(int idx, u64 L) {
    char *m = (char *)shm + 0x400 + idx * 0x100;
    u64 orig_plain = *(u64 *)(m + 0x08);
    u64 orig_vm    = *(u64 *)(m + 0xB8);
    int is_vm = verify_L(L);
    u64 orig = is_vm ? orig_vm : orig_plain;
    if (!orig) return 0;
    if (is_vm) {
        *(DWORD *)(m + 0x10) += 1;
        *(DWORD *)(m + 0x0C) += 1;
        u64 top0 = 0; safe_q(L + 0x28, &top0);
        int ret = ((cfn_t)orig)(L);
        u64 top1 = 0; safe_q(L + 0x28, &top1);
        *(int *)(m + 0x18) = ret;
        *(u64 *)(m + 0x28) = top1;
        int n = (int)((top1 - top0) / 24);
        if (n < 0) n = 0;
        if (n > 8) n = 8;
        u64 *out = (u64 *)(m + 0x30);
        for (int i = 0; i < n; i++) {
            u64 s = top0 + (u64)i * 24, v = 0, t = 0, x = 0;
            safe_q(s, &v); safe_q(s + 8, &t); safe_q(s + 0x10, &x);
            out[i * 3] = v; out[i * 3 + 1] = t; out[i * 3 + 2] = x;
        }
        *(int *)(m + 0x20) = n;
        return ret;
    }
    // 游戏路径：纯透传（rcx 原样）
    return ((cfn_t)orig)(L);
}

#define DEFT(i) __declspec(dllexport) u64 T##i(u64 L) { \
    if (verify_L(L)) return (u64)(u32)hook_common(i, L);  /* VM 路径：int 结果 */ \
    return hook64(i, L);                                  /* 游戏路径：64 位透传 */ \
}
DEFT(0) DEFT(1) DEFT(2) DEFT(3) DEFT(4) DEFT(5) DEFT(6) DEFT(7)

static DWORD WINAPI executor(LPVOID p) {
    (void)p;
    static const void *tv[8] = {T0, T1, T2, T3, T4, T5, T6, T7};
    for (;;) {
        DWORD cmd = *(DWORD *)((char *)shm + 0x10);
        if (cmd == 3) {   // arm-multi：存 orig_plain，槽位写 T#i（orig_vm 由外部预置 +0xB8）
            int nslot = *(int *)((char *)shm + 0x18);
            int ok = 1;
            for (int i = 0; i < nslot && i < 8; i++) {
                char *m = (char *)shm + 0x400 + i * 0x100;
                u64 slot = *(u64 *)(m + 0x00), cur = 0;
                if (!slot || !safe_q(slot, &cur)) { ok = 0; continue; }
                *(u64 *)(m + 0x08) = cur;              // orig_plain = 槽现值
                u64 hk = (u64)tv[i];
                memcpy((void *)slot, &hk, 8);          // 槽 = T#i
            }
            *(DWORD *)((char *)shm + 0x28) = ok ? 2 : 3;
            *(DWORD *)((char *)shm + 0x10) = 0;
        } else if (cmd == 4) {   // disarm：还原 orig_plain
            for (int i = 0; i < 8; i++) {
                char *m = (char *)shm + 0x400 + i * 0x100;
                u64 slot = *(u64 *)(m + 0x00), orig = *(u64 *)(m + 0x08);
                if (slot && orig) memcpy((void *)slot, &orig, 8);
            }
            *(DWORD *)((char *)shm + 0x28) = 2;
            *(DWORD *)((char *)shm + 0x10) = 0;
        }
        Sleep(30);
    }
    return 0;
}

static DWORD WINAPI keepalive(LPVOID p) {
    (void)p; int n = 0;
    while (1) { Sleep(10000); if (shm) *(DWORD *)((char *)shm + 0x08) = ++n; }
    return 0;
}

__declspec(dllexport) u64 Init(u64 shm_va) {
    shm = (void *)shm_va;
    if (!shm) return 1;
    memset(shm, 0, SHM_SIZE);
    *(u64 *)shm = 0x50524F41ULL;   // 'PROA' = probe17
    CreateThread(NULL, 0, executor, NULL, 0, NULL);
    CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    return 0;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
