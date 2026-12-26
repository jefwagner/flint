# Build and run the trial on Windows, from PowerShell:
#   powershell -ExecutionPolicy Bypass -File trial\core-math\run.ps1
# Needs the Clang component of the Visual Studio 2022 Build Tools.
Set-Location $PSScriptRoot
$installer = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer"
$paths = & "$installer\vswhere.exe" -products * -sort -property installationPath
$clang = $null
foreach ($path in $paths) {
    $candidate = Join-Path $path "VC\Tools\Llvm\x64\bin\clang.exe"
    if (-not $clang -and (Test-Path $candidate)) { $clang = $candidate }
}
if (-not $clang) {
    Write-Host "No Clang in these Visual Studio installations:"
    $paths | ForEach-Object { Write-Host "  $_" }
    Write-Host "Add it to one of them: open 'Visual Studio Installer', choose"
    Write-Host "Modify, Individual components, 'C++ Clang Compiler for Windows'."
    exit 1
}
& $clang --version
New-Item -ItemType Directory -Force build | Out-Null
$status = 0
foreach ($options in @(@(), @("-mfma"))) {
    Write-Host "=== clang -O2 $options"
    & $clang -O2 -ffp-contract=off -fno-builtin -D_CRT_SECURE_NO_WARNINGS `
        $options -o build\trial.exe `
        trial.c loops_system.c loops_vendored.c `
        ..\..\vendor\core-math\pow.c ..\..\vendor\core-math\sin.c ..\..\vendor\core-math\cos.c ..\..\vendor\core-math\cbrt.c
    if ($LASTEXITCODE -ne 0) { $status = 1; continue }
    & .\build\trial.exe ..\..\tests\core_math_cases.txt
    if ($LASTEXITCODE -ne 0) { $status = 1 }
}
exit $status
