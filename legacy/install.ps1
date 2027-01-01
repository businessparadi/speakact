# SpeakAct (barre heritee de SkyCraft 1.1) - installe le moteur Freefall (MSI officiel v0.3.0) + la barre (Ctrl+Espace) qui clique et tape.
# N'utilise pas l'installeur de SkyCraft 1.1 publie par son auteur : il n'a pas nos corrections de securite.
# Ou telecharge le zip d'une version (Code > Download ZIP sur la page d'un tag), decompresse-le, puis dans ce dossier
# (pas besoin d'etre administrateur, Windows te demandera l'accord pour le MSI) :
#   powershell -ExecutionPolicy Bypass -File .\install.ps1
# Ajoute -AvecWindows a la fin pour que SpeakAct demarre avec Windows (desactive par defaut, F12).
# Ne le lance jamais en le telechargeant et en l executant d un coup : il n'installe que les fichiers poses a cote de lui (F8).
param([switch]$AvecWindows)

function Install-SkyCraft {
    param([switch]$AvecWindows)
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    # Les messages sont en anglais, sauf si l'utilisateur a choisi le francais dans les reglages de SpeakAct.
    $Fr = try { [IO.File]::ReadAllText((Join-Path $env:LOCALAPPDATA 'SkyCraft\langue.txt')).Trim() -eq 'fr' } catch { $false }
    function T($en, $fr) { if ($Fr) { $fr } else { $en } }
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    $Version  = 'v0.3.0'
    $MsiName  = 'Freefall-windows-x64.msi'
    # Empreinte du MSI figee ICI, jamais lue a cote du MSI (F7). Origine : docs/DECISIONS.md. A changer avec $Version.
    $MsiSha256 = '3d8e58fe9de50db96f83176f8855cac56ed002b3a0c885660820832f03c96da9'
    $Release  = "https://github.com/walidboulanouar/freefall/releases/download/$Version"
    $Dir      = Join-Path $env:LOCALAPPDATA 'SkyCraft'
    $CfgDir   = Join-Path $env:USERPROFILE '.config\freefall'
    $Barre    = Join-Path $Dir 'skycraft.ps1'
    $Startup  = [Environment]::GetFolderPath('Startup')
    $Programs = [Environment]::GetFolderPath('Programs')
    $Local    = $null
    if ($PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot 'skycraft.ps1'))) { $Local = $PSScriptRoot }
    # F8 : rien n'est telecharge depuis la branche main. Sans les fichiers locaux, on s'arrete avant tout le reste.
    if (-not $Local) {
        throw (T "SpeakAct's files are missing next to install.ps1. Download the zip, unzip it, then run install.ps1 from that folder." 'Fichiers de SpeakAct introuvables a cote de install.ps1. Telecharge le zip d une version, decompresse-le, puis lance install.ps1 depuis ce dossier.')
    }

    function Step($t) { Write-Host ''; Write-Host "> $t" -ForegroundColor Magenta }
    function Find-Python {
        foreach ($b in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, (Join-Path $env:LOCALAPPDATA 'Programs'))) {
            if ($b) { $p = Join-Path $b 'Freefall\brain\python\python.exe'; if (Test-Path $p) { return $p } }
        }
        return $null
    }
    # Supprime le fichier et arrete tout si son SHA-256 n'est pas celui fige dans ce script.
    function Assert-EmpreinteMsi([string]$Chemin, [string]$Attendu) {
        $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $Chemin).Hash.ToLower()
        if ($Attendu -notmatch '^[0-9a-f]{64}$' -or $actual -ne $Attendu) {
            Remove-Item -LiteralPath $Chemin -Force
            throw "Wrong SHA-256 fingerprint: file deleted, installation stopped (MSI supprime, installation arretee). Expected $Attendu, got $actual"
        }
        $actual
    }
    # F13 : n'arrete que NOTRE barre, decrite par son verrou (PID + heure de creation). Un PID reutilise par un autre
    # programme a une autre heure de creation : il n'est pas touche. Plus jamais de recherche dans la ligne de commande.
    function Stop-BarreSkyCraft([string]$Verrou) {
        if (-not (Test-Path -LiteralPath $Verrou)) { return $false }
        $lignes = @(Get-Content -LiteralPath $Verrou -ErrorAction SilentlyContinue)
        $id = 0; $ticks = 0L; $arrete = $false
        if ($lignes.Count -ge 2 -and [int]::TryParse("$($lignes[0])", [ref]$id) -and [long]::TryParse("$($lignes[1])", [ref]$ticks)) {
            $p = Get-Process -Id $id -ErrorAction SilentlyContinue
            $debut = $null; if ($p) { try { $debut = $p.StartTime.ToUniversalTime().Ticks } catch { } }
            if ($debut -eq $ticks) {
                Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
                $p.WaitForExit(5000) | Out-Null
                $arrete = $true
            }
        }
        Remove-Item -LiteralPath $Verrou -Force -ErrorAction SilentlyContinue
        return $arrete
    }
    # Le veilleur (SpeakAct eteint, il attend seulement la touche) s'arrete a ce signe.
    function Stop-Veilleur {
        $fin = $null; $m = $null
        if (-not [Threading.EventWaitHandle]::TryOpenExisting('Local\SpeakActVeilleurFin', [ref]$fin)) { return }
        $fin.Set() | Out-Null; $fin.Dispose()
        for ($i = 0; $i -lt 50 -and [Threading.Mutex]::TryOpenExisting('Local\SpeakActVeilleur', [ref]$m); $i++) { $m.Dispose(); Start-Sleep -Milliseconds 100 }
    }
    # Une barre toujours ouverte (ancienne version sans verrou) garde son mutex : on s'arrete en disant quoi faire.
    function Assert-AucuneBarre {
        $m = $null
        if ([Threading.Mutex]::TryOpenExisting('Local\SkyCraftCtrlEspace', [ref]$m)) {
            $m.Dispose()
            throw (T "A SpeakAct bar is still open. Close it (or sign out of Windows), then try again." 'Une barre SpeakAct est encore ouverte. Ferme-la (ou ferme ta session Windows), puis relance.')
        }
    }
    function Get-RepoFile($name, $dest) {
        Copy-Item (Join-Path $Local $name) $dest -Force
    }
    # Menu Demarrer toujours ; demarrage avec Windows seulement si demande (F12). Sinon, retire un ancien raccourci de
    # demarrage s'il lance SkyCraft (meme test que uninstall.ps1), jamais un raccourci etranger du meme nom.
    function Set-RaccourcisSkyCraft([string]$Startup, [string]$Programs, [string]$Dir, [string]$Barre, [switch]$AvecWindows) {
        $sh = New-Object -ComObject WScript.Shell
        $ps = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        $barreArgs = "-NoProfile -STA -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$Barre`""
        $demarrage = Join-Path $Startup 'SpeakAct.lnk'
        $liens = @(Join-Path $Programs 'SpeakAct.lnk')
        # Les raccourcis a l'ancien nom sont remplaces.
        $anciens = @((Join-Path $Programs 'SkyCraft.lnk'), (Join-Path $Startup 'SkyCraft.lnk'))
        if ($AvecWindows) { $liens += $demarrage } else { $anciens += $demarrage }
        foreach ($a in $anciens) {
            if ((Test-Path -LiteralPath $a) -and $sh.CreateShortcut($a).Arguments -like '*SkyCraft*skycraft.ps1*') {
                Remove-Item -LiteralPath $a -Force; Write-Host (T "  old shortcut removed: $a" "  ancien raccourci retire : $a")
            }
        }
        foreach ($lnk in $liens) {
            $s = $sh.CreateShortcut($lnk)
            $s.TargetPath = $ps; $s.Arguments = $barreArgs
            # SpeakAct.exe, prepare par skycraft.ps1 -Preparer, s'allume en une seconde. Avec Windows : seul le veilleur, qui attend la touche.
            $exe = Join-Path $Dir 'SpeakAct.exe'
            if (Test-Path -LiteralPath $exe) { $s.TargetPath = $exe; $s.Arguments = "`"$Barre`"" + $(if ($lnk -eq $demarrage) { ' --veille' }) }
            $s.WorkingDirectory = $Dir; $s.WindowStyle = 7
            $s.IconLocation = (Join-Path $Dir 'skycraft.ico'); $s.Description = 'SpeakAct (Ctrl+Alt)'
            $s.Save()
        }
    }

    Write-Host ''
    Write-Host (T "  SpeakAct  -  You speak. It acts." '  SpeakAct  -  Vous parlez. Il agit.') -ForegroundColor Magenta
    if (-not [Environment]::Is64BitOperatingSystem) { throw (T "SpeakAct needs 64-bit Windows." 'SpeakAct demande un Windows 64 bits.') }

    # 1. Le moteur : Freefall officiel (MSI de la release GitHub, empreinte SHA-256 verifiee)
    $py = Find-Python
    if ($py) {
        Step (T "Engine already installed ($py)" "Moteur Freefall deja installe ($py)")
    } else {
        Step (T "Downloading the Freefall engine $Version (official MSI, about 31 MB)" "Telechargement du moteur Freefall $Version (MSI officiel, ~31 Mo)")
        $tmp = Join-Path $env:TEMP 'skycraft-install'
        New-Item -ItemType Directory -Force $tmp | Out-Null
        $msi = Join-Path $tmp $MsiName
        Invoke-WebRequest -UseBasicParsing -Uri "$Release/$MsiName" -OutFile $msi
        $actual = Assert-EmpreinteMsi $msi $MsiSha256
        Write-Host (T "  SHA-256 fingerprint checked: $actual" "  Empreinte SHA-256 verifiee : $actual") -ForegroundColor Green
        Step (T "Installing the engine (say yes to Windows)" 'Installation du moteur (accepte la demande de Windows)')
        $p = Start-Process msiexec.exe -ArgumentList @('/i', "`"$msi`"", '/qb', '/norestart') -Verb RunAs -Wait -PassThru
        if ($p.ExitCode -eq 1602) { throw (T "Installation cancelled." 'Installation annulee.') }
        if (@(0, 3010) -notcontains $p.ExitCode) { throw (T "The engine's installer returned code $($p.ExitCode)." "L'installeur Freefall a renvoye le code $($p.ExitCode).") }
        $py = Find-Python
        if (-not $py) { throw (T "The engine is installed, but its Python is missing (Freefall\brain\python\python.exe)." "Freefall installe, mais son cerveau Python est introuvable (Freefall\brain\python\python.exe).") }
        Write-Host "  OK : $py" -ForegroundColor Green
    }

    # 2. La barre SpeakAct (on arrete d'abord toute ancienne barre, sinon Ctrl+Espace serait deja pris)
    Step (T "Installing SpeakAct in $Dir" "Installation de SpeakAct dans $Dir")
    Stop-BarreSkyCraft (Join-Path $Dir 'barre.pid') | Out-Null; Stop-Veilleur
    Assert-AucuneBarre
    $sh = New-Object -ComObject WScript.Shell
    foreach ($old in @((Join-Path $Startup 'Freefall Ctrl+Espace.lnk'), (Join-Path $Programs 'Freefall Ctrl+Espace.lnk'))) {
        if (Test-Path $old) {
            $a = $sh.CreateShortcut($old).Arguments
            if ($a -like '*barre-freefall.ps1*' -or $a -like '*raccourci-freefall.ps1*') { Remove-Item $old -Force; Write-Host (T "  old bar removed: $old" "  ancienne barre retiree : $old") }
        }
    }
    New-Item -ItemType Directory -Force (Join-Path $Dir 'runs') | Out-Null
    Get-RepoFile 'skycraft.ps1' $Barre
    Get-RepoFile 'lanceur.py' (Join-Path $Dir 'lanceur.py')
    foreach ($f in 'cible.py', 'reflexes.py', 'directs.py', 'remplacant.py', 'approbations.py', 'ordinaires.py', 'messages.py', 'marche.py', 'bourse.py', 'graphique.html', 'lightweight-charts.js', 'remplacant-opencode.js', 'concat.py', 'studio.py', 'voixoff.py', 'montage.py', 'realisateur.py', 'montage-guide.md', 'mission.txt', 'mission.en.txt', 'langue.py', 'langue.en.json', 'ecoute.py', 'install-voix.ps1', 'requirements-voix.txt') { Get-RepoFile $f (Join-Path $Dir $f) }
    Get-RepoFile 'assets/skycraft-64.png' (Join-Path $Dir 'skycraft-64.png')
    Get-RepoFile 'assets/skycraft.ico' (Join-Path $Dir 'skycraft.ico')
    Get-RepoFile 'uninstall.ps1' (Join-Path $Dir 'uninstall.ps1')
    New-Item -ItemType Directory -Force (Join-Path $Dir 'fonts') | Out-Null
    foreach ($f in @('Figtree-Regular.ttf', 'Figtree-Medium.ttf', 'Figtree-SemiBold.ttf', 'Figtree-Bold.ttf', 'OFL.txt')) {
        Get-RepoFile "assets/fonts/$f" (Join-Path $Dir "fonts\$f")
    }
    $cons = Join-Path $Dir 'consignes.txt'
    if (Test-Path $cons) { Write-Host (T "  consignes.txt already there: kept as it is" '  consignes.txt deja la : garde tel quel') }
    else { Get-RepoFile 'consignes.txt' $cons }

    # 3. Reglages du moteur (seulement s'il n'y en a pas deja)
    $cfg = Join-Path $CfgDir 'config.toml'
    if (Test-Path $cfg) { Step (T "config.toml already exists: kept as it is" "config.toml existe deja : garde tel quel") }
    else {
        Step (T "Engine settings ($cfg)" "Reglages du moteur ($cfg)")
        New-Item -ItemType Directory -Force $CfgDir | Out-Null
        Get-RepoFile 'config.toml' $cfg
    }

    # 4. Raccourcis : menu Demarrer, et demarrage avec Windows seulement si demande (F12)
    if ($AvecWindows) { Step (T "Shortcuts (Start menu + start with Windows)" 'Raccourcis (menu Demarrer + demarrage avec Windows)') }
    else { Step (T "Shortcut (Start menu; add -AvecWindows to start with Windows)" 'Raccourci (menu Demarrer ; ajoute -AvecWindows pour demarrer avec Windows)') }
    $ps = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $barreArgs = "-NoProfile -STA -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$Barre`""
    Start-Process $ps -ArgumentList "$barreArgs -Preparer" -WindowStyle Hidden -Wait
    Set-RaccourcisSkyCraft -Startup $Startup -Programs $Programs -Dir $Dir -Barre $Barre -AvecWindows:$AvecWindows

    # 5. Lancement
    Step (T "Starting SpeakAct" 'Lancement de SpeakAct')
    Start-Process $ps -ArgumentList $barreArgs -WindowStyle Hidden

    Write-Host ''
    Write-Host (T "SpeakAct is ready." 'SpeakAct est pret.') -ForegroundColor Green
    Write-Host (T "  Ctrl+Alt      = turn SpeakAct on and speak; again: turn it off" '  Ctrl+Alt      = allumer SpeakAct et parler ; encore une fois : l eteindre')
    Write-Host (T "  Ctrl+Space    = open the bar to type" '  Ctrl+Espace   = ouvrir la barre pour ecrire')
    Write-Host (T "  Ctrl+1 video editing, Ctrl+2 trading, Ctrl+3 stand in for me, Ctrl+4 explain my screen, Ctrl+5 my phone (change them: gear, Shortcuts)" '  Ctrl+1 montage, Ctrl+2 trading, Ctrl+3 me remplacer, Ctrl+4 explique mon ecran, Ctrl+5 mon telephone (tout se change : rouage, Raccourcis)')
    Write-Host (T "  Gear          = free local model (on your PC), API key (OpenRouter, Anthropic, OpenAI) or Ollama account" '  Rouage        = modele local 100 % gratuit (sur ta machine), cle API (OpenRouter, Anthropic, OpenAI) ou compte Ollama')
    Write-Host (T "  ?             = guide + installed models (Delete button)" '  ?             = mode d emploi + modeles installes (bouton Supprimer)')
    Write-Host (T "  Enter         = start; before sending, paying or deleting, it always asks" '  Entree        = lancer ; avant un envoi, un paiement ou une suppression, il demande toujours')
    Write-Host (T "  Memory        = the next task continues the conversation; + New / History" '  Memoire       = la tache suivante reprend la conversation ; + Nouvelle / Historique')
    Write-Host (T "  Handle        = bottom centre, to move the bar" '  Poignee       = en bas au centre, pour deplacer la barre')
    Write-Host (T "  Ctrl+Space during a task, or Esc twice = stop everything" '  Ctrl+Espace pendant une tache, ou Echap deux fois = tout arreter')
    Write-Host ''
    Write-Host (T "Careful: a picture of your screen goes to the model's provider (except with a local model). Close what is private before you start a task." 'Attention : l image de ton ecran part chez le fournisseur du modele (sauf modele local). Ferme ce qui est prive avant de lancer une tache.') -ForegroundColor Yellow
}

Install-SkyCraft -AvecWindows:$AvecWindows
