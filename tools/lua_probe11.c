// lua_probe11.c - in-process VM API caller (holds L, calls c.f directly)
// shm Global\PBProbe11Shm (0x100000):
//   [0x00] magic 0x50524F3B   [0x08] heartbeat
//   [0x10] cmd: 4=enum globals  5=call api  6=set L
//   [0x18] arg1: cmd5=fn VA, cmd6=L ptr
//   [0x20] arg2: cmd5=closure obj VA, cmd5 string arg: ptr to utf8 (0=none)
//   [0x28] status: 0 idle 1 busy 2 done 3 error
//   [0x30] result0: returned value qword  [0x38] result tt  [0x40] result extra
//   [0x48] c.f return int
//   [0x100..] cmd4 text output (name,tt lines, NUL-separated, 0x100000 cap)
#include <windows.h>
#include <stdio.h>
#include <tlhelp32.h>
#include <string.h>

#define SHM_NAME "Global\\PBProbe11Shm"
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

static void suspend_all(HANDLE *th, int *pn, int maxn) {
    DWORD mytid = GetCurrentThreadId();
    DWORD pid = GetCurrentProcessId();
    HANDLE snap = CreateToolhelp32Snapshot(0x4, 0);
    *pn = 0;
    if (snap == INVALID_HANDLE_VALUE) return;
    THREADENTRY32 te; te.dwSize = sizeof(te);
    if (Thread32First(snap, &te)) {
        do {
            if (te.th32OwnerProcessID == pid && te.th32ThreadID != mytid && *pn < maxn) {
                HANDLE t = OpenThread(THREAD_SUSPEND_RESUME, FALSE, te.th32ThreadID);
                if (t && SuspendThread(t) != (DWORD)-1) th[(*pn)++] = t;
                else if (t) CloseHandle(t);
            }
        } while (Thread32Next(snap, &te));
    }
    CloseHandle(snap);
}

// fake TString: GC hdr 0x20, tt@0x10, len@0x18, data@0x20
static unsigned char fake_str[0x60];
static u64 make_fake_str(const char *s, u64 len) {
    memset(fake_str, 0, sizeof(fake_str));
    *(unsigned int *)(fake_str + 0x10) = 4;
    *(u64 *)(fake_str + 0x18) = len;
    memcpy(fake_str + 0x20, s, len > 0x30 ? 0x30 : len);
    return (u64)fake_str;
}

// TValue = 24B: value@0 tt@8 extra@0x10
static void put_tv(u64 addr, u64 value, unsigned int tt) {
    u64 buf[3] = {value, tt, 0};
    memcpy((void *)addr, buf, 24);  // direct write: we are in-process; stack region is RW
}

static int cmd_call(void) {
    u64 fn = *(u64 *)((char *)shm + 0x18);
    u64 closure = *(u64 *)((char *)shm + 0x20);
    // string arg: python writes name bytes at shm+0x200 and sets [0x24]=1
    u64 strarg = (*(u64 *)((char *)shm + 0x24)) ? (u64)((char *)shm + 0x200) : 0;
    if (!g_L || !fn) return 3;
    HANDLE th[256]; int nth = 0;
    suspend_all(th, &nth, 256);
    u64 top, base;
    if (!safe_read(g_L + 0x28, &top, 8) || !safe_read(g_L + 0x30, &base, 8)) {
        for (int i = 0; i < nth; i++) { ResumeThread(th[i]); CloseHandle(th[i]); }
        return 3;
    }
    u64 saved_top = top, saved_base = base;
    // frame: func@newbase; L->base = newbase+24 (lua base points AFTER func);
    // args at base+0, base+24..; top = base + 24*nargs
    u64 Lp = g_L;
    u64 newbase = saved_top;
    u64 newtop;
    put_tv(newbase, closure, 6);
    u64 lbase = newbase + 24;
    memcpy((void *)(Lp + 0x30), &lbase, 8);
    u64 nargs = 0;
    if (strarg) {
        u64 fs = make_fake_str((const char *)strarg, strlen((const char *)strarg));
        put_tv(lbase, fs, 4);
        nargs = 1;
    }
    newtop = lbase + 24 * nargs;
    memcpy((void *)(Lp + 0x28), &newtop, 8);
    cfn_t f = (cfn_t)fn;
    int ret = f(Lp);
    // read results: convention: C fn leaves n results at top-n; our push may have moved top
    u64 curtop;
    safe_read(Lp + 0x28, &curtop, 8);
    u64 rslot = (curtop >= newbase + 24) ? (curtop - 24) : newbase;
    u64 rv = 0, rt = 0, rx = 0;
    safe_read(rslot, &rv, 8);
    safe_read(rslot + 8, &rt, 8);
    safe_read(rslot + 0x10, &rx, 8);
    *(u64 *)((char *)shm + 0x30) = rv;
    *(u64 *)((char *)shm + 0x38) = rt;
    *(u64 *)((char *)shm + 0x40) = rx;
    *(int *)((char *)shm + 0x48) = ret;
    *(u64 *)((char *)shm + 0x50) = curtop;
    // restore
    memcpy((void *)(Lp + 0x28), &saved_top, 8);
    memcpy((void *)(Lp + 0x30), &saved_base, 8);
    for (int i = 0; i < nth; i++) { ResumeThread(th[i]); CloseHandle(th[i]); }
    return 2;
}

static int cmd_enum(void) {
    // walk globals hash nodes (stride 48, {val(24)|key(24)}), emit "name=tt" lines
    u64 G;
    if (!g_L || !safe_read(g_L + 0x38, &G, 8)) return 3;
    u64 reg;
    if (!safe_read(G + 0xb8, &reg, 8)) return 3;
    u64 arr;
    if (!safe_read(reg + 0x20, &arr, 8)) return 3;
    u64 glob;
    if (!safe_read(arr + 0x18, &glob, 8)) return 3;   // array idx2, TValue 24
    u64 node;
    if (!safe_read(glob + 0x28, &node, 8)) return 3;
    char *out = (char *)shm + 0x100;
    u64 cap = SHM_SIZE - 0x100;
    u64 used = 0;
    for (int i = 0; i < (1 << 16) && used < cap - 64; i++) {
        u64 nk = node + i * 48;
        u64 vval, vtt, kval, ktt;
        if (!safe_read(nk, &vval, 8)) break;
        safe_read(nk + 8, &vtt, 8);
        if (!safe_read(nk + 24, &kval, 8)) break;
        safe_read(nk + 32, &ktt, 8);
        if (!kval || (ktt & 0xff) != 4) continue;
        unsigned int objtt = 0;
        if (!safe_read(kval + 0x10, &objtt, 1)) continue;
        if (objtt != 4) continue;
        u64 slen = 0;
        safe_read(kval + 0x18, &slen, 8);
        if (slen == 0 || slen > 60) continue;
        char name[64];
        if (!safe_read(kval + 0x20, name, slen + 1)) continue;
        name[slen] = 0;
        int n = _snprintf(out + used, cap - used, "%s=%llu,", name, vtt & 0xff);
        if (n > 0) used += n;
    }
    *(u64 *)((char *)shm + 0x58) = used;
    return 2;
}

static DWORD WINAPI executor(LPVOID p) {
    (void)p;
    for (;;) {
        DWORD cmd = *(DWORD *)((char *)shm + 0x10);
        if (cmd == 4) {
            *(DWORD *)((char *)shm + 0x28) = 1;
            *(DWORD *)((char *)shm + 0x28) = cmd_enum();
            *(DWORD *)((char *)shm + 0x10) = 0;
        } else if (cmd == 5) {
            *(DWORD *)((char *)shm + 0x28) = 1;
            *(DWORD *)((char *)shm + 0x28) = cmd_call();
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

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(mod);
        HANDLE mf = CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE, 0, SHM_SIZE, SHM_NAME);
        if (mf) {
            shm = MapViewOfFile(mf, FILE_MAP_ALL_ACCESS, 0, 0, SHM_SIZE);
            if (shm) { memset(shm, 0, SHM_SIZE); *(u64 *)shm = 0x50524F3BULL; }
        }
        CreateThread(NULL, 0, executor, NULL, 0, NULL);
        CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    }
    return TRUE;
}
