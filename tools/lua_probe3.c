// lua_probe3.c - spawn-time injected probe: waits for Lua VM init, finds L via in-process stack scan
#include <windows.h>
#include <stdio.h>
#include <tlhelp32.h>

static char LOG[] = "D:\\tdsh\\wow\\tools\\probe3_log.txt";

static void wlog(const char *text) {
    HANDLE hf = CreateFileA("D:\\tdsh\\wow\\tools\\probe3_log.txt", FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_ALWAYS, 0, NULL);
    if (hf != INVALID_HANDLE_VALUE) {
        DWORD written = 0;
        char pre[64];
        int pl = snprintf(pre, sizeof pre, "[%lu] ", (unsigned long)GetCurrentThreadId());
        WriteFile(hf, pre, pl, &written, NULL);
        WriteFile(hf, text, (DWORD)strlen(text), &written, NULL);
        WriteFile(hf, "\r\n", 2, &written, NULL);
        CloseHandle(hf);
    }
}
static void wlog_crt(const char *text) {
    FILE *f = fopen(LOG, "a");
    if (f) { fprintf(f, "%lu %s\n", (unsigned long)GetCurrentThreadId(), text); fclose(f); }
}

static int readable(unsigned long long v, unsigned long long size) {
    MEMORY_BASIC_INFORMATION mbi;
    if (!VirtualQuery((LPCVOID)v, &mbi, sizeof(mbi))) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    DWORD protect = mbi.Protect & 0xFF;
    if (protect == 0x01 || protect == 0x00) return 0;  // NOACCESS
    return (v - (unsigned long long)mbi.BaseAddress + size) <= mbi.RegionSize;
}

static int looks_like_L(unsigned long long v) {
    if (!readable(v, 0x48)) return 0;
    unsigned char tt = *(unsigned char *)(v + 8);
    if (tt != 8) return 0;
    unsigned long long top = *(unsigned long long *)(v + 0x28);
    unsigned long long base = *(unsigned long long *)(v + 0x30);
    unsigned long long g = *(unsigned long long *)(v + 0x38);
    if (base > top || top - base > 0x20000) return 0;
    if (base < 0x1000000 || g < 0x1000000) return 0;
    if (g == v) return 0;
    return 1;
}

typedef struct { unsigned long long addr; unsigned long long g; } LFOUND;

static DWORD WINAPI finder(LPVOID p) {
    (void)p;
    wlog("finder up, waiting 25s for game init...");
    Sleep(25000);
    wlog("begin in-process stack scan");
    HANDLE th[512];
    int nth = 0;
    DWORD pid = GetCurrentProcessId();
    DWORD mytid = GetCurrentThreadId();
    HANDLE snap = CreateToolhelp32Snapshot(0x4, 0);
    if (snap == INVALID_HANDLE_VALUE) { wlog("snap fail"); return 0; }
    THREADENTRY32 te; te.dwSize = sizeof(te);
    if (Thread32First(snap, &te)) {
        do {
            if (te.th32OwnerProcessID == pid && te.th32ThreadID != mytid && nth < 500) {
                HANDLE t = OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT, FALSE, te.th32ThreadID);
                if (t) { SuspendThread(t); th[nth++] = t; }
            }
        } while (Thread32Next(snap, &te));
    }
    CloseHandle(snap);
    wlog("threads suspended");
    char buf[128];
    snprintf(buf, sizeof buf, "suspended %d threads", nth);
    wlog(buf);

    LFOUND found[64];
    int nfound = 0;
    for (int i = 0; i < nth; i++) {
        CONTEXT ctx; ctx.ContextFlags = 0x100000 | 0x10;
        if (!GetThreadContext(th[i], &ctx)) continue;
        unsigned long long rsp = ctx.Rsp;
        if (!readable(rsp, 0x10000)) continue;
        unsigned long long *stk = (unsigned long long *)rsp;
        for (int k = 0; k < 8192; k++) {
            unsigned long long v = stk[k];
            if (v < 0x1000000) continue;
            if (looks_like_L(v)) {
                int dup = 0;
                for (int j = 0; j < nfound; j++) if (found[j].addr == v) { dup = 1; break; }
                if (!dup && nfound < 64) {
                    found[nfound].addr = v;
                    found[nfound].g = *(unsigned long long *)(v + 0x38);
                    nfound++;
                }
            }
        }
    }
    snprintf(buf, sizeof buf, "scan done, %d L candidates", nfound);
    wlog(buf);

    FILE *f = fopen("D:\\tdsh\\wow\\tools\\lstate_found3.json", "w");
    if (f) {
        fprintf(f, "[\n");
        for (int i = 0; i < nfound; i++)
            fprintf(f, "  {\"L\": \"0x%llx\", \"G\": \"0x%llx\"}%s\n",
                    found[i].addr, found[i].g, i < nfound - 1 ? "," : "");
        fprintf(f, "]\n");
        fclose(f);
    }
    wlog("lstate_found3.json written");
    for (int i = 0; i < nth; i++) ResumeThread(th[i]);
    wlog("threads resumed, finder done");
    return 0;
}

static DWORD WINAPI keepalive(LPVOID p) {
    (void)p;
    int n = 0;
    char buf[96];
    while (1) {
        Sleep(30000);
        snprintf(buf, sizeof buf, "heartbeat %d", ++n);
        wlog(buf);
    }
    return 0;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(mod);
        wlog("=== ATTACH (spawn-time injection) ===");
        CreateThread(NULL, 0, finder, NULL, 0, NULL);
        CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    }
    return TRUE;
}

