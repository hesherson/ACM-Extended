# Ws47.ps1: start a process on a NEW, non-interactive window station (not WinSta0).
# Only WinSta0 has the display's input: a process on another window station has no keyboard, no mouse, and
# (to be checked by probe47.ps1 before any game is started there) no access to the cursor or its clip rectangle.
# Nothing here calls SetForegroundWindow, SetCursorPos, ClipCursor or SendInput.
if (-not ('Ws47' -as [type])) {
Add-Type @"
using System; using System.Text; using System.Runtime.InteropServices;
public static class Ws47 {
 [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] public struct SI { public int cb; public string r; public string desk; public string title; public int x, y, xs, ys, xc, yc, fill, flags; public short show; public short cb2; public IntPtr r2, i, o, e; }
 [StructLayout(LayoutKind.Sequential)] public struct PI { public IntPtr hp, ht; public int pid, tid; }
 [StructLayout(LayoutKind.Sequential)] public struct RECT { public int l, t, r, b; }
 [StructLayout(LayoutKind.Sequential)] public struct POINT { public int x, y; }
 [DllImport("user32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern IntPtr CreateWindowStationW(string name, uint flags, uint access, IntPtr sa);
 [DllImport("user32.dll", SetLastError=true)] static extern bool CloseWindowStation(IntPtr h);
 [DllImport("user32.dll", SetLastError=true)] static extern IntPtr GetProcessWindowStation();
 [DllImport("user32.dll", SetLastError=true)] static extern bool SetProcessWindowStation(IntPtr h);
 [DllImport("user32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern IntPtr CreateDesktopW(string name, IntPtr dev, IntPtr dm, uint flags, uint access, IntPtr sa);
 [DllImport("user32.dll", SetLastError=true)] static extern bool CloseDesktop(IntPtr h);
 [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern bool CreateProcessW(string app, StringBuilder cmd, IntPtr pa, IntPtr ta, bool inh, uint f, IntPtr env, string cwd, ref SI si, out PI pi);
 [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
 [DllImport("user32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern bool GetUserObjectInformationW(IntPtr h, int index, StringBuilder info, int len, out int need);
 [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
 [DllImport("user32.dll")] public static extern bool GetClipCursor(out RECT r);
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out int pid);
 public static IntPtr Station, Desktop; public static string StationName;
 // a new window station with one desktop 'default' in it; this process stays on its own station
 public static string Create(string name) {
  IntPtr old = GetProcessWindowStation();
  IntPtr ws = CreateWindowStationW(null, 0, 0x02000000, IntPtr.Zero);   // MAXIMUM_ALLOWED; a name needs administrator rights, so the system names it
  if (ws != IntPtr.Zero) { var sn = new StringBuilder(256); int nn; GetUserObjectInformationW(ws, 2, sn, 512, out nn); name = sn.ToString(); }
  if (ws == IntPtr.Zero) throw new Exception("CreateWindowStation " + Marshal.GetLastWin32Error());
  if (!SetProcessWindowStation(ws)) { int e = Marshal.GetLastWin32Error(); CloseWindowStation(ws); throw new Exception("SetProcessWindowStation " + e); }
  IntPtr d = CreateDesktopW("default", IntPtr.Zero, IntPtr.Zero, 0, 0x10000000, IntPtr.Zero);
  int de = Marshal.GetLastWin32Error();
  if (!SetProcessWindowStation(old)) throw new Exception("could not return to the own window station " + Marshal.GetLastWin32Error());
  if (d == IntPtr.Zero) { CloseWindowStation(ws); throw new Exception("CreateDesktop " + de); }
  Station = ws; Desktop = d; StationName = name; return name + "\\default"; }
 public static void Close() { if (Desktop != IntPtr.Zero) CloseDesktop(Desktop); if (Station != IntPtr.Zero) CloseWindowStation(Station); Desktop = IntPtr.Zero; Station = IntPtr.Zero; }
 public static int Start(string desk, string exe, string args, string cwd, bool noWindow) {
  SI si = new SI(); si.cb = Marshal.SizeOf(typeof(SI)); si.desk = desk; si.flags = 0x80;   // STARTF_FORCEOFFFEEDBACK
  PI pi; StringBuilder cmd = new StringBuilder("\"" + exe + "\" " + args);
  uint f = noWindow ? 0x08000000u : 0u;
  if (!CreateProcessW(null, cmd, IntPtr.Zero, IntPtr.Zero, false, f, IntPtr.Zero, cwd, ref si, out pi)) throw new Exception("CreateProcess " + Marshal.GetLastWin32Error() + " " + exe);
  CloseHandle(pi.hp); CloseHandle(pi.ht); return pi.pid; }
 public static string Clip() { RECT k; GetClipCursor(out k); return k.l + "," + k.t + "," + k.r + "," + k.b; }
 public static string Cursor() { POINT c; GetCursorPos(out c); return c.x + "," + c.y; }
 public static int FgPid() { int p; GetWindowThreadProcessId(GetForegroundWindow(), out p); return p; }
}
"@
}

# A test Arma that crashes leaves its CrashReporter.exe behind: on the hidden window station nobody can close its window. Steam counts it as
# part of the running game, so for Steam that game never ends, and after some of them it hands out no more tickets ("Invalid Steam ticket",
# 25 December). Closes only the reporters whose parent is a game the calling script started ($Parents, since $Since).
function Close-CrashReports([int[]]$Parents,[datetime]$Since) {
  Get-CimInstance Win32_Process -Filter "Name='CrashReporter.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $Parents -contains [int]$_.ParentProcessId -and $_.CreationDate -ge $Since } |
    ForEach-Object { try { Stop-Process -Id $_.ProcessId -Force -ErrorAction Stop; Log "closed the crash report $($_.ProcessId) of $($_.ParentProcessId)" } catch {} }
}
