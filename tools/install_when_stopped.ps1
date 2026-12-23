# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
# Installs the editor that waits in build_out\next the moment no GTA6SaveEditor runs (Astra XO closed, or Setup -> Stop).
# Astra XO runs as administrator, so its editor cannot be stopped from here; this never stops anything. It just renames
# folders in the short gap: a rename fails while the editor runs (its files are in use), so it can never break a running
# editor or a transfer. The previous editor stays in build_out\dist\GTA6SaveEditor.old.
param([int]$MaxWaitHours = 8)
$root = Split-Path $PSScriptRoot -Parent
$live = Join-Path $root 'build_out\dist\GTA6SaveEditor'
$old  = Join-Path $root 'build_out\dist\GTA6SaveEditor.old'
$next = Join-Path $root 'build_out\next\GTA6SaveEditor'
function Say($m) { Write-Output ("[{0:HH:mm:ss}] {1}" -f (Get-Date), $m) }
if (-not (Test-Path $next)) { Say 'nothing waits in build_out\next'; exit 0 }
# Only the owner build becomes the owner's editor (tools\build_editor.ps1 -Kind owner): a user build, or one straight from
# the tree, would refuse every edited upload under Astra XO 1.6.35. Checked before waiting; otherwise nothing is moved.
& (Join-Path $PSScriptRoot 'check_kind.ps1') -Build $next -Kind owner
if ($LASTEXITCODE -ne 0) { Say 'NOT INSTALLING: build_out\next does not hold the owner build. Make it with tools\build_editor.ps1 -Kind owner.'; exit 1 }
Say 'waiting until no editor runs (close Astra XO, or GTA VI Save Editor -> Setup -> Stop)'
$deadline = (Get-Date).AddHours($MaxWaitHours); $lastNote = Get-Date '2000-01-01'
while ((Get-Date) -lt $deadline) {
    if (-not (Get-Process GTA6SaveEditor -ErrorAction SilentlyContinue)) {
        $tmp = "$old.tmp"
        try {
            if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force -ErrorAction Stop }
            Move-Item $live $tmp -ErrorAction Stop                       # fails while anything uses the editor
            try { Move-Item $next $live -ErrorAction Stop } catch { Move-Item $tmp $live; throw }
            if (Test-Path $old) { Remove-Item $old -Recurse -Force -ErrorAction SilentlyContinue }
            Move-Item $tmp $old -ErrorAction SilentlyContinue
            Say 'new editor installed (previous one in build_out\dist\GTA6SaveEditor.old)'
            exit 0
        } catch {
            if (((Get-Date) - $lastNote).TotalSeconds -gt 60) { Say "not yet: $($_.Exception.Message)"; $lastNote = Get-Date }
        }
    }
    Start-Sleep -Milliseconds 300
}
Say 'gave up waiting: the new editor still waits in build_out\next'
exit 2
