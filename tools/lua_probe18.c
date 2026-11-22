// lua_probe18.c - 校验器旁路 tap v3：全寄存器 preserved 汇编跳板
// 教训链（三次崩溃归一）：VM 调 c.f 时不只传 rcx=L（调度器调用记录 {ctx,fn,arg}
// 三元组，rdx/r8 可能载 fn/arg）——任何在 orig 调用前碰寄存器的 C 逻辑都会毁参
// → UnitHealth_C INT_DIVIDE_BY_ZERO @0x1fa81f9（增量 5/6 与本轮 gadget 三案同址）。
// 方案：T0 为裸 asm——保存全部易失寄存器 → hook_pre 决策(纯 C，碰寄存器无所谓)
// → 恢复全部寄存器 → 尾跳 orig（VM 传什么 orig 收到什么）→ orig 返回到 .post
// 记账（top1/收割）→ ret 回 VM。游戏路径同样全透传。
// shm（槽0 基址 0x400）：+0x08 orig_plain +0x10 tap_cnt +0x18 ret +0x20 n
//   +0x28 curtop +0x30.. 收割 +0xB0 vm_cnt +0xB8 orig_vm
#include <windows.h>
#include <string.h>

#define SHM_SIZE 0x100000
static void *shm = NULL;
typedef unsigned long long u64;
typedef unsigned int u32;
typedef unsigned char BYTE2;

static int safe_read(u64 addr, void *buf, u64 size) {
    SIZE_T got = 0;
    if (!ReadProcessMemory(GetCurrentProcess(), (LPCVOID)addr, buf, size, &got)) return 0;
    return got == size;
}
static int safe_q(u64 addr, u64 *out) { return safe_read(addr, out, 8); }
static int in_range(u64 v) { return v > 0x10000 && v < 0x800000000000; }

static int verify_L(u64 L) {
    // ci/func 链（不依赖 G+0xb8 registry——该锚本启动失效）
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
    if ((ttv & 0xFF) != 6) return 0;   // TValue tt==6 (function)
    return 1;
}

static int g_isvm = 0;
static u64 g_top0 = 0;
// g_L/g_ret 被 asm T0 引用，不能 static（符号需链接可见）
__attribute__((used)) u64 g_L = 0, g_ret = 0;

// 由 asm T0 调用：决策 orig，返回 0 = 无 orig（调用方透返回 0）
__attribute__((used)) u64 hook_pre(int idx, u64 L, void *saved) {
    (void)saved;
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
        g_top0 = 0; safe_q(L + 0x28, &g_top0);
    }
    return orig;
}

// orig 返回后由 asm .post 调用：记账 + 收割，返回应传回调用方的值
__attribute__((used)) u64 hook_post(int idx, u64 L) {
    (void)idx;
    char *m = (char *)shm + 0x400;
    if (g_isvm) {
        u64 top1 = 0; safe_q(g_L + 0x28, &top1);
        *(int *)(m + 0x18) = (int)(u32)g_ret;
        *(u64 *)(m + 0x28) = top1;
        int n = (int)((top1 - g_top0) / 24);
        if (n < 0) n = 0;
        if (n > 8) n = 8;
        u64 *out = (u64 *)(m + 0x30);
        for (int i = 0; i < n; i++) {
            u64 s = g_top0 + (u64)i * 24, v = 0, t = 0, x = 0;
            safe_q(s, &v); safe_q(s + 8, &t); safe_q(s + 0x10, &x);
            out[i * 3] = v; out[i * 3 + 1] = t; out[i * 3 + 2] = x;
        }
        *(int *)(m + 0x20) = n;
    }
    return g_ret;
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
"  xor %r8d, %r8d\n"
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
"  lea .Lpost(%rip), %rax\n"        // 替换返回地址 → orig 返回到 .post 记账
"  mov %rax, 0xD8(%rsp)\n"
"  mov 0x38(%rsp), %rax\n"
"  add $0xD8, %rsp\n"
"  jmp *%rax\n"                     // 尾跳 orig：寄存器/栈与 VM 所见完全一致
".Lpost:\n"                         // orig 已返回，rax=返回值；[rsp]=VM 返回地址
"  mov %rax, g_ret(%rip)\n"
"  mov $0, %ecx\n"
"  mov g_L(%rip), %rdx\n"
"  call hook_post\n"                // 记账，rax 原样返回
"  ret\n"                           // 回 VM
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

// T1-T7 未用（本测试只挂 1 槽），给占位防链接缺符号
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

__declspec(dllexport) u64 Init(u64 shm_va) {
    shm = (void *)shm_va;
    if (!shm) return 1;
    memset(shm, 0, SHM_SIZE);
    *(u64 *)shm = 0x50524F42ULL;   // 'PROB' = probe18
    CreateThread(NULL, 0, executor, NULL, 0, NULL);
    CreateThread(NULL, 0, keepalive, NULL, 0, NULL);
    return 0;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
