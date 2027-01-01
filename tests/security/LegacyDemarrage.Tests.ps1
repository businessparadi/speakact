# F12 : SkyCraft ne démarre avec Windows que si l'utilisateur le choisit (option désactivée par défaut).

BeforeAll {
    $legacy = Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'legacy'
    $jetons = $null; $erreurs = $null
    $ast = [Management.Automation.Language.Parser]::ParseFile((Join-Path $legacy 'install.ps1'), [ref]$jetons, [ref]$erreurs)
    $fonction = $ast.Find({ param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Set-RaccourcisSkyCraft' }, $true)
    if ($fonction) { . ([scriptblock]::Create($fonction.Extent.Text)) }
    $traduire = $ast.Find({ param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'T' }, $true)
    . ([scriptblock]::Create($traduire.Extent.Text))
    $cs = [IO.File]::ReadAllText((Join-Path $legacy 'installer\SkyCraftSetup.cs'))

    function New-Dossiers {
        $racine = Join-Path $TestDrive ([guid]::NewGuid().ToString('N'))
        $d = @{ Startup = (Join-Path $racine 'Startup'); Programs = (Join-Path $racine 'Programs'); Dir = (Join-Path $racine 'SkyCraft') }
        foreach ($p in $d.Values) { New-Item -ItemType Directory -Force $p | Out-Null }
        $d.Barre = Join-Path $d.Dir 'skycraft.ps1'
        return $d
    }
    function New-Lien([string]$Chemin, [string]$Arguments) {
        $s = (New-Object -ComObject WScript.Shell).CreateShortcut($Chemin)
        $s.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'; $s.Arguments = $Arguments; $s.Save()
    }
}

Describe 'F12 : démarrage avec Windows en option, désactivé par défaut' {
    It 'install.ps1 a une fonction Set-RaccourcisSkyCraft et une option -AvecWindows' {
        $fonction | Should -Not -BeNullOrEmpty
        $ast.ParamBlock.Parameters.Name.VariablePath.UserPath | Should -Contain 'AvecWindows'
    }

    It 'sans l''option : menu Démarrer oui, démarrage avec Windows non' {
        $d = New-Dossiers
        Set-RaccourcisSkyCraft -Startup $d.Startup -Programs $d.Programs -Dir $d.Dir -Barre $d.Barre
        Join-Path $d.Programs 'SpeakAct.lnk' | Should -Exist
        (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d.Programs 'SpeakAct.lnk')).Hotkey | Should -BeIn '', '+'
        Join-Path $d.Startup 'SpeakAct.lnk' | Should -Not -Exist
    }

    It 'SpeakAct.exe prêt : les raccourcis le lancent, et avec Windows seul le veilleur attend la touche' {
        $d = New-Dossiers; Set-Content (Join-Path $d.Dir 'SpeakAct.exe') 'x'
        Set-RaccourcisSkyCraft -Startup $d.Startup -Programs $d.Programs -Dir $d.Dir -Barre $d.Barre -AvecWindows
        $w = New-Object -ComObject WScript.Shell; $m = $w.CreateShortcut((Join-Path $d.Programs 'SpeakAct.lnk')); $s = $w.CreateShortcut((Join-Path $d.Startup 'SpeakAct.lnk'))
        $m.TargetPath | Should -Match 'SpeakAct\.exe$'; $m.Arguments | Should -Match 'skycraft\.ps1"$'; $m.Arguments | Should -Not -Match 'discret'
        $s.Arguments | Should -Match '--veille$'
    }

    It 'avec l''option : le raccourci de démarrage est créé' {
        $d = New-Dossiers
        Set-RaccourcisSkyCraft -Startup $d.Startup -Programs $d.Programs -Dir $d.Dir -Barre $d.Barre -AvecWindows
        Join-Path $d.Startup 'SpeakAct.lnk' | Should -Exist
    }

    It 'sans l''option : un ancien raccourci de démarrage SkyCraft est retiré' {
        $d = New-Dossiers
        $ancien = Join-Path $d.Startup 'SkyCraft.lnk'
        New-Lien $ancien "-NoProfile -File `"$($d.Barre)`""
        Set-RaccourcisSkyCraft -Startup $d.Startup -Programs $d.Programs -Dir $d.Dir -Barre $d.Barre
        $ancien | Should -Not -Exist
    }

    It 'sans l''option : un raccourci du même nom qui ne lance pas SkyCraft est gardé' {
        $d = New-Dossiers
        $autre = Join-Path $d.Startup 'SkyCraft.lnk'
        New-Lien $autre '-NoProfile -File "C:\autre\outil.ps1"'
        Set-RaccourcisSkyCraft -Startup $d.Startup -Programs $d.Programs -Dir $d.Dir -Barre $d.Barre
        $autre | Should -Exist
    }

    It 'l''installeur .exe crée la case « avec Windows » décochée' {
        $cs | Should -Match 'cDemarrage\s*=\s*new Case\("Ctrl\+Alt prêt dès l''allumage du PC",\s*false\)'
    }
}
