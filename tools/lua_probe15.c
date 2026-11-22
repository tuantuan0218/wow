// lua_probe15.c - tap + pump + numeric args. HookFn serves both:
//  - tap: harvest natural call results (UnitHealth stream)
//  - pump: cmd=5 call any c.f with 0-2 args (string/number), REAL frame context
// shm layout (1MB RW in target):
//   [0x00] magic 0x50524F3F [0x08] hb [0x0C] hookhb
//   [0x10] cmd: 1=arm 2=disarm 5=call
//   [0x18] fn VA        [0x20] closure VA
//   [0x24] nargs        [0x28] status
//   [0x2C] hook slot    [0x58] orig c.f
//   [0x60] tap count    [0x68] last ret   [0x70] curtop   [0x78] harvested n
//   [0x80..0x140) harvested TValues (8)
//   [0x200..0x280) args: per arg {tt(8), value(8)} ; tt 3=number 4=string(ptr to shm+0x300)
//   [0x300] string bytes window
//   [0x380..] call result {value,tt,extra,ret}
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

static unsigned char fake_str[0x60];
static u64 make_fake_str(const char *s, u64 len) {
    memset(fake_str, 0, sizeof(fake_str));
    *(unsigned int *)(fake_str + 0x10) = 4;
    *(u64 *)(fake_str + 0x18) = len;
    memcpy(fake_str + 0x20, s, len > 0x30 ? 0x30 : len);
    return (u64)fake_str;
}

static void put_tv(u64 addr, u64 value, unsigned int tt) {
    u64 buf[3] = {value, tt, 0};
    memcpy((void *)addr, buf, 24);
}

static int do_call(u64 L, u64 fn, u64 closure, u64 nargs) {
    u64 top, base;
    if (!safe_read(L + 0x28, &top, 8) || !safe_read(L + 0x30, &base, 8)) return 3;
    u64 saved_top = top, saved_base = base;
    u64 newbase = saved_top;
    put_tv(newbase, closure, 6);
    u64 lbase = newbase + 24;
    memcpy((void *)(L + 0x30), &lbase, 8);
    char *aw = (char *)shm + 0x200;
    for (u64 i = 0; i < nargs && i < 2; i++) {
        u64 tt = *(u64 *)(aw + i * 16);
        u64 val = *(u64 *)(aw + i * 16 + 8);
        if (tt == 4) {
            const char *s = (const char *)val;  // python passes shm+0x300 VA
            val = make_fake_str(s, strlen(s));
        }
        put_tv(lbase + i * 24, val, (unsigned int)tt);
    }
    u64 newtop = lbase + 24 * nargs;
    memcpy((void *)(L + 0x28), &newtop, 8);
    int ret = ((cfn_t)fn)(L);
    u64 curtop = 0;
    safe_read(L + 0x28, &curtop, 8);
    u64 rslot = (curtop >= newbase + 24) ? (curtop - 24) : newbase;
    u64 rv = 0, rt = 0, rx = 0;
    safe_read(rslot, &rv, 8);
    safe_read(rslot + 8, &rt, 8);
    safe_read(rslot + 0x10, &rx, 8);
    char *res = (char *)shm + 0x380;
    memcpy(res, &rv, 8); memcpy(res + 8, &rt, 8); memcpy(res + 0x10, &rx, 8);
    memcpy(res + 0x18, &ret, 4);
    memcpy((void *)(L + 0x28), &saved_top, 8);
    memcpy((void *)(L + 0x30), &saved_base, 8);
    return 2;
}

__declspec(dllexport) int WINAPI HookFn(u64 L) {
    *(DWORD *)((char *)shm + 0x0C) += 1;
    // pump first (uses this real context for the synthetic call)
    DWORD cmd = *(DWORD *)((char *)shm + 0x10);
    if (cmd == 5) {
        u64 fn = *(u64 *)((char *)shm + 0x18);
        u64 closure = *(u64 *)((char *)shm + 0x20);
        u64 nargs = *(u64 *)((char *)shm + 0x24);
        *(DWORD *)((char *)shm + 0x28) = 1;
        int st = do_call(L, fn, closure, nargs);
        *(DWORD *)((char *)shm + 0x28) = st;
        *(DWORD *)((char *)shm + 0x10) = 0;
    }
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
    *(u64 *)shm = 0x50524F3FULL;
    CreateThread(NULL, 0, executor, NULL, 0, NULL);
    CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    return 0;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
