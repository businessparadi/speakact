# F1 et F2 : aucun moyen de couper les confirmations, et un consentement avant le premier envoi d'image.

BeforeAll {
    . (Join-Path $PSScriptRoot '..\legacy-harness.ps1')
    Import-SkyCraft
    $python = & (Join-Path $PSScriptRoot '..\get-freefall-python.ps1')
    $espion = (Resolve-Path (Join-Path $PSScriptRoot '..\lanceur-espion.py')).Path
    $faux = New-FauxMoteur (Join-Path $TestDrive 'moteur')
    function New-Dossier { $d = Join-Path $TestDrive ([guid]::NewGuid()); New-Item -ItemType Directory $d | Out-Null; $d }
}

Describe 'F1 : les confirmations sont toujours actives' {
    It 'un ancien mode.txt « auto » n''a plus d''effet, et seules les options prévues sont passées' {
        $d = New-Dossier
        [IO.File]::WriteAllText((Join-Path $d 'mode.txt'), 'auto')
        $r = Invoke-TacheLegacy -Dossier $d -Moteur $faux -Tache 'x'
        $r.Arguments | Where-Object { $_ -like '--*' } | Sort-Object |
            Should -Be ('--decider', '--display', '--live', '--max-turns', '--provider', '--runs-dir')
    }

    It 'le mode AUTO n''est plus proposé dans <Fichier>' -ForEach @(
        'skycraft.ps1', 'install.ps1', 'installer/SkyCraftSetup.cs', 'README.md' | ForEach-Object { @{ Fichier = $_ } }
    ) {
        [IO.File]::ReadAllText((Join-Path $dossierLegacy $Fichier)) | Should -Not -MatchExactly '\b(AUTO|MANUEL|MANUAL)\b'
    }

    It 'la configuration de Freefall ne peut pas les couper (<Source>)' -ForEach @(
        @{ Source = 'config.toml' }, @{ Source = 'variables d''environnement' }
    ) {
        $d = New-Dossier
        $reglages = [ordered]@{ confirmations = 'false'; risk_check = 'off'; risk_threshold = '1.0' }
        try {
            if ($Source -eq 'config.toml') {
                New-Item -ItemType Directory (Join-Path $d '.config\freefall') | Out-Null
                [IO.File]::WriteAllText((Join-Path $d '.config\freefall\config.toml'), ("{0} = false`nrisk_check = `"off`"`nrisk_threshold = 1.0`n" -f 'confirmations'))
            } else { $reglages.Keys | ForEach-Object { Set-Item "Env:FREEFALL_$($_.ToUpper())" $reglages[$_] } }
            $r = Invoke-TacheLegacy -Dossier $d -Moteur $python -Lanceur $espion -Tache 'x'
        } finally { $reglages.Keys | ForEach-Object { Remove-Item "Env:FREEFALL_$($_.ToUpper())" -ErrorAction SilentlyContinue } }
        $r.Journal | Should -Match 'reglages confirmations=True risk_check=mutating risk_threshold=0\.6'
    }

    It 'le lanceur refuse une option non prévue : <Option>' -ForEach @(
        @{ Option = '--no-c' + 'onfirm' }, @{ Option = '--yes-l' + 'ive' }, @{ Option = '--config=x.toml' }, @{ Option = '--text=x' }, @{ Option = 'x.toml' }
    ) {
        $tache = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes('Task: x'))
        $sortie = cmd /c "echo $tache| `"$python`" -I -B -X utf8 `"$espion`" run --live $Option 2>&1"
        $LASTEXITCODE | Should -Be 2
        "$sortie" | Should -Match 'error: option'
        "$sortie" | Should -Not -Match 'recu '
    }
}

Describe 'F2 : consentement' {
    It 'demande avant la première tâche, puis retient la réponse' {
        $d = New-Dossier
        $un = Invoke-TacheLegacy -Dossier $d -Moteur $faux -Tache 'x'
        $un.Consentements.Count | Should -Be 1
        $un.Consentements[0] | Should -Match 'OpenRouter'
        (Invoke-TacheLegacy -Dossier $d -Moteur $faux -Tache 'y').Consentements.Count | Should -Be 0
    }

    It 'un refus ne lance rien et n''est pas retenu comme un accord' {
        $d = New-Dossier
        (Invoke-TacheLegacy -Dossier $d -Moteur $faux -Tache 'x' -Consentement $false).Demarre | Should -BeFalse
        (Invoke-TacheLegacy -Dossier $d -Moteur $faux -Tache 'x' -Consentement $false).Consentements.Count | Should -Be 1
    }

    It 'redemande quand le destinataire des images change, pas pour un autre modèle du même' {
        $d = New-Dossier
        [void](Invoke-TacheLegacy -Dossier $d -Moteur $faux -Tache 'x' -Spec 'openrouter:google/a')
        (Invoke-TacheLegacy -Dossier $d -Moteur $faux -Tache 'x' -Spec 'openrouter:google/b').Consentements.Count | Should -Be 0
        $r = Invoke-TacheLegacy -Dossier $d -Moteur $faux -Tache 'x' -Spec 'openrouter:deepseek/c'
        $r.Consentements.Count | Should -Be 1
        $r.Consentements[0] | Should -Match 'deepseek'
    }

    It 'distingue un modèle local d''un modèle cloud d''Ollama' {
        [Consentement]::Texte('ollama:qwen3-vl:4b') | Should -Match 'restent sur ce PC'
        [Consentement]::Texte('ollama:qwen3-vl:235b-cloud') | Should -Match 'envoy'
        [Consentement]::Destinataire('ollama:qwen3-vl:4b') | Should -Not -Be ([Consentement]::Destinataire('ollama:qwen3-vl:235b-cloud'))
    }

    It 'répond à la question de Freefall seulement après cet accord' {
        $r = Invoke-TacheLegacy -Dossier (New-Dossier) -Moteur $python -Lanceur $espion -Tache 'x' -Reponse $true
        $r.Journal | Should -Match "reponse 'y'"
    }

    It 'la touche Entrée, qui vient de lancer la tâche, n''accepte pas à ta place' {
        $parent = New-Object FenetreRonde
        $f = New-Object FenetreConsentement $parent, 'texte'
        try {
            Invoke-MethodePrivee $f 'OnKeyDown' @((New-Object Windows.Forms.KeyEventArgs ([Windows.Forms.Keys]::Return)))
            $f.Oui | Should -BeFalse
        } finally { $f.Dispose(); $parent.Dispose() }
    }
}
