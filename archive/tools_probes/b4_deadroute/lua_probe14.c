// lua_probe14.c - tap-mode parasite: hook a hot API closure's c.f; on every
// natural VM call, chain to orig and HARVEST the result TValues (raw, incl.
// secret-marked) into shm. No fake frames, no synthetic calls.
//
// shm layout:
//   [0x00] magic 0x50524F3E  [0x08] executor hb  [0x0C] hook hb
//   [0x10] cmd: 1=arm 2=disarm
//   [0x2C] hook slot (closure+0x30)  [0x58] orig c.f
//   [0x60] tap counter
//   [0x68] last ret n  [0x70] curtop
//   [0x80..0x80+8*24) last 8 result TValues {value,tt,extra}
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

__declspec(dllexport) int WINAPI HookFn(u64 L) {
    *(DWORD *)((char *)shm + 0x0C) += 1;
    u64 orig = *(u64 *)((char *)shm + 0x58);
    if (!orig) return 0;
    u64 top0 = 0;
    safe_read(L + 0x28, &top0, 8);
    int ret = ((cfn_t)orig)(L);
    u64 top1 = 0;
    safe_read(L + 0x28, &top1, 8);
    *(DWORD *)((char *)shm + 0x60) += 1;
    *(int *)((char *)shm + 0x68) = ret;
    *(u64 *)((char *)shm + 0x70) = top1;
    // harvest up to 8 TValues above top0
    int n = (int)((top1 - top0) / 24);
    if (n < 0) n = 0;
    if (n > 8) n = 8;
    u64 *out = (u64 *)((char *)shm + 0x80);
    for (int i = 0; i < n; i++) {
        u64 slot = top0 + (u64)i * 24;
        u64 v = 0, t = 0, x = 0;
        safe_read(slot, &v, 8);
        safe_read(slot + 8, &t, 8);
        safe_read(slot + 0x10, &x, 8);
        out[i * 3] = v; out[i * 3 + 1] = t; out[i * 3 + 2] = x;
    }
    *(int *)((char *)shm + 0x78) = n;
    return ret;
}

static DWORD WINAPI executor(LPVOID p) {
    (void)p;
    for (;;) {
        DWORD cmd = *(DWORD *)((char *)shm + 0x10);
        if (cmd == 1) {
            u64 slot = *(u64 *)((char *)shm + 0x2C);
            u64 cur = 0;
            if (slot && safe_read(slot, &cur, 8)) {
                *(u64 *)((char *)shm + 0x58) = cur;
                u64 hk = (u64)&HookFn;
                memcpy((void *)slot, &hk, 8);
                *(DWORD *)((char *)shm + 0x28) = 2;
            } else {
                *(DWORD *)((char *)shm + 0x28) = 3;
            }
            *(DWORD *)((char *)shm + 0x10) = 0;
        } else if (cmd == 2) {
            u64 slot = *(u64 *)((char *)shm + 0x2C);
            u64 orig = *(u64 *)((char *)shm + 0x58);
            if (slot && orig) memcpy((void *)slot, &orig, 8);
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
    *(u64 *)shm = 0x50524F3EULL;
    CreateThread(NULL, 0, executor, NULL, 0, NULL);
    CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    return 0;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
