// probe_patch.c - one-shot in-process patcher:
// enlarges the c.f validator's image-size var at [image_base + 0x958FDC0]
// so hooked closures pointing into OUR dll pass the dispatch check.
// Init(shm_va): patches, writes {old,new} to shm_va.
#include <windows.h>

typedef unsigned long long u64;

__declspec(dllexport) u64 Init(u64 shm_va) {
    u64 base = (u64)GetModuleHandleW(NULL);
    volatile u64 *slot = (volatile u64 *)(base + 0x958FDC0);
    u64 oldv = *slot;
    *slot = 0x30000000ULL;
    u64 *out = (u64 *)shm_va;
    out[0] = 0x5052415443ULL;   // 'PATCH'
    out[1] = oldv;
    out[2] = *slot;
    return 0;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved) {
    (void)mod; (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(mod);
    return TRUE;
}
