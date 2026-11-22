// lua_probe7b.c - generic in-process memory command executor
// Shared memory protocol (Global\PBProbe6Shm, 0x2000 bytes):
//   [0x00] magic 0x50524F36
//   [0x08] heartbeat (u32, +1 per 10s)
//   [0x10] cmd (u32): 1=read memory
//   [0x18] arg_addr (u64)
//   [0x20] arg_len (u64, max 0x800)
//   [0x28] status (u32): 0=idle 1=busy 2=done 3=error
//   [0x30..0x830] result data (2KB)
//   [0x830] result_len (u64)
//   [0x840] probe L-candidates from boot scan (A/B/C first hits)
#include <windows.h>
#include <stdio.h>
#include <tlhelp32.h>
#include <string.h>

#define SHM_NAME "Global\\PBProbe6Shm"
#define SHM_SIZE 0x2000
static void *shm = NULL;


static int safe_read(unsigned long long addr, void *buf, unsigned long long size) {
    SIZE_T got = 0;
    HANDLE self = GetCurrentProcess();
    if (!ReadProcessMemory(self, (LPCVOID)addr, buf, size, &got)) return 0;
    return got == size;
}

static int readable(unsigned long long v, unsigned long long size) {
    MEMORY_BASIC_INFORMATION mbi;
    if (!VirtualQuery((LPCVOID)v, &mbi, sizeof(mbi))) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    DWORD p = mbi.Protect;
    if (p & 0x100) return 0;  // guard
    p &= 0xFF;
    if (p == 0x00 || p == 0x01) return 0;
    return (v - (unsigned long long)mbi.BaseAddress + size) <= mbi.RegionSize;
}

static DWORD WINAPI executor(LPVOID p) {
    (void)p;
    DWORD mytid = GetCurrentThreadId();
    HANDLE snap = CreateToolhelp32Snapshot(0x4, 0);
    HANDLE th[512];
    int nth = 0;
    DWORD pid = GetCurrentProcessId();
    if (snap != INVALID_HANDLE_VALUE) {
        THREADENTRY32 te; te.dwSize = sizeof(te);
        if (Thread32First(snap, &te)) {
            do {
                if (te.th32OwnerProcessID == pid && te.th32ThreadID != mytid && nth < 500) {
                    HANDLE t = OpenThread(THREAD_SUSPEND_RESUME, FALSE, te.th32ThreadID);
                    if (t) { SuspendThread(t); th[nth++] = t; }
                }
            } while (Thread32Next(snap, &te));
        }
        CloseHandle(snap);
    }
    // threads suspended: do the boot L-scan now (same as probe5 but results to shm tail)
    shm_stage:;
    *(DWORD *)((char *)shm + 0x838) = nth;  // threads suspended count
    // boot scan: whole private memory, criteria B (no-tt) — record first 16 into 0x840+
    int nfound = 0;
    unsigned long long a = 0x10000;
    MEMORY_BASIC_INFORMATION mbi;
    while (a < 0x7FFFFFFFFFFF && nfound < 16) {
        if (!VirtualQuery((LPCVOID)a, &mbi, sizeof(mbi))) break;
        unsigned long long rbase = (unsigned long long)mbi.BaseAddress;
        unsigned long long rend = rbase + mbi.RegionSize;
        if (mbi.State == MEM_COMMIT && mbi.Type == MEM_PRIVATE && !(mbi.Protect & 0x100)) {
            DWORD pr = mbi.Protect & 0xFF;
            if (pr == 0x04 || pr == 0x40) {
                unsigned long long chunk = 0x800000;
                for (unsigned long long off = 0; off < mbi.RegionSize && nfound < 16; off += chunk) {
                    unsigned long long sz = (mbi.RegionSize - off > chunk) ? chunk : (mbi.RegionSize - off);
                    unsigned char *mem = (unsigned char *)(rbase + off);
                    unsigned long long n64 = sz / 8;
                    for (unsigned long long k = 0; k < n64 && nfound < 16; k++) {
                        unsigned long long v = ((unsigned long long *)mem)[k];
                        if (v < 0x1000000 || v > 0x7FFFFFFFFFFF || v == a) continue;
                        unsigned char dd[0x48];
                        if (!safe_read(v, dd, 0x48)) continue;
                        unsigned char tt = dd[8];  // record tt, no filter
                        unsigned long long top, base, g, ci;
                        memcpy(&top, dd + 0x28, 8);
                        memcpy(&base, dd + 0x30, 8);
                        memcpy(&g, dd + 0x38, 8);
                        memcpy(&ci, dd + 0x40, 8);
                        if (base > top || top - base > 0x1000000) continue;
                        if (base < 0x1000000 || g < 0x1000000 || ci < 0x1000000) continue;
                        if (g == v) continue;
                        if (!readable(g, 0x80)) continue;
                        unsigned long long *slot = (unsigned long long *)((char *)shm + 0x840 + nfound * 16);
                        slot[0] = v; slot[1] = g;
                        if (nfound < 200) {  // tt histogram for first 200
                            unsigned char *th = (unsigned char *)shm + 0xA00;
                            th[tt]++;
                        }
                        nfound++;
                    }
                }
            }
        }
        a = rend;
    }
    *(unsigned long long *)((char *)shm + 0x940) = nfound;  // boot L count
    // resume threads
    for (int i = 0; i < nth; i++) ResumeThread(th[i]);
    // command loop
    for (;;) {
        DWORD cmd = *(DWORD *)((char *)shm + 0x10);
        if (cmd == 1) {
            *(DWORD *)((char *)shm + 0x28) = 1;  // busy
            unsigned long long addr = *(unsigned long long *)((char *)shm + 0x18);
            unsigned long long len = *(unsigned long long *)((char *)shm + 0x20);
            if (len > 0x800) len = 0x800;
            if (safe_read(addr, (char *)shm + 0x30, len)) {
                *(unsigned long long *)((char *)shm + 0x830) = len;
                *(DWORD *)((char *)shm + 0x28) = 2;  // done
            } else {
                *(unsigned long long *)((char *)shm + 0x830) = 0;
                *(DWORD *)((char *)shm + 0x28) = 3;  // error (unreadable)
            }
            *(DWORD *)((char *)shm + 0x10) = 0;  // cmd consumed
        }
        Sleep(50);
    }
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
                *(unsigned long long *)shm = 0x50524F36ULL;
            }
        }
        CreateThread(NULL, 0, executor, NULL, 0, NULL);
        CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    }
    return TRUE;
}
