# Installe la voix locale de SpeakAct : modules Python figes par empreinte, puis le modele Parakeet v3 (francais, anglais).
# Rien n'est ajoute au moteur Freefall. Environ 790 Mo a telecharger, une seule fois. Relancable sans risque.
#   powershell -ExecutionPolicy Bypass -File .\install-voix.ps1
# Avec -VoixOff : ajoute la voix off de synthese pour les videos (Supertonic 3, francais et anglais, ~400 Mo de plus).
param([string]$Python, [switch]$VoixOff)
$ErrorActionPreference = 'Stop'
if (-not $Python) {
    $Python = @($env:FREEFALL_PYTHON) + @($env:ProgramFiles, ${env:ProgramFiles(x86)}, (Join-Path $env:LOCALAPPDATA 'Programs') |
        Where-Object { $_ } | ForEach-Object { Join-Path $_ 'Freefall\brain\python\python.exe' }) |
        Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
}
if (-not $Python) { throw 'Moteur Freefall introuvable : installe d abord SpeakAct.' }
$paquets = Join-Path $env:LOCALAPPDATA 'SkyCraft\voix\paquets'
New-Item -ItemType Directory -Force $paquets | Out-Null
Write-Host '[1/2] Modules de reconnaissance vocale (~120 Mo)'
& $Python -I -m pip install --disable-pip-version-check --no-deps --only-binary :all: --require-hashes --upgrade --timeout 120 --retries 10 `
    --target $paquets -r (Join-Path $PSScriptRoot 'requirements-voix.txt')
if ($LASTEXITCODE) { throw 'Installation des modules impossible. Verifie ta connexion, puis relance.' }
Write-Host '[2/2] Modele Parakeet v3 (~670 Mo)'
& $Python -I -X utf8 (Join-Path $PSScriptRoot 'ecoute.py') --paquets $paquets --installer
if ($LASTEXITCODE) { throw 'Telechargement du modele impossible. Verifie ta connexion, puis relance.' }
if ($VoixOff) {
    Write-Host '[+] Voix off de synthese Supertonic 3 (~400 Mo)'
    & $Python -I -X utf8 (Join-Path $PSScriptRoot 'voixoff.py') --paquets $paquets --installer
    if ($LASTEXITCODE) { throw 'Telechargement de la voix off impossible. Verifie ta connexion, puis relance.' }
}
Write-Host 'La voix est prete.' -ForegroundColor Green
