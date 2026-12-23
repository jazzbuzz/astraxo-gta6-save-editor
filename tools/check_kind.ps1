# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Says which kind a built editor folder is and exits 0 only when it is the kind asked for and every other check of
# tools\compare_build.py passes too. compare_build.py reads the kind from the exe without running anything from it
# (read-only). install_when_stopped.ps1 and update_app.ps1 run this (-Kind owner) before they put anything into
# build_out\dist: a user build there would refuse every edited upload under Astra XO 1.6.35 (saves_old_loader), and a
# build straight from the tree is neither kind.
# Exit codes: 0 the kind asked for, and every check passed; 1 another kind, or not a whole build (the CHECK lines say why);
# 2 cannot tell (python, PyInstaller or compare_build.py missing, or compare_build.py stopped before it read the kind);
# 3 (since 0.4.0) the kind asked for, but another check failed, e.g. 'neon data' (a picture without its credit entry).
# update_app.ps1 never deletes a build in build_out\next that answers 0, 2 or 3; install_when_stopped.ps1, update_app.ps1's
# install and publishing take only 0.
# Usage: powershell -ExecutionPolicy Bypass -File tools\check_kind.ps1 -Build <folder with GTA6SaveEditor.exe> -Kind owner|user
param([Parameter(Mandatory = $true)][string]$Build, [Parameter(Mandatory = $true)][ValidateSet('owner', 'user')][string]$Kind)
$py = (Get-Command python -ErrorAction SilentlyContinue).Source
$compare = Join-Path $PSScriptRoot 'compare_build.py'
if (-not $py -or -not (Test-Path $compare)) { Write-Output 'kind check: cannot tell (python on PATH and tools\compare_build.py are needed)'; exit 2 }
$prev = $ErrorActionPreference; $ErrorActionPreference = 'Continue'     # a stderr line of python must not stop the caller
try { $out = @(& $py -I $compare --build $Build --kind $Kind 2>&1 | ForEach-Object { "$_" }); $code = $LASTEXITCODE }
finally { $ErrorActionPreference = $prev }
$checks = @($out | Where-Object { $_ -match '^CHECK ' })
$checks | ForEach-Object { Write-Output "kind check: $_" }
$out | Where-Object { $_ -match '^INFO ' } | ForEach-Object { Write-Output "kind check: $_" }
if (-not ($checks | Where-Object { $_ -match '^CHECK exe ' })) {
    $out | Select-Object -Last 6 | ForEach-Object { Write-Output "kind check:   $_" }
    Write-Output 'kind check: cannot tell (compare_build.py did not run; is PyInstaller installed for this python?)'
    exit 2
}
# The details of each failed check (indented lines under its CHECK line), at most 20.
$inFail = $false; $shown = 0
foreach ($line in $out) {
    if ($line -match '^CHECK ') { $inFail = $line -match ': FAIL\b' }
    elseif ($inFail -and $line -match '^      ' -and $shown -lt 20) { Write-Output "kind check:   $($line.Trim())"; $shown++ }
}
$kindLine = @($checks | Where-Object { $_ -match '^CHECK build kind\s*:' })
$kindOk = [bool]($kindLine | Where-Object { $_ -match '^CHECK build kind\s*: ok\b' })
if ($kindOk -and $code -eq 0) { Write-Output "kind check: $Build is the $Kind build"; exit 0 }
if ($kindOk) { Write-Output "kind check: $Build is the $Kind build, but another check failed (exit 3)"; exit 3 }
if (-not $kindLine.Count -and ($checks | Where-Object { $_ -match '^CHECK exe\s*: ok\b' })) {
    $out | Select-Object -Last 6 | ForEach-Object { Write-Output "kind check:   $_" }
    Write-Output 'kind check: cannot tell (compare_build.py stopped before it read the kind)'
    exit 2
}
Write-Output "kind check: $Build is not the $Kind build"
exit 1
