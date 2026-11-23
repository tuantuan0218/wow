// lua_probe21q.c — WH_GETMESSAGE 消息钩子通道测试（2026-11-24，用户已授权方向）
// 钩子回调在主线程消息分发时执行（内核管理），验证能否获得主线程执行权。
// 导出 msg_hook；g_fired 计数供外部 RPM 读取。
#include <windows.h>

__declspec(dllexport) volatile unsigned long long g_fired = 0;
__declspec(dllexport) volatile unsigned long long g_tid = 0;

__declspec(dllexport) LRESULT CALLBACK msg_hook(int code, WPARAM wp, LPARAM lp) {
    if (code >= 0) {
        g_fired++;
        g_tid = (unsigned long long)GetCurrentThreadId();
    }
    return CallNextHookEx(NULL, code, wp, lp);
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
