# Boot a GDI in Flycast and capture the emulator window at fixed times.
# usage: flycast_boot_test.ps1 -Gdi <disc.gdi> -Out <dir> [-Times 15,40,75] [-Flycast D:\Flycast\flycast.exe]
param(
    [Parameter(Mandatory)] [string]$Gdi,
    [Parameter(Mandatory)] [string]$Out,
    [int[]]$Times = @(15, 40, 75),
    [string]$Flycast = $(if ($env:HLDC_FLYCAST) { $env:HLDC_FLYCAST } else { 'D:\Flycast\flycast.exe' })
)
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class W {
  [StructLayout(LayoutKind.Sequential)] public struct R { public int L, T, Ri, B; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
}
'@
[W]::SetProcessDPIAware() | Out-Null
New-Item -ItemType Directory -Force $Out | Out-Null
$p = Start-Process $Flycast -ArgumentList "`"$Gdi`"" -WorkingDirectory (Split-Path $Flycast) -PassThru
$t0 = Get-Date
foreach ($t in $Times) {
    while (((Get-Date) - $t0).TotalSeconds -lt $t) { Start-Sleep -Milliseconds 500 }
    $p.Refresh()
    if ($p.HasExited) { "flycast exited (code $($p.ExitCode)) before t=$t"; break }
    $h = $p.MainWindowHandle
    [W]::SetForegroundWindow($h) | Out-Null
    Start-Sleep -Milliseconds 300
    $r = New-Object W+R; [W]::GetWindowRect($h, [ref]$r) | Out-Null
    $w = $r.Ri - $r.L; $hh = $r.B - $r.T
    if ($w -le 0 -or $hh -le 0) { "no window at t=$t"; continue }
    $bmp = New-Object System.Drawing.Bitmap $w, $hh
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.L, $r.T, 0, 0, $bmp.Size)
    $f = Join-Path $Out ("t{0:D3}.png" -f $t)
    $bmp.Save($f, [System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()
    "captured $f ($w x $hh)"
}
if (-not $p.HasExited) { Stop-Process -Id $p.Id }
