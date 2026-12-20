# probe_terminal.ps1
# Simulates a real terminal input box: reads characters one by one and writes them
# to -OutFile after EVERY keystroke, so you can verify that Handy's Ctrl+V paste
# (or a typed sentence) actually landed in a console window.
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File probe_terminal.ps1 -OutFile "D:\tmp\probe-out.txt"
#   Then make the new console window the foreground (title: PasteTerminalProbe), press
#   Alt+Shift to record, speak, press Alt+Shift again; the pasted text appears in -OutFile.
#   Press Enter to finish.

param(
    [Parameter(Mandatory = $true)][string]$OutFile
)

$Host.UI.RawUI.WindowTitle = 'PasteTerminalProbe'
$dir = Split-Path -Parent $OutFile
if ($dir -and -not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
[IO.File]::WriteAllText($OutFile, '', [Text.UTF8Encoding]::new($false))

$buf = ''
while ($true) {
    $k = [Console]::ReadKey($true)
    if ($k.Key -eq 'Enter') { break }
    if ($k.Key -eq 'Backspace') {
        if ($buf.Length -gt 0) { $buf = $buf.Substring(0, $buf.Length - 1) }
    } else {
        $buf += $k.KeyChar
    }
    [IO.File]::WriteAllText($OutFile, $buf, [Text.UTF8Encoding]::new($false))
}
[IO.File]::WriteAllText("$OutFile.done", $buf, [Text.UTF8Encoding]::new($false))
Start-Sleep -Seconds 5
