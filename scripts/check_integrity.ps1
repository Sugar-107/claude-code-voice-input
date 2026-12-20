# check_integrity.ps1
# Check whether a directory/file carries a Windows "Mandatory Label" (integrity level).
#
# Why: if a folder is tagged "Low Mandatory Level" (e.g. some sandboxed workspaces),
# EVERY executable started from it runs at Low integrity. A Low-integrity Handy then:
#   - logs "tray icon error: 拒绝访问 (os error 5)" / "Failed to apply autostart setting"
#   - gets blocked by its own check before pasting ("Integrity levels: foreground Level(8192), Handy Some(4096)")
#   - fails to write its Run key for autostart
# Fix: move the portable Handy folder to a normal directory (e.g. D:\voice-input or %LOCALAPPDATA%\Handy).
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File check_integrity.ps1 -Path "D:\voice-input\handy-portable\handy.exe"
#   powershell -NoProfile -ExecutionPolicy Bypass -File check_integrity.ps1 -Path "D:\voice-input\handy-portable" -Recurse

param(
    [Parameter(Mandatory = $true)][string]$Path,
    [switch]$Recurse
)

# 注意：icacls 在域信任异常的环境会往 stderr 打一行警告，但 stdout 仍有完整 ACL。
# 所以这里把 stderr 丢弃，只解析 stdout，避免误报 icacls failed。
$ErrorActionPreference = 'Continue'
if (-not (Test-Path -LiteralPath $Path)) { Write-Error "Path not found: $Path"; exit 2 }

$items = @(Get-Item -LiteralPath $Path)
if ($Recurse -and (Get-Item -LiteralPath $Path).PSIsContainer) {
    $items += @(Get-ChildItem -LiteralPath $Path -Recurse -File -ErrorAction SilentlyContinue)
}

$low = @()
foreach ($p in $items) {
    try {
        $out = & icacls $p.FullName 2>$null | Out-String
        $m = [regex]::Match($out, 'Mandatory Label\\([^:]+):')
        if ($m.Success) {
            $label = $m.Groups[1].Value.Trim()
            Write-Output ("{0,-70} label={1}" -f $p.FullName, $label)
            if ($label -match 'Low') { $low += $p.FullName }
        } else {
            Write-Output ("{0,-70} label=(none / Medium)" -f $p.FullName)
        }
    } catch {
        Write-Output ("{0,-70} (icacls failed: {1})" -f $p.FullName, $_.Exception.Message)
    }
}

if ($low.Count -gt 0) {
    Write-Output ""
    Write-Output "[WARN] Low Mandatory Level detected on $($low.Count) item(s)."
    Write-Output "       Executables started from this location run at Low integrity and cannot paste into normal windows."
    Write-Output "       Recommended fix: copy the portable folder to e.g. D:\voice-input\ or %LOCALAPPDATA%\Handy\ and run from there."
    exit 1
}
Write-Output ""
Write-Output "[OK] No Low Mandatory Level label found."
exit 0
