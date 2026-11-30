$ErrorActionPreference = "Continue"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$GameDir = Join-Path $RepoRoot "game"
$WinOutDir = Join-Path $RepoRoot "builds\windows"
$SteamOutDir = Join-Path $RepoRoot "builds\steam_depot"
$TemplateDir = Join-Path $env:APPDATA "Godot\export_templates\4.7.2.stable"
$ReleaseTemplateExe = Join-Path $TemplateDir "windows_release_x86_64.exe"

function Find-GodotBinary {
    $cmd = Get-Command "godot" -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $wingetPkgs = Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages"
    $found = Get-ChildItem -Path $wingetPkgs -Filter "*Godot*console*.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
    if ($found) { return $found }
    return $null
}

$GodotBin = Find-GodotBinary
if (-not $GodotBin) {
    Write-Error "Godot 4.7.2 console binary not found."
    exit 1
}

if (-not (Test-Path $ReleaseTemplateExe)) {
    Write-Host "[build_release] Downloading official Godot 4.7.2 export templates via curl.exe..."
    $dlDir = Join-Path $RepoRoot ".local_tools\downloads"
    New-Item -ItemType Directory -Force -Path $dlDir, $TemplateDir | Out-Null
    $tpzZip = Join-Path $dlDir "Godot_v4.7.2-stable_export_templates.zip"
    if (Test-Path $tpzZip) { Remove-Item $tpzZip -Force }
    & curl.exe -fsSL -o $tpzZip "https://github.com/godotengine/godot/releases/download/4.7.2-stable/Godot_v4.7.2-stable_export_templates.tpz"
    if ($LASTEXITCODE -ne 0) {
        Write-Error "[build_release] Failed to download export templates."
        exit 1
    }
    Write-Host "[build_release] Extracting windows_release_x86_64.exe & templates..."
    $extractDir = Join-Path $dlDir "templates_extract"
    if (Test-Path $extractDir) { Remove-Item $extractDir -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $extractDir | Out-Null
    & tar.exe -xf $tpzZip -C $extractDir
    Copy-Item "$extractDir\templates\*" $TemplateDir -Recurse -Force
    Write-Host "[build_release] Installed Godot 4.7.2 export templates to $TemplateDir"
}

if (Test-Path $WinOutDir) { Remove-Item $WinOutDir -Recurse -Force }
if (Test-Path $SteamOutDir) { Remove-Item $SteamOutDir -Recurse -Force }
New-Item -ItemType Directory -Force -Path $WinOutDir, $SteamOutDir | Out-Null

$SingleExePath = Join-Path $WinOutDir "ProjectAetherSpire.exe"
$SteamExePath = Join-Path $SteamOutDir "ProjectAetherSpire.exe"

Write-Host "[build_release] Exporting Windows Portable (Single EXE)..."
& $GodotBin --headless --path $GameDir --export-release "Windows Portable (Single EXE)" $SingleExePath 2>&1 | ForEach-Object { Write-Host $_ }
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $SingleExePath)) {
    Write-Error "[build_release] Single EXE export failed!"
    exit 1
}

$winFiles = Get-ChildItem -Path $WinOutDir -File
Write-Host "[build_release] Files in builds/windows/: $(($winFiles | Select-Object -ExpandProperty Name) -join ', ')"
if ($winFiles.Count -ne 1 -or $winFiles[0].Name -ne "ProjectAetherSpire.exe") {
    Write-Error "[build_release] Expected strictly 1 standalone EXE in builds/windows/, found $($winFiles.Count) files!"
    exit 1
}
$sizeMB = [Math]::Round($winFiles[0].Length / 1MB, 2)
Write-Host "[build_release] Verified TRUE SINGLE-FILE EXE: $SingleExePath ($sizeMB MB, zero DLLs, zero external PCK)"

Write-Host "[build_release] Exporting Windows Steam Depot..."
& $GodotBin --headless --path $GameDir --export-release "Windows Steam Depot" $SteamExePath 2>&1 | ForEach-Object { Write-Host $_ }
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $SteamExePath)) {
    Write-Error "[build_release] Steam Depot export failed!"
    exit 1
}
Copy-Item (Join-Path $RepoRoot "THIRD_PARTY_NOTICES.txt") (Join-Path $SteamOutDir "THIRD_PARTY_NOTICES.txt") -Force

Write-Host "[build_release] Running automated headless smoke test on ProjectAetherSpire.exe..."
& $SingleExePath --headless --quit 2>&1 | ForEach-Object { Write-Host $_ }
if ($LASTEXITCODE -ne 0) {
    Write-Error "[build_release] Smoke test failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}

Write-Host "[build_release] ALL RELEASE BUILDS AND SMOKE TESTS PASSED!"
exit 0
