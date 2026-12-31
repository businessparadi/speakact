# Rend le chemin d'un Python où « import freefall » marche, installé dans .tools au premier appel.
$ErrorActionPreference = 'Stop'
$versionPython = '3.12.13'
$racine = Split-Path -Parent $PSScriptRoot
$moteur = Join-Path $racine 'engine\freefall'
$dossierPython = Join-Path $racine '.tools\freefall-python'
$python = Join-Path $dossierPython "cpython-$versionPython-windows-x86_64-none\python.exe"
$verrous = (Join-Path $moteur 'scripts\brain-lock-windows.txt'), (Join-Path $PSScriptRoot 'requirements-freefall-dev.txt')

# Python complet et dépendances, refaits seulement quand une version change.
#    Pas de venv : sous Windows son python.exe n'est qu'un lanceur, et test_acting_lock doit tuer le vrai processus.
# verify.ps1 lance plusieurs suites à la fois : une seule installe, les autres attendent.
$verrou = New-Object Threading.Mutex $false, 'Local\SpeakActFreefallPython'
try { [void]$verrou.WaitOne() } catch [Threading.AbandonedMutexException] { }
try {
    $empreinte = (@($versionPython) + ($verrous | ForEach-Object {   # sans les fins de ligne : elles changent d'une copie à l'autre
        $octets = [Text.Encoding]::UTF8.GetBytes([IO.File]::ReadAllText($_).Replace("`r", '')); $sha = [Security.Cryptography.SHA256]::Create()
        [BitConverter]::ToString($sha.ComputeHash($octets)).Replace('-', '') })) -join '-'
    $temoin = Join-Path $dossierPython 'speakact-lock.txt'
    if (-not (Test-Path $temoin) -or (Get-Content $temoin) -ne $empreinte) {
        Write-Host "Installation des dépendances de test (une seule fois, plusieurs minutes si la connexion est lente)..."
        # Connexions lentes : peu de téléchargements à la fois, et 10 minutes au lieu de 30 s pour chacun.
        if (-not $env:UV_HTTP_TIMEOUT) { $env:UV_HTTP_TIMEOUT = '600' }
        if (-not $env:UV_CONCURRENT_DOWNLOADS) { $env:UV_CONCURRENT_DOWNLOADS = '4' }
        uv python install --quiet --reinstall --no-bin --no-registry --install-dir $dossierPython $versionPython | Out-Host
        if ($LASTEXITCODE) { throw 'Installation de Python impossible.' }
        uv pip install --quiet --break-system-packages --python $python --require-hashes -r $verrous[0] -r $verrous[1] | Out-Host
        if ($LASTEXITCODE) { throw 'Installation des dépendances impossible.' }
        # Rend « import freefall » possible sans installer le paquet (donc sans écrire dans le sous-module).
        $sitePackages = Join-Path (Split-Path -Parent $python) 'Lib\site-packages'
        [IO.File]::WriteAllText((Join-Path $sitePackages 'freefall-src.pth'), (Join-Path $moteur 'src'))
        # Sans cela, chaque démarrage recalcule tout (SpeakAct lance Python avec -B) : les tests dépassaient leur limite de temps.
        & $python -I -m compileall -q -j 4 (Join-Path (Split-Path -Parent $python) 'Lib') | Out-Null
        Set-Content -Path $temoin -Value $empreinte -Encoding ascii
    }
} finally { $verrou.ReleaseMutex() }
$python
