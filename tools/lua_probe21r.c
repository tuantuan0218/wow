// lua_probe21r.c — WH_GETMESSAGE 合成调用通道（2026-11-24，用户已授权方向）
// 突破：msg_hook_test 实证钩子回调在游戏主线程执行（g_fired=1）。
// 本 DLL：Init 时布 WH_GETMESSAGE 钩子（钩自己主线程），armed 时在回调内
// 直接调 scheduler(L, fn, arg)（fn=映像内 c.f），结果写 shm。
// 零 SetThreadContext / 零外来线程 / 零 patch。
//
// SHM：
//   +0x18 fn      调度器 fn（映像内 c.f VA）
//   +0x28 arg     fn 第二参
//   +0x30 state   0=idle 1=armed 2=fired 3=busy
//   +0x50 L       lua_State
//   +0x58 result  scheduler eax
//   +0x60 main_tid 主线程 TID（Init 时布钩用）
#include <windows.h>
#include <string.h>

typedef unsigned long long u64;
#define SHM_MAGIC 0x444D4856ULL
static void *shm = NULL;
static HHOOK g_hook = NULL;
static HMODULE g_self = NULL;

__declspec(dllexport) LRESULT CALLBACK msg_hook(int code, WPARAM wp, LPARAM lp) {
    if (code >= 0 && shm) {
        volatile u64 *m = (volatile u64 *)shm;
        if (m[6] == 1) {                       /* armed */
            m[6] = 3;                          /* busy（防重入）*/
            u64 L = m[10], fn = m[3], arg = m[5];
            int st = ((int (*)(u64, u64, u64))fn)(L, arg, 0);
            m[11] = (u64)(int)st;
            m[6] = 2;                          /* fired */
        }
    }
    return CallNextHookEx(NULL, code, wp, lp);
}

__declspec(dllexport) u64 Init(u64 shm_va) {
    shm = (void *)shm_va;
    if (!shm) return 1;
    memset(shm, 0, 0x1000);
    *(u64 *)shm = SHM_MAGIC;
    *(unsigned int *)((char *)shm + 4) = 21;
    if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS |
                            GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                            (LPCWSTR)&msg_hook, &g_self))
        return 2;
    u64 tid = *(volatile u64 *)((char *)shm + 0x60);
    g_hook = SetWindowsHookExW(WH_GETMESSAGE, msg_hook, g_self, (DWORD)tid);
    return g_hook ? 0 : 3;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
