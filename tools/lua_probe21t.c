// lua_probe21t.c — 21s + 回写自身视图地址（+0x70），支持在共享内存构造 TString
#include <windows.h>
#include <string.h>

typedef unsigned long long u64;
#define SHM_MAGIC 0x444D4856ULL

static volatile u64 *g_shm = NULL;

static void lazy_init(void) {
    if (g_shm) return;
    HANDLE m = OpenFileMappingW(FILE_MAP_ALL_ACCESS, FALSE, L"Local\PB21S");
    if (!m) return;
    g_shm = (volatile u64 *)MapViewOfFile(m, FILE_MAP_ALL_ACCESS, 0, 0, 0x1000);
    if (g_shm) g_shm[14] = (u64)g_shm;      /* +0x70：本进程视图地址 */
}

static void do_call(void) {
    volatile u64 *m = g_shm;
    m[6] = 3;
    u64 L = m[10], fn = m[3], arg = m[5];
    u64 saved_slots[6];
    u64 saved_top = 0, saved_ci = 0;
    if (m[9] == 1) {
        u64 *Lp = (u64 *)L;
        u64 top = Lp[5];
        u64 ci0 = Lp[8];
        memcpy(saved_slots, (void *)top, 48);
        saved_top = top;
        saved_ci = ci0;
        u64 tv_func[3] = { m[12], 6, 0 };
        u64 tv_arg[3]  = { arg, m[13], 0 };   /* tt 从 +0x68 读 */
        memcpy((void *)top, tv_func, 24);
        memcpy((void *)(top + 24), tv_arg, 24);
        Lp[5] = top + 48;
        static u64 fake_ci[7];
        memcpy(fake_ci, (void *)ci0, 0x38);
        fake_ci[1] = top;
        Lp[8] = (u64)fake_ci;
        int st = ((int (*)(u64, u64, u64))fn)(L, 0, 0);
        m[11] = (u64)(int)st;
        /* 捕获返回值：C 函数 push 的第一个结果在 top+48（还原前） */
        memcpy((void *)&m[14], (void *)(top + 48), 24);
        Lp[8] = saved_ci;
        Lp[5] = saved_top;
        memcpy((void *)top, saved_slots, 48);
    } else {
        int st = ((int (*)(u64, u64, u64))fn)(L, arg, 0);
        m[11] = (u64)(int)st;
    }
    m[6] = 2;
}

__declspec(dllexport) LRESULT CALLBACK msg_hook(int code, WPARAM wp, LPARAM lp) {
    if (code >= 0) {
        lazy_init();
        if (g_shm && g_shm[6] == 1) do_call();
    }
    return CallNextHookEx(NULL, code, wp, lp);
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
