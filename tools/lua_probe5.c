// lua_probe5.c - in-process full L hunt: TEB-precise stacks + whole-memory criteria matrix
// Shared memory: [0]=magic [8]=stage [16]=countA [20]=countB [24]=countC [28]=stacks_scanned
//   [64 + i*32]: {L, G, tt, topbase_diff} x 64 per criterion (A@64, B@64+2048, C@64+4096)
//   [0x800]: heartbeat
#include <windows.h>
#include <stdio.h>
#include <tlhelp32.h>

#define SHM_NAME "Global\\PBProbe5Shm"
#define SHM_SIZE 0x2000

static void *shm = NULL;
typedef long long (__stdcall *NQIT_t)(HANDLE, unsigned long, void *, unsigned long, unsigned long *);

static void shm_set(int off, unsigned long long v) {
    if (shm) *(unsigned long long *)((char *)shm + off) = v;
}
static void shm_stage(DWORD s) { if (shm) *(DWORD *)((char *)shm + 8) = s; }

static int readable(unsigned long long v, unsigned long long size) {
    MEMORY_BASIC_INFORMATION mbi;
    if (!VirtualQuery((LPCVOID)v, &mbi, sizeof(mbi))) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    DWORD p = mbi.Protect & 0xFF;
    if (p == 0x00 || p == 0x01) return 0;
    return (v - (unsigned long long)mbi.BaseAddress + size) <= mbi.RegionSize;
}

// criteria: A = tt==8 + standard layout; B = no-tt + standard layout; C = no-tt + deep-stack
// returns 0=none else 1/2/3 (criterion)
static int check_L(unsigned long long v, unsigned long long *G_out, unsigned long long *tt_out, unsigned long long *diff_out) {
    if (!readable(v, 0x48)) return 0;
    unsigned char tt = *(unsigned char *)(v + 8);
    unsigned long long top = *(unsigned long long *)(v + 0x28);
    unsigned long long base = *(unsigned long long *)(v + 0x30);
    unsigned long long g = *(unsigned long long *)(v + 0x38);
    unsigned long long ci = *(unsigned long long *)(v + 0x40);
    if (top < 0x1000000 || base < 0x1000000 || g < 0x1000000 || ci < 0x1000000) return 0;
    if (top > 0x7FFFFFFFFFFF || base > 0x7FFFFFFFFFFF || g > 0x7FFFFFFFFFFF) return 0;
    if (g == v) return 0;
    unsigned long long diff = (top >= base) ? (top - base) : 0xFFFFFFFFFFFFFFFF;
    if (diff > 0x1000000) return 0;  // 16MB max stack depth
    int crit = 0;
    if (tt == 8) crit = 1;
    else crit = 2;  // layout match regardless of tt
    if (crit == 2 && diff > 0x400000) crit = 3;  // deep-stack variant
    // G validation: readable and has counter pair at +0x70/+0x78 (nonzero or at least readable)
    if (!readable(g, 0x80)) return 0;
    unsigned long long c70 = *(unsigned long long *)(g + 0x70);
    unsigned long long c78 = *(unsigned long long *)(g + 0x78);
    (void)c70; (void)c78;  // readable is enough
    *G_out = g; *tt_out = tt; *diff_out = diff;
    return crit;
}

static void record(int crit, int *counts, unsigned long long v, unsigned long long g, unsigned long long tt, unsigned long long diff) {
    if (!shm) return;
    int base_off = 64 + (crit - 1) * 2048;
    int cnt = *(int *)((char *)shm + 16 + (crit - 1) * 4);
    if (cnt >= 60) return;
    unsigned long long *slot = (unsigned long long *)((char *)shm + base_off + cnt * 32);
    slot[0] = v; slot[1] = g; slot[2] = tt; slot[3] = diff;
    *(int *)((char *)shm + 16 + (crit - 1) * 4) = cnt + 1;
}

static void scan_range(unsigned long long lo, unsigned long long hi, int *counts) {
    unsigned long long a = lo;
    while (a < hi) {
        MEMORY_BASIC_INFORMATION mbi;
        if (!VirtualQuery((LPCVOID)a, &mbi, sizeof(mbi))) break;
        unsigned long long rbase = (unsigned long long)mbi.BaseAddress;
        unsigned long long rsize = mbi.RegionSize;
        unsigned long long rend = rbase + rsize;
        if (mbi.State == MEM_COMMIT) {
            if (mbi.Type != MEM_PRIVATE) continue;  // skip images/mapped (libxell guard pages live there)
            DWORD p = mbi.Protect;
            if (p & 0x100) continue;  // guard page - skip (crashes on access)
            p = p & 0xFF;
            if (p == 0x04 || p == 0x40) {
                unsigned long long chunk = 0x400000;
                for (unsigned long long off = 0; off < rsize; off += chunk) {
                    unsigned long long sz = (rsize - off > chunk) ? chunk : (rsize - off);
                    unsigned char *mem = (unsigned char *)(rbase + off);
                    unsigned long long n64 = sz / 8;
                    for (unsigned long long k = 0; k < n64; k++) {
                        unsigned long long v = ((unsigned long long *)mem)[k];
                        if (v < 0x1000000 || v > 0x7FFFFFFFFFFF) continue;
                        unsigned long long g, tt, diff;
                        int c = check_L(v, &g, &tt, &diff);
                        if (c) record(c, counts, v, g, tt, diff);
                    }
                }
            }
        }
        a = rend;
    }
}

static DWORD WINAPI finder(LPVOID p) {
    (void)p;
    shm_stage(2);
    int counts[4] = {0, 0, 0, 0};
    HANDLE snap = CreateToolhelp32Snapshot(0x4, 0);
    if (snap == INVALID_HANDLE_VALUE) { shm_stage(9); return 0; }
    THREADENTRY32 te; te.dwSize = sizeof(te);
    NQIT_t NtQIT;
    HMODULE ntdll = GetModuleHandleA("ntdll.dll");
    NtQIT = (NQIT_t)GetProcAddress(ntdll, "NtQueryInformationThread");
    DWORD pid = GetCurrentProcessId();
    DWORD mytid = GetCurrentThreadId();
    HANDLE th[512];
    int nth = 0;
    if (Thread32First(snap, &te)) {
        do {
            if (te.th32OwnerProcessID == pid && te.th32ThreadID != mytid && nth < 500) {
                HANDLE t = OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT | 0x0040, FALSE, te.th32ThreadID);
                if (t) { SuspendThread(t); th[nth++] = t; }
            }
        } while (Thread32Next(snap, &te));
    }
    CloseHandle(snap);
    shm_stage(3);
    int stacks_scanned = 0;
    // TEB-precise stack scan
    for (int i = 0; i < nth; i++) {
        if (!NtQIT) break;
        unsigned char tbi[48];
        LONG st = (LONG)NtQIT(th[i], 0, tbi, 48, NULL);
        if (st != 0) continue;
        unsigned long long teb;
        memcpy(&teb, tbi + 8, 8);
        if (!teb || !readable(teb, 0x100)) continue;
        unsigned long long stack_base = *(unsigned long long *)(teb + 0x08);  // NtTib.StackBase
        unsigned long long stack_limit = *(unsigned long long *)(teb + 0x10); // StackLimit
        if (!stack_base || !stack_limit || stack_base <= stack_limit) continue;
        unsigned long long range = stack_base - stack_limit;
        if (range > 0x800000) range = 0x800000;
        // scan committed part of stack
        scan_range(stack_limit, stack_base, counts);
        stacks_scanned++;
        shm_set(28, stacks_scanned);
    }
    shm_stage(4);
    // whole-memory scan (in-process, fast)
    scan_range(0x10000, 0x7FFFFFFFFFFF, counts);
    shm_stage(5);
    // resume
    for (int i = 0; i < nth; i++) ResumeThread(th[i]);
    shm_stage(6);
    return 0;
}

static DWORD WINAPI keepalive(LPVOID p) {
    (void)p;
    int n = 0;
    while (1) {
        Sleep(15000);
        if (shm) *(DWORD *)((char *)shm + 0x1000) = ++n;
    }
    return 0;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(mod);
        HANDLE mf = CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE, 0, SHM_SIZE, SHM_NAME);
        if (mf) {
            shm = MapViewOfFile(mf, FILE_MAP_ALL_ACCESS, 0, 0, SHM_SIZE);
            if (shm) {
                memset(shm, 0, SHM_SIZE);
                *(unsigned long long *)shm = 0x50524F35ULL;  // '5ORP'
                shm_stage(1);
            }
        }
        CreateThread(NULL, 0, finder, NULL, 0, NULL);
        CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    }
    return TRUE;
}
