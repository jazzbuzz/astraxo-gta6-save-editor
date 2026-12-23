# Gets the Astra XO app (AstraXoGta6Editor.exe, the editor inside; no account) from this project's GitHub Releases
# into the "app" folder of this project, then opens it. start.bat runs this. It downloads only the first time.
# GitHub can't keep the app in the source download itself: the exe is bigger than GitHub's 100 MB file limit.
#   -Zip <file> : use this zip instead of downloading (tests)   -NoStart : don't open the app (tests)
# Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
# GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
param([string]$Zip, [switch]$NoStart)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$app = Join-Path $root 'app'
$exe = Join-Path $app 'AstraXoGta6Editor\AstraXoGta6Editor.exe'
if (-not (Test-Path $exe)) {
    $downloaded = $false
    if (-not $Zip) {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $rel = Invoke-RestMethod 'https://api.github.com/repos/jazzbuzz/astraxo-gta6-save-editor/releases/latest' -UseBasicParsing
        $asset = $rel.assets | Where-Object { $_.name -like 'AstraXoGta6Editor*.zip' } | Select-Object -First 1
        if (-not $asset) { throw 'No app download found in Releases.' }
        Write-Host ('Downloading the Astra XO app ({0}, {1:N0} MB, one time only)...' -f $asset.name, ($asset.size / 1MB))
        $Zip = Join-Path $env:TEMP $asset.name
        $ProgressPreference = 'SilentlyContinue'    # the progress bar makes downloads very slow in Windows PowerShell
        Invoke-WebRequest $asset.browser_download_url -OutFile $Zip -UseBasicParsing
        $downloaded = $true
    }
    Write-Host 'Unpacking...'
    $part = Join-Path $root 'app.part'
    if (Test-Path $part) { Remove-Item $part -Recurse -Force }      # an unfinished unpack from before
    Expand-Archive $Zip -DestinationPath $part -Force
    if (-not (Test-Path (Join-Path $part 'AstraXoGta6Editor\AstraXoGta6Editor.exe'))) { throw 'The download does not hold AstraXoGta6Editor.exe.' }
    if (Test-Path $app) { Rename-Item $app ('app.old-' + (Get-Date -Format 'yyyyMMdd-HHmmss')) }    # kept, never deleted
    Rename-Item $part 'app'
    if ($downloaded) { Remove-Item $Zip -Force }
}
if (-not $NoStart) { Start-Process $exe -WorkingDirectory (Split-Path $exe) }
Write-Host "Astra XO app: $exe"
