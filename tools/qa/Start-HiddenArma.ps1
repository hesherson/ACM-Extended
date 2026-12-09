# Start-HiddenArma.ps1: run test Armas (and any helper that must touch their window) on a separate Windows desktop.
#
# A process started on a desktop that is not the input desktop cannot activate a window on the user's desktop, does not
# get the user's keyboard or mouse, and cannot move or clip the user's cursor (SetCursorPos / ClipCursor fail off the
# input desktop). The desktop is never switched to (no SwitchDesktop). Nothing here calls SetForegroundWindow,
# SetCursorPos, ClipCursor, SendInput or mouse_event on the user's desktop.
#
# Dot-source it, then:
#   $d    = New-QaDesktop                                   # WinSta0\acme_qa_<pid of this PowerShell>
#   $proof= Start-QaProof $d 'F:\...\proof.log'               # samples the user's desktop 5x a second
#   $apid = Start-QaProcess $d 'F:\...\arma3_x64.exe' $armaArgs $armaDir
#   $hpid = Start-QaProcess $d 'python.exe' '"rec.py" ...' $dir -NoWindow   # a helper that grabs the test window
#   Add-QaProofPid $proof $apid                              # (any pid started on the desktop)
#   ...
#   Stop-QaProcess $apid                                     # only a pid you started
#   $sum  = Stop-QaProof $proof                              # one line: samples, foreground changes, any owned by a test pid
#   Close-QaDesktop $d
#
# Get-QaWindows $d lists the windows on the desktop (EnumDesktopWindows): title, pid, client size.
param()
if (-not ('QaDesk' -as [type])) {
Add-Type @"
using System; using System.IO; using System.Text; using System.Threading; using System.Collections.Generic; using System.Runtime.InteropServices;
public static class QaDesk {
 [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] public struct SI { public int cb; public string r; public string desk; public string title; public int x, y, xs, ys, xc, yc, fill, flags; public short show; public short cb2; public IntPtr r2, i, o, e; }
 [StructLayout(LayoutKind.Sequential)] public struct PI { public IntPtr hp, ht; public int pid, tid; }
 [StructLayout(LayoutKind.Sequential)] public struct RECT { public int l, t, r, b; }
 [StructLayout(LayoutKind.Sequential)] public struct POINT { public int x, y; }
 [DllImport("user32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern IntPtr CreateDesktopW(string name, IntPtr dev, IntPtr dm, uint flags, uint access, IntPtr sa);
 [DllImport("user32.dll", SetLastError=true)] static extern bool CloseDesktop(IntPtr h);
 [DllImport("user32.dll", SetLastError=true)] static extern IntPtr OpenInputDesktop(uint flags, bool inherit, uint access);
 [DllImport("user32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern bool GetUserObjectInformationW(IntPtr h, int index, StringBuilder info, int len, out int need);
 delegate bool EP(IntPtr h, IntPtr l);
 [DllImport("user32.dll")] static extern bool EnumDesktopWindows(IntPtr desk, EP cb, IntPtr l);
 [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern bool CreateProcessW(string app, StringBuilder cmd, IntPtr pa, IntPtr ta, bool inh, uint f, IntPtr env, string cwd, ref SI si, out PI pi);
 [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
 [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] static extern bool GetCursorPos(out POINT p);
 [DllImport("user32.dll")] static extern bool GetClipCursor(out RECT r);
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out int pid);
 [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr h, out RECT r);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetWindowTextW(IntPtr h, StringBuilder s, int n);

 public static IntPtr Create(string name) {
  // GENERIC_ALL on a new desktop of this window station (WinSta0); it is not switched to
  IntPtr h = CreateDesktopW(name, IntPtr.Zero, IntPtr.Zero, 0, 0x10000000, IntPtr.Zero);
  if (h == IntPtr.Zero) throw new Exception("CreateDesktop " + Marshal.GetLastWin32Error());
  return h; }
 public static bool Close(IntPtr h) { return CloseDesktop(h); }
 public static int Start(string desk, string exe, string args, string cwd, bool noWindow) {
  SI si = new SI(); si.cb = Marshal.SizeOf(typeof(SI)); si.desk = "WinSta0\\" + desk; si.flags = 0x80;   // STARTF_FORCEOFFFEEDBACK
  PI pi; StringBuilder cmd = new StringBuilder("\"" + exe + "\" " + args);
  uint f = noWindow ? 0x08000000u : 0u;   // CREATE_NO_WINDOW for console helpers
  if (!CreateProcessW(null, cmd, IntPtr.Zero, IntPtr.Zero, false, f, IntPtr.Zero, cwd, ref si, out pi)) throw new Exception("CreateProcess " + Marshal.GetLastWin32Error() + " " + exe);
  CloseHandle(pi.hp); CloseHandle(pi.ht); return pi.pid; }
 public static string InputDesktop() {
  IntPtr h = OpenInputDesktop(0, false, 0x0001);   // DESKTOP_READOBJECTS
  if (h == IntPtr.Zero) return "(locked or secure desktop)";
  var s = new StringBuilder(256); int n; GetUserObjectInformationW(h, 2, s, 512, out n); CloseDesktop(h); return s.ToString(); }
 public static List<string> Windows(IntPtr desk) {
  var r = new List<string>();
  EnumDesktopWindows(desk, (h, l) => { int p; GetWindowThreadProcessId(h, out p); var s = new StringBuilder(256); GetWindowTextW(h, s, 256); RECT c; GetClientRect(h, out c);
   r.Add(h + "|pid " + p + "|visible " + IsWindowVisible(h) + "|client " + (c.r - c.l) + "x" + (c.b - c.t) + "|'" + s + "'"); return true; }, IntPtr.Zero);
  return r; }

 // ---- proof: the user's desktop sampled 5x a second; a line is written when anything changes
 public class Proof {
  public string Path; public HashSet<int> Pids = new HashSet<int>(); volatile bool stop; Thread t;
  public int Samples, FgChanges, CursorChanges, ClipChanges, FgTest, InputNotDefault;
  public void Run() {
   IntPtr lastFg = (IntPtr)(-1); int lx = int.MinValue, ly = 0; string lastClip = null, lastIn = null;
   using (var w = new StreamWriter(Path, true)) {
    w.AutoFlush = true;
    w.WriteLine(DateTime.Now.ToString("HH:mm:ss.fff") + " proof start; input desktop '" + InputDesktop() + "'");
    while (!stop) {
     IntPtr fg = GetForegroundWindow(); int fp; GetWindowThreadProcessId(fg, out fp);
     POINT c; GetCursorPos(out c); RECT k; GetClipCursor(out k); string clip = k.l + "," + k.t + "," + k.r + "," + k.b;
     string inp = InputDesktop(); bool test; lock (Pids) test = Pids.Contains(fp);
     Samples++;
     string ts = DateTime.Now.ToString("HH:mm:ss.fff");
     if (fg != lastFg) { if (lastFg != (IntPtr)(-1)) FgChanges++; if (test) FgTest++;
      string pn = ""; try { pn = System.Diagnostics.Process.GetProcessById(fp).ProcessName; } catch {}
      w.WriteLine(ts + " foreground " + fg + " pid " + fp + " " + pn + (test ? "  <-- A TEST PROCESS" : "")); lastFg = fg; }
     if (c.x != lx || c.y != ly) { if (lx != int.MinValue) CursorChanges++; lx = c.x; ly = c.y; }
     if (clip != lastClip) { if (lastClip != null) ClipChanges++; w.WriteLine(ts + " cursor clip " + clip + " (cursor at " + c.x + "," + c.y + ")"); lastClip = clip; }
     if (inp != lastIn) { if (inp != "Default") InputNotDefault++; w.WriteLine(ts + " input desktop '" + inp + "'"); lastIn = inp; }
     Thread.Sleep(200);
    }
    w.WriteLine(DateTime.Now.ToString("HH:mm:ss.fff") + " proof end; " + Summary());
   } }
  public string Summary() { return "samples " + Samples + "; foreground changes " + FgChanges + ", of them to a test process " + FgTest + "; cursor moved in " + CursorChanges + " samples (the user's own hand); clip changes " + ClipChanges + "; input desktop other than Default " + InputNotDefault; }
  public void AddPid(int p) { lock (Pids) Pids.Add(p); }
  public void Begin() { t = new Thread(Run); t.IsBackground = true; t.Start(); }
  public string End() { stop = true; if (t != null) t.Join(3000); return Summary(); }
 }
}
"@
}

function New-QaDesktop([string]$Name = ('acme_qa_' + $PID)) {
  $h = [QaDesk]::Create($Name)
  [pscustomobject]@{ Name = $Name; Handle = $h }
}
function Start-QaProcess($Desk, [string]$Exe, [string]$Arguments, [string]$Cwd, [switch]$NoWindow) {
  if (-not $Cwd) { $Cwd = Split-Path -Parent $Exe }
  if (-not [IO.Path]::IsPathRooted($Exe)) { $Exe = (Get-Command $Exe -CommandType Application | Select-Object -First 1).Source }
  [QaDesk]::Start($Desk.Name, $Exe, $Arguments, $Cwd, [bool]$NoWindow)
}
function Get-QaWindows($Desk) { [QaDesk]::Windows($Desk.Handle) }
function Stop-QaProcess([int]$ProcessId) {
  # only a pid this script started: the caller passes its own
  $p = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
  if ($p) { $p.Kill(); $p.WaitForExit(10000) | Out-Null; return $p.HasExited }
  $true
}
function Close-QaDesktop($Desk) { [QaDesk]::Close($Desk.Handle) }
function Start-QaProof($Desk, [string]$Path) { $p = New-Object QaDesk+Proof; $p.Path = $Path; $p.Begin(); $p }
function Add-QaProofPid($Proof, [int]$ProcessId) { $Proof.AddPid($ProcessId) }
function Stop-QaProof($Proof) { $Proof.End() }
