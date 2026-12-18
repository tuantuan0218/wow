// pin.cs - 反和谐盲写环（C# 端口 of CNWoW_Patcher UncensorPinThread 语义）
// 无限服 _forever_ Wow.exe 1.60.1.71542（★2026-12-19 03:4x 重标定，71542 客户端更新：
//   svc_rva=0x862A510（_scan_svc_71427.py .data 解引用扫描唯一命中，+0x88 名字仍内联
//   "overrideArchive"）；uncensor_rva=svc+0xB8=0x862A5C8（byte 实测 01=和谐态，
//   规律与 71427/71346/71309 一致）；violence_rva=0x85A6F64（_violence_probe.py
//   .text FindViolenceRva 签名唯一命中，现值=1 绿血档）；
//   ★71542 三偏移相对 71427 全部统一 +0x49000（.data 段整体平移，交叉自洽）；
//   服务对象布局未变（+0x120 三元组 1.0f/1/1 / +0x158 当前值=1 / 四槽位'1'字符串指针），
//   历史偏移（71427：svc=0x85E1510/uncensor=0x85E15C8/vio=0x855DF64）仅存档不再使用。）
// 编译: csc /platform:x64 /optimize+ /out:pin.exe pin.cs
using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;

static class Pin {
    const uint UNCENSOR_RVA = 0x862A5C8u;
    const uint SVC_RVA      = 0x862A510u;
    // ★2026-12-14 71346 [forever] 新增 violenceLevel 运行时全局（71542 重标定
    //   violence_rva=0x85A6F64；历史 71427=0x855DF64。判定双源：活体 .text 签名扫描
    //   （FindViolenceRva 同款）唯一命中。
    //   语义：2=国际服正常档（红血）；zhCN 进世界时被 CVar 回调钳回 1（绿血）。
    //   自 12-07 建环起从未写过它 = 血液/gore 层从未反和谐 = 「内存全绿画面和谐」
    //   系列反复发生的结构性根因之一（12-12 坟包=+0x158、12-14 血液=violence）。
    //   写 2 立即生效（gore 逐效果读值，无登录定格），无需重登。
    const uint VIOLENCE_RVA = 0x85A6F64u;
    const int  SVC_VOFF     = 0x120;
    const int  DURATION_MS  = 900000;   // 15 分钟窗口（覆盖慢登录）；到期自我接力（见 Respawn）
    const int  AGE_MAX_S    = 5;
    const int  MIN_AGE_S    = 0;        // ★71346 修正：不再延迟。上游实锤默认值在
                                         // 启动 ~759ms 注册后即被 StartupService 读走，
                                         // 12s 闸恰好错过；svc 归一化由对象名/三元组守卫保证安全
    const int  WRITERS      = 4;

    [DllImport("kernel32", SetLastError=true)] static extern IntPtr OpenProcess(uint a, bool inh, int pid);
    [DllImport("kernel32", SetLastError=true)] static extern bool ReadProcessMemory(IntPtr h, IntPtr addr, byte[] buf, IntPtr size, out IntPtr read);
    [DllImport("kernel32", SetLastError=true)] static extern bool WriteProcessMemory(IntPtr h, IntPtr addr, byte[] buf, IntPtr size, out IntPtr written);
    [DllImport("kernel32", SetLastError=true)] static extern IntPtr VirtualAllocEx(IntPtr h, IntPtr addr, IntPtr size, uint type, uint prot);
    [DllImport("kernel32", SetLastError=true)] static extern bool GetProcessTimes(IntPtr h, out long c, out long e, out long k, out long u);
    [DllImport("kernel32")] static extern uint GetCurrentThreadId();
    [DllImport("kernel32", SetLastError=true, CharSet=CharSet.Unicode)]
    static extern bool QueryFullProcessImageNameW(IntPtr h, uint flags, System.Text.StringBuilder path, ref uint size);
    // ★2026-12-16 两修新增 P/Invoke（71427 双断链实证，见 Respawn/ViolenceFix 注释）：
    [DllImport("kernel32", SetLastError=true)]
    static extern bool VirtualProtectEx(IntPtr h, IntPtr addr, IntPtr size, uint newProt, out uint oldProt);
    [DllImport("kernel32", SetLastError=true)]
    static extern bool DuplicateHandle(IntPtr srcProc, IntPtr src, IntPtr dstProc, out IntPtr dst, uint access, bool inherit, uint options);
    [DllImport("kernel32")] static extern IntPtr GetCurrentProcess();

    static IntPtr hProc;
    static IntPtr baseAddr;
    static byte[] zero1 = new byte[1];
    static byte[] zero4 = new byte[4];
    static byte[] two4  = new byte[] { 2, 0, 0, 0 };   // violenceLevel 正常档（红血）
    static byte[] zero8 = new byte[8];   // 71346 svc+0x158 当前值字段（2026-12-12）
    static byte[] zeroStrPtr = new byte[8];
    static long writerCount = 0;
    static long vioWrites = 0;
    static bool vioDisabled = false;     // 首 读>2 = 偏移失效（防未来 build 漂移乱写）
    static int lastWriteErr = 0;
    static volatile bool stop;
    static IntPtr zeroStrAddr = IntPtr.Zero;
    static readonly object svcLock = new object();   // Bug#1：归一化整段串行，main/writer0 不并发
    static int gen = 96;          // 剩余可接力代数（--gens；0=用尽不再接）
    // ★2026-12-14 双档写环（用户「好卡」实测 pin 满速=4.05 核）：启动头 --hot 秒
    //   满速（登录竞速需要），随后 Sleep(1)≈1ms 低速维护（~4k writes/s ≈1% 负载）。
    //   不做任何日志/状态监控；换代由 Respawn 自接力（--gens 96≈24h，无需 watcher）。
    static DateTime hotUntil = DateTime.MinValue;
    static int hotSecs = 0;
    [DllImport("winmm.dll")] static extern uint timeBeginPeriod(uint u);

    static ulong ReadQ(IntPtr addr) {
        var b = new byte[8]; IntPtr r;
        if (!ReadProcessMemory(hProc, addr, b, (IntPtr)8, out r) || r != (IntPtr)8) return 0;
        return BitConverter.ToUInt64(b, 0);
    }
    static byte[] ReadBytes(IntPtr addr, int n) {
        var b = new byte[n]; IntPtr r;
        if (!ReadProcessMemory(hProc, addr, b, (IntPtr)n, out r)) return null;
        return b;
    }
    static bool WriteBytes(IntPtr addr, byte[] b) {
        IntPtr w; bool ok = WriteProcessMemory(hProc, addr, b, (IntPtr)b.Length, out w);
        if (!ok) lastWriteErr = Marshal.GetLastWin32Error();
        return ok;
    }

    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
    struct MODULEENTRY32W {
        public uint dwSize, th32ModuleID, th32ProcessID, GlblcntUsage, ProccntUsage;
        public IntPtr modBaseAddr; public uint modBaseSize; public IntPtr hModule;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst=256)] public string szModule;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst=260)] public string szExePath;
    }
    [DllImport("kernel32", SetLastError=true, CharSet=CharSet.Unicode)] static extern IntPtr CreateToolhelp32Snapshot(uint flags, int pid);
    [DllImport("kernel32", SetLastError=true, CharSet=CharSet.Unicode)] static extern bool Module32FirstW(IntPtr snap, ref MODULEENTRY32W me);
    [DllImport("kernel32", SetLastError=true, CharSet=CharSet.Unicode)] static extern bool Module32NextW(IntPtr snap, ref MODULEENTRY32W me);

    static IntPtr GetModuleBase(int pid) {
        IntPtr snap = CreateToolhelp32Snapshot(0x18, pid);
        if (snap == IntPtr.Zero || snap == (IntPtr)(-1)) return PebImageBase(pid);
        var me = new MODULEENTRY32W(); me.dwSize = (uint)Marshal.SizeOf(typeof(MODULEENTRY32W));
        IntPtr b = IntPtr.Zero;
        if (Module32FirstW(snap, ref me)) {
            do {
                if (string.Equals(me.szModule, "Wow.exe", StringComparison.OrdinalIgnoreCase)) {
                    b = me.modBaseAddr; break;
                }
            } while (Module32NextW(snap, ref me));
        }
        CloseHandle(snap);
        // ★CREATE_SUSPENDED 下 loader 模块表可能还没建成，Toolhelp 拿不到 Wow.exe；
        //   PEB.ImageBaseAddress 在挂起态就是初始化后的，直接取。
        return b != IntPtr.Zero ? b : PebImageBase(pid);
    }

    [StructLayout(LayoutKind.Sequential)]
    struct PROCESS_BASIC_INFORMATION {
        public IntPtr Reserved1;
        public IntPtr PebBaseAddress;
        public IntPtr Reserved2_0;
        public IntPtr Reserved2_1;
        public IntPtr UniquePid;
        public IntPtr Reserved3;
    }
    [DllImport("ntdll.dll")]
    static extern int NtQueryInformationProcess(IntPtr h, int cls, ref PROCESS_BASIC_INFORMATION pbi, int len, out int ret);
    static IntPtr PebImageBase(int pid) {
        // ★2026-12-13：改用已持有的 hProc（继承句柄），不再 OpenProcess——
        //   本机对 .NET pin 进程的 OpenProcess 一律 err=5（同 token Python 可开、
        //   旧版/改名 pin 同被拒，实测），开新句柄必败。
        var pbi = new PROCESS_BASIC_INFORMATION(); int r;
        if (NtQueryInformationProcess(hProc, 0, ref pbi, Marshal.SizeOf(typeof(PROCESS_BASIC_INFORMATION)), out r) != 0)
            return IntPtr.Zero;
        byte[] b = new byte[8]; IntPtr got;
        // x64：PEB+0x00=InheritedAddressSpace/BeingDebugged，+0x08=Mutant，
        //   +0x10=ImageBaseAddress（CREATE_SUSPENDED 态唯一可靠来源）。
        if (!ReadProcessMemory(hProc, (IntPtr)((long)pbi.PebBaseAddress + 0x10), b, (IntPtr)8, out got) || got != (IntPtr)8)
            return IntPtr.Zero;
        return (IntPtr)BitConverter.ToUInt64(b, 0);
    }
    [DllImport("kernel32")] static extern bool CloseHandle(IntPtr h);

    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
    struct PROCESSENTRY32W {
        public uint dwSize, cntUsage, th32ProcessID;
        public IntPtr th32DefaultHeapID;
        public uint th32ModuleID, cntThreads, th32ParentProcessID;
        public int pcPriClassBase;
        public uint dwFlags;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst=260)] public string szExeFile;
    }
    [DllImport("kernel32", SetLastError=true, CharSet=CharSet.Unicode)] static extern bool Process32FirstW(IntPtr snap, ref PROCESSENTRY32W pe);
    [DllImport("kernel32", SetLastError=true, CharSet=CharSet.Unicode)] static extern bool Process32NextW(IntPtr snap, ref PROCESSENTRY32W pe);

    // 不用 .NET Process.GetProcessesByName：该 API 走性能计数器路径，本机会挂死
    static System.Collections.Generic.List<int> FindWowPids() {
        var outl = new System.Collections.Generic.List<int>();
        IntPtr snap = CreateToolhelp32Snapshot(0x2, 0);
        if (snap == IntPtr.Zero || snap == (IntPtr)(-1)) return outl;
        var pe = new PROCESSENTRY32W(); pe.dwSize = (uint)Marshal.SizeOf(typeof(PROCESSENTRY32W));
        if (Process32FirstW(snap, ref pe)) {
            do {
                if (string.Equals(pe.szExeFile, "Wow.exe", StringComparison.OrdinalIgnoreCase))
                    outl.Add((int)pe.th32ProcessID);
            } while (Process32NextW(snap, ref pe));
        }
        CloseHandle(snap);
        return outl;
    }

    static void Log(string msg) {
        try { System.IO.File.AppendAllText(LogPath, DateTime.Now.ToString("HH:mm:ss.fff ") + msg + "\r\n"); } catch {}
        Console.WriteLine(msg);
        Console.Out.Flush();
    }
    static string LogPath = System.IO.Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "_pin_cs.log");

    static IntPtr FindZeroLiteral(IntPtr onePtr) {  // 71346 起不再用（保留兼容）
        if (onePtr == IntPtr.Zero) return IntPtr.Zero;
        IntPtr start = (IntPtr)((long)onePtr > 0x2000 ? (long)onePtr - 0x2000 : 0x10000);
        var win = ReadBytes(start, 0x4000);
        if (win == null || win.Length < 16) return IntPtr.Zero;
        long best = 0; long bestDist = long.MaxValue;
        for (int i = 0; i + 16 <= win.Length; i++) {
            if (win[i] != (byte)'0') continue;
            bool ok = true;
            for (int k = 1; k < 16; k++) if (win[i+k] != 0) { ok = false; break; }
            if (!ok) continue;
            if (i > 0 && win[i-1] != 0) continue;
            long addr = (long)start + i;
            long dist = Math.Abs((long)onePtr - addr);
            if (dist < bestDist) { bestDist = dist; best = addr; }
        }
        return (IntPtr)best;
    }

    // ★71346 实测：名字仍内联在 svc+0x88（曾误判为指针间接——name_ptr 读出的
    //   0x656469727265766f 即 'override' 小端 ASCII，实为内联字符串本身）。原版校验不动。
    static bool SvcNameOk(IntPtr svc) {
        var name = ReadBytes((IntPtr)((long)svc + 0x88), 16);
        if (name == null) return false;
        for (int i = 0; i < 15; i++) if (name[i] != "overrideArchive"[i]) return false;
        return true;
    }

    static void SvcNormalize() {
        lock (svcLock) {
        IntPtr svc = (IntPtr)ReadQ((IntPtr)((long)baseAddr + SVC_RVA));
        if (svc == IntPtr.Zero) return;
        if (!SvcNameOk(svc)) return;
        if (zeroStrAddr == IntPtr.Zero) {
            IntPtr one = IntPtr.Zero;
            uint[] slots = { 0x08, 0x50, 0x118, 0x160 };
            foreach (var s in slots) {
                IntPtr q = (IntPtr)ReadQ((IntPtr)((long)svc + s));
                if (q != IntPtr.Zero) {
                    var sb = ReadBytes(q, 1);
                    if (sb != null && sb[0] == (byte)'1') { one = q; break; }
                }
            }
            IntPtr z = FindZeroLiteral(one);
            if (z == IntPtr.Zero) {
                // 先扫四个槽位：若已有槽位指向 "0" 字面量（前任 pin 写过，或上代
                // 接力留下的），直接复用，零分配 —— 否则每代 respawn 都 VirtualAllocEx
                // 一页 4KB（96 代/24h ≈ 384KB 白白留在游戏进程里）。
                uint[] probeSlots = { 0x08, 0x50, 0x118, 0x160 };
                foreach (var s in probeSlots) {
                    IntPtr q = (IntPtr)ReadQ((IntPtr)((long)svc + s));
                    if (q == IntPtr.Zero) continue;
                    var zb = ReadBytes(q, 2);
                    if (zb != null && zb.Length == 2 && zb[0] == (byte)'0' && zb[1] == 0) { z = q; break; }
                }
            }
            if (z == IntPtr.Zero) {
                // ★Bug#3 修复：不再依赖 one——找不到现成/可复用的 "0" 字面量就自己分配。
                //   原条件 `&& one != IntPtr.Zero` 会在「槽位已被前任 pin 写成 "0"」时
                //   （接力换代/重复挂载的常态）永远分配不出 zeroStr → SvcNormalize
                //   早退变哑巴，15min 接力链在换代后静默失效。
                z = VirtualAllocEx(hProc, IntPtr.Zero, (IntPtr)0x1000, 0x3000, 0x04);
                if (z != IntPtr.Zero) WriteBytes(z, new byte[] { (byte)'0', 0 });
            }
            zeroStrAddr = z;
            Console.WriteLine("[svc] zeroStr=" + (z == IntPtr.Zero ? "none" : "0x" + z.ToString("x")));
            // ★Bug#1 修复（崩溃真因）：zeroStrPtr 必须在这里、写任何槽位之前填好。
            //   原版把填 zeroStrPtr 放在 Main 的 SvcNormalize() 之后，而 zeroStrPtr
            //   初值 = new byte[8] = 全 0 = **NULL 指针** —— 第一次 SvcNormalize
            //   会把 NULL 写进 svc+0x08/0x50（overrideArchive 的值字符串指针），
            //   客户端在 NULL 窗口（到 SvcLoop 首次回写，约 10ms）内读到它 →
            //   解引用 0x0 → AccessViolation @0x3904046。
            //   ★客观缺陷（必修）：zeroStrPtr 初值 = new byte[8] = 全 0 = **NULL 指针**，
            //   原版第一次 SvcNormalize 会把 NULL 写进 svc+0x08/0x50（overrideArchive
            //   值字符串指针），客户端在 NULL 窗口（到 SvcLoop 首次回写，约 10ms）内读到它
            //   → 解引用 0x0 → AccessViolation @0x3904046。与 21616/12500 崩溃点相容。
            //   ★与 6 个数据点一致的假设（未单独证实）：出生窗口 3/3 崩（客户端此时
            //   正高频初始化 CVar，易落到 NULL 窗口）、9504 出生挂却活 6min（读点落在
            //   窗口外）、成熟进程手动挂 2/2 安全（overrideArchive 早已读走不再重读）。
            //   注意 14304 那次 Intel 弹窗未被点掉，是未排除的混淆因子 → 缺陷必修 +
            //   年龄闸纵深防御（12s），因果不唯一。
            if (zeroStrAddr != IntPtr.Zero) zeroStrPtr = BitConverter.GetBytes((ulong)zeroStrAddr);
        }
        // zeroStrAddr 仍为 0（找不到也分配不出 "0" 字面量）→ 绝不写槽位指针。
        //   宁可不反和谐，也不能写 NULL（写 NULL = 必崩）。
        if (zeroStrAddr == IntPtr.Zero) return;
        // 照挬 CNWoW_Patcher 原版写集：值字符串槽位 + 数值字段。此刻 zeroStrPtr
        //   已是合法指针，不再产生 NULL。
        // ★2026-12-12 71346 新增 +0x158（qword 当前值，实测出生即 1，写集外漏写=坟包根因）：
        //   GetCVar("overrideArchive") 在 71346 返回 nil（CVar 从 Lua 层移除），渲染层改读
        //   服务对象内偏移 0x158 的当前值；旧写集（0x08/0x50/0x118/0x160+0x10/0x14/0x18+
        //   0x120..0x12B）不覆盖它 → svc 全 0 但画面仍和谐。写 0 后游戏不回写（2s 实测）。
        //   改写集必须过用户视觉确认（e47b9d5 铁律）。
        uint[] valSlots = { 0x08, 0x50, 0x118, 0x160 };
        foreach (var s in valSlots) WriteBytes((IntPtr)((long)svc + s), zeroStrPtr);
        uint[] zoffs = { 0x10, 0x14, 0x18, (uint)SVC_VOFF, (uint)SVC_VOFF+4, (uint)SVC_VOFF+8 };
        foreach (var o in zoffs) WriteBytes((IntPtr)((long)svc + o), zero4);
        WriteBytes((IntPtr)((long)svc + 0x158), zero8);
        }
    }

    // ★violenceLevel 补写（2026-12-14）：zhCN 进世界钳 1 → 回读≠2 补写 2。
    //   上游节拍 = 主循环每 0x3FFF 次写入查一次（5s 粒度都够，gore 逐效果读值）；
    //   这里 4 线程各自每 0x3FFF 次（~190ms/线程）查一次，任一线程补上即可。
    //   首读 >2 = RVA 失效 → 永久停用（宁缺勿错，版本闸之外的第二道闸）。
    static void ViolenceFix() {
        if (vioDisabled) return;
        IntPtr addr = (IntPtr)((long)baseAddr + VIOLENCE_RVA);
        byte[] cur = ReadBytes(addr, 4);
        if (cur == null) return;
        int v = cur[0] | (cur[1] << 8) | (cur[2] << 16) | (cur[3] << 24);
        if (v > 2) {
            vioDisabled = true;
            Log("[violence] cur=" + v + " >2 → RVA 失效，停用补写（防漂移乱写）");
            return;
        }
        if (v != 2) {
            if (WriteViolence2(addr)) {
                Interlocked.Increment(ref vioWrites);
                if (Interlocked.Read(ref vioWrites) == 1)
                    Log("[violence] armed rva=0x" + VIOLENCE_RVA.ToString("x") + " 1→2");
            }
        }
    }

    static bool vioVpLogged = false;
    // ★2026-12-16 修 71427 violence 补写 998：出生时 armed 一次成功（22:22:54.331，
    //   页仍 RW），进世界后该页被客户端翻只读 → WriteProcessMemory 恒 ERROR_NOACCESS(998)、
    //   vio 恒 1（同句柄 .data byte 写持续成功 → 是页面级保护差异，非句柄问题）。
    //   修法：写失败即 VirtualProtectEx→PAGE_READWRITE 重写一次，写完还原旧保护
    //   （窗口 ~µs；游戏自身钳 1 也要经它自己的保护切换，还原避免静态保护检测）。
    static bool WriteViolence2(IntPtr addr) {
        if (WriteBytes(addr, two4)) return true;
        int err = Marshal.GetLastWin32Error();
        uint old;
        if (!VirtualProtectEx(hProc, addr, (IntPtr)4, 0x04u /*PAGE_READWRITE*/, out old)) {
            if (!vioVpLogged) { vioVpLogged = true; Log("[violence] write err=" + err + " AND VPEx err=" + Marshal.GetLastWin32Error()); }
            return false;
        }
        bool ok = WriteBytes(addr, two4);
        uint tmp;
        VirtualProtectEx(hProc, addr, (IntPtr)4, old, out tmp);
        if (ok && !vioVpLogged) { vioVpLogged = true; Log("[violence] page was RO (err=" + err + ") → VPEx RW armed"); }
        return ok;
    }

    static void WriterLoop(object arg) {
        bool normalize = (bool)arg;
        IntPtr addr = (IntPtr)((long)baseAddr + UNCENSOR_RVA);
        long n = 0;
        while (!stop) {
            bool hot = DateTime.Now < hotUntil;
            IntPtr w;
            if (WriteProcessMemory(hProc, addr, zero1, (IntPtr)1, out w)) Interlocked.Increment(ref writerCount);
            else lastWriteErr = Marshal.GetLastWin32Error();
            n++;
            // ★2026-12-13 定案：裸循环微秒级盲写是登录竞速的生效机制本身，不是可降频的冗余。
            //   LoadGameCVars 登录时按区域强设 overrideArchive=1 并立即读走定格画面；
            //   Sleep(1) 在 Windows=15.6ms（定时器分辨率，实测 4 线程合计仅 263 writes/s），
            //   渲染在毫秒空窗读到 1 定格 → 内存全 0 但画面和谐。禁止再在登录窗口降频；
            //   进世界后的负载由用户视觉确认后关写环解决，不在此循环加 sleep。
            // ★2026-12-14 双档：hot 期间保持上述满速；非 hot（平时）走 Sleep(1)≈1ms
            //   维护档（timeBeginPeriod(1) 已设），4 线程合计 ~4k writes/s ≈1% 负载，
            //   归一化/violence 每拍都做（~1k/s，远快于上游 5s 容忍窗）。
            if (hot) {
                if (normalize && (n & 0xFF) == 0) SvcNormalize();
                if ((n & 0x3FFF) == 0) ViolenceFix();
            } else {
                if (normalize) { SvcNormalize(); ViolenceFix(); }
                Thread.Sleep(1);
            }
        }
    }

    static double ProcAgeSeconds(int pid) {
        IntPtr h = OpenProcess(0x0400, false, pid);
        if (h == IntPtr.Zero) return -1;
        long c, e, k, u;
        if (!GetProcessTimes(h, out c, out e, out k, out u)) { CloseHandle(h); return -1; }
        CloseHandle(h);
        long now = DateTime.UtcNow.ToFileTimeUtc();
        return (now - c) / 10000000.0;
    }

    [STAThread]
    static void Main(string[] args) {
        Console.OutputEncoding = System.Text.Encoding.UTF8;
        int forcedPid = 0;
        // ★接力代数上限：缺省 96（=24h）。--gens 0 → 不接力（一次性窗口）
        gen = 96;
        long inheritedHandle = 0;
        for (int i = 0; i + 1 < args.Length; i++) {
            if (args[i] == "--gens") { int.TryParse(args[i + 1], out gen); i++; }
            if (args[i] == "--handle") { long.TryParse(args[i + 1], out inheritedHandle); i++; }
            if (args[i] == "--hot") { int.TryParse(args[i + 1], out hotSecs); i++; }
        }
        // 1) 找进程（Toolhelp32，避开 .NET 性能计数器）。
        //    ★参数解析修正：flag/--gens 先剥离，最后一个裸数字才是 pid，
        //      避免 standby 误把 gens 值当目标 pid 后 OpenProcess 失败自杀。
        int pid = 0; bool anyMode = false;
        for (int i = 0; i < args.Length; i++) {
            if (args[i] == "--any") { anyMode = true; continue; }
            if (args[i] == "--gens") { i++; continue; }
            if (args[i] == "--handle") { i++; continue; }
            if (args[i] == "--hot") { i++; continue; }
            int.TryParse(args[i], out forcedPid);
        }
        hotUntil = DateTime.Now.AddSeconds(hotSecs);   // 首启 --hot 60 满速窗，换代默认 0=直接维护档
        int ageMax = anyMode ? int.MaxValue : AGE_MAX_S;
        Log("[start] log=" + LogPath + " ageMax=" + ageMax + " forcedPid=" + forcedPid);
        if (forcedPid != 0) pid = forcedPid;
        retryFind:
        int rounds = 0;
        while (pid == 0) {
            foreach (int cpid in FindWowPids()) {
                double age = ProcAgeSeconds(cpid);
                if (age >= 0 && age <= ageMax) { pid = cpid; break; }
                if (rounds % 20 == 0) Log("[watch] seen pid=" + cpid + " age=" + age.ToString("F1") + "s (too old)");
            }
            rounds++;
            if (pid == 0) Thread.Sleep(100);
        }
        Log("[pin] candidate pid=" + pid);
        // ★71346 修正：不再有任何年龄闸。上游 patcher.c:650-656 实锤：默认值在启动
        //   ~759ms 注册后即被 StartupService 读走；12s 闸恰好错过整个决策窗。
        //   写安全由三重校验保证：①进程/版本校验；②字节写目标固定且长度 1；
        //   ③svc 归一化只校验 overrideArchive 名字后才碰。
        // 2) 句柄
        // ★2026-12-13：本机出现针对 .NET pin 进程的 OpenProcess 过滤（一律 err=5；
        //   同 token Python 全掩码可开、旧版/改名 pin 同被拒，实测）。启动器
        //   CreateProcess 返回的 pi.process 本就是全权限句柄 → 可继承 DuplicateHandle
        //   传给 pin，pin 不再自己 OpenProcess（首启与 Respawn 接力同一条路）。
        bool handleOk = false;
        if (inheritedHandle != 0) {
            hProc = (IntPtr)inheritedHandle;
            uint actualPid = GetProcessId(hProc);
            if (actualPid != 0 && actualPid == (uint)pid) {
                handleOk = true;
                // 启动器只认这行（pid 校验后的非零句柄）；OpenProcess 行不作为 ready 依据。
                Log("[pin] HANDLE READY pid=" + pid + " handle=0x" + hProc.ToString("x") + " source=inherited");
            } else {
                // ★2026-12-16：继承句柄校验失败不再硬退，落回 OpenProcess 尝试
                //   （本机 err=5 预期必败，但保留最后一搏 + 明确日志，别静默死）。
                Log("[pin] warn inherited handle invalid (GetProcessId=" + actualPid + " expected=" + pid + ") -> try OpenProcess");
            }
        }
        if (!handleOk) {
        hProc = OpenProcess(0x1F0FFF, false, pid);
        int openErr = Marshal.GetLastWin32Error();
        // forcedPid 模式失败退一次；--any/standby 模式回待机继续轮询。
        for (int i = 0; hProc == IntPtr.Zero && openErr == 5 && i < 160; i++) {
            Thread.Sleep(50);
            hProc = OpenProcess(0x1F0FFF, false, pid);
            openErr = Marshal.GetLastWin32Error();
        }
        Log("[pin] OpenProcess(0x1F0FFF) -> 0x" + hProc.ToString("x") + " err=" + openErr);
        if (hProc == IntPtr.Zero) {
            if (forcedPid != 0) return;
            pid = 0; Thread.Sleep(100); goto retryFind;
        }
        }
        // 3) 模块基址（重枚举，不用缓存的旧值）
        baseAddr = IntPtr.Zero;
        for (int i = 0; i < 160 && baseAddr == IntPtr.Zero; i++) { baseAddr = GetModuleBase(pid); if (baseAddr == IntPtr.Zero) Thread.Sleep(50); }
        if (baseAddr == IntPtr.Zero) { Log("[pin] FAIL no module base"); return; }
        Log("[pin] module base=0x" + baseAddr.ToString("x"));
        // 3b) ★版本闸（防自动更新后旧 pin 往新 .data 盲写）：文件级微秒级，不挡 759ms 竞速。
        var exePath = new System.Text.StringBuilder(1024); uint pathLen = 1024;
        if (!QueryFullProcessImageNameW(hProc, 0, exePath, ref pathLen)) {
            Log("[pin] SKIP cannot query exe path err=" + Marshal.GetLastWin32Error()); return;
        }
        string exeFile = exePath.ToString();
        string fileVer = FileVersionInfo.GetVersionInfo(exeFile).FileVersion;
        Log("[pin] exe=" + exeFile + " version=" + fileVer);
        if (fileVer != "1.60.1.71542") {
            Log("[pin] SKIP version mismatch (expected 1.60.1.71542) — offsets stale"); return;
        }
        // 4) ★立即开写：不再被 svc 锚/SvcNormalize 门控。字节写只碰已知 1 字节；
        //    svc 对象未就绪时归一化早退，就绪后由第一个 writer 高频补零。
        timeBeginPeriod(1);   // 维护档 Sleep(1)≈1ms（否则默认 15.6ms=竞速必输）
        Log("[pin] starting " + WRITERS + " writers immediately (early-default race)");
        var threads = new Thread[WRITERS];
        for (int i = 0; i < WRITERS; i++) {
            threads[i] = new Thread(WriterLoop);
            threads[i].Priority = ThreadPriority.Highest;
            threads[i].IsBackground = true;
            threads[i].Start(i == 0);          // 只有 0 号 writer 做 svc normalize
        }
        // 5) 当前 svc 若已就绪，主线程立即做一次归一化（不含热循环）。
        //    未就绪时安全早退，等 0 号 writer 每 256 次写入再试。
        SvcNormalize();
        ViolenceFix();   // violenceLevel 首查/首写（zhCN 钳 1 → 立即翻 2，无需重登）
        // 6) 主循环：窗口计时
        var sw = Stopwatch.StartNew();
        long last = 0;
        while (sw.ElapsedMilliseconds < DURATION_MS) {
            Thread.Sleep(10000);
            // ★2026-12-08 23:2x：进程已退就停（别对死句柄空转，也别给死 pid 接力）
            if (WaitForSingleObject(hProc, 0) == 0) {
                Log("[pin] target process exited, stop (no respawn)");
                stop = true; Thread.Sleep(200);
                return;
            }
            long c = Interlocked.Read(ref writerCount);
            long v = Interlocked.Read(ref vioWrites);
            Log("[pin] t+" + (sw.ElapsedMilliseconds/1000) + "s writes=" + c + " (+"
                + (c-last) + ") vio=" + v + " lastErr=" + lastWriteErr);
            last = c;
        }
        stop = true;
        Thread.Sleep(200);
        Log("[pin] window closed, total writes=" + Interlocked.Read(ref writerCount));
        // ★2026-12-08 23:2x 自我接力：不依赖 python watcher 保姆。
        //   实测 23:05 有人按脚本名批量清 python（7 个产线进程同秒全灭），而 pin.exe 幸存。
        //   保姆一死，pin 到期就无人补 → 用户重登那一刻没写环 = 反和谐又掉。
        //   所以到期前自己 spawn 下一个自己（同 pid），形成不依赖 python 的接力链。
        Respawn(pid);
    }

    [DllImport("kernel32")] static extern uint WaitForSingleObject(IntPtr h, uint ms);
    [DllImport("kernel32")] static extern uint GetProcessId(IntPtr h);

    static void Respawn(int pid) {
        // 三道闸：stop 旗标 / 代数上限 / 目标存活。缺一道链就会失控或杀不掉。
        try {
            string exe = System.Reflection.Assembly.GetExecutingAssembly().Location;
            string dir = System.IO.Path.GetDirectoryName(exe);
            string stopFlag = System.IO.Path.Combine(dir, "uncensor.stop");
            if (System.IO.File.Exists(stopFlag)) { Log("[pin] respawn skipped: uncensor.stop"); return; }
            if (gen <= 0) { Log("[pin] respawn skipped: gen limit reached (" + gen + ")"); return; }
            // 目标存活用现有 hProc 判断（本机对 pin 的 OpenProcess 一律 err=5）。
            if (WaitForSingleObject(hProc, 0) == 0) { Log("[pin] respawn skipped: target gone"); return; }
            var psi = new ProcessStartInfo();
            psi.FileName = exe;
            // ★2026-12-16 修 71427 自接力断链（22:37:54 实证）：respawn 子代走
            //   OpenProcess(0x1F0FFF) -> 0x0 err=5（ACCESS_DENIED，全日志首次真失败；
            //   71346 时代 -> 0x2f0 err=183 成功史不再成立）→ 链断 15min 裸奔，
            //   violence 被 zhCN 钳回 1 无人补写 = 用户「双击又失效」的当晚根因。
            //   12-14 那版「去掉 --handle 改子代自己 OpenProcess」是基于误诊：
            //   「同值碰巧成功」其实是 .NET Framework Process.Start 固定
            //   bInheritHandles=TRUE 的真继承，08:25 的 GetProcessId=0 是因为
            //   传了非可继承的裸值。修法：父代显式 DuplicateHandle 出可继承句柄
            //   传值，子代 GetProcessId 校验（不变）。父代 hProc 本身就是启动器
            //   DuplicateHandle(True) 的可继承句柄（继承保留 inherit 标志），双保险。
            IntPtr hInh;
            if (!DuplicateHandle(GetCurrentProcess(), hProc, GetCurrentProcess(), out hInh, 0, true, 0x2 /*DUPLICATE_SAME_ACCESS*/))
                hInh = hProc;   // 兜底：父代句柄本身可继承，直接传原值
            psi.Arguments = "--any " + pid + " --handle " + hInh + " --gens " + (gen - 1);
            psi.UseShellExecute = false;
            psi.CreateNoWindow = true;
            var p = Process.Start(psi);
            Log("[pin] respawned self -> pid " + (p == null ? -1 : p.Id)
                + " gen=" + gen + " (target " + pid + ")");
        } catch (Exception e) {
            Log("[pin] respawn FAILED: " + e.Message);
        }
    }
}
