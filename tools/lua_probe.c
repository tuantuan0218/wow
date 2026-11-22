// lua_probe.c - hook-injected probe for WoW Lua VM
// Modes (via dll_cfg.txt "<L_hex> <pushcc_hex> <callk_hex>"):
//   L=0 -> channel test only (safe): writes inject_ok.txt + channel_ok.txt
//   L!=0 -> lua_pushcclosure(L, my_func, 0) + lua_callk -> writes lua_hello.txt
#include <windows.h>
#include <stdio.h>

typedef int (*lua_CFunction)(void *L);
typedef void (*pushcclosure_t)(void *L, lua_CFunction fn, int n);
typedef void (*callk_t)(void *L, int nargs, int nresults, long long ctx, lua_CFunction k);

static pushcclosure_t lua_pushcclosure;
static callk_t lua_callk;
static void *g_L;

static void wfile(const char *path, const char *text) {
    FILE *f = fopen(path, "a");
    if (f) { fprintf(f, "%s", text); fclose(f); }
}

static int my_func(void *L) {
    char buf[256];
    snprintf(buf, sizeof buf, "HELLO FROM INSIDE LUA VM L=%p tid=%lu\n", L, GetCurrentThreadId());
    wfile("D:\\tdsh\\wow\\tools\\lua_hello.txt", buf);
    return 0;
}

static DWORD WINAPI worker(LPVOID p) {
    (void)p;
    Sleep(800);
    if (g_L == 0) {
        wfile("D:\\tdsh\\wow\\tools\\channel_ok.txt", "channel test: DLL runs inside game, thread alive\n");
        return 0;
    }
    wfile("D:\\tdsh\\wow\\tools\\lua_test_start.txt", "lua test begin\n");
    lua_pushcclosure(g_L, my_func, 0);
    lua_callk(g_L, 0, 0, 0, NULL);
    wfile("D:\\tdsh\\wow\\tools\\lua_probe_done.txt", "pushcclosure+callk completed\n");
    return 0;
}

static unsigned long long parse_hex(const char *s) {
    return strtoull(s, NULL, 16);
}

__declspec(dllexport) long long __stdcall hookproc(int code, unsigned long long wparam, long long lparam) {
    return CallNextHookEx(NULL, code, (WPARAM)wparam, (LPARAM)lparam);
}

static char cfg_buf[256];

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        char info[128];
        snprintf(info, sizeof info, "inject event pid=%lu tid=%lu\n", GetCurrentProcessId(), GetCurrentThreadId());
        wfile("D:\\tdsh\\wow\\tools\\inject_ok.txt", info);
        FILE *f = fopen("D:\\tdsh\\wow\\tools\\dll_cfg.txt", "r");
        if (f) {
            char l1[64] = "0", l2[64] = "0", l3[64] = "0";
            if (fscanf(f, "%63s %63s %63s", l1, l2, l3) == 3) {
                g_L = (void *)parse_hex(l1);
                lua_pushcclosure = (pushcclosure_t)parse_hex(l2);
                lua_callk = (callk_t)parse_hex(l3);
            }
            fclose(f);
        }
        CreateThread(NULL, 0, worker, NULL, 0, NULL);
    }
    return TRUE;
}
