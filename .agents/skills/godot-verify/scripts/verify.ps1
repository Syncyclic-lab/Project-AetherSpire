$ErrorActionPreference = "Continue"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..\..")).Path
$GameDir = Join-Path $RepoRoot "game"

function Find-GodotBinary {
    $candidates = @()
    $cmd = Get-Command "godot" -ErrorAction SilentlyContinue
    if ($cmd) { $candidates += $cmd.Source }

    $localTools = Join-Path $RepoRoot ".local_tools\godot"
    if (Test-Path $localTools) {
        $candidates += Get-ChildItem -Path $localTools -Filter "*Godot*console*.exe" -Recurse | Select-Object -ExpandProperty FullName
        $candidates += Get-ChildItem -Path $localTools -Filter "*Godot*.exe" -Recurse | Select-Object -ExpandProperty FullName
    }

    $wingetPkgs = Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages"
    if (Test-Path $wingetPkgs) {
        $candidates += Get-ChildItem -Path $wingetPkgs -Filter "*Godot*console*.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
        $candidates += Get-ChildItem -Path $wingetPkgs -Filter "*Godot*.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
    }

    foreach ($c in $candidates) {
        if ($c -and (Test-Path $c)) {
            return $c
        }
    }
    return $null
}

$GodotBin = Find-GodotBinary
if (-not $GodotBin) {
    Write-Error "Godot 4.7.2 executable not found. Install via winget or place in .local_tools/godot/."
    exit 1
}

Write-Host "[godot-verify] Using Godot: $GodotBin"
& $GodotBin --version

Write-Host "[godot-verify] Step 1: Headless import & script validation..."
$importOutput = & $GodotBin --headless --path $GameDir --import --quit 2>&1
$importExit = $LASTEXITCODE
$importOutput | ForEach-Object { Write-Host $_ }
if ($importExit -ne 0) {
    Write-Error "[godot-verify] Headless import failed with exit code $importExit"
    exit $importExit
}

$errorLines = $importOutput | Where-Object { $_ -match "SCRIPT ERROR:|Parse Error:|ERROR:" }
if ($errorLines.Count -gt 0) {
    Write-Error "[godot-verify] Detected Godot errors during import:`n$($errorLines -join "`n")"
    exit 1
}

$GutCmd = Join-Path $GameDir "addons\gut\gut_cmdln.gd"
if (-not (Test-Path $GutCmd)) {
    Write-Error "[godot-verify] GUT addon not found at $GutCmd"
    exit 1
}

Write-Host "[godot-verify] Step 2: Running GUT unit test suite..."
$gutOutput = & $GodotBin --headless --path $GameDir -s addons/gut/gut_cmdln.gd -gdir=res://tests/unit -gexit 2>&1
$gutExit = $LASTEXITCODE
$gutOutput | ForEach-Object { Write-Host $_ }
if ($gutExit -ne 0) {
    Write-Error "[godot-verify] GUT tests failed with exit code $gutExit"
    exit $gutExit
}

Write-Host "[godot-verify] ALL CHECKS PASSED."
exit 0
