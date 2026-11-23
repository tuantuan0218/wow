// lua_probe21m.c — VEH + DR 硬件断点版合成调用（2026-11-24）
// 背景：c.f patch 被 3-6min 延迟检测（增量 31）；外部 SetThreadContext 重定向
// 中途放弃帧 → 异步杀手静默杀（增量 32 补三次实锤）。唯一干净入口 = 函数入口边界。
// 方案：DR0 执行断点打在 UnitHealth_C 入口（int1 时 rcx=L/rsp=entry/分发寄存器
// 全新鲜），VEH 内 patch func 槽+arg1 后改 RIP → 等价于分发器调了另一个函数。
// 与 21k 的 tap 机制完全独立，不含任何 hook/tap 代码。
//
// SHM 布局：
//   +0x00 magic 'VHMD' | +0x04 ver 21
//   +0x10 cmd（未用，保留）
//   +0x18 target_rip   要重定向到的 c.f VA
//   +0x20 closure      闭包对象 VA
//   +0x28 arg          double bits
//   +0x30 state        0=idle 1=armed 2=fired
//   +0x38 bp_rip       断点地址（DR0，校验用）
#include <windows.h>
#include <string.h>

typedef unsigned long long u64;

#define SHM_MAGIC 0x444D4856ULL   // 'VHMD'
static void *shm = NULL;

static LONG WINAPI veh(EXCEPTION_POINTERS *ep) {
    if (ep->ExceptionRecord->ExceptionCode != EXCEPTION_SINGLE_STEP)
        return EXCEPTION_CONTINUE_SEARCH;
    CONTEXT *c = ep->ContextRecord;
    volatile u64 *m = (volatile u64 *)shm;
    if (!shm || m[6] != 1)                 /* state != armed */
        return EXCEPTION_CONTINUE_SEARCH;
    if (c->Rip != m[7])                    /* 不是我们的断点地址 */
        return EXCEPTION_CONTINUE_SEARCH;
    u64 L = c->Rcx;                        /* c.f 入口分发新鲜：rcx = L */
    u64 ci = 0, func = 0, tt = 0;
    if (!ReadProcessMemory(GetCurrentProcess(), (LPCVOID)(L + 0x40), &ci, 8, 0) ||
        !ReadProcessMemory(GetCurrentProcess(), (LPCVOID)(ci + 8), &func, 8, 0) ||
        !ReadProcessMemory(GetCurrentProcess(), (LPCVOID)(func + 8), &tt, 8, 0) ||
        (tt & 0xFF) != 6)
        return EXCEPTION_CONTINUE_SEARCH;
    /* patch func 槽 + arg1 槽（TValue 24B: v@0 tt@8 x@0x10） */
    u64 tv_func[3] = { m[4], 6, 0 };
    u64 tv_arg[3]  = { m[5], 3, 0 };
    SIZE_T w;
    WriteProcessMemory(GetCurrentProcess(), (LPVOID)func, tv_func, 24, &w);
    WriteProcessMemory(GetCurrentProcess(), (LPVOID)(func + 24), tv_arg, 24, &w);
    c->Rip = m[3];                         /* 重定向到目标 c.f */
    c->Dr7 = 0;                            /* one-shot：关断点 */
    m[6] = 2;                              /* state = fired */
    return EXCEPTION_CONTINUE_EXECUTION;
}

__declspec(dllexport) void GetT0(void) { }

__declspec(dllexport) u64 Init(u64 shm_va) {
    shm = (void *)shm_va;
    if (!shm) return 1;
    memset(shm, 0, 0x1000);
    *(u64 *)shm = SHM_MAGIC;
    *(unsigned int *)((char *)shm + 4) = 21;
    AddVectoredExceptionHandler(1, veh);
    return 0;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
