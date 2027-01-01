# Installe la voix locale de SpeakAct : modules Python figes par empreinte, puis le modele Parakeet v3 (francais, anglais).
# Rien n'est ajoute au moteur Freefall. Environ 790 Mo a telecharger, une seule fois. Relancable sans risque.
#   powershell -ExecutionPolicy Bypass -File .\install-voix.ps1
# Avec -VoixOff : ajoute la voix off de synthese pour les videos (Supertonic 3, francais et anglais, ~400 Mo de plus).
param([string]$Python, [switch]$VoixOff)
$ErrorActionPreference = 'Stop'
# Les messages sont en anglais, sauf si l'utilisateur a choisi le francais dans les reglages de SpeakAct.
$Fr = try { [IO.File]::ReadAllText((Join-Path $env:LOCALAPPDATA 'SkyCraft\langue.txt')).Trim() -eq 'fr' } catch { $false }
function T($en, $fr) { if ($Fr) { $fr } else { $en } }
if (-not $Python) {
    $Python = @($env:FREEFALL_PYTHON) + @($env:ProgramFiles, ${env:ProgramFiles(x86)}, (Join-Path $env:LOCALAPPDATA 'Programs') |
        Where-Object { $_ } | ForEach-Object { Join-Path $_ 'Freefall\brain\python\python.exe' }) |
        Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
}
if (-not $Python) { throw (T "Engine not found: install SpeakAct first." 'Moteur Freefall introuvable : installe d abord SpeakAct.') }
$paquets = Join-Path $env:LOCALAPPDATA 'SkyCraft\voix\paquets'
New-Item -ItemType Directory -Force $paquets | Out-Null
Write-Host (T "[1/2] Speech recognition modules (about 120 MB)" '[1/2] Modules de reconnaissance vocale (~120 Mo)')
& $Python -I -m pip install --disable-pip-version-check --no-deps --only-binary :all: --require-hashes --upgrade --timeout 120 --retries 10 `
    --target $paquets -r (Join-Path $PSScriptRoot 'requirements-voix.txt')
if ($LASTEXITCODE) { throw (T "The modules could not be installed. Check your connection, then try again." 'Installation des modules impossible. Verifie ta connexion, puis relance.') }
Write-Host (T "[2/2] Parakeet v3 model (about 670 MB)" '[2/2] Modele Parakeet v3 (~670 Mo)')
& $Python -I -X utf8 (Join-Path $PSScriptRoot 'ecoute.py') --paquets $paquets --installer
if ($LASTEXITCODE) { throw (T "The model could not be downloaded. Check your connection, then try again." 'Telechargement du modele impossible. Verifie ta connexion, puis relance.') }
if ($VoixOff) {
    Write-Host (T "[+] Supertonic 3 voice-over (about 400 MB)" '[+] Voix off de synthese Supertonic 3 (~400 Mo)')
    & $Python -I -X utf8 (Join-Path $PSScriptRoot 'voixoff.py') --paquets $paquets --installer
    if ($LASTEXITCODE) { throw (T "The voice-over could not be downloaded. Check your connection, then try again." 'Telechargement de la voix off impossible. Verifie ta connexion, puis relance.') }
}
Write-Host (T "The voice is ready." 'La voix est prete.') -ForegroundColor Green
