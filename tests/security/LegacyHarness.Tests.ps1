# Le harnais des tests de /legacy fait ce qu'il promet : le vrai code de SkyCraft, un faux moteur, rien hors du dossier de test.

BeforeAll {
    . (Join-Path $PSScriptRoot '..\legacy-harness.ps1')
    Import-SkyCraft
    $dossier = Join-Path $TestDrive 'skycraft'
    $moteur = New-FauxMoteur (Join-Path $TestDrive 'moteur')
}

Describe 'Harnais de /legacy' {
    It 'charge le C# de skycraft.ps1 sans lancer la barre' {
        'SkyCraftBarre' -as [type] | Should -Not -BeNullOrEmpty
        'Memoire' -as [type] | Should -Not -BeNullOrEmpty
    }

    It 'donne au faux moteur les arguments et la clé, et lit son résultat' {
        $r = Invoke-TacheLegacy -Dossier $dossier -Moteur $moteur -Tache 'ouvre le bloc-notes' -Sortie 'result: tout est fait'
        $r.Tache | Should -Be 'Task: ouvre le bloc-notes'
        $r.Arguments | Should -Contain (Join-Path $dossierLegacy 'lanceur.py')
        $r.Arguments | Should -Contain '--live'
        $r.Environnement | Should -Contain 'OPENROUTER_API_KEY'
        $r.Conversation.Echanges[0].Tache | Should -Be 'ouvre le bloc-notes'
        $r.Journal | Should -Match 'result: tout est fait'
    }

    It 'transmet la réponse « <Attendu> » à une confirmation' -ForEach @(
        @{ Reponse = $true; Attendu = 'y' }
        @{ Reponse = $false; Attendu = 'n' }
    ) {
        $r = Invoke-TacheLegacy -Dossier $dossier -Moteur $moteur -Tache 'envoie' -Reponse $Reponse `
            -Sortie '[confirm] click "Envoyer"  (send). Run it? [y/N] ', 'result: fini'
        $r.Entree | Should -Be $Attendu
    }

    It 'signale un moteur qui ne finit pas, et l''arrête' {
        { Invoke-TacheLegacy -Dossier $dossier -Moteur $moteur -Tache 'x' -Sortie 'ATTENDRE' -DelaiSecondes 2 } |
            Should -Throw '*pas fini*'
        Get-Process | Where-Object { $_.Path -eq $moteur } | Should -BeNullOrEmpty
    }

    It 'garde réglages et clés dans le dossier de test' {
        [Reglages]::Dir | Should -Be $dossier
        foreach ($champ in 'CleDir', 'AncienneCleDir') {
            Get-ChampPrive ([Reglages]) $champ | Should -BeLike "$dossier*"
        }
    }

    It 'extrait une fonction d''un script sans exécuter le script' {
        Get-FonctionLegacy 'install.ps1' 'Find-Python' | Should -Match '^function Find-Python'
        { Get-FonctionLegacy 'install.ps1' 'Inexistante' } | Should -Throw '*Inexistante*'
    }
}
