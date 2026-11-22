// lua_probe10.c - in-process thread context + stack capturer
// Shared memory protocol (Global\PBProbe10Shm, SHM_SIZE bytes):
//   [0x00] magic 0x50524F3A
//   [0x08] heartbeat (u32, +1 per 10s)
//   [0x10] cmd (u32): 2=capture all threads
//   [0x28] status (u32): 0=idle 1=busy 2=done 3=error
//   [0x30] n_records (u32)
//   [0x100..] records, each:
//      +0x00 tid (u32)  +0x04 pad
//      +0x08 rip (u64)  +0x10 rsp (u64)
//      +0x18 stack_len (u64)
//      +0x20 stack bytes (up to STACK_MAX)
#include <windows.h>
#include <stdio.h>
#include <tlhelp32.h>
#include <string.h>

#define SHM_NAME "Global\\PBProbe10Shm"
#define SHM_SIZE 0x800000          // 1MB
#define STACK_MAX 0x3000           // 32KB per thread
#define MAX_THREADS 200
#define REC_SIZE (0x20 + STACK_MAX)
static void *shm = NULL;

static int safe_read(unsigned long long addr, void *buf, unsigned long long size) {
    SIZE_T got = 0;
    if (!ReadProcessMemory(GetCurrentProcess(), (LPCVOID)addr, buf, size, &got)) return 0;
    return got == size;
}

static void do_capture(void) {
    DWORD mytid = GetCurrentThreadId();
    DWORD pid = GetCurrentProcessId();
    HANDLE snap = CreateToolhelp32Snapshot(0x4, 0);
    if (snap == INVALID_HANDLE_VALUE) { *(DWORD *)((char *)shm + 0x28) = 3; return; }
    HANDLE th[MAX_THREADS];
    DWORD tids[MAX_THREADS];
    int nth = 0;
    THREADENTRY32 te; te.dwSize = sizeof(te);
    if (Thread32First(snap, &te)) {
        do {
            if (te.th32OwnerProcessID == pid && te.th32ThreadID != mytid && nth < MAX_THREADS) {
                HANDLE t = OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT | THREAD_QUERY_INFORMATION,
                                      FALSE, te.th32ThreadID);
                if (t) {
                    if (SuspendThread(t) != (DWORD)-1) { th[nth] = t; tids[nth] = te.th32ThreadID; nth++; }
                    else CloseHandle(t);
                }
            }
        } while (Thread32Next(snap, &te));
    }
    CloseHandle(snap);

    int nrec = 0;
    for (int i = 0; i < nth; i++) {
        CONTEXT ctx; memset(&ctx, 0, sizeof(ctx));
        ctx.ContextFlags = CONTEXT_CONTROL | CONTEXT_INTEGER;
        if (!GetThreadContext(th[i], &ctx)) continue;
        char *rec = (char *)shm + 0x100 + nrec * REC_SIZE;
        *(DWORD *)(rec + 0x00) = tids[i];
        *(unsigned long long *)(rec + 0x08) = ctx.Rip;
        *(unsigned long long *)(rec + 0x10) = ctx.Rsp;
        unsigned long long slen = 0;
        // read below rsp too (return addrs just above rsp are the interesting ones)
        unsigned long long start = ctx.Rsp - 0x1000;
        if (safe_read(start, rec + 0x20, STACK_MAX)) slen = STACK_MAX;
        *(unsigned long long *)(rec + 0x18) = slen;
        nrec++;
    }
    *(DWORD *)((char *)shm + 0x30) = nrec;
    for (int i = 0; i < nth; i++) { ResumeThread(th[i]); CloseHandle(th[i]); }
    *(DWORD *)((char *)shm + 0x28) = 2;
}

static DWORD WINAPI executor(LPVOID p) {
    (void)p;
    for (;;) {
        DWORD cmd = *(DWORD *)((char *)shm + 0x10);
        if (cmd == 2) {
            *(DWORD *)((char *)shm + 0x28) = 1;
            do_capture();
            *(DWORD *)((char *)shm + 0x10) = 0;
        }
        Sleep(30);
    }
    return 0;
}

static DWORD WINAPI keepalive(LPVOID p) {
    (void)p;
    int n = 0;
    while (1) {
        Sleep(10000);
        if (shm) *(DWORD *)((char *)shm + 0x08) = ++n;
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
                *(unsigned long long *)shm = 0x50524F3AULL;
            }
        }
        CreateThread(NULL, 0, executor, NULL, 0, NULL);
        CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    }
    return TRUE;
}



