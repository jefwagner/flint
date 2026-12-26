# Build wheels with the system's math library and with CORE-MATH, install each
# in its own environment, run the tests and compare the speed in numpy arrays:
#   powershell -ExecutionPolicy Bypass -File vendor\core-math\tools\run_package.ps1
# Needs uv, and the Clang component of the Visual Studio 2022 Build Tools.
param([string]$Python = "3.12")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$root = (Resolve-Path "..\..\..").Path
$work = Join-Path $PSScriptRoot "build\package"

function Check($what) {
    if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: $what"; exit 1 }
}

if (Test-Path $work) { Remove-Item -Recurse -Force $work }
foreach ($kind in @("system", "core-math")) {
    $out = Join-Path $work $kind
    $source = Join-Path $out "source"
    Write-Host "=== $kind, Python $Python"
    # A copy without earlier builds
    New-Item -ItemType Directory -Force "$source\src\flint" | Out-Null
    New-Item -ItemType Directory -Force "$source\vendor\core-math" | Out-Null
    Get-ChildItem "$root\vendor\core-math" | Where-Object { $_.Name -ne "tools" } |
        Copy-Item -Recurse -Destination "$source\vendor\core-math"
    foreach ($file in @("setup.py", "pyproject.toml", "MANIFEST.in", "readme.md", "LICENSE")) {
        Copy-Item "$root\$file" $source
    }
    foreach ($type in @("*.c", "*.h", "*.py")) {
        Copy-Item "$root\src\flint\$type" "$source\src\flint"
    }
    if ($kind -eq "system") { $env:FLINT_SYSTEM_MATH = "1" } else { $env:FLINT_SYSTEM_MATH = "" }
    & uv build --wheel -p $Python -o $out $source
    Check "build"
    & uv venv -q -p $Python "$out\venv"
    Check "venv"
    $wheel = (Get-ChildItem "$out\*.whl").FullName
    & uv pip install -q -p "$out\venv\Scripts\python.exe" pytest $wheel
    Check "install"
    & "$out\venv\Scripts\python.exe" -m pytest -q "$root\tests"
    if ($LASTEXITCODE -ne 0) { Write-Host "TESTS FAILED: $kind" }
}
$env:FLINT_SYSTEM_MATH = ""
$old = "$work\system\venv\Scripts\python.exe"
$new = "$work\core-math\venv\Scripts\python.exe"
& $old bench_numpy.py "$work\1.json"
Check "benchmark"
& $new bench_numpy.py "$work\2.json"
Check "benchmark"
$env:FLINT_NO_FMA = "1"
& $new bench_numpy.py "$work\3.json"
Check "benchmark"
$env:FLINT_NO_FMA = ""
Write-Host "=== Nanoseconds per flint"
& $new bench_numpy.py --compare "$work\1.json" "$work\2.json" "$work\3.json"
