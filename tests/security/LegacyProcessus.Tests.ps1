# F13 : on n'arrête que NOTRE barre, identifiée par un verrou (PID + heure de création),
# jamais un processus parce que sa ligne de commande contient « skycraft.ps1 ».

BeforeDiscovery {
    $scripts = @(@{ Script = 'install.ps1' }, @{ Script = 'uninstall.ps1' })
}

BeforeAll {
    $legacy = Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'legacy'
    function Get-Ast([string]$Nom) {
        $jetons = $null; $erreurs = $null
        [Management.Automation.Language.Parser]::ParseFile((Join-Path $legacy $Nom), [ref]$jetons, [ref]$erreurs)
    }
    function Get-Fonction([string]$Nom, [string]$Fonction) {
        (Get-Ast $Nom).Find({ param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $Fonction }, $true)
    }
    # Un PowerShell factice dont la ligne de commande contient le texte que l'ancien code cherchait.
    function Start-Factice {
        Start-Process powershell.exe -PassThru -WindowStyle Hidden -ArgumentList '-NoProfile', '-Command', 'Start-Sleep 120 # skycraft.ps1'
    }
    function New-Verrou([int]$Id, [long]$Ticks) {
        $f = Join-Path $TestDrive ([guid]::NewGuid().ToString('N') + '.pid')
        [IO.File]::WriteAllLines($f, [string[]]@($Id, $Ticks))
        return $f
    }
    function Get-Ticks($p) { (Get-Process -Id $p.Id).StartTime.ToUniversalTime().Ticks }
}

Describe 'F13 : plus aucun arrêt par texte de ligne de commande' {
    It '<_> ne cherche plus dans CommandLine' -ForEach @('install.ps1', 'uninstall.ps1', 'installer\SkyCraftSetup.cs') {
        [IO.File]::ReadAllText((Join-Path $legacy $_)) | Should -Not -Match 'CommandLine'
    }

    It 'skycraft.ps1 écrit son verrou (PID + heure de création) et le retire en sortant' {
        $texte = [IO.File]::ReadAllText((Join-Path $legacy 'skycraft.ps1'))
        $texte | Should -Match 'barre\.pid'
        $texte | Should -Match 'StartTime\.ToUniversalTime\(\)\.Ticks'
        $texte | Should -Match 'finally \{ try \{ File\.Delete\(verrou\); \}'
    }

    It 'l''installeur .exe utilise le même verrou' {
        $cs = [IO.File]::ReadAllText((Join-Path $legacy 'installer\SkyCraftSetup.cs'))
        $cs | Should -Match 'barre\.pid'
        $cs | Should -Match 'StartTime\.ToUniversalTime\(\)\.Ticks'
    }
}

Describe 'F13 : Stop-BarreSkyCraft dans <Script>' -ForEach $scripts {
    BeforeAll {
        $fonction = Get-Fonction $Script 'Stop-BarreSkyCraft'
        if ($fonction) { . ([scriptblock]::Create($fonction.Extent.Text)) }
    }
    BeforeEach { $p = Start-Factice }
    AfterEach { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }

    It 'la fonction existe' { $fonction | Should -Not -BeNullOrEmpty }

    It 'sans verrou : personne n''est arrêté' {
        Stop-BarreSkyCraft (Join-Path $TestDrive 'absent.pid') | Should -BeFalse
        $p.HasExited | Should -BeFalse
    }

    It 'PID réutilisé (heure de création différente) : rien n''est arrêté et le verrou périmé est retiré' {
        $v = New-Verrou $p.Id ((Get-Ticks $p) - 1)
        Stop-BarreSkyCraft $v | Should -BeFalse
        $p.HasExited | Should -BeFalse
        $v | Should -Not -Exist
    }

    It 'verrou exact : notre processus est arrêté' {
        $v = New-Verrou $p.Id (Get-Ticks $p)
        Stop-BarreSkyCraft $v | Should -BeTrue
        $p.WaitForExit(5000) | Should -BeTrue
        $v | Should -Not -Exist
    }

    It 'verrou illisible : rien n''est arrêté' {
        $v = Join-Path $TestDrive 'abime.pid'; Set-Content -LiteralPath $v -Value 'n importe quoi'
        Stop-BarreSkyCraft $v | Should -BeFalse
        $p.HasExited | Should -BeFalse
    }

    It 'PID disparu : pas d''erreur' {
        $mort = Start-Factice; $ticks = Get-Ticks $mort; Stop-Process -Id $mort.Id -Force; $mort.WaitForExit(5000) | Out-Null
        { Stop-BarreSkyCraft (New-Verrou $mort.Id $ticks) } | Should -Not -Throw
    }
}
