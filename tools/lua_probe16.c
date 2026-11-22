// lua_probe16.c - multi-slot tap: up to 8 {slot, orig} pairs in shm map.
// HookFn looks up its own caller slot? No: we patch each slot with the SAME
// HookFn VA, so HookFn must chain to the right orig per CALLER. It can't know
// the slot... so instead: chain orig determined by matching the RETURN
// ADDRESS? Overkill. Solution: 8 tiny trampolines! Each trampoline is a
// distinct exported function T0..T7 that calls HookCommon with its index.
#include <windows.h>
#include <stdio.h>
#include <string.h>

#define SHM_SIZE 0x100000
static void *shm = NULL;
typedef unsigned long long u64;
typedef int (WINAPI *cfn_t)(u64 L);

static int safe_read(u64 addr, void *buf, u64 size) {
    SIZE_T got = 0;
    if (!ReadProcessMemory(GetCurrentProcess(), (LPCVOID)addr, buf, size, &got)) return 0;
    return got == size;
}

// map in shm: [0x400 + i*0x40] per slot:
//   +0x00 slot addr   +0x08 orig c.f   +0x10 tap count   +0x18 last ret
//   +0x20 last n      +0x28 curtop     +0x30..0x30+8*24 harvested TValues
static int hook_common(int idx, u64 L) {
    *(DWORD *)((char *)shm + 0x0C) += 1;
    char *m = (char *)shm + 0x400 + idx * (0x40 + 8 * 24);
    u64 orig = *(u64 *)(m + 0x08);
    if (!orig) return 0;
    *(DWORD *)(m + 0x10) += 1;
    u64 top0 = 0;
    safe_read(L + 0x28, &top0, 8);
    int ret = ((cfn_t)orig)(L);
    u64 top1 = 0;
    safe_read(L + 0x28, &top1, 8);
    *(int *)(m + 0x18) = ret;
    *(u64 *)(m + 0x28) = top1;
    int n = (int)((top1 - top0) / 24);
    if (n < 0) n = 0;
    if (n > 8) n = 8;
    u64 *out = (u64 *)(m + 0x30);
    for (int i = 0; i < n; i++) {
        u64 slot = top0 + (u64)i * 24;
        u64 v = 0, t = 0, x = 0;
        safe_read(slot, &v, 8);
        safe_read(slot + 8, &t, 8);
        safe_read(slot + 0x10, &x, 8);
        out[i * 3] = v; out[i * 3 + 1] = t; out[i * 3 + 2] = x;
    }
    *(int *)(m + 0x20) = n;
    return ret;
}

#define DEFT(i) __declspec(dllexport) int WINAPI T##i(u64 L) { return hook_common(i, L); }
DEFT(0) DEFT(1) DEFT(2) DEFT(3) DEFT(4) DEFT(5) DEFT(6) DEFT(7)

// executor: cmd=3 arm-multi: reads pairs at [0x40..] {slot} and T-index VA table at [0x1000]
static DWORD WINAPI executor(LPVOID p) {
    (void)p;
    static const void *tv[8] = {T0, T1, T2, T3, T4, T5, T6, T7};
    for (;;) {
        DWORD cmd = *(DWORD *)((char *)shm + 0x10);
        if (cmd == 3) {
            int nslot = *(int *)((char *)shm + 0x18);
            int ok = 1;
            for (int i = 0; i < nslot && i < 8; i++) {
                char *m = (char *)shm + 0x400 + i * (0x40 + 8 * 24);
                u64 slot = *(u64 *)(m + 0x00);
                u64 cur = 0;
                if (!slot || !safe_read(slot, &cur, 8)) { ok = 0; continue; }
                *(u64 *)(m + 0x08) = cur;
                u64 hk = (u64)tv[i];
                memcpy((void *)slot, &hk, 8);
            }
            *(DWORD *)((char *)shm + 0x28) = ok ? 2 : 3;
            *(DWORD *)((char *)shm + 0x10) = 0;
        } else if (cmd == 4) {   // disarm all
            for (int i = 0; i < 8; i++) {
                char *m = (char *)shm + 0x400 + i * (0x40 + 8 * 24);
                u64 slot = *(u64 *)(m + 0x00);
                u64 orig = *(u64 *)(m + 0x08);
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
    *(u64 *)shm = 0x50524F40ULL;
    CreateThread(NULL, 0, executor, NULL, 0, NULL);
    CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    return 0;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
