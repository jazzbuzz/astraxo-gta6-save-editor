# Builds one kind of the GTA VI Save Editor from a snapshot of this source tree (the tree itself is never changed):
#   -Kind owner : the owner's own copy, no save limits (OWNER_BUILD = True compiled into the exe), into
#                 build_out\next\GTA6SaveEditor; tools\install_when_stopped.ps1 then installs it whenever no editor runs.
#   -Kind free  : 2026-12-06 the free edition for GitHub (inside the GTA app): no Astra XO account, no save limits, no
#                 Astra XO bridge: Community has its own sign-in (FREE_BUILD = True compiled in); its snapshot leaves out the Astra XO-only modules
#                 (axo_limits, members, claude_lab; since 0.7.1 community ships, with its own sign-in), into build_out\free-<version>
#   -Kind user  : the copy published for other Astra XO accounts, save limits on (OWNER_BUILD = False, as in the tree),
#                 into build_out\publish-<VERSION>\GTA6SaveEditor; server\tools\publish_ps5_editor.py then publishes it.
#   Both kinds also get ASTRAXO_ONLY = True compiled in: a copy runs only when Astra XO starts it, also with the
#   astraxo_only.flag file deleted.
#   -OutDir     : another output folder (absolute, or relative to the project folder). It must be empty or not exist yet,
#                 and never build_out\next for the user kind or a publish-* folder for the owner kind.
#   -DryRun     : steps 1-4 only (snapshot, kind file, compile, page selftest, 0.4.0 data); builds and moves nothing.
# Steps: 1 refuse an output folder that already holds something; 2 snapshot the sources into build_out\snap-<kind>
# (tests, test helpers and tools left out: engine\test_*, engine\page040_*, engine\build_gun_kits.py, backup copies such
# as *.py.pre033, and any test_data or testdata folder); 3 write the snapshot's engine\build_kind.py; 4 py_compile every
# snapshot .py (into a temp folder; engine\neon is data, never code) and run ui\selftest.cjs there; since 0.4.0 also check
# the data update_app.ps1 will bundle (tools\compare_build.py --source: the files of engine\neon it takes, every picture
# with its credit entry, no text of a source that may not ship, engine\tested.json and engine\gun_kits.json readable,
# NOTICE.md naming every credit) and run the catalog's own check (engine\neon_catalog.py problems() must be empty);
# 5 run the snapshot's update_app.ps1 -BuildOnly -AstraXO (it bundles the neon_* modules, the data and pictures of
# engine\neon and nothing else of it, engine\tested.json, engine\gun_kits.json, engine\neon_catalog_pins.json and
# NOTICE.md); 6 check the build against the snapshot (tools\compare_build.py: code of every engine module, every data
# file, the Astra XO flag, the kind inside the exe, the neon data); 7 move the build to the output folder and delete the
# snapshot.
# Never touches build_out\dist, never runs update_app.ps1 without -BuildOnly, never runs the built exe, installs or publishes.
# Usage: powershell -ExecutionPolicy Bypass -File tools\build_editor.ps1 -Kind owner|user|free [-OutDir <folder>] [-DryRun]
param([Parameter(Mandatory = $true)][ValidateSet('owner', 'user', 'free')][string]$Kind, [string]$OutDir, [switch]$DryRun)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
function Say($m) { Write-Output ("[{0:HH:mm:ss}] {1}" -f (Get-Date), $m) }
function Test-SameBytes([byte[]]$a, [byte[]]$b) {
    if ($a.Length -ne $b.Length) { return $false }
    for ($i = 0; $i -lt $a.Length; $i++) { if ($a[$i] -ne $b[$i]) { return $false } }
    return $true
}
function Test-Under([string]$p, [string]$dir) { $p -eq $dir -or $p.StartsWith($dir + '\', [StringComparison]::OrdinalIgnoreCase) }
# A native program's exit code and every output line (stderr too) as text. 'Continue' keeps a stderr line from stopping
# this script (Windows PowerShell turns it into an error record).
function Invoke-Native([string]$exe, [string[]]$argList) {
    $prev = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    try { $out = @(& $exe @argList 2>&1 | ForEach-Object { "$_" }); $code = $LASTEXITCODE } finally { $ErrorActionPreference = $prev }
    return [pscustomobject]@{ Code = $code; Out = $out }
}
# The kind file, byte for byte (engine\test_build_kind.py and tools\compare_build.py check the same bytes); the tree keeps
# its one-line file (a build straight from the tree is neither kind).
$kindBytes = @{ owner = [Text.Encoding]::ASCII.GetBytes("OWNER_BUILD = True`nASTRAXO_ONLY = True`n");
                user = [Text.Encoding]::ASCII.GetBytes("OWNER_BUILD = False`nASTRAXO_ONLY = True`n");
                free = [Text.Encoding]::ASCII.GetBytes("OWNER_BUILD = False`nFREE_BUILD = True`nASTRAXO_ONLY = True`n") }
# The free edition has no Astra XO account: these engine modules are left out of its snapshot (and of the GitHub source).
$freeLeftOut = @('axo_limits.py', 'members.py', 'claude_lab.py')   # 0.7.1: community.py ships (Community saves with their own optional sign-in)
# "Play as Mandy" (2026-12-10 Trial) is in the owner's build only until he says users get it (2026-12-11: "No, owner only").
# Its card is off in every other build anyway (engine\app.py money_policy); leaving its modules out of their snapshots
# makes sure of it, and the GitHub source leaves them out as well (github-export\export_source.py LEFT_OUT).
# 2026-12-11: the Characters category (be Mandy, Vicki and the others; engine\characters.py, own_looks.py and Save Garage
# 1.57.0's character looks in engine\sgx) goes the same way, with its page file ui\characters.js. Since the whole of
# 1.57.0 is in engine\sgx, its storyhair.py is the one charlooks.py imports; barber.py and others use it in every build.
$ownerOnly = @('play_as.py', 'play_as_looks.py', 'characters.py', 'own_looks.py', 'sgx/charlooks.py', 'sgx/charlooksdata.py', 'sgx/charlooksworn.py')
# 2026-12-11: so is the picture on its card (ui\playas-mandy.webp, cut from the owner's own photo of his game). The page
# asks for it only where the card shows; ui\selftest.cjs, which runs in every snapshot, holds the rule that the file is
# there exactly where these modules are. The GitHub source must leave it out as well (LEFT_OUT).
$ownerOnlyUi = @('playas-mandy.webp', 'characters.js', 'cats/characters.webp')
$treeBytes = [Text.Encoding]::ASCII.GetBytes("OWNER_BUILD = False`n")

# 1. The output folder: refuse one that already holds something (this never deletes a build it did not make).
$m = Select-String -Path (Join-Path $root 'engine\app.py') -Pattern "^VERSION = '([^']+)'" | Select-Object -First 1
if (-not $m) { Say 'FAILED: no VERSION line in engine\app.py'; exit 1 }
$version = $m.Matches[0].Groups[1].Value
if ($OutDir) { $out = if ([IO.Path]::IsPathRooted($OutDir)) { $OutDir } else { Join-Path $root $OutDir } }
elseif ($Kind -eq 'owner') { $out = Join-Path $root 'build_out\next' }
elseif ($Kind -eq 'free') { $out = Join-Path $root "build_out\free-$version" }
else { $out = Join-Path $root "build_out\publish-$version" }
$out = [IO.Path]::GetFullPath($out).TrimEnd('\')
$buildOut = [IO.Path]::GetFullPath((Join-Path $root 'build_out'))
$snap = Join-Path $buildOut "snap-$Kind"
if (Test-Under $out (Join-Path $buildOut 'dist')) { Say "FAILED: never into build_out\dist ($out)"; exit 1 }
if ((Test-Under $out (Join-Path $buildOut 'snap-owner')) -or (Test-Under $out (Join-Path $buildOut 'snap-user')) -or (Test-Under $out (Join-Path $buildOut 'snap-free'))) { Say "FAILED: not into a snapshot folder ($out)"; exit 1 }
if ((Test-Under $out $root) -and -not $out.StartsWith($buildOut + '\', [StringComparison]::OrdinalIgnoreCase)) {
    Say "FAILED: inside the project folder the output goes under build_out ($out)"; exit 1
}
# build_out\next is what install_when_stopped.ps1 installs as the owner's editor, publish-* what gets published for
# everyone else: neither may ever hold the other kind.
if ($Kind -eq 'free' -and ((Test-Under $out (Join-Path $buildOut 'next')) -or (Split-Path $out -Leaf) -like 'publish-*' -or $out -match '\\publish-[^\\]*(\\|$)')) {
    Say "FAILED: the free build goes into neither build_out\next nor a publish-* folder (those are Astra XO's): $out"; exit 1
}
if ($Kind -eq 'user' -and (Test-Under $out (Join-Path $buildOut 'next'))) { Say "FAILED: the user build never goes into build_out\next (the owner's next editor): $out"; exit 1 }
if ($Kind -eq 'owner' -and ((Split-Path $out -Leaf) -like 'publish-*' -or $out -match '\\publish-[^\\]*(\\|$)')) {
    Say "FAILED: the owner build never goes into a publish-* folder (that is published for other accounts): $out"; exit 1
}
if ((Test-Path -LiteralPath $out) -and (Get-ChildItem -LiteralPath $out -Force | Select-Object -First 1)) {
    Say "FAILED: the output folder already holds something: $out (this never deletes a build it did not make)"; exit 1
}
Say "output         : $out\GTA6SaveEditor ($Kind build, version $version)"
$treeKind = Join-Path $root 'engine\build_kind.py'
# 0.9.3: the GitHub source has the free edition's own kind file (github-export\export_source.py writes it; git may give it
# Windows line ends). Only the free build is made from it.
$githubKind = "OWNER_BUILD = False`nFREE_BUILD = True`n"
$fromGithub = (Test-Path $treeKind) -and ([IO.File]::ReadAllText($treeKind).Replace("`r`n", "`n") -ceq $githubKind)
if ($fromGithub -and $Kind -ne 'free') { Say "FAILED: this is the GitHub source, the free edition: build it with -Kind free"; exit 1 }
if (-not $fromGithub -and (-not (Test-Path $treeKind) -or -not (Test-SameBytes ([IO.File]::ReadAllBytes($treeKind)) $treeBytes))) {
    Say 'FAILED: engine\build_kind.py in the source tree must stay exactly "OWNER_BUILD = False" (only this script writes the kind files, into its snapshot)'; exit 1
}
Say ('source tree    : engine\build_kind.py says {0}' -f $(if ($fromGithub) { 'FREE_BUILD = True (the GitHub source)' } else { 'OWNER_BUILD = False' }))
$py = (Get-Command python -ErrorAction SilentlyContinue).Source
$node = (Get-Command node -ErrorAction SilentlyContinue).Source
if (-not $py -or -not $node) { Say 'FAILED: python and node must be on PATH'; exit 1 }
$pyVer = (Invoke-Native $py @('-I', '-c', 'import sys, PyInstaller; print(sys.version.split()[0], PyInstaller.__version__)')).Out -join ' '
Say "tools          : python $pyVer ($py), node $((Invoke-Native $node @('--version')).Out -join ' ')"

# 2. Snapshot the sources: this is what gets compiled, tested, built and compared; later edits to the tree do not count.
if (Test-Path -LiteralPath $snap) { Say "FAILED: the snapshot folder already exists: $snap (left by an earlier run? look at it, then delete it)"; exit 1 }
$ok = $false
try {
    New-Item -ItemType Directory $snap | Out-Null
    foreach ($d in 'engine', 'ui', 'vendor', 'assets', 'docs') {
        $r = Invoke-Native 'robocopy' @((Join-Path $root $d), (Join-Path $snap $d), '/E', '/XD', '__pycache__', 'test_data', 'testdata', '/R:1', '/W:1', '/NFL', '/NDL', '/NJH', '/NJS', '/NP')
        if ($r.Code -ge 8) { throw "robocopy $d failed (exit $($r.Code)): $($r.Out -join ' ')" }
    }
    foreach ($f in 'LICENSE', 'README.md', 'NOTICE.md', 'NOTICE-SaveGarage', 'astraxo_only.flag', 'update_app.ps1', 'build.bat', 'requirements.txt') {
        Copy-Item -LiteralPath (Join-Path $root $f) -Destination (Join-Path $snap $f)
    }
    # Tests, their helpers and tools are not the editor: none of them is built, compiled here or compared. engine\test_*
    # (the tests and their node drivers), engine\page040_* (the 0.4.0 page prototype's test helpers), engine\build_gun_kits.py
    # (it writes engine\gun_kits.json from the saves on this PC) and backup copies like engine\test_no_key.py.pre033.
    $tests = @(Get-ChildItem -LiteralPath (Join-Path $snap 'engine') -File | Where-Object {
        $_.Name -like 'test_*' -or $_.Name -like 'page040_*' -or $_.Name -eq 'build_gun_kits.py' -or $_.Name -match '\.py\.[^.\\]+$' })
    $tests | Remove-Item -Force
    if ($Kind -eq 'free') {
        foreach ($f in $freeLeftOut) { $x = Join-Path $snap "engine\$f"; if (Test-Path -LiteralPath $x) { Remove-Item -LiteralPath $x -Force } }
        Say ("free edition   : left out {0}" -f ($freeLeftOut -join ', '))
    }
    if ($Kind -ne 'owner') {
        foreach ($f in $ownerOnly) { $x = Join-Path $snap "engine\$f"; if (Test-Path -LiteralPath $x) { Remove-Item -LiteralPath $x -Force } }
        foreach ($f in $ownerOnlyUi) { $x = Join-Path $snap "ui\$f"; if (Test-Path -LiteralPath $x) { Remove-Item -LiteralPath $x -Force } }
        Say ("owner only     : left out {0}" -f ((@($ownerOnly) + @($ownerOnlyUi | ForEach-Object { "ui\$_" })) -join ', '))
        # its section of NOTICE.md goes too: it tells what the owner's own build does, not this copy
        $nf = Join-Path $snap 'NOTICE.md'
        $cut = [regex]::Replace([IO.File]::ReadAllText($nf), '(?ms)^## Play as Mandy.*?(?=^## )', '')
        if ($cut -match 'play_as|Mandy') { throw 'NOTICE.md still names Play as Mandy after its section was cut' }
        [IO.File]::WriteAllText($nf, $cut, (New-Object Text.UTF8Encoding $false))
    }
    $sm = Select-String -Path (Join-Path $snap 'engine\app.py') -Pattern "^VERSION = '([^']+)'" | Select-Object -First 1
    if (-not $sm -or $sm.Matches[0].Groups[1].Value -ne $version) { throw 'VERSION in engine\app.py changed while the snapshot was taken' }
    Say ("snapshot       : build_out\snap-{0} (engine, ui, vendor, assets, docs and 7 files; left out: {1})" -f $Kind, (($tests | ForEach-Object { $_.Name }) -join ', '))

    # 3. The kind, written into the snapshot only.
    $kindFile = Join-Path $snap 'engine\build_kind.py'
    [IO.File]::WriteAllBytes($kindFile, $kindBytes[$Kind])
    if (-not (Test-SameBytes ([IO.File]::ReadAllBytes($kindFile)) $kindBytes[$Kind])) { throw 'engine\build_kind.py could not be written' }
    Say ("kind file      : snapshot engine\build_kind.py = {0}" -f [Text.Encoding]::ASCII.GetString($kindBytes[$Kind]).Trim().Replace("`n", ', '))

    # 4. Every snapshot .py compiles (into a temp folder, never __pycache__; engine\neon is data, never code), and the page
    # selftest passes there.
    $pycDir = Join-Path ([IO.Path]::GetTempPath()) ('gse-pyc-' + [guid]::NewGuid().ToString('N'))
    $code = "import pathlib, py_compile, sys`nroot, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])`n" +
            "files = sorted(p for p in root.rglob('*.py') if p.relative_to(root).parts[0] != 'build_out' and [x.lower() for x in p.relative_to(root).parts[:2]] != ['engine', 'neon'])`n" +
            "for p in files: py_compile.compile(str(p), cfile=str(out / p.relative_to(root)) + 'c', doraise=True)`n" +
            "print(len(files))"
    try { $r = Invoke-Native $py @('-I', '-c', $code, $snap, $pycDir) }
    finally { if (Test-Path -LiteralPath $pycDir) { Remove-Item -LiteralPath $pycDir -Recurse -Force -ErrorAction SilentlyContinue } }
    if ($r.Code -ne 0) { throw "py_compile failed: $(($r.Out | Select-Object -Last 8) -join ' | ')" }
    Say "py_compile     : $($r.Out[-1]) files compile"
    Push-Location $snap
    try { $r = Invoke-Native $node @('ui\selftest.cjs') } finally { Pop-Location }
    if ($r.Code -ne 0) { throw "ui\selftest.cjs failed: $(($r.Out | Select-Object -First 12) -join ' | ')" }
    $line = [string]($r.Out | Where-Object { $_ -like '*assertions*' } | Select-Object -First 1)
    if ($line -match '(\d+) scenarios\D+(\d+) languages; (\d+) assertions') { Say ("ui selftest    : pass ({0} scenarios x {1} languages, {2} assertions)" -f $Matches[1], $Matches[2], $Matches[3]) }
    else { Say 'ui selftest    : pass' }

    # 4b (0.4.0 and later: the snapshot has a neon_* module). The data update_app.ps1 will bundle, before anything is
    # built: tools\compare_build.py --source (the same 'neon data' check step 6 runs on the build), then the catalog's own
    # rule on the same files (engine\neon_catalog.py problems() must be empty; -B: no cache is written into the snapshot).
    if (@(Get-ChildItem -LiteralPath (Join-Path $snap 'engine') -Filter 'neon_*.py' -File).Count) {
        $r = Invoke-Native $py @('-I', (Join-Path $PSScriptRoot 'compare_build.py'), '--source', $snap)
        $r.Out | Where-Object { $_ -match '^(CHECK|INFO) ' } | ForEach-Object { Say $_ }
        if ($r.Code -ne 0) {
            $r.Out | Where-Object { $_ -notmatch '^(CHECK|INFO) ' } | Select-Object -First 40 | ForEach-Object { Write-Output "      $_" }
            throw 'the 0.4.0 data of the snapshot does not pass its check (tools\compare_build.py --source)'
        }
        $code = "import sys`nsys.path.insert(0, sys.argv[1])`nimport neon_catalog`np = neon_catalog.problems()`n" +
                "print('problems', len(p))`nfor x in p[:30]: print(x)`nsys.exit(1 if p else 0)"
        $r = Invoke-Native $py @('-I', '-B', '-c', $code, (Join-Path $snap 'engine'))
        if ($r.Code -ne 0) { throw "engine\neon_catalog.py problems() is not empty: $(($r.Out | Select-Object -First 12) -join ' | ')" }
        Say 'neon catalog   : engine\neon_catalog.py problems() is empty'
    }

    if ($DryRun) {
        Say "dry run        : would build with the snapshot's update_app.ps1 -BuildOnly -AstraXO, check it and move it to $out\GTA6SaveEditor"
    } else {
        # 5. Build with the snapshot's own update_app.ps1: it builds into the snapshot's build_out\next; -BuildOnly installs nothing.
        $ps = (Get-Process -Id $PID).Path
        Push-Location $snap
        try { $r = Invoke-Native $ps @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $snap 'update_app.ps1'), '-BuildOnly', '-AstraXO') }
        finally { Pop-Location }
        $built = Join-Path $snap 'build_out\next\GTA6SaveEditor'
        if ($r.Code -ne 0 -or -not (Test-Path (Join-Path $built 'GTA6SaveEditor.exe'))) { throw "the build failed (exit $($r.Code)): $($r.Out -join ' | ')" }
        Say 'build          : ok (snapshot update_app.ps1 -BuildOnly -AstraXO)'

        # 6. The build is exactly the snapshot, of the kind asked for.
        $r = Invoke-Native $py @('-I', (Join-Path $PSScriptRoot 'compare_build.py'), '--build', $built, '--copy', $snap, '--kind', $Kind)
        $r.Out | Where-Object { $_ -match '^(CHECK|INFO) ' } | ForEach-Object { Say $_ }
        if ($r.Code -ne 0) {
            $r.Out | Where-Object { $_ -notmatch '^(CHECK|INFO) ' } | Select-Object -First 80 | ForEach-Object { Write-Output "      $_" }
            throw 'the build does not match its snapshot'
        }

        # 7. Into the output folder (checked again: nothing may have appeared there meanwhile).
        $dest = Join-Path $out 'GTA6SaveEditor'
        if (Test-Path -LiteralPath $dest) { throw "$dest appeared during the build; not replacing it" }
        if (-not (Test-Path -LiteralPath $out)) { New-Item -ItemType Directory -Force $out | Out-Null }
        Move-Item -LiteralPath $built -Destination $dest
        if (-not (Test-Path (Join-Path $dest 'GTA6SaveEditor.exe'))) { throw "the move to $dest failed" }
        Say "moved          : $dest"
    }
    $ok = $true
} catch {
    Say "FAILED: $($_.Exception.Message)"
} finally {
    if (Test-Path -LiteralPath $snap) {
        Remove-Item -LiteralPath $snap -Recurse -Force -ErrorAction SilentlyContinue
        if (Test-Path -LiteralPath $snap) { Say "snapshot       : could not delete $snap (delete it before the next run)" } else { Say 'snapshot       : deleted' }
    }
}
if (-not $ok) { exit 1 }
if ($DryRun) { Say "done: dry run of the $Kind build $version passed (nothing built)"; exit 0 }
if ($Kind -eq 'owner') { Say "done: owner build $version in $out\GTA6SaveEditor. Install it with tools\install_when_stopped.ps1 (it takes build_out\next)" }
elseif ($Kind -eq 'free') { Say "done: free build $version in $out\GTA6SaveEditor. It goes into the GTA app (loader tools\package.js, AXO_EDITION=gta)" }
else { Say "done: user build $version in $out\GTA6SaveEditor. Publish it only with the owner's OK: server\tools\publish_ps5_editor.py $version `"$out\GTA6SaveEditor`"" }
exit 0
