// lua_probe21e.c - 21d 三处硬化（2026-11-24，第五崩后）
// 基于 lua_probe21.c（=21d 源）。变更：
//  ① 直调模式 fn 映像域校验：fn 必须 ∈ Wow.exe 映像（Init 时 GetModuleHandle(NULL)
//     解析 SizeOfImage）。第五崩教训：驱动侧误传 RVA（近 NULL）也会被直调。
//  ② 返回值保存全 64 位 rax（21d 截 32 位——getter 类函数返回指针时丢失高位）。
//  ③ 双参数注入：+0x1160 = ARG2（double bits），非 0 时注入 arg2 为 number TValue
//     （CastSpell(index, book)：number 自动转 string，走 lua_tolstring 安全路径）。
// 其余与 21d 逐字节一致。
#include <windows.h>
#include <string.h>

#define SHM_SIZE 0x100000
static void *shm = NULL;
typedef unsigned long long u64;
typedef unsigned int u32;

static u64 wow_base = 0, wow_size = 0;   // Wow.exe 映像域（Init 时填充）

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
    if (g_isvm) {
        // 21h 诊断严格门：链 = ci=[L+0x40] → func=[ci+8] → fv=[func] → cf=[fv+0x30]。
        // 门失败时把 {L,ci,func,fv,cf,gadget} 记入诊断环（+0x1300，16 组）——
        // #8 教训：不能只猜层级，要看断在哪环。gate 计数 +0x1180/+0x1188。
        u64 ci2 = 0, func2 = 0, fv = 0, cf = 0;
        u64 gadget = *(u64 *)(m + 0xC0);
        int ok = safe_q(L + 0x40, &ci2) && ci2 && safe_q(ci2 + 8, &func2) && func2
                 && safe_q(func2, &fv) && fv && safe_q(fv + 0x30, &cf) && cf == gadget;
        u64 *GC_ = (u64 *)((char *)shm + 0x1180);
        if (ok) {
            GC_[0] += 1;               // gate_pass
        } else {
            GC_[1] += 1;               // gate_fail
            u64 *R = (u64 *)((char *)shm + 0x1300);
            int gi = (int)(GC_[1] & 15) * 6;
            R[gi] = L; R[gi + 1] = ci2; R[gi + 2] = func2;
            R[gi + 3] = fv; R[gi + 4] = cf; R[gi + 5] = gadget;
        }
        if (!ok) g_isvm = 0;
    }
    u64 orig_plain = *(u64 *)(m + 0x08);
    u64 orig_vm    = *(u64 *)(m + 0xB8);
    // 21i 路由修正（今日 #8/#9/#10 归一）：orig_plain 是冷槽旧值（stub），与被
    // patch 函数语义无关。凡调被 patch 闭包/表条目者都期望原 CF——一律回
    // orig_vm。verify_L+严格门只决定计数与泵消费，不决定路由。
    u64 orig = orig_vm ? orig_vm : orig_plain;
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
            if (sched_va & 1) {
                // 直调模式：fn=API c.f（映像内）+ 映像域校验（21e 新增）
                if (!wow_size || fn < wow_base || fn >= wow_base + wow_size) {
                    result = 3;            // 拒：fn 不在映像内
                } else {
                    u64 saved_top = 0, cur_top = 0;
                    u64 argbase = 0, st;
                    unsigned char saved_arg[24] = {0};
                    safe_q(L + 0x28, &saved_top);
                    unsigned char saved_arg2[24] = {0};
                    int injected = 0, injected2 = 0;
                    u64 *P2 = (u64 *)((char *)shm + 0x1160);
                    // 21f 预调用日志（+0x1200）：崩后驱动侧可读最后现场
                    u64 *LOG = (u64 *)((char *)shm + 0x1200);
                    LOG[0] = L; LOG[1] = 0;
                    safe_q(L + 0x40, &LOG[1]);
                    safe_q(L + 0x30, &argbase);
                    LOG[2] = argbase;
                    if (arg && argbase && in_range(argbase)
                        && safe_read(argbase, saved_arg, 24)) {
                        double dv = (double)(long long)arg;
                        u64 bits;
                        memcpy(&bits, &dv, 8);
                        u64 tv[2] = {bits, 3};      // v + tt(u32)+pad(u32)
                        SIZE_T w = 0;
                        WriteProcessMemory(GetCurrentProcess(), (LPVOID)argbase,
                                           tv, 16, &w);
                        injected = 1;
                    }
                    // 21e ③：ARG2（+0x1160）非 0 → 注入 arg2 为 number TValue
                    if (*P2 && argbase && in_range(argbase)
                        && safe_read(argbase + 24, saved_arg2, 24)) {
                        u64 tv2[2] = {*P2, 3};
                        SIZE_T w = 0;
                        WriteProcessMemory(GetCurrentProcess(), (LPVOID)(argbase + 24),
                                           tv2, 16, &w);
                        injected2 = 1;
                    }
                    LOG[3] = (injected ? 1 : 0) | (injected2 ? 2 : 0);
                    LOG[4] = fn;
                    *(u64 *)((char *)shm + 0x1040) += 1;   // exec_cnt 先记（崩前可见）
                    st = ((u64 (*)(u64))fn)(L);
                    if (injected) {
                        SIZE_T w = 0;
                        WriteProcessMemory(GetCurrentProcess(), (LPVOID)argbase,
                                           saved_arg, 24, &w);   // 24B 全量还原
                    }
                    if (injected2) {
                        SIZE_T w = 0;
                        WriteProcessMemory(GetCurrentProcess(), (LPVOID)(argbase + 24),
                                           saved_arg2, 24, &w);
                    }
                    safe_q(L + 0x28, &cur_top);
                    if (cur_top != saved_top) {
                        SIZE_T w = 0;
                        WriteProcessMemory(GetCurrentProcess(), (LPVOID)(L + 0x28),
                                           &saved_top, 8, &w);
                    }
                    *(u64 *)((char *)shm + 0x1038) = st;   // 21e ②：全 64 位 rax
                    result = (st == 0) ? 1 : 2;
                }
            } else if (sched_va && in_range(fn)) {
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
            memset(P, 0, 0x168);   // 含 ARG2（+0x1160）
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
    // 21e ①：Wow.exe 映像域（直调模式 fn 校验用）
    {
        HMODULE wow = GetModuleHandle(NULL);
        IMAGE_NT_HEADERS *nth;
        if (wow) {
            nth = (IMAGE_NT_HEADERS *)((char *)wow + ((IMAGE_DOS_HEADER *)wow)->e_lfanew);
            wow_base = (u64)wow;
            wow_size = nth->OptionalHeader.SizeOfImage;
        }
    }
    memset(shm, 0, SHM_SIZE);
    *(u64 *)shm = 0x50524F44ULL;             // 'PROD'
    *(u32 *)((char *)shm + 0x04) = 21;       // 版本号
    CreateThread(NULL, 0, executor, NULL, 0, NULL);
    CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    return 0;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
