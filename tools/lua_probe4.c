// lua_probe4.c - shared-memory based probe (no file I/O)
// Shared region layout: [0]=magic 0x50524F34 ('4ORP'), [8]=stage, [16]=L candidates count, [32..] L/G pairs
#include <windows.h>
#include <stdio.h>
#include <tlhelp32.h>

#define SHM_NAME "Global\\PBProbe4Shm"
#define SHM_SIZE 0x1000

static void *shm = NULL;

static void shm_write_stage(DWORD stage) {
    if (shm) *(DWORD *)((char *)shm + 8) = stage;
}

static void shm_write_L(int idx, unsigned long long L, unsigned long long G) {
    if (!shm) return;
    unsigned long long *base = (unsigned long long *)shm;
    base[4 + idx * 2] = L;
    base[5 + idx * 2] = G;
}

static int readable(unsigned long long v, unsigned long long size) {
    MEMORY_BASIC_INFORMATION mbi;
    if (!VirtualQuery((LPCVOID)v, &mbi, sizeof(mbi))) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    DWORD protect = mbi.Protect & 0xFF;
    if (protect == 0x01 || protect == 0x00) return 0;
    return (v - (unsigned long long)mbi.BaseAddress + size) <= mbi.RegionSize;
}

static int looks_like_L(unsigned long long v) {
    if (!readable(v, 0x48)) return 0;
    unsigned char tt = *(unsigned char *)(v + 8);
    if (tt != 8) return 0;
    unsigned long long top = *(unsigned long long *)(v + 0x28);
    unsigned long long base = *(unsigned long long *)(v + 0x30);
    unsigned long long g = *(unsigned long long *)(v + 0x38);
    unsigned long long ci = *(unsigned long long *)(v + 0x40);
    if (base > top || top - base > 0x400000) return 0;
    if (base < 0x1000000 || g < 0x1000000) return 0;
    if (g == v) return 0;
    if (ci < 0x1000000) return 0;
    return 1;
}

typedef struct { unsigned long long addr; unsigned long long g; } LFOUND;

static DWORD WINAPI finder(LPVOID p) {
    (void)p;
    shm_write_stage(2);  // scanning
    HANDLE snap = CreateToolhelp32Snapshot(0x4, 0);
    if (snap == INVALID_HANDLE_VALUE) { shm_write_stage(9); return 0; }
    THREADENTRY32 te; te.dwSize = sizeof(te);
    HANDLE th[512];
    int nth = 0;
    DWORD pid = GetCurrentProcessId();
    DWORD mytid = GetCurrentThreadId();
    if (Thread32First(snap, &te)) {
        do {
            if (te.th32OwnerProcessID == pid && te.th32ThreadID != mytid && nth < 500) {
                HANDLE t = OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT, FALSE, te.th32ThreadID);
                if (t) { SuspendThread(t); th[nth++] = t; }
            }
        } while (Thread32Next(snap, &te));
    }
    CloseHandle(snap);
    shm_write_stage(3);  // threads suspended

    LFOUND found[32];
    int nfound = 0;
    for (int i = 0; i < nth; i++) {
        CONTEXT ctx; ctx.ContextFlags = 0x100010;
        if (!GetThreadContext(th[i], &ctx)) continue;
        unsigned long long rsp = ctx.Rsp;
        if (!readable(rsp, 0x8000)) continue;
        unsigned long long *stk = (unsigned long long *)rsp;
        for (int k = 0; k < 4096; k++) {
            unsigned long long v = stk[k];
            if (v < 0x1000000) continue;
            if (looks_like_L(v)) {
                int dup = 0;
                for (int j = 0; j < nfound; j++) if (found[j].addr == v) { dup = 1; break; }
                if (!dup && nfound < 32) {
                    found[nfound].addr = v;
                    found[nfound].g = *(unsigned long long *)(v + 0x38);
                    shm_write_L(nfound, v, found[nfound].g);
                    nfound++;
                    *(DWORD *)((char *)shm + 16) = nfound;
                }
            }
        }
    }
    shm_write_stage(4);  // done
    for (int i = 0; i < nth; i++) ResumeThread(th[i]);
    shm_write_stage(5);  // resumed, complete
    return 0;
}

static DWORD WINAPI keepalive(LPVOID p) {
    (void)p;
    int n = 0;
    while (1) {
        Sleep(15000);
        *(DWORD *)((char *)shm + 0x800) = ++n;  // heartbeat counter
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
                *(unsigned long long *)shm = 0x50524F34ULL;  // magic
                shm_write_stage(1);  // attached
            }
        }
        CreateThread(NULL, 0, finder, NULL, 0, NULL);
        CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    }
    return TRUE;
}
