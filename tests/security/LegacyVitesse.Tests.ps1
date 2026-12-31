# Le moteur est chargé à l'avance, sans rien voir ni faire, et une question oubliée ne bloque pas les suivantes.

BeforeAll {
    . (Join-Path $PSScriptRoot '..\legacy-harness.ps1')
    Import-SkyCraft
    $python = & (Join-Path $PSScriptRoot '..\get-freefall-python.ps1')
    $espion = (Resolve-Path (Join-Path $PSScriptRoot '..\lanceur-espion.py')).Path
    $faux = New-FauxMoteur (Join-Path $TestDrive 'moteur')
}

Describe 'Préchargement du moteur' {
    It 'la tâche utilise le moteur préchargé, déjà prêt avant de la recevoir' {
        $d = Join-Path $TestDrive 'a'
        $froid = Invoke-TacheLegacy -Dossier $d -Moteur $python -Lanceur $espion -Tache 'x' -Reponse $true
        $chaud = Invoke-TacheLegacy -Dossier $d -Moteur $python -Lanceur $espion -Tache 'x' -Reponse $true -Precharger
        $chaud.PretUtilise | Should -BeTrue
        $chaud.Journal | Should -Match "reponse 'y'"
        $chaud.Journal | Should -Match 'charge avant la tache : True'
        # Durées affichées seulement : sur un PC occupé, elles varient trop pour décider.
        Write-Host "    première question : $($froid.PremiereMs) ms à froid, $($chaud.PremiereMs) ms préchargé"
    }

    It 'un autre modèle choisi entre-temps : l''ancien moteur est arrêté, jamais utilisé' {
        $r = Invoke-TacheLegacy -Dossier (Join-Path $TestDrive 'b') -Moteur $python -Lanceur $espion -Tache 'x' -Precharger -SpecAuPrechargement 'openrouter:autre/modele'
        $r.PretUtilise | Should -BeFalse
        $r.PretArrete | Should -BeTrue
        $r.Journal | Should -Match 'openrouter:test/modele'
    }

    It 'sans tâche, le moteur préchargé ne fait rien et s''arrête avec la barre' {
        $i = New-Object Diagnostics.ProcessStartInfo $python, "-I -B -X utf8 `"$espion`" run --live --provider openrouter:a/b"
        $i.UseShellExecute = $false; $i.CreateNoWindow = $true; $i.RedirectStandardInput = $true; $i.RedirectStandardOutput = $true; $i.RedirectStandardError = $true
        $p = [Diagnostics.Process]::Start($i)
        try {
            $p.WaitForExit(2500) | Should -BeFalse
            $p.StandardInput.Close()
            # Il finit de charger Freefall avant de voir stdin fermé : sur un PC chargé, plusieurs secondes.
            $p.WaitForExit(30000) | Should -BeTrue
            $p.ExitCode | Should -Be 2
            $p.StandardOutput.ReadToEnd() | Should -BeNullOrEmpty
        } finally { if (-not $p.HasExited) { $p.Kill() } }
    }
}

Describe 'Question sans réponse' {
    It 'vaut non, et la réponse suivante va à la bonne question' {
        $q = '[confirm] click "Envoyer"  (send). Run it? [y/N] '
        $r = Invoke-TacheLegacy -Dossier (Join-Path $TestDrive 'c') -Moteur $faux -Tache 'x' -Sortie $q, $q, 'result: fini' -Reponse $true -IgnorerPremiere
        $r.Entree | Should -Be @('n', 'y')
    }

    It 'SkyCraft répond avant la limite de 60 s de Freefall' {
        $b = New-Object SkyCraftBarre
        Get-ChampPrive $b 'DelaiReponse' | Should -BeLessThan 60000
    }
}
