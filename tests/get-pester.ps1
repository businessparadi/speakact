# Renvoie le chemin de Pester, téléchargé une seule fois dans .tools/ (ignoré par git).
# L'archive est comparée à l'empreinte écrite ici. Pour changer de version, changer les deux lignes ensemble.

$ErrorActionPreference = 'Stop'
$version = '5.9.2'
$sha256 = '98ec757703d92d1a487dbe0f3f76fe3492f2ab3081c095448ea3f93db3dbf1bb'

$dossier = Join-Path (Split-Path -Parent $PSScriptRoot) ".tools\pester\$version"
$module = Join-Path $dossier 'Pester.psd1'
if (-not (Test-Path $module)) {
    $zip = Join-Path ([IO.Path]::GetTempPath()) "pester-$version-$PID.zip"
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $ProgressPreference = 'SilentlyContinue'
        Invoke-WebRequest -UseBasicParsing -TimeoutSec 120 -OutFile $zip `
            -Uri "https://www.powershellgallery.com/api/v2/package/Pester/$version"
        $recu = (Get-FileHash -Algorithm SHA256 $zip).Hash.ToLower()
        if ($recu -ne $sha256) { throw "Pester $version refusé : empreinte $recu, attendue $sha256." }
        Expand-Archive -Path $zip -DestinationPath $dossier -Force
    } finally {
        Remove-Item $zip -Force -ErrorAction SilentlyContinue
    }
}
$module
