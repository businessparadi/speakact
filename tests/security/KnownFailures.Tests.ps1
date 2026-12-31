# Les échecs connus de Freefall ne sont acceptés qu'avec leur symptôme exact.

BeforeAll {
    $jetons = $null; $erreurs = $null
    $ast = [Management.Automation.Language.Parser]::ParseFile((Resolve-Path (Join-Path $PSScriptRoot '..\run-freefall.ps1')).Path, [ref]$jetons, [ref]$erreurs)
    $fonction = $ast.Find({ param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Test-EchecConnu' }, $true)
    . ([scriptblock]::Create($fonction.Extent.Text))
}

Describe 'Échec connu du test vocal' {
    It '<Cas> : connu = <Connu>' -ForEach @(
        @{ Cas = 'le symptôme exact'; Connu = $true; Classe = 'tests.test_voice_file_stt_errors'; Nom = 'test_a_later_utterance_that_works_still_runs_the_task'; Raison = '2 utterances (RuntimeError)'; Fin = 'assert 3 == 0' }
        @{ Cas = 'une autre raison'; Connu = $false; Classe = 'tests.test_voice_file_stt_errors'; Nom = 'test_a_later_utterance_that_works_still_runs_the_task'; Raison = '2 utterances (HTTP 503)'; Fin = 'assert 3 == 0' }
        @{ Cas = 'un autre code de sortie'; Connu = $false; Classe = 'tests.test_voice_file_stt_errors'; Nom = 'test_a_later_utterance_that_works_still_runs_the_task'; Raison = '2 utterances (RuntimeError)'; Fin = 'assert 1 == 0' }
        @{ Cas = 'un autre test du fichier'; Connu = $false; Classe = 'tests.test_voice_file_stt_errors'; Nom = 'test_a_200_transcript_runs_the_task'; Raison = '2 utterances (RuntimeError)'; Fin = 'assert 3 == 0' }
        @{ Cas = 'le même nom ailleurs'; Connu = $false; Classe = 'tests.autre'; Nom = 'test_a_later_utterance_that_works_still_runs_the_task'; Raison = '2 utterances (RuntimeError)'; Fin = 'assert 3 == 0' }
    ) {
        # Forme réelle : le résumé de pytest est tronqué, seul le rapport complet contient la raison.
        $message = "AssertionError: [  0.000] freefall 0.3.0`n[+3 more lines; full report in element text]"
        $detail = "    assert code == 0, out`nE   AssertionError: [  0.000] freefall 0.3.0`nE     [  7.047] speech-to-text failed: openai-compatible:whisper-1 could not transcribe $Raison; check the speech-to-text service, its key and the network. Nothing to do`nE     `nE   $Fin"
        Test-EchecConnu $Classe $Nom $message $detail | Should -Be $Connu
    }
}
