# Le remplaçant de Claude Code (docs/10) : ce qu'il répond, et surtout ce qu'il ne décide jamais.

Describe 'Remplaçant dans Claude Code' {
    It '<Nom>' -ForEach @(
        @{ Nom = 'répond avec une option de la question' }
        @{ Nom = 'citation absente de la mission : attend' }
        @{ Nom = 'option inventée : attend' }
        @{ Nom = 'dit de continuer' }
        @{ Nom = 'reprend la conversation qui attendait' }
        @{ Nom = 'envoyer, publier, supprimer : jamais' }
        @{ Nom = 'ne tourne pas en rond' }
        @{ Nom = 'mission finie : se tait' }
        @{ Nom = 'travail en cours : se tait' }
        @{ Nom = 'permissions : seulement les fichiers du projet' }
        @{ Nom = 'ne touche pas aux autres réglages' }
        @{ Nom = 'délégation écrite puis effacée' }
        @{ Nom = 'masque les secrets' }
        @{ Nom = 'seulement dans le projet choisi' }
        @{ Nom = 'tests, compilation, git et commit local' }
        @{ Nom = 'pousser, publier, sortir du projet : attend' }
        @{ Nom = 'OpenCode : mêmes limites, même après la fin' }
        @{ Nom = 'téléphone : phrases fixes, sans secret ni rafale' }
        @{ Nom = 'téléphone : seul le bon compte est relié' }
        @{ Nom = 'téléphone : numéro, nom ou phrase' }
        @{ Nom = 'téléphone : un inconnu ne fait rien' }
        @{ Nom = 'téléphone : oui à un git push ne passe pas' }
        @{ Nom = 'téléphone : réveille Claude' }
        @{ Nom = 'écritures en même temps' }
        @{ Nom = 'téléphone : prévient même sans réseau pour décider' }
        @{ Nom = 'téléphone : réglé sur le PC' }
        @{ Nom = 'téléphone : deux projets' }
        @{ Nom = 'téléphone : OpenCode' }
        @{ Nom = 'citation : chaque phrase vient de la mission' }
        @{ Nom = 'OpenCode : questions et fin de tour' }
        @{ Nom = 'OpenCode : en panne, demande' }
        @{ Nom = 'ses fichiers restent hors des commits' }
        @{ Nom = 'installe dans le projet, rien d''autre' }
        @{ Nom = 'paquet louche : prévient' }
        @{ Nom = 'supprime après copie, et remet à l''identique' }
        @{ Nom = 'suppression douteuse : attend, sans laisser de copie' }
        @{ Nom = 'copie abîmée : ne remet rien' }
        @{ Nom = 'décide avec OpenRouter, avec l''abonnement seulement si choisi' }
        @{ Nom = 'garde-fous : l''agent ne les change pas' }
        @{ Nom = 'faux claude.exe dans le projet : ignoré' }
    ) {
        if (-not $script:essais) { $script:essais = @(& (& (Join-Path $PSScriptRoot '..\get-freefall-python.ps1')) -I -B -X utf8 (Join-Path $PSScriptRoot '..\remplacant.py') | ForEach-Object { ConvertFrom-Json $_ }) }
        $l = @($script:essais | Where-Object nom -eq $Nom); $l.Count | Should -Be 1
        $l[0].erreur | Should -BeNullOrEmpty
    }
    It 'sans mission, le hook ne dit rien et ne bloque rien' {
        $r = '{"hook_event_name":"Stop","cwd":"C:\\nulle-part","last_assistant_message":"Je continue ?"}' | & (& (Join-Path $PSScriptRoot '..\get-freefall-python.ps1')) -I -B -X utf8 (Join-Path $PSScriptRoot '..\..\legacy\remplacant.py') hook
        $LASTEXITCODE | Should -Be 0; $r | Should -BeNullOrEmpty
    }
    It 'le Claude qui décide n''a aucun outil, aucun réglage et un seul point de lancement' {
        $s = [IO.File]::ReadAllText((Join-Path $PSScriptRoot '..\..\legacy\remplacant.py'))
        $s | Should -Match '"--tools", "", "--setting-sources", "", "--strict-mcp-config"'
        ([regex]::Matches($s, 'subprocess\.(?:run|Popen|call)')).Count | Should -Be 1
        foreach ($f in 'approbations.py', 'ordinaires.py') { [IO.File]::ReadAllText((Join-Path $PSScriptRoot "..\..\legacy\$f")) | Should -Not -Match 'subprocess|os\.system' }
    }
    It 'ne lance jamais Claude Code sans ses permissions, et ne tape rien au clavier' {
        [IO.File]::ReadAllText((Join-Path $PSScriptRoot '..\..\legacy\remplacant.py')) | Should -Not -Match 'skip-permissions|bypassPermissions|acceptEdits|keybd_event|SendInput|shell=True'
    }
}

Describe 'Fenêtre du remplaçant : prête en deux clics' {
    BeforeAll {
        . (Join-Path $PSScriptRoot '..\legacy-harness.ps1')
        Import-SkyCraft
        [Remplacant]::Script = Join-Path $dossierLegacy 'remplacant.py'
        # $TestDrive est dans AppData : le test donne donc lui-même le dossier à ignorer.
        $racine = Join-Path $TestDrive 'r'; $claude = Join-Path $racine 'claude'; $exclu = Join-Path $racine 'AppData'; $script:age = 0
        function Conversation([string]$Nom, [string]$Cwd, [string]$Avant = '') {
            $d = New-Item -ItemType Directory -Force (Join-Path $claude "projects\$Nom"); $f = Join-Path $d 'a.jsonl'
            [IO.File]::WriteAllText($f, "$Avant{`"type`":`"user`",`"cwd`":$(ConvertTo-Json $Cwd)}`n")
            (Get-Item $f).LastWriteTimeUtc = [DateTime]::UtcNow.AddMinutes(-($script:age++))
        }
        $bons = 'Été à la plage', 'site', 'p\appli'
        foreach ($n in $bons + 'p', 'AppData\Temp\essai', 'site\.tools\essai', 'maison') { New-Item -ItemType Directory -Force (Join-Path $racine $n) | Out-Null }
        Conversation 'a' (Join-Path $racine 'Été à la plage')
        Conversation 'b' (Join-Path $racine 'AppData\Temp\essai')
        Conversation 'c' (Join-Path $racine 'site\.tools\essai')
        Conversation 'd' (Join-Path $racine 'maison')
        Conversation 'e' (Join-Path $racine 'disparu')
        Conversation 'f' (Join-Path $racine 'p')
        # Un message qui cite « "cwd":"…" » ne choisit pas le dossier.
        Conversation 'g' (Join-Path $racine 'site') ('{"type":"user","message":' + (ConvertTo-Json '"cwd":"C:\\Windows"') + "}`n")
        Conversation 'h' (Join-Path $racine 'p\appli')
        Conversation 'i' (Join-Path $racine 'SITE')
        New-Item -ItemType Directory -Force (Join-Path $claude 'projects\vide') | Out-Null
    }
    It 'propose les vrais projets, du plus récent au plus ancien' {
        $r = [Remplacant]::Recents($claude, (Join-Path $racine 'maison'), $exclu)
        $r -join '|' | Should -Be (($bons | ForEach-Object { Join-Path $racine $_ }) -join '|')
    }
    It 'sans Claude Code, ne propose rien et n''échoue pas' {
        [Remplacant]::Recents((Join-Path $racine 'rien'), 'x', 'y').Count | Should -Be 0
    }
    It 'la mission type demande avant ce qui coûte, se voit ou change le but' {
        $m = [Remplacant]::MissionType()
        $m | Should -Match '(?s)DEMANDE-MOI QUAND.*prix.*argent.*base de données.*seul à connaître'
        $m | Should -Not -Match '(?i)push|pousse|publie|déploie|supprime|paie'
    }
    It 'ouvre Claude dans le bon dossier, sans les variables d''une autre conversation' {
        $d = New-Item -ItemType Directory -Force (Join-Path $racine 'mon projet'); $f = Join-Path $d 'vu.txt'
        $env:CLAUDECODE = '1'
        try { [Remplacant]::OuvrirClaude("$env:WINDIR\System32\cmd.exe", '/c "cd > vu.txt & set CLAUDE >> vu.txt & echo fin >> vu.txt"', $d.FullName) } finally { $env:CLAUDECODE = $null }
        $t = [DateTime]::UtcNow.AddSeconds(15); while ([DateTime]::UtcNow -lt $t -and -not ((Test-Path $f) -and (Get-Content $f -ErrorAction SilentlyContinue) -match '^fin')) { Start-Sleep -Milliseconds 100 }
        (Get-Content $f | ForEach-Object { $_.Trim() }) -join '|' | Should -Be "$($d.FullName)|fin"
    }
    It 'rien ne s''active et aucune modification n''est permise sans un clic ou un ordre de l''utilisateur' {
        $s = [IO.File]::ReadAllText((Join-Path $dossierLegacy 'skycraft.ps1'))
        $s | Should -Match 'Heures = \{ 1, 2, 4, 8, 12 \};'; $s | Should -Match 'duree\.Choix = 1;'; $s | Should -Match '"M''attendre", "Accepter"'; $s | Should -Match 'modifier \{ get \{ return fichiers\.Choix == 1; \} \}'
        ([regex]::Matches($s, '"activer \\""')).Count | Should -Be 2   # le bouton Activer, et « Continue le projet X » dit ou écrit par l'utilisateur
        ([regex]::Matches($s, 'Remplacant\.Continuer\(')).Count | Should -Be 1
        $s | Should -Match 'Equals\(m\["modifier"\], true\) \? " --modifier" : ""\), m != null'
    }
}
