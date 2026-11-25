// lua_probe21s.c — WH_GETMESSAGE 完整合成调用通道（2026-11-24，用户已授权方向）
// 架构（已实证）：Python 侧 SetWindowsHookEx 外布钩 → Windows 自动注入本 DLL →
// Python PostMessage 泵消息 → msg_hook 在主线程执行 → 读命名共享内存参数 →
// 调 scheduler(L, fn, arg) → 写回结果。
// mode 0：0 参直调（无帧手术）。mode 1：帧手术 + 1 参（CastSpellByID 用）。
//
// 命名共享内存 'Local\PB21S'（Python 创建，DLL 打开）：
//   +0x18 fn        调度器 fn（映像内 c.f VA）
//   +0x28 arg       double bits（mode 1 的 spellID）
//   +0x30 state     0=idle 1=armed 2=fired 3=busy
//   +0x48 mode      0=直调 1=帧手术
//   +0x50 L         lua_State
//   +0x58 result    scheduler eax
//   +0x60 closure   mode 1 用：闭包对象 VA
#include <windows.h>
#include <string.h>

typedef unsigned long long u64;
#define SHM_MAGIC 0x444D4856ULL

static volatile u64 *g_shm = NULL;
static HHOOK g_hook = NULL;
static int g_sched_rva_done = 0;

static void lazy_init(void) {
    if (g_shm) return;
    HANDLE m = OpenFileMappingW(FILE_MAP_ALL_ACCESS, FALSE, L"Local\\PB21S");
    if (!m) return;
    g_shm = (volatile u64 *)MapViewOfFile(m, FILE_MAP_ALL_ACCESS, 0, 0, 0x1000);
}

static void do_call(void) {
    volatile u64 *m = g_shm;
    m[6] = 3;                                    /* busy */
    u64 L = m[10], fn = m[3], arg = m[5];
    u64 saved_slots[6] = {0, 0, 0, 0, 0, 0};
    u64 saved_top = 0, saved_ci = 0;
    if (m[9] == 1) {
        /* 帧手术：func TValue + arg TValue 写在 L->top，fake ci */
        u64 *Lp = (u64 *)L;
        u64 top = Lp[5];                         /* L+0x28 top */
        u64 ci0 = Lp[8];                         /* L+0x40 ci */
        memcpy(saved_slots, (void *)top, 48);
        saved_top = top;
        saved_ci = ci0;
        u64 tv_func[3] = { m[12], 6, 0 };        /* closure */
        u64 tv_arg[3]  = { arg, 3, 0 };
        memcpy((void *)top, tv_func, 24);
        memcpy((void *)(top + 24), tv_arg, 24);
        Lp[5] = top + 48;
        static u64 fake_ci[7];                   /* 0x38B */
        memcpy(fake_ci, (void *)ci0, 0x38);
        fake_ci[1] = top;                        /* func 槽 */
        Lp[8] = (u64)fake_ci;
        int st = ((int (*)(u64, u64, u64))fn)(L, 0, 0);
        m[11] = (u64)(int)st;
        Lp[8] = saved_ci;
        Lp[5] = saved_top;
        memcpy((void *)top, saved_slots, 48);
    } else {
        int st = ((int (*)(u64, u64, u64))fn)(L, arg, 0);
        m[11] = (u64)(int)st;
    }
    m[6] = 2;                                    /* fired */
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
