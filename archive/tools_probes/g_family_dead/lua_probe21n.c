// lua_probe21n.c — int3 + VEH 合成调用（2026-11-24，用户已授权）
// 背景：SetThreadContext RIP 重定向被静默杀手检测（dry-run 实锤）；DR 寄存器被
// 内核层剥离。唯一干净通道：int3 字节 patch（1 字节，毫秒级暴露）+ 进程内 VEH。
// int3 在 c.f 入口触发：rcx=L/rsp=entry/分发寄存器全新鲜，VEH patch func/arg
// 后改 CONTEXT->Rip → 等价于分发器调了另一个函数，零帧放弃。
//
// SHM 布局（同 21m + 新增）：
//   +0x18 target_rip   重定向目标 c.f VA
//   +0x20 closure      闭包对象 VA
//   +0x28 arg          double bits
//   +0x30 state        0=idle 1=armed 2=fired
//   +0x38 bp_rip       断点地址（c.f 入口）
//   +0x40 orig_byte    被替换的原始字节（handler 自恢复）
#include <windows.h>
#include <string.h>

typedef unsigned long long u64;

#define SHM_MAGIC 0x444D4856ULL   // 'VHMD'
static void *shm = NULL;

static LONG WINAPI veh(EXCEPTION_POINTERS *ep) {
    DWORD code = ep->ExceptionRecord->ExceptionCode;
    CONTEXT *c = ep->ContextRecord;
    volatile u64 *m = (volatile u64 *)shm;
    if (!shm || m[6] != 1)                       /* state != armed */
        return EXCEPTION_CONTINUE_SEARCH;
    /* int3（0x80000003）：RIP 指向 int3 后一字节 */
    if (code == EXCEPTION_BREAKPOINT) {
        if (c->Rip != m[7] + 1)                  /* 不是我们的断点 */
            return EXCEPTION_CONTINUE_SEARCH;
    } else if (code == EXCEPTION_SINGLE_STEP) {
        if (c->Rip != m[7])
            return EXCEPTION_CONTINUE_SEARCH;
    } else {
        return EXCEPTION_CONTINUE_SEARCH;
    }
    u64 L = c->Rcx;                              /* c.f 入口：rcx = L */
    u64 ci = 0, func = 0, tt = 0;
    if (!ReadProcessMemory(GetCurrentProcess(), (LPCVOID)(L + 0x40), &ci, 8, 0) ||
        !ReadProcessMemory(GetCurrentProcess(), (LPCVOID)(ci + 8), &func, 8, 0) ||
        !ReadProcessMemory(GetCurrentProcess(), (LPCVOID)(func + 8), &tt, 8, 0) ||
        (tt & 0xFF) != 6)
        return EXCEPTION_CONTINUE_SEARCH;
    u64 tv_func[3] = { m[4], 6, 0 };
    u64 tv_arg[3]  = { m[5], 3, 0 };
    SIZE_T w;
    WriteProcessMemory(GetCurrentProcess(), (LPVOID)func, tv_func, 24, &w);
    WriteProcessMemory(GetCurrentProcess(), (LPVOID)(func + 24), tv_arg, 24, &w);
    /* 自恢复原始字节（int3 → orig） */
    unsigned char ob = (unsigned char)m[8];
    WriteProcessMemory(GetCurrentProcess(), (LPVOID)m[7], &ob, 1, &w);
    c->Rip = m[3];                               /* 重定向到目标 c.f */
    m[6] = 2;                                    /* state = fired */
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
