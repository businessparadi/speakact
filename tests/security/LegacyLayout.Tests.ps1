# SkyCraft vit dans /legacy, avec tout ce que ses installeurs attendent, et les licences tierces sont citées.

BeforeAll {
    $racine = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
    $legacy = Join-Path $racine 'legacy'
}

Describe 'Organisation du dépôt' {
    It 'aucun fichier de SkyCraft ne reste à la racine' {
        'skycraft.ps1', 'install.ps1', 'uninstall.ps1', 'config.toml', 'consignes.txt', 'installer', 'assets' |
            Where-Object { Test-Path (Join-Path $racine $_) } | Should -BeNullOrEmpty
    }

    It 'legacy contient les fichiers copiés par install.ps1' {
        $texte = [IO.File]::ReadAllText((Join-Path $legacy 'install.ps1'))
        $noms = @([regex]::Matches($texte, "Get-RepoFile '([^']+)'") | ForEach-Object { $_.Groups[1].Value })
        $noms += [regex]::Matches($texte, "'(Figtree-\w+\.ttf|OFL\.txt)'") | ForEach-Object { "assets/fonts/$($_.Groups[1].Value)" }
        $noms.Count | Should -BeGreaterThan 5
        $noms | Where-Object { -not (Test-Path (Join-Path $legacy $_)) } | Should -BeNullOrEmpty
    }

    It 'legacy contient les ressources embarquées par installer/build.ps1' {
        $texte = [IO.File]::ReadAllText((Join-Path $legacy 'installer/build.ps1'))
        $bloc = [regex]::Match($texte, '(?s)\$res = @\((.*?)\n\)').Groups[1].Value
        $noms = @([regex]::Matches($bloc, "'([^']+)'") | ForEach-Object { $_.Groups[1].Value })
        $noms.Count | Should -BeGreaterThan 5
        $noms | Where-Object { -not (Test-Path (Join-Path $legacy $_)) } | Should -BeNullOrEmpty
    }

    It 'les images du README de legacy existent' {
        $texte = [IO.File]::ReadAllText((Join-Path $legacy 'README.md'))
        $liens = @([regex]::Matches($texte, '(?:\]\(|src=")((?:docs|assets)/[^)"]+)') | ForEach-Object { $_.Groups[1].Value })
        $liens.Count | Should -BeGreaterThan 0
        $liens | Where-Object { -not (Test-Path (Join-Path $legacy $_)) } | Should -BeNullOrEmpty
    }
}

Describe 'Licences tierces' {
    It 'THIRD_PARTY_NOTICES.md cite <Nom>' -ForEach @(
        @{ Nom = 'SkyCraft'; Motif = 'Copyright \(c\) 2026 AlanECE' }
        @{ Nom = 'Freefall'; Motif = 'Copyright \(c\) 2026 Freefall contributors' }
        @{ Nom = 'Figtree'; Motif = 'SIL OPEN FONT LICENSE Version 1\.1' }
    ) {
        [IO.File]::ReadAllText((Join-Path $racine 'THIRD_PARTY_NOTICES.md')) | Should -Match $Motif
    }
}
