// lua_probe13.c - parasite payload: hijack a high-frequency API closure's c.f.
// Our HookFn is then called BY THE VM THREAD with REAL frames -> safe to call
// any API (errors land in the game's own pcall chain).
//
// shm (VirtualAllocEx RW in target, address passed to Init):
//   [0x00] magic 0x50524F3D   [0x08] heartbeat (executor)  [0x0C] hook heartbeat
//   [0x10] cmd: 1=arm hook 2=disarm 5=call api 6=set L
//   [0x18] arg1: cmd5=fn VA  [0x20] arg2: closure obj VA
//   [0x24] nargs (0/1)        [0x28] status
//   [0x2C] hook slot: address of c.f qword to patch (closure+0x30)
//   [0x38] result value  [0x40] result tt  [0x48] result extra  [0x50] ret int
//   [0x58] orig c.f saved
//   [0x200] string arg window
#include <windows.h>
#include <stdio.h>
#include <tlhelp32.h>
#include <string.h>

#define SHM_SIZE 0x100000
static void *shm = NULL;
static unsigned long long g_L = 0;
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

// ---- called BY THE VM THREAD (real frames) ----
static int do_call_on_vm_thread(u64 L, u64 fn, u64 closure, u64 strarg, u64 nargs) {
    u64 top, base;
    if (!safe_read(L + 0x28, &top, 8) || !safe_read(L + 0x30, &base, 8)) return 3;
    u64 saved_top = top, saved_base = base;
    u64 newbase = saved_top;
    put_tv(newbase, closure, 6);
    u64 lbase = newbase + 24;
    memcpy((void *)(L + 0x30), &lbase, 8);
    if (strarg && nargs) {
        u64 fs = make_fake_str((const char *)strarg, strlen((const char *)strarg));
        put_tv(lbase, fs, 4);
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
    *(u64 *)((char *)shm + 0x38) = rv;
    *(u64 *)((char *)shm + 0x40) = rt;
    *(u64 *)((char *)shm + 0x48) = rx;
    *(int *)((char *)shm + 0x50) = ret;
    memcpy((void *)(L + 0x28), &saved_top, 8);
    memcpy((void *)(L + 0x30), &saved_base, 8);
    return 2;
}

// HookFn: installed as c.f of a hot API. Called by VM dispatcher with real L.
__declspec(dllexport) int WINAPI HookFn(u64 L) {
    *(DWORD *)((char *)shm + 0x0C) += 1;
    // command pump
    DWORD cmd = *(DWORD *)((char *)shm + 0x10);
    if (cmd == 5 && g_L) {
        u64 fn = *(u64 *)((char *)shm + 0x18);
        u64 closure = *(u64 *)((char *)shm + 0x20);
        u64 nargs = *(u64 *)((char *)shm + 0x24);
        u64 strarg = nargs ? (u64)((char *)shm + 0x200) : 0;
        *(DWORD *)((char *)shm + 0x28) = 1;
        int st = do_call_on_vm_thread(L, fn, closure, strarg, nargs);
        *(DWORD *)((char *)shm + 0x28) = st;
        *(DWORD *)((char *)shm + 0x10) = 0;
    }
    // chain to orig
    u64 orig = *(u64 *)((char *)shm + 0x58);
    if (orig) return ((cfn_t)orig)(L);
    return 0;
}

static DWORD WINAPI executor(LPVOID p) {
    (void)p;
    for (;;) {
        DWORD cmd = *(DWORD *)((char *)shm + 0x10);
        if (cmd == 1) {           // arm hook: patch closure c.f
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
        } else if (cmd == 2) {    // disarm
            u64 slot = *(u64 *)((char *)shm + 0x2C);
            u64 orig = *(u64 *)((char *)shm + 0x58);
            if (slot && orig) memcpy((void *)slot, &orig, 8);
            *(DWORD *)((char *)shm + 0x28) = 2;
            *(DWORD *)((char *)shm + 0x10) = 0;
        } else if (cmd == 6) {
            g_L = *(u64 *)((char *)shm + 0x18);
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
    *(u64 *)shm = 0x50524F3DULL;
    CreateThread(NULL, 0, executor, NULL, 0, NULL);
    CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    return 0;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
