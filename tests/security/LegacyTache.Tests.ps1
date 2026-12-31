# F4 : la tâche passe par stdin, jamais par la ligne de commande, et arrive intacte.

BeforeDiscovery {
    $nl = [string][char]10
    $cas = @(
        @{ Nom = 'un \ final'; Tache = 'ouvre C:\temp\' }
        @{ Nom = 'des guillemets'; Tache = 'écris "bonjour" puis \"fin\"' }
        @{ Nom = 'des retours à la ligne'; Tache = "ligne 1${nl}ligne 2`r${nl}ligne 3" }
        @{ Nom = 'des accents et un emoji'; Tache = 'réponds « ça marche » ' + [char]::ConvertFromUtf32(0x1F680) }
        @{ Nom = 'une fausse option'; Tache = 'x" --exclude-app "y' }
        @{ Nom = 'plus que la limite de Windows (32 767)'; Tache = 'a' * 40000 }
    )
}

BeforeAll {
    . (Join-Path $PSScriptRoot '..\legacy-harness.ps1')
    Import-SkyCraft
    $python = & (Join-Path $PSScriptRoot '..\get-freefall-python.ps1')
    $espion = (Resolve-Path (Join-Path $PSScriptRoot '..\lanceur-espion.py')).Path
    $lanceur = Join-Path $dossierLegacy 'lanceur.py'
    $faux = New-FauxMoteur (Join-Path $TestDrive 'moteur')

    # Lance lanceur.py seul, avec des octets choisis sur stdin.
    function Invoke-Lanceur([byte[]]$Entree) {
        $i = New-Object Diagnostics.ProcessStartInfo $python, "-I -B -X utf8 `"$lanceur`" run"
        $i.UseShellExecute = $false; $i.CreateNoWindow = $true; $i.RedirectStandardInput = $true; $i.RedirectStandardOutput = $true; $i.RedirectStandardError = $true
        $p = [Diagnostics.Process]::Start($i)
        $p.StandardInput.BaseStream.Write($Entree, 0, $Entree.Length); $p.StandardInput.BaseStream.Close()
        $sortie = $p.StandardOutput.ReadToEnd() + $p.StandardError.ReadToEnd(); $p.WaitForExit()
        [pscustomobject]@{ Code = $p.ExitCode; Sortie = $sortie }
    }
}

Describe 'F4 : tâche par stdin' {
    It 'Freefall reçoit intacte une tâche avec <Nom>, puis la confirmation' -ForEach $cas {
        $r = Invoke-TacheLegacy -Dossier (Join-Path $TestDrive ([guid]::NewGuid())) -Moteur $python -Lanceur $espion -Tache $Tache -Reponse $true
        $r.Journal | Should -Match 'recu \S+'
        $recu = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([regex]::Match($r.Journal, 'recu (\S+)').Groups[1].Value))
        $recu | Should -BeExactly "Task: $Tache"
        $r.Journal | Should -Match "reponse 'y'"
    }

    It 'la ligne de commande ne contient pas la tâche, même dans le journal' {
        $r = Invoke-TacheLegacy -Dossier (Join-Path $TestDrive 'args') -Moteur $faux -Tache 'MOT_SECRET_42'
        $r.Arguments -join ' ' | Should -Not -Match 'MOT_SECRET_42'
        $r.Arguments | Should -Not -Contain '--text'
        $r.Journal -split "`n" | Where-Object { $_ -like 'args:*' } | Should -Not -Match 'MOT_SECRET_42'
    }

    It 'les réponses restent lisibles quand la console est en UTF-8 (pas de BOM devant « y »)' {
        $avant = [Console]::InputEncoding
        try {
            [Console]::InputEncoding = New-Object Text.UTF8Encoding $true
            $r = Invoke-TacheLegacy -Dossier (Join-Path $TestDrive 'bom') -Moteur $python -Lanceur $espion -Tache 'é' -Reponse $true
        } finally { [Console]::InputEncoding = $avant }
        $r.Journal | Should -Match "reponse 'y'"
    }

    It 'le lanceur refuse <Nom>' -ForEach @(
        @{ Nom = 'un stdin vide'; Texte = '' }
        @{ Nom = 'une tâche vide'; Texte = "`n" }
        @{ Nom = 'une ligne illisible'; Texte = "pas du base64 !`n" }
        @{ Nom = 'une ligne coupée'; Texte = 'VGFzazog' }
    ) {
        $r = Invoke-Lanceur ([Text.Encoding]::ASCII.GetBytes($Texte))
        $r.Code | Should -Be 2
        $r.Sortie | Should -Match 'error: '
    }

    It 'les deux installeurs livrent lanceur.py' {
        $lire = { param($f) [IO.File]::ReadAllText((Join-Path $dossierLegacy $f)) }
        & $lire 'install.ps1' | Should -Match "Get-RepoFile 'lanceur\.py'"
        & $lire 'installer/SkyCraftSetup.cs' | Should -Match 'Ecrire\("lanceur\.py"'
        & $lire 'installer/build.ps1' | Should -Match "'lanceur\.py'"
    }
}
