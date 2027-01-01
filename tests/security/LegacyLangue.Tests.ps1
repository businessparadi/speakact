# L'anglais est la langue de depart, le francais se choisit dans les reglages. Le code parle francais ; langue.en.json traduit.
BeforeDiscovery {
    $python = (Resolve-Path (Join-Path $PSScriptRoot '..\..\.tools\freefall-python\cpython-3.12.13-windows-x86_64-none\python.exe')).Path
    $avant = [Console]::OutputEncoding; [Console]::OutputEncoding = [Text.Encoding]::UTF8
    try { $cas = @(& $python -B -X utf8 (Join-Path $PSScriptRoot '..\langue.py') | ForEach-Object { $o = $_ | ConvertFrom-Json; @{ Nom = $o.nom; Ok = $o.ok; Vu = $o.vu } }) }
    finally { [Console]::OutputEncoding = $avant }
    if ($cas.Count -lt 7) { throw "tests/langue.py : $($cas.Count) cas lus." }
}
Describe 'SpeakAct en anglais' {
    BeforeAll {
        . (Join-Path $PSScriptRoot '..\legacy-harness.ps1'); $env:SPEAKACT_LANGUE = 'en'; Import-SkyCraft
        $script:legacy = (Resolve-Path (Join-Path $PSScriptRoot '..\..\legacy')).Path; [Langue]::Code = 'en'; [Langue]::Charger($legacy); [Remplacant]::Script = "$legacy\remplacant.py"
        function Textes($c) { if ($c -is [Windows.Forms.TextBoxBase]) { return }; if ($c.Text) { $c.Text }; if ($c -isnot [Windows.Forms.ComboBox]) { foreach ($e in $c.Controls) { Textes $e } } }
    }
    AfterAll { $env:SPEAKACT_LANGUE = 'fr'; [Langue]::Code = 'fr' }
    It '<Nom>' -ForEach $cas { $Vu | Should -BeNullOrEmpty; $Ok | Should -BeTrue }

    It 'la fenêtre <F> ne montre aucun mot français' -ForEach @(@{ F = 'FenetreBourse' }, @{ F = 'FenetreTelegram' }, @{ F = 'FenetreReglages' }, @{ F = 'FenetreAide' }, @{ F = 'FenetreRaccourcis' }) {
        $p = New-Object Windows.Forms.Form
        $f = if ($F -in 'FenetreBourse', 'FenetreTelegram') { New-Object $F $p, 'x' } elseif ($F -eq 'FenetreRaccourcis') { New-Object $F $p, $null, 'x', 'x' } else { New-Object $F $p }
        try { @(Textes $f | Where-Object { $_ -match '[àâçéèêîôùû«]|\b(le|la|les|une|des|est|et|pas|je|tu|ton|ta|tes|pour|dans|avec|que|qui)\b' }) -join ' / ' | Should -BeNullOrEmpty; @(Textes $f).Count | Should -BeGreaterThan 8 } finally { $f.Dispose() }
    }

    It 'la barre et Python traduisent pareil : <P>' -ForEach @(@{ P = "Je m'en occupe." }, @{ P = "C'est fait. Je reste avec toi." }, @{ P = 'Trade fini   ·   je t''écoute pour la suite' }, @{ P = 'Mon fichier à moi.txt' }, @{ P = "J'écris « bonjour » dans le Bloc-notes ?" }) {
        $python = (Resolve-Path (Join-Path $PSScriptRoot '..\..\.tools\freefall-python\cpython-3.12.13-windows-x86_64-none\python.exe')).Path
        $env:SA_P = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($P)); $env:SA_L = $legacy
        $r = & $python -B -X utf8 -c "import os,sys,base64; sys.path.insert(0, os.environ['SA_L']); import langue; print(base64.b64encode(langue.T(base64.b64decode(os.environ['SA_P']).decode()).encode()).decode())"
        [Langue]::T($P) | Should -Be ([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String("$r")))
    }

    It "un champ où l'on écrit n'est jamais traduit" {
        $f = New-Object FenetrePro; $c = New-Object Windows.Forms.TextBox; $c.Text = 'Fermer'; $f.Controls.Add($c); $b = New-Object Pastille; $b.Text = 'Fermer'; $f.Controls.Add($b)
        $c.Text | Should -Be 'Fermer'; $b.Text | Should -Be 'Close'; $b.Text = 'Annuler'; $b.Text | Should -Be 'Cancel'; $f.Dispose()
    }

    It 'une mission livrée suit la langue, une mission écrite par toi ne change pas' {
        $fr = Get-Content "$legacy\mission.txt" -Raw -Encoding UTF8; [Remplacant]::MissionGardee($fr) | Should -Match '^MY GOAL'
        [Remplacant]::MissionGardee('Finis le site, prends toujours le plus simple.') | Should -Be 'Finis le site, prends toujours le plus simple.'
    }

    It 'en anglais, « <P> » va au trading : <Oui>' -ForEach @(
        @{ P = 'Analyze Bitcoin.'; Oui = $true }, @{ P = 'Watch the market'; Oui = $true }, @{ P = 'Find me a trade'; Oui = $true }, @{ P = 'Close my trade'; Oui = $true }, @{ P = 'Stop trading'; Oui = $true }
        @{ P = 'My results'; Oui = $true }, @{ P = 'Short Solana'; Oui = $true }, @{ P = 'Watch'; Oui = $true }
        @{ P = 'Watch a video about bitcoin'; Oui = $false }, @{ P = 'Open TradingView and show bitcoin'; Oui = $false }, @{ P = 'Close the tab'; Oui = $false }, @{ P = 'Buy some bread'; Oui = $false }, @{ P = 'Make a folder for my trades'; Oui = $false }
    ) { [Bourse]::EstPour($P) | Should -Be $Oui }
}
