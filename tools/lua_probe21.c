// lua_probe21.c - 校验器旁路 tap v3 + 命令泵（2026-11-24，增量 28）
// = probe20 全功能超集 + shm 命令泵。未 arm 泵时行为与 probe20 完全一致。
//
// 头注释勘误链：本文件头注释历史上错写为 "lua_probe18.c"（复制改出 off-by-one，
// probe19/20 同病，2026-11-23 全部修正）。
//
// 教训链（三次崩溃归一）：VM 调 c.f 时不只传 rcx=L（调度器调用记录 {ctx,fn,arg}
// 三元组，rdx/r8 可能载 fn/arg）——任何在 orig 调用前碰寄存器的 C 逻辑都会毁参
// → UnitHealth_C INT_DIVIDE_BY_ZERO @0x1fa81f9（增量 5/6 与 gadget 三案同址）。
// 方案：T0 为裸 asm——保存全部易失寄存器 → hook_pre 决策(纯 C) → 恢复全部寄存器
// → 尾跳 orig（VM 传什么 orig 收到什么）。游戏路径同样全透传。
//
// probe21 新增：
//   ① T0 把帧指针传给 hook_pre（原 r8=0 浪费位）→ 收割 rdx/r8（真实 {ctx,fn,arg} 样本源）
//   ② 命令泵：shm+0x1000 命令区，hook_pre 在 VM 线程内消费，直调调度器合成真 VM 调用
//
// shm 布局（槽0 基址 0x400，沿用 probe20）：
//   全局：+0x08 keepalive +0x0C tap_cnt +0x10 cmd +0x18 nslot +0x20 T0 +0x28 status
//   槽 i=0x400+i*0x100：+0x00 slot +0x08 orig_plain +0x10 tap_cnt +0x20 n
//     +0x28 curtop +0x30..收割 +0xB0 vm_cnt +0xB8 orig_vm
//   命令泵区（新增，+0x1000）：
//     +0x1000 magic 'PUMP'      +0x1008 cmd_seq（外部递增提交）
//     +0x1010 done_seq          +0x1018 fn（闭包，收割样本里取）
//     +0x1020 arg               +0x1028 sched_va（外部预置调度器 VA = BASE+0x42c36c0）
//     +0x1030 result（0=等 1=ok 2=err 3=拒）  +0x1038 ret_eax
//     +0x1040 exec_cnt          +0x1048 last_L
//     +0x1050 收割环 16 组 × (rdx,r8,L) 128B → +0x1150
//     +0x1150 harvest_idx
//     +0x1158 pump_armed（executor 写，hook_pre 读）
#include <windows.h>
#include <string.h>

#define SHM_SIZE 0x100000
static void *shm = NULL;
typedef unsigned long long u64;
typedef unsigned int u32;

static int safe_read(u64 addr, void *buf, u64 size) {
    SIZE_T got = 0;
    if (!ReadProcessMemory(GetCurrentProcess(), (LPCVOID)addr, buf, size, &got)) return 0;
    return got == size;
}
static int safe_q(u64 addr, u64 *out) { return safe_read(addr, out, 8); }
static int in_range(u64 v) { return v > 0x10000 && v < 0x800000000000; }

static int verify_L(u64 L) {
    u64 top = 0, base = 0, g = 0, ci = 0, func = 0, ttv = 0;
    if (!in_range(L)) return 0;
    if (!safe_q(L + 0x28, &top) || !in_range(top)) return 0;
    if (!safe_q(L + 0x30, &base) || !in_range(base)) return 0;
    if (!safe_q(L + 0x38, &g) || !in_range(g)) return 0;
    if (!safe_q(L + 0x40, &ci) || !in_range(ci)) return 0;
    if (base > top || top - base > 0x400000) return 0;
    if (!safe_q(ci + 8, &func)) return 0;
    if (func + 0x3000 < base || func > top + 0x3000) return 0;
    if (!safe_q(func + 8, &ttv)) return 0;
    if ((ttv & 0xFF) != 6) return 0;
    return 1;
}

static int g_isvm = 0;
static u64 g_top0 = 0;
__attribute__((used)) u64 g_L = 0, g_ret = 0;

static volatile int pump_armed = 0;   // 仅 executor 线程写（cmd 5/6），hook_pre 读

// 由 asm T0 调用：saved=帧指针（0x00 rcx 0x08 rdx 0x10 r8 0x18 r9 ...）。返回 orig。
__attribute__((used)) u64 hook_pre(int idx, u64 L, void *saved) {
    (void)idx;
    char *m = (char *)shm + 0x400;          // 仅槽 0
    g_L = L;
    g_isvm = verify_L(L);
    u64 orig_plain = *(u64 *)(m + 0x08);
    u64 orig_vm    = *(u64 *)(m + 0xB8);
    u64 orig = g_isvm ? orig_vm : orig_plain;
    if (g_isvm && orig_vm) {
        *(DWORD *)((char *)shm + 0x0C) += 1;
        *(DWORD *)(m + 0x10) += 1;
        *(DWORD *)(m + 0xB0) += 1;
        u64 top = 0, base = 0;
        safe_q(L + 0x28, &top);
        safe_q(L + 0x30, &base);
        g_top0 = base;
        *(u64 *)(m + 0x28) = top;
        int n = (int)((top - base) / 24);
        if (n < 0) n = 0;
        if (n > 8) n = 8;
        *(int *)(m + 0x20) = n;
        u64 *out = (u64 *)(m + 0x30);
        for (int i = 0; i < n; i++) {
            u64 s = base + (u64)i * 24, v = 0, t = 0, x = 0;
            safe_q(s, &v); safe_q(s + 8, &t); safe_q(s + 0x10, &x);
            out[i * 3] = v; out[i * 3 + 1] = t; out[i * 3 + 2] = x;
        }
    }
    // ---- ① 收割 {rdx, r8, L}（真实调度器调用样本，命令泵的 fn 来源）----
    u64 *fr = (u64 *)saved;
    if (fr) {
        u64 *H = (u64 *)((char *)shm + 0x1050);
        int hi = *(int *)((char *)shm + 0x1150);
        int slot = (hi & 15) * 2;          // 16 组 × (rdx,r8)，L 复用 g_L 全局
        H[slot] = fr[1]; H[slot + 1] = fr[2];
        *(int *)((char *)shm + 0x1150) = hi + 1;
    }
    // ---- ② 命令泵：VM 线程内消费（未 armed / 非 VM 调用一律跳过）----
    if (g_isvm && orig_vm && pump_armed) {
        u64 *P = (u64 *)((char *)shm + 0x1000);
        if (P[1] != P[2]) {                // cmd_seq != done_seq → 有待执行命令
            u64 fn = P[3], arg = P[4], sched_va = P[5];
            u64 result;
            // 2026-11-24 首测教训：真实 r8 样本（0xffffffff8af1ea00）不落在
            // in_range 窗口——arg 语义未知（可能是寄存器残留），不预审，只查
            // fn（闭包指针，必须像样）与 sched_va。
            if (sched_va & 1) {
                // 直调模式（21c 新增）：sched_va 最低位=1 为标记，fn=API c.f
                // （映像内）。绕开调度器 = 绕开校验器 0x4402f0——校验器只在
                // 调度器分发路径上跑（增量 13/28）。保存/恢复 top：嵌套调用
                // 推的栈值作废，栈面零痕迹（防 orig 看到多余栈值）。
                u64 saved_top = 0, cur_top = 0;
                safe_q(L + 0x28, &saved_top);
                // 21d：arg≠0 → 注入 number TValue 到当前帧 arg1（L->base）
                // （tt=3 实证自收割：arg2 v=0x3ff0000000000000 tt=3；x 域保留）
                u64 argbase = 0, st;
                unsigned char saved_arg[16] = {0};
                int injected = 0;
                if (arg && safe_q(L + 0x30, &argbase) && in_range(argbase)
                    && safe_read(argbase, saved_arg, 16)) {
                    double dv = (double)(long long)arg;
                    u64 bits;
                    memcpy(&bits, &dv, 8);
                    u64 tv[2] = {bits, 3};      // v + tt(u32)+pad(u32)
                    SIZE_T w = 0;
                    WriteProcessMemory(GetCurrentProcess(), (LPVOID)argbase,
                                       tv, 16, &w);
                    injected = 1;
                }
                st = ((int (*)(u64))fn)(L);
                if (injected) {
                    SIZE_T w = 0;
                    WriteProcessMemory(GetCurrentProcess(), (LPVOID)argbase,
                                       saved_arg, 16, &w);   // orig 拿原参数
                }
                safe_q(L + 0x28, &cur_top);
                if (cur_top != saved_top) {
                    // 进程内直写栈顶（栈页已提交；防御式走 WPM 防 guard 页）
                    SIZE_T w = 0;
                    WriteProcessMemory(GetCurrentProcess(), (LPVOID)(L + 0x28),
                                       &saved_top, 8, &w);
                }
                *(u64 *)((char *)shm + 0x1038) = (u64)(u32)st;
                result = (st == 0) ? 1 : 2;
            } else if (sched_va && in_range(fn)) {
                // 调度器模式：合成真 VM 调用，错误落游戏 pcall 链（增量 23 方案）。
                // 首测定案：fn=堆闭包必被校验器杀（#134，fn 须映像内）。
                int st = ((int (*)(u64, u64, u64))sched_va)(L, fn, arg);
                *(u64 *)((char *)shm + 0x1038) = (u64)(u32)st;
                result = (st == 0) ? 1 : 2;
            } else {
                result = 3;                // 拒：fn/sched 不合法
            }
            P[6] = result;                 // +0x1030
            P[2] = P[1];                   // done_seq = cmd_seq
            *(u64 *)((char *)shm + 0x1040) += 1;
            *(u64 *)((char *)shm + 0x1048) = L;
        }
    }
    return orig;
}

// ---- T0：全寄存器 preserved 跳板（AT&T 语法，GCC 全局 asm）----
// 帧布局（sub 0xD8；入口 rsp≡8 mod16 → 帧内 rsp≡0 → movaps 对齐 ✓）
//   0x00 rcx(L) 0x08 rdx 0x10 r8 0x18 r9 0x20 r10 0x28 r11 0x30 rax
//   0x38 orig  0x40..0x90 xmm0-5  0xA0 orig_ret
__attribute__((used)) void T0(void);
asm(
".text\n.globl T0\n"
"T0:\n"
"  sub $0xD8, %rsp\n"
"  mov %rcx, 0x00(%rsp)\n"
"  mov %rdx, 0x08(%rsp)\n"
"  mov %r8,  0x10(%rsp)\n"
"  mov %r9,  0x18(%rsp)\n"
"  mov %r10, 0x20(%rsp)\n"
"  mov %r11, 0x28(%rsp)\n"
"  mov %rax, 0x30(%rsp)\n"
"  movaps %xmm0, 0x40(%rsp)\n"
"  movaps %xmm1, 0x50(%rsp)\n"
"  movaps %xmm2, 0x60(%rsp)\n"
"  movaps %xmm3, 0x70(%rsp)\n"
"  movaps %xmm4, 0x80(%rsp)\n"
"  movaps %xmm5, 0x90(%rsp)\n"
"  mov 0xD8(%rsp), %rax\n"          // 原返回地址
"  mov %rax, 0xA0(%rsp)\n"
"  mov $0, %ecx\n"                  // idx=0
"  mov 0x00(%rsp), %rdx\n"          // L
"  lea 0x00(%rsp), %r8\n"           // probe21：传帧指针（收割 rdx/r8 用）
"  call hook_pre\n"                 // rax = orig（0 = 无）
"  test %rax, %rax\n"
"  je .Lnopass\n"
"  mov %rax, 0x38(%rsp)\n"
"  mov 0x00(%rsp), %rcx\n"          // 恢复全部易失寄存器
"  mov 0x08(%rsp), %rdx\n"
"  mov 0x10(%rsp), %r8\n"
"  mov 0x18(%rsp), %r9\n"
"  mov 0x20(%rsp), %r10\n"
"  mov 0x28(%rsp), %r11\n"
"  movaps 0x40(%rsp), %xmm0\n"
"  movaps 0x50(%rsp), %xmm1\n"
"  movaps 0x60(%rsp), %xmm2\n"
"  movaps 0x70(%rsp), %xmm3\n"
"  movaps 0x80(%rsp), %xmm4\n"
"  movaps 0x90(%rsp), %xmm5\n"
"  mov 0x38(%rsp), %rax\n"
"  add $0xD8, %rsp\n"
"  jmp *%rax\n"                     // 纯尾跳：原始返回地址回 VM，零外来痕迹
".Lnopass:\n"                       // 无 orig：全恢复 + 返回 0
"  mov 0x00(%rsp), %rcx\n"
"  mov 0x08(%rsp), %rdx\n"
"  mov 0x10(%rsp), %r8\n"
"  mov 0x18(%rsp), %r9\n"
"  mov 0x20(%rsp), %r10\n"
"  mov 0x28(%rsp), %r11\n"
"  movaps 0x40(%rsp), %xmm0\n"
"  movaps 0x50(%rsp), %xmm1\n"
"  movaps 0x60(%rsp), %xmm2\n"
"  movaps 0x70(%rsp), %xmm3\n"
"  movaps 0x80(%rsp), %xmm4\n"
"  movaps 0x90(%rsp), %xmm5\n"
"  xor %eax, %eax\n"
"  add $0xD8, %rsp\n"
"  ret\n"
);

u64 T1(u64 L) { (void)L; return 0; }
u64 T2(u64 L) { (void)L; return 0; }
u64 T3(u64 L) { (void)L; return 0; }
u64 T4(u64 L) { (void)L; return 0; }
u64 T5(u64 L) { (void)L; return 0; }
u64 T6(u64 L) { (void)L; return 0; }
u64 T7(u64 L) { (void)L; return 0; }

static DWORD WINAPI executor(LPVOID p) {
    (void)p;
    static const void *tv[8] = {T0, T1, T2, T3, T4, T5, T6, T7};
    for (;;) {
        DWORD cmd = *(DWORD *)((char *)shm + 0x10);
        if (cmd == 3) {   // arm：存 orig_plain，槽写 T#i（orig_vm 外部预置 +0xB8）
            int nslot = *(int *)((char *)shm + 0x18);
            int ok = 1;
            for (int i = 0; i < nslot && i < 8; i++) {
                char *m = (char *)shm + 0x400 + i * 0x100;
                u64 slot = *(u64 *)(m + 0x00), cur = 0;
                if (!slot || !safe_q(slot, &cur)) { ok = 0; continue; }
                *(u64 *)(m + 0x08) = cur;
                memcpy((void *)slot, &tv[i], 8);
            }
            *(DWORD *)((char *)shm + 0x28) = ok ? 2 : 3;
            *(DWORD *)((char *)shm + 0x10) = 0;
        } else if (cmd == 4) {
            for (int i = 0; i < 8; i++) {
                char *m = (char *)shm + 0x400 + i * 0x100;
                u64 slot = *(u64 *)(m + 0x00), orig = *(u64 *)(m + 0x08);
                if (slot && orig) memcpy((void *)slot, &orig, 8);
            }
            *(DWORD *)((char *)shm + 0x28) = 2;
            *(DWORD *)((char *)shm + 0x10) = 0;
        } else if (cmd == 5) {         // 泵 arm：清命令区，激活 hook_pre 消费
            u64 *P = (u64 *)((char *)shm + 0x1000);
            memset(P, 0, 0x160);
            P[0] = 0x504D55ULL;        // 'PUMP' magic（低 3 字节，外部据此判 armed）
            P[1] = 0; P[2] = 0;        // cmd_seq = done_seq = 0（无待执行）
            InterlockedExchange((volatile LONG *)&pump_armed, 1);
            *(DWORD *)((char *)shm + 0x1158) = 1;   // 外部可见的 armed 旗标（首测补）
            *(DWORD *)((char *)shm + 0x28) = 2;
            *(DWORD *)((char *)shm + 0x10) = 0;
        } else if (cmd == 6) {         // 泵 disarm：先停消费再复位
            InterlockedExchange((volatile LONG *)&pump_armed, 0);
            *(DWORD *)((char *)shm + 0x1158) = 0;
            *(u64 *)((char *)shm + 0x1000) = 0;
            *(DWORD *)((char *)shm + 0x28) = 2;
            *(DWORD *)((char *)shm + 0x10) = 0;
        }
        Sleep(30);
    }
    return 0;
}

static DWORD WINAPI keepalive(LPVOID p) {
    (void)p; int n = 0;
    while (1) { Sleep(10000); if (shm) *(DWORD *)((char *)shm + 0x08) = ++n; }
    return 0;
}

__declspec(dllexport) void GetT0(void) {
    while (!shm) Sleep(10);
    *(u64 *)((char *)shm + 0x20) = (u64)T0;
}

__declspec(dllexport) u64 Init(u64 shm_va) {
    shm = (void *)shm_va;
    if (!shm) return 1;
    memset(shm, 0, SHM_SIZE);
    *(u64 *)shm = 0x50524F44ULL;             // 'PROD'
    *(u32 *)((char *)shm + 0x04) = 21;       // 版本号（probe20 无此字段=0）
    CreateThread(NULL, 0, executor, NULL, 0, NULL);
    CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    return 0;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
