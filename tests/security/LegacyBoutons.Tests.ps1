# Le garde-fou connaît le bouton visé : envoyer, supprimer, payer, installer demandent toujours l'accord. La voix ne le donne jamais.

BeforeDiscovery {
    $demandent = 'bouton Envoyer', 'icône dans un bouton Envoyer', 'bouton Send avec aide', 'bouton Supprimer', 'bouton Installer',
        'OK dans un dialogue de suppression', 'glisser vers la corbeille', 'change juste avant le clic', 'illisible, tâche de message',
        'sans nom, tâche de message', 'symbole seul, tâche de message', 'bouton ordinaire, tâche d''envoi', 'entrée dans une discussion', 'fausse barre d''adresse'
}

BeforeAll {
    . (Join-Path $PSScriptRoot '..\legacy-harness.ps1')
    $python = & (Join-Path $PSScriptRoot '..\get-freefall-python.ps1')
    $avant = [Console]::OutputEncoding; [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
    $cas = @{}
    & $python -I -B -X utf8 (Resolve-Path (Join-Path $PSScriptRoot '..\boutons.py')).Path | ForEach-Object { $c = $_ | ConvertFrom-Json; $cas[$c.nom] = $c }
    [Console]::OutputEncoding = $avant
    if ($LASTEXITCODE -or $cas.Count -ne 21) { throw "boutons.py : $($cas.Count) scénarios lus sur 21" }
}

Describe 'Bouton visé' {
    It 'demande l''accord, et rien ne part sans lui : <_>' -ForEach $demandent {
        $cas[$_].questions.Count | Should -Be 1
        $cas[$_].clics + $cas[$_].texte | Should -Be 0
    }
    It 'passe sans question : <_>' -ForEach 'bouton ordinaire', 'dessin' {
        $cas[$_].questions.Count | Should -Be 0
        $cas[$_].clics | Should -Be 1
    }
    It 'tape sans question : <_>' -ForEach 'phrase dans le bloc-notes', 'entrée dans la barre d''adresse' {
        $cas[$_].questions.Count | Should -Be 0
        $cas[$_].texte | Should -BeGreaterThan 0
    }
    It 'ne tape jamais dans un champ mot de passe, sans même le demander' {
        $cas['champ mot de passe'].questions.Count + $cas['champ mot de passe'].texte | Should -Be 0
    }
}

Describe 'Voix pendant une tâche' {
    It 'une phrase dite ne répond jamais à une demande d''accord, le clavier si' {
        $b = $cas['par la barre']
        $b.'repondu par la voix' | Should -BeFalse
        $b.reponse | Should -BeFalse
        $b.'reponse au clavier' | Should -BeTrue
        $b.consignes | Should -Be 1
        $b.interruption | Should -Be 'voice'
    }
    It 'barre fermée pendant une question : non' { $cas['par la barre'].'barre fermee' | Should -BeFalse }
    It 'une nouvelle consigne rejoint la tâche, et le geste en cours est abandonné' {
        $c = $cas['consigne en cours de route']
        $c.tache | Should -Match 'plutôt Firefox'
        $c.clics | Should -Be 0
    }
}

Describe 'Ordinaire, grave ou déjà demandé' {
    It 'range chaque geste du bon côté, et le doute compte comme grave' {
        $l = @(& $python -I -B -X utf8 (Join-Path $PSScriptRoot '..\questions.py') | ForEach-Object { ConvertFrom-Json $_ })
        $l.Count | Should -Be 18
        ($l | Where-Object { $_.vu -ne $_.attendu } | ForEach-Object nom) | Should -BeNullOrEmpty
    }
}

Describe 'Dessins' {
    It 'arrivent à la barre en pixels de l''écran' {
        $d = $cas['dessin'].ecran
        ($d[0] -replace '^dessin ' | ConvertFrom-Json).x | Should -Be 193
        $d[2] | Should -Match '^geste '
    }
}

Describe 'Lecture par l''accessibilité de Windows' {
    It 'reconnaît un vrai bouton Envoyer et un vrai champ mot de passe' {
        Add-Type -AssemblyName System.Windows.Forms, System.Drawing
        $f = New-Object Windows.Forms.Form; $f.FormBorderStyle = 'None'; $f.StartPosition = 'Manual'; $f.TopMost = $true; $f.ShowInTaskbar = $false
        $f.Location = New-Object Drawing.Point 40, 40; $f.Size = New-Object Drawing.Size 240, 90
        $b = New-Object Windows.Forms.Button; $b.Text = 'Envoyer'; $b.SetBounds(10, 10, 200, 30); $f.Controls.Add($b)
        $m = New-Object Windows.Forms.TextBox; $m.UseSystemPasswordChar = $true; $m.SetBounds(10, 50, 200, 24); $f.Controls.Add($m)
        try {
            $f.Show(); [Windows.Forms.Application]::DoEvents()
            $p1 = $b.PointToScreen((New-Object Drawing.Point 100, 15)); $p2 = $m.PointToScreen((New-Object Drawing.Point 100, 10))
            $code = "import sys, json; sys.path.append(sys.argv[1]); import cible; print(json.dumps([cible.sous_le_point(int(sys.argv[2]), int(sys.argv[3])), cible.sous_le_point(int(sys.argv[4]), int(sys.argv[5]))]))"
            $sortie = Join-Path $TestDrive 'uia.txt'
            $p = Start-Process $python -ArgumentList '-I', '-B', '-X', 'utf8', '-c', "`"$code`"", "`"$dossierLegacy`"", $p1.X, $p1.Y, $p2.X, $p2.Y -PassThru -WindowStyle Hidden -RedirectStandardOutput $sortie
            $fin = (Get-Date).AddSeconds(30)
            while (-not $p.HasExited -and (Get-Date) -lt $fin) { [Windows.Forms.Application]::DoEvents(); Start-Sleep -Milliseconds 10 }
            $r = Get-Content $sortie -Raw | ConvertFrom-Json
        } finally { $f.Dispose() }
        $r[0].role | Should -Be 'AXButton'; $r[0].title | Should -Be 'Envoyer'
        $r[1].role | Should -Be 'AXSecureTextField'
    }
}
