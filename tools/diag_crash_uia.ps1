param([int]$TargetPid)
$code = @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public static class EnumW2 {
  public delegate bool CB(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(CB cb, IntPtr l);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  public static List<IntPtr> Get(int target) {
    var list = new List<IntPtr>(); uint tp = (uint)target;
    EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p); if (p == tp) list.Add(h); return true; }, IntPtr.Zero);
    return list;
  }
}
'@
try { Add-Type -TypeDefinition $code -ErrorAction Stop } catch {}
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
foreach ($h in [EnumW2]::Get($TargetPid)) {
  $el = [System.Windows.Automation.AutomationElement]::FromHandle($h)
  if ($null -eq $el) { continue }
  if ($el.Current.Name -notmatch 'Fatal') { continue }
  Write-Output ("DLG hwnd={0} name={1}" -f $h, $el.Current.Name)
  $all = $el.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
  foreach ($e in $all) {
    $n = $e.Current.Name
    if ($n) { Write-Output ("  [{0}] {1}" -f $e.Current.ControlType.ProgrammaticName, $n) }
  }
}
