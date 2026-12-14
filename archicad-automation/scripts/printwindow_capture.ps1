# Capture one top-level window by exact title with PrintWindow (PW_RENDERFULLCONTENT = 2),
# so covered windows (e.g. a Tapir palette behind the chat app) are captured correctly.
# Must run in the user's interactive session (scheduled task, Interactive principal), not in
# the SSH session 0. Writes <Out>.jpg, <Out>.b64 (base64 with line breaks) and <Out>.log.
# Usage: powershell -File printwindow_capture.ps1 -Title "Heizlast DIN EN 12831-1" -Out C:\Users\<user>\Tapir\capture\pw
param([Parameter(Mandatory)][string]$Title, [Parameter(Mandatory)][string]$Out, [int]$MaxSide = 1100)
$ErrorActionPreference = "Continue"
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System; using System.Text; using System.Runtime.InteropServices;
public class PW { public delegate bool P(IntPtr h, IntPtr l);
[DllImport("user32.dll")] public static extern bool EnumWindows(P p, IntPtr l);
[DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
[DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
[DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
[DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
public struct R { public int L,T,Ri,B; }
public static IntPtr Find(string t){ IntPtr f=IntPtr.Zero; EnumWindows((h,l)=>{ var s=new StringBuilder(256); GetWindowText(h,s,256); if(IsWindowVisible(h) && s.ToString()==t){ f=h; return false;} return true; }, IntPtr.Zero); return f; } }
'@
[PW]::SetProcessDPIAware() | Out-Null
$h = [PW]::Find($Title)
if ($h -eq [IntPtr]::Zero) { "not found: $Title" | Set-Content "$Out.log"; exit 1 }
$r = New-Object PW+R; [PW]::GetWindowRect($h, [ref]$r) | Out-Null
$w = $r.Ri - $r.L; $hh = $r.B - $r.T
$bmp = New-Object Drawing.Bitmap $w, $hh
$g = [Drawing.Graphics]::FromImage($bmp); $dc = $g.GetHdc(); $ok = [PW]::PrintWindow($h, $dc, 2); $g.ReleaseHdc($dc)
$s = [Math]::Min(1.0, $MaxSide / [Math]::Max($w, $hh))
$cb = New-Object Drawing.Bitmap ([int]($w * $s)), ([int]($hh * $s))
$cg = [Drawing.Graphics]::FromImage($cb); $cg.InterpolationMode = 'HighQualityBicubic'; $cg.DrawImage($bmp, 0, 0, $cb.Width, $cb.Height)
$enc = [Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
$ep = New-Object Drawing.Imaging.EncoderParameters 1
$ep.Param[0] = New-Object Drawing.Imaging.EncoderParameter ([Drawing.Imaging.Encoder]::Quality), 80L
$cb.Save("$Out.jpg", $enc, $ep)
[IO.File]::WriteAllText("$Out.b64", [Convert]::ToBase64String([IO.File]::ReadAllBytes("$Out.jpg"), [Base64FormattingOptions]::InsertLineBreaks))
"PrintWindow=$ok ${w}x${hh}" | Set-Content "$Out.log"
