// pin.cs - 反和谐盲写环（C# 端口 of CNWoW_Patcher UncensorPinThread 语义）
// 无限服 _forever_ Wow.exe 1.60.1.71309
// 编译: csc /platform:x64 /optimize+ /out:pin.exe pin.cs
using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;

static class Pin {
    const uint UNCENSOR_RVA = 0x84A3608u;
    const uint SVC_RVA      = 0x84A3550u;
    const uint SIG_RVA      = 0x30E9B3u;
    const int  SVC_VOFF     = 0x120;
    const int  DURATION_MS  = 900000;   // 15 分钟窗口（覆盖慢登录）；到期自我接力（见 Respawn）
    const int  AGE_MAX_S    = 5;
    const int  MIN_AGE_S    = 12;       // 出生期崩溃区闸门（3 次崩溃均在出生 3-9s）
    const int  WRITERS      = 4;

    [DllImport("kernel32", SetLastError=true)] static extern IntPtr OpenProcess(uint a, bool inh, int pid);
    [DllImport("kernel32", SetLastError=true)] static extern bool ReadProcessMemory(IntPtr h, IntPtr addr, byte[] buf, IntPtr size, out IntPtr read);
    [DllImport("kernel32", SetLastError=true)] static extern bool WriteProcessMemory(IntPtr h, IntPtr addr, byte[] buf, IntPtr size, out IntPtr written);
    [DllImport("kernel32", SetLastError=true)] static extern IntPtr VirtualAllocEx(IntPtr h, IntPtr addr, IntPtr size, uint type, uint prot);
    [DllImport("kernel32", SetLastError=true)] static extern bool GetProcessTimes(IntPtr h, out long c, out long e, out long k, out long u);
    [DllImport("kernel32")] static extern uint GetCurrentThreadId();

    static IntPtr hProc;
    static IntPtr baseAddr;
    static byte[] zero1 = new byte[1];
    static byte[] zero4 = new byte[4];
    static byte[] zeroStrPtr = new byte[8];
    static long writerCount = 0;
    static int lastWriteErr = 0;
    static volatile bool stop;
    static IntPtr zeroStrAddr = IntPtr.Zero;
    static int gen = 96;          // 剩余可接力代数（--gens；0=用尽不再接）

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
        if (snap == IntPtr.Zero || snap == (IntPtr)(-1)) return IntPtr.Zero;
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
        return b;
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

    static IntPtr FindZeroLiteral(IntPtr onePtr) {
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

    static void SvcNormalize() {
        IntPtr svc = (IntPtr)ReadQ((IntPtr)((long)baseAddr + SVC_RVA));
        if (svc == IntPtr.Zero) return;
        var name = ReadBytes((IntPtr)((long)svc + 0x88), 16);
        if (name == null) return;
        for (int i = 0; i < 15; i++) if (name[i] != "overrideArchive"[i]) return;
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
            // ★Bug#1（客观缺陷，必修）：zeroStrPtr 初值 = new byte[8] = 全 0 = NULL 指针，
            //   原版第一次 SvcNormalize 会把 NULL 写进 svc+0x08/0x50（overrideArchive
            //   值字符串指针），客户端在 NULL 窗口（到 SvcLoop 首次回写，约 10ms）内读到
            //   它 → 解引用 0x0 → AccessViolation @0x3904046。与 21616/12500 崩溃点相容；
            //   14304 有 Intel 弹窗未点的混淆因子，因果不唯一 → 缺陷必修 + 12s 年龄闸纵深防御。
            if (zeroStrAddr != IntPtr.Zero) zeroStrPtr = BitConverter.GetBytes((ulong)zeroStrAddr);
        }
        // zeroStrAddr 仍为 0（找不到也分配不出 "0" 字面量）→ 绝不写槽位指针。
        //   宁可不反和谐，也不能写 NULL（写 NULL = 必崩）。
        if (zeroStrAddr == IntPtr.Zero) return;
        // ★写前校验（对齐上游 CNWoW_Patcher v1.24.1「服务对象写前校验，修复
        //   经典系 1 秒启动崩溃」——同一崩溃类的上游官方修法）：
        //   ①字符串槽位：只写「当前指向 '1' 或已是我们的 '0'」的槽位。
        //     71309 活体实测：+0x08/+0x50 是值字符串视图（指 "1"）；+0x118/+0x160
        //     不是 —— +0x118 内联 "WOWSTATI..."、+0x160 为 0，属相邻对象
        //     （+0x110 "WDC5" + +0x120 "C_1_60_1_70399"）。无条件写 4 槽
        //     = 把相邻对象的数据当槽位改 = 出生窗口崩溃向量 + 潜在晚到地雷。
        //   ②数值三元组：写前校验 (1.0f,1,1)，否则跳过 —— 上游原话「对象不对时
        //     那里可能是指针，清零会崩（5.5.4 实测启动 1 秒闪退）」。
        //     71309 的真三元组在 +0x10（活体实测 1.0f/1/1）；上游 ini 给 forever
        //     的 svc_value_off=0x120 在本 build 落在相邻对象上，三体校验会拒写。
        foreach (var s in new uint[] { 0x08, 0x50, 0x118, 0x160 }) {
            IntPtr q = (IntPtr)ReadQ((IntPtr)((long)svc + s));
            if (!SlotWritable(q)) continue;
            WriteBytes((IntPtr)((long)svc + s), zeroStrPtr);
        }
        foreach (var grp in new uint[][] {
                    new uint[] { 0x10, 0x14, 0x18 },
                    new uint[] { (uint)SVC_VOFF, (uint)SVC_VOFF+4, (uint)SVC_VOFF+8 } }) {
            if (!TripleWritable(ReadBytes((IntPtr)((long)svc + grp[0]), 12))) continue;
            foreach (var o in grp) WriteBytes((IntPtr)((long)svc + o), zero4);
        }
    }

    // 槽位可写判定：目标已是我们的 "0" 字面量（幂等），或指向 "1"（待归零）。
    //   指向其它任何内容（内联数据/野指针）→ 不是本 CVar 的字符串视图，绝不写。
    static bool SlotWritable(IntPtr q) {
        if (q == IntPtr.Zero) return false;
        if (q == zeroStrAddr) return true;
        var sb = ReadBytes(q, 1);
        return sb != null && sb.Length == 1 && sb[0] == (byte)'1';
    }

    // 三元组可写判定：恰好 (1.0f,1,1) 才写（待归零）。已全 0 时不重写——
    //   免得把「被旧 pin 写坏的相邻对象全 0 区」一直按着不让客户端重建。
    static bool TripleWritable(byte[] b) {
        if (b == null || b.Length < 12) return false;
        return b[0] == 0 && b[1] == 0 && b[2] == 0x80 && b[3] == 0x3F
            && b[4] == 1 && b[5] == 0 && b[6] == 0 && b[7] == 0
            && b[8] == 1 && b[9] == 0 && b[10] == 0 && b[11] == 0;
    }

    static void WriterLoop() {
        IntPtr addr = (IntPtr)((long)baseAddr + UNCENSOR_RVA);
        long n = 0;
        int fails = 0;
        while (!stop) {
            IntPtr w;
            if (WriteProcessMemory(hProc, addr, zero1, (IntPtr)1, out w)) {
                fails = 0;
                Interlocked.Increment(ref writerCount);
            } else if (++fails > 64) {
                // ★对齐上游 UncensorWriter：连续 64 次写失败 = 目标已退出/不可访问，
                //   不再空转（原版会永久 spinning 烧 CPU，且掩盖「写不进」失效模式）。
                Log("[pin] writer exit: " + fails + " consecutive write fails, lastErr=" + lastWriteErr);
                return;
            }
            n++;
            // 定期探活（每 4096 次 ≈ 10ms 量级）：进程已退就停，不空转
            if ((n & 0xFFF) == 0 && WaitForSingleObject(hProc, 0) == 0) { stop = true; return; }
        }
    }

    static void SvcLoop() {
        while (!stop) { SvcNormalize(); Thread.Sleep(10); }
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
        int ageMax = AGE_MAX_S;
        if (args.Length > 0 && args[0] == "--any") ageMax = int.MaxValue;
        int forcedPid = 0;
        if (args.Length > 1) int.TryParse(args[1], out forcedPid);
        // ★接力代数上限：缺省 96（=24h）。--gens 0 → 不接力（一次性窗口）
        gen = 96;
        for (int i = 0; i + 1 < args.Length; i++)
            if (args[i] == "--gens") int.TryParse(args[i + 1], out gen);
        Log("[start] log=" + LogPath + " ageMax=" + ageMax + " forcedPid=" + forcedPid);
        // 1) 找进程（Toolhelp32，避开 .NET 性能计数器）
        int pid = forcedPid;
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
        // 1b) ★出生期年龄闸（纵深防御，修好 NULL 缺陷后的第二道保险）：
        //     3 次崩溃全在出生后 3-9s；本局 General.log 实测客户端首次
        //     LoadGameCVars（=overrideArchive 生效读点）在出生后 ~26s。
        //     闸 12s = 避开崩溃区 + 稳覆盖首读（比 20s 更早，热缓存/换机
        //     时序更快的也不会错过）。--force 跳过（仅调试用）。
        bool force = false;
        for (int i = 0; i < args.Length; i++) if (args[i] == "--force") force = true;
        if (!force) {
            double ageNow = ProcAgeSeconds(pid);
            if (ageNow >= 0 && ageNow < MIN_AGE_S) {
                Log("[pin] age gate: target age " + ageNow.ToString("F1") + "s < " + MIN_AGE_S + "s — waiting");
                while (ageNow >= 0 && ageNow < MIN_AGE_S) { Thread.Sleep(250); ageNow = ProcAgeSeconds(pid); }
            }
            Log("[pin] age gate passed: target age " + ageNow.ToString("F1") + "s");
        }
        // 2) 句柄
        hProc = OpenProcess(0x1F0FFF, false, pid);
        int openErr = Marshal.GetLastWin32Error();
        Log("[pin] OpenProcess(0x1F0FFF) -> 0x" + hProc.ToString("x") + " err=" + openErr);
        if (hProc == IntPtr.Zero) return;
        // 3) 模块基址（重枚举，不用缓存的旧值）
        baseAddr = IntPtr.Zero;
        for (int i = 0; i < 160 && baseAddr == IntPtr.Zero; i++) { baseAddr = GetModuleBase(pid); if (baseAddr == IntPtr.Zero) Thread.Sleep(50); }
        if (baseAddr == IntPtr.Zero) { Log("[pin] FAIL no module base"); return; }
        Log("[pin] module base=0x" + baseAddr.ToString("x"));
        // 4) sig 轮询至 .text 解密
        bool sigOk = false;
        var sw = Stopwatch.StartNew();
        while (sw.ElapsedMilliseconds < 2500) {
            var sig = ReadBytes((IntPtr)((long)baseAddr + SIG_RVA), 3);
            if (sig != null && sig.Length == 3 && sig[0] == 0x0F && sig[1] == 0x94 && sig[2] == 0xC3) { sigOk = true; break; }
            Thread.Sleep(20);
        }
        if (!sigOk) { Log("[pin] SKIP sig mismatch (build changed?)"); return; }
        Log("[pin] sig OK 0f94c3 — starting " + WRITERS + " writers");
        // 5) 先解析 "0" 字面量（zeroStrAddr + zeroStrPtr）再写槽位 —— 顺序在
        //    SvcNormalize 内部保证（Bug#1）。此处不再事后补填。
        SvcNormalize();
        // 6) 线程
        var threads = new Thread[WRITERS];
        for (int i = 0; i < WRITERS; i++) { threads[i] = new Thread(WriterLoop); threads[i].Priority = ThreadPriority.Highest; threads[i].IsBackground = true; threads[i].Start(); }
        var svcT = new Thread(SvcLoop); svcT.IsBackground = true; svcT.Start();
        // 7) 主循环：窗口计时
        sw.Restart();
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
            Log("[pin] t+" + (sw.ElapsedMilliseconds/1000) + "s writes=" + c + " (+"
                + (c-last) + ") lastErr=" + lastWriteErr);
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

    static void Respawn(int pid) {
        // 三道闸：stop 旗标 / 代数上限 / 目标存活。缺一道链就会失控或杀不掉。
        try {
            string exe = System.Reflection.Assembly.GetExecutingAssembly().Location;
            string dir = System.IO.Path.GetDirectoryName(exe);
            string stopFlag = System.IO.Path.Combine(dir, "uncensor.stop");
            if (System.IO.File.Exists(stopFlag)) { Log("[pin] respawn skipped: uncensor.stop"); return; }
            if (gen <= 0) { Log("[pin] respawn skipped: gen limit reached (" + gen + ")"); return; }
            IntPtr h = OpenProcess(0x1000, false, pid);   // PROCESS_QUERY_LIMITED_INFORMATION
            if (h == IntPtr.Zero) { Log("[pin] respawn skipped: target gone"); return; }
            CloseHandle(h);
            var psi = new ProcessStartInfo();
            psi.FileName = exe;
            psi.Arguments = "--any " + pid + " --gens " + (gen - 1);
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
