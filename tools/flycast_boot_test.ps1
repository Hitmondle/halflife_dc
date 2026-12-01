# Boot a GDI in Flycast, optionally send timed key presses, and capture the window at fixed times.
# usage: flycast_boot_test.ps1 -Gdi <disc.gdi> -Out <dir> [-Times 15,40,75]
#          [-Keys '82=Return','90=Down','92=Return'] [-Flycast D:\Flycast\flycast.exe] [-Keep]
# Keys: "<seconds>=<System.Windows.Forms.Keys name>[+hold_ms]", e.g. '100=Up+1500' holds Up for 1.5 s.
# Flycast forwards the PC keyboard to the Dreamcast keyboard port (maple_sdl_keyboard in emu.cfg).
param(
    [Parameter(Mandatory)] [string]$Gdi,
    [Parameter(Mandatory)] [string]$Out,
    [int[]]$Times = @(15, 40, 75),
    [string[]]$Keys = @(),
    [string]$Flycast = $(if ($env:HLDC_FLYCAST) { $env:HLDC_FLYCAST } else { 'D:\Flycast\flycast.exe' }),
    [switch]$Keep
)
Add-Type -AssemblyName System.Drawing, System.Windows.Forms
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class W {
  [StructLayout(LayoutKind.Sequential)] public struct R { public int L, T, Ri, B; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint code, uint type);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
  static bool Ext(uint vk) { return vk==0x25||vk==0x26||vk==0x27||vk==0x28||vk==0x2D||vk==0x2E||vk==0x21||vk==0x22||vk==0x23||vk==0x24; }
  public static void Key(uint vk, bool up) {
    uint sc = MapVirtualKey(vk, 0); uint f = 0x0008 | (Ext(vk) ? 0x0001u : 0u) | (up ? 0x0002u : 0u);
    keybd_event((byte)vk, (byte)sc, f, UIntPtr.Zero);
  }
}
'@
[W]::SetProcessDPIAware() | Out-Null
New-Item -ItemType Directory -Force $Out | Out-Null

$events = @()
foreach ($t in $Times) { $events += [pscustomobject]@{ At = [double]$t; Kind = 'shot'; Key = $null; Hold = 0 } }
foreach ($k in $Keys) {
    if ($k -notmatch '^([\d.]+)=(\w+)(?:\+(\d+))?$') { throw "bad key spec: $k" }
    $events += [pscustomobject]@{ At = [double]$Matches[1]; Kind = 'key'; Key = $Matches[2]; Hold = [int]$(if ($Matches[3]) { $Matches[3] } else { 120 }) }
}
$events = $events | Sort-Object At, @{ e = { $_.Kind -eq 'shot' } }

$p = Start-Process $Flycast -ArgumentList "`"$Gdi`"" -WorkingDirectory (Split-Path $Flycast) -PassThru
$t0 = Get-Date
foreach ($e in $events) {
    while (((Get-Date) - $t0).TotalSeconds -lt $e.At) { Start-Sleep -Milliseconds 100 }
    $p.Refresh()
    if ($p.HasExited) { "flycast exited (code $($p.ExitCode)) before t=$($e.At)"; break }
    $h = $p.MainWindowHandle
    [W]::SetForegroundWindow($h) | Out-Null
    if ($e.Kind -eq 'key') {
        $vk = [uint32][System.Windows.Forms.Keys]::($e.Key)
        [W]::Key($vk, $false); Start-Sleep -Milliseconds $e.Hold; [W]::Key($vk, $true)
        "t=$($e.At) key $($e.Key) ($($e.Hold) ms)"
        continue
    }
    Start-Sleep -Milliseconds 200
    $r = New-Object W+R; [W]::GetWindowRect($h, [ref]$r) | Out-Null
    $w = $r.Ri - $r.L; $hh = $r.B - $r.T
    if ($w -le 0 -or $hh -le 0) { "no window at t=$($e.At)"; continue }
    $bmp = New-Object System.Drawing.Bitmap $w, $hh
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.L, $r.T, 0, 0, $bmp.Size)
    $f = Join-Path $Out ("t{0:000.0}.png" -f $e.At)
    $bmp.Save($f, [System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()
    "captured $f ($w x $hh)"
}
if (-not $Keep -and -not $p.HasExited) { Stop-Process -Id $p.Id }
