# Abre um programa numa área de trabalho escondida, tira print da janela dele (PrintWindow) e fecha. O usuário não vê nada.
param([string]$Exe, [string]$Argumentos = "", [int]$Segundos = 8, [string]$Saida)
Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing @'
using System; using System.Runtime.InteropServices; using System.Text; using System.Drawing;
public static class E {
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] public struct SI { public int cb; public string r, desk, title; public int x, y, w, h, cx, cy, fill, flags; public short show, r2; public IntPtr r3, i, o, e; }
  [StructLayout(LayoutKind.Sequential)] public struct PI { public IntPtr hp, ht; public int pid, tid; }
  [StructLayout(LayoutKind.Sequential)] public struct R { public int L, T, Ri, B; }
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr CreateDesktop(string n, IntPtr a, IntPtr b, int f, uint acc, IntPtr s);
  [DllImport("user32.dll")] public static extern bool CloseDesktop(IntPtr d);
  [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] public static extern bool CreateProcess(string app, StringBuilder cmd, IntPtr pa, IntPtr ta, bool inh, int f, IntPtr env, string dir, ref SI si, out PI pi);
  public delegate bool CB(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumDesktopWindows(IntPtr d, CB cb, IntPtr l);
  [DllImport("user32.dll")] public static extern int GetWindowThreadProcessId(IntPtr h, out int pid);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
  public static IntPtr Janela(IntPtr d, int pid) { IntPtr achou = IntPtr.Zero; int maior = 0; EnumDesktopWindows(d, (h, l) => { int p; GetWindowThreadProcessId(h, out p); R r; GetWindowRect(h, out r); int a = (r.Ri - r.L) * (r.B - r.T); if (p == pid && IsWindowVisible(h) && a > maior) { maior = a; achou = h; } return true; }, IntPtr.Zero); return achou; }
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out R r);
  public static string Print(IntPtr h, string arq) { R r; GetClientRect(h, out r); int w = r.Ri - r.L, a = r.B - r.T; using (var b = new Bitmap(w, a)) { using (var g = Graphics.FromImage(b)) { var dc = g.GetHdc(); PrintWindow(h, dc, 3); g.ReleaseHdc(dc); } b.Save(arq); } return w + "x" + a; }
}
'@
$d = [E]::CreateDesktop("JarvisPrint", [IntPtr]::Zero, [IntPtr]::Zero, 0, 0x10000000, [IntPtr]::Zero)
$si = New-Object E+SI; $si.cb = [Runtime.InteropServices.Marshal]::SizeOf($si); $si.desk = 'JarvisPrint'
$pi = New-Object E+PI; $cmd = New-Object Text.StringBuilder ("`"$Exe`" $Argumentos")
if (-not [E]::CreateProcess([NullString]::Value, $cmd, [IntPtr]::Zero, [IntPtr]::Zero, $false, 0, [IntPtr]::Zero, [NullString]::Value, [ref]$si, [ref]$pi)) { "não abriu: " + [Runtime.InteropServices.Marshal]::GetLastWin32Error(); exit 1 }
Start-Sleep $Segundos
$h = [E]::Janela($d, $pi.pid)
if ($h -ne [IntPtr]::Zero) { "print " + [E]::Print($h, $Saida) } else { "sem janela" }
Stop-Process -Id $pi.pid -Force -ErrorAction SilentlyContinue
[void][E]::CloseDesktop($d)
