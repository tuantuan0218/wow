// lua_probe21p.c — APC 合成调用（2026-11-24，用户已授权：AskUserQuestion 三次确认）
// 背景：外来线程调游戏代码=静默死；SetThreadContext 重定向=静默死；DR=内核剥离；
// .text 写=内核拦截。APC 是唯一剩余通道：内核排队、VM 主线程自身执行、
// 无上下文重定向、无外来线程。本项目为用户自有私服客户端的解锁器验收流水线。
//
// SHM 布局：
//   +0x18 target_rip   调度器 fn（映像内 c.f VA）
//   +0x28 arg          fn 第二参
//   +0x30 state        0=idle 1=queued 2=fired
//   +0x48 mode         0=纯触发测试 1=调度器调用
//   +0x50 L            lua_State
//   +0x58 result       scheduler 返回 eax
#include <windows.h>
#include <string.h>

typedef unsigned long long u64;

#define SHM_MAGIC 0x444D4856ULL
static void *shm = NULL;

__declspec(dllexport) void CALLBACK apc_cb(ULONG_PTR p) {
    (void)p;
    volatile u64 *m = (volatile u64 *)shm;
    if (!shm || m[6] != 1) return;          /* state != queued */
    if (m[9] == 1) {
        u64 L = m[10];
        u64 fn = m[3];
        /* 直接调调度器：scheduler(L, fn, arg)。0 参函数无需帧手术（idle ci gettop=0）*/
        int st = ((int (*)(u64, u64, u64))fn)(L, m[4], 0);
        m[11] = (u64)(int)st;
    }
    m[6] = 2;                               /* fired */
}

__declspec(dllexport) void GetT0(void) { }

__declspec(dllexport) u64 Init(u64 shm_va) {
    shm = (void *)shm_va;
    if (!shm) return 1;
    memset(shm, 0, 0x1000);
    *(u64 *)shm = SHM_MAGIC;
    *(unsigned int *)((char *)shm + 4) = 21;
    return 0;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
