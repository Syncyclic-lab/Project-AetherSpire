$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..\..")).Path
$GameDir = Join-Path $RepoRoot "game"
$ScriptPath = (Resolve-Path (Join-Path $PSScriptRoot "capture_checkpoints.gd")).Path

$cmd = Get-Command "godot" -ErrorAction SilentlyContinue
$GodotBin = if ($cmd) { $cmd.Source } else {
    Get-ChildItem -Path (Join-Path $RepoRoot ".local_tools\godot"), (Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages") -Filter "*Godot*.exe" -Recurse -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -notmatch "console" } |
        Select-Object -First 1 -ExpandProperty FullName
}

if (-not $GodotBin) {
    Write-Error "Godot executable not found."
    exit 1
}

Write-Host "[visual-checkpoint] Capturing 8 viewpoints using $GodotBin..."
& $GodotBin --path $GameDir --script $ScriptPath
exit $LASTEXITCODE
