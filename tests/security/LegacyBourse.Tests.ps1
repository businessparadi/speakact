# Trading (docs/11) : rien ne part sans la touche Entrée, tout ordre a son stop, et la perte est limitée.
BeforeDiscovery {
    $python = (Resolve-Path (Join-Path $PSScriptRoot '..\..\.tools\freefall-python\cpython-3.12.13-windows-x86_64-none\python.exe')).Path
    $avant = [Console]::OutputEncoding; [Console]::OutputEncoding = [Text.Encoding]::UTF8
    try { $cas = @(& $python -B -X utf8 (Join-Path $PSScriptRoot '..\bourse.py') | ForEach-Object { $o = $_ | ConvertFrom-Json; @{ Nom = $o.nom; Ok = $o.ok; Vu = $o.vu } }) }
    finally { [Console]::OutputEncoding = $avant }
    if ($cas.Count -lt 32) { throw "tests/bourse.py : $($cas.Count) cas lus." }
}
Describe 'Trading avec BloFin' {
    BeforeAll { . (Join-Path $PSScriptRoot '..\legacy-harness.ps1'); Import-SkyCraft }
    It '<Nom>' -ForEach $cas { $Vu | Should -BeNullOrEmpty; $Ok | Should -BeTrue }

    It 'la phrase « <P> » va au trading : <Oui>' -ForEach @(
        @{ P = 'Analyse le Bitcoin.'; Oui = $true }, @{ P = 'SpeakAct, achète du bitcoin, stop à 47000'; Oui = $true }, @{ P = 'Vends mon ethereum'; Oui = $true }
        @{ P = 'Trouve-moi un trade'; Oui = $true }, @{ P = 'Ferme ma position'; Oui = $true }, @{ P = 'Surveille le marché'; Oui = $true }, @{ P = 'Trade pour moi'; Oui = $true }
        @{ P = "N'achète pas de bitcoin"; Oui = $true }
        @{ P = 'Ouvre TradingView et montre le bitcoin'; Oui = $false }, @{ P = 'Achète du bitcoin sur Binance'; Oui = $false }, @{ P = "Ferme l'onglet bitcoin"; Oui = $false }
        @{ P = 'Cherche une vidéo sur le trading'; Oui = $false }, @{ P = 'Vends mon vélo sur Facebook'; Oui = $false }, @{ P = 'Ouvre le bloc-notes et écris bitcoin'; Oui = $false }, @{ P = 'Achète du pain'; Oui = $false }
    ) { [Bourse]::EstPour($P) | Should -Be $Oui }

    It 'règle le trading ouvre la fenêtre' { [Bourse]::EstReglage('Règle le trading.') | Should -BeTrue; [Bourse]::EstReglage('ouvre un article sur le trading') | Should -BeFalse }

    It 'un seul endroit envoie un ordre, après la touche Entrée' {
        $code = Get-Content (Join-Path $PSScriptRoot '..\..\legacy\skycraft.ps1') -Raw -Encoding UTF8
        ([regex]::Matches($code, '"placer"')).Count | Should -Be 1
        $code | Should -Match '(?s)a\.Choisi \+= oui => \{.{0,120}if \(!oui\).{0,220}return; \}.{0,200}"placer", exact'
        ([regex]::Matches($code, 'accordBourse\.Decider\(true\)|a\.Decider\(true\)')).Count | Should -Be 0
    }

    It "la fenêtre montre l'ordre exact, et une touche déjà en route ne compte pas" {
        $f = New-Object FenetreAccord 'VRAI ARGENT · Acheter Bitcoin', "ligne 1`nStop à 47 000`nObjectif"
        try {
            $f.Height | Should -Be 146
            @($f.Controls | Where-Object { $_.Text -match 'Stop à 47 000' }).Count | Should -Be 1
            $script:vu = 0; $f.add_Choisi({ param($o) $script:vu++ }); $f.Decider($true); $script:vu | Should -Be 0
        } finally { $f.Dispose() }
    }

    It 'de la phrase à l''envoi : <Nom>' -ForEach @(
        @{ Nom = 'Entrée envoie l''ordre montré'; Touche = 13; Envoye = $true }
        @{ Nom = 'Échap n''envoie rien'; Touche = 27; Envoye = $false }
        @{ Nom = '« oui » à voix haute n''envoie rien'; Dit = 'Oui, vas-y.'; Envoye = $false }
        @{ Nom = '« non » à voix haute referme'; Dit = 'Non.'; Envoye = $false; Ferme = $true }
    ) {
        if (-not ('PosterTouche' -as [type])) { Add-Type 'using System; using System.Runtime.InteropServices; public static class PosterTouche { [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, int m, IntPtr w, IntPtr l); }' }
        $python = (Resolve-Path (Join-Path $PSScriptRoot '..\..\.tools\freefall-python\cpython-3.12.13-windows-x86_64-none\python.exe')).Path
        $dossier = Join-Path $TestDrive ([guid]::NewGuid().ToString('N')); New-Item -ItemType Directory $dossier | Out-Null
        # Un faux bourse.py : il donne un ordre, et écrit ce qu'on lui demande de placer.
        Set-Content (Join-Path $dossier 'bourse.py') @'
import json, pathlib, sys
ici = pathlib.Path(__file__).parent
if sys.argv[1] == "demander":
    print(json.dumps({"ordre": {"inst": "BTC-USDT", "taille": "3.1", "risque": 48.7}, "titre": "Argent fictif", "detail": "é", "texte": "Tu risques 48 dollars."}, ensure_ascii=False))
else:
    (ici / "envoye.json").write_bytes(sys.stdin.buffer.read())
    print(json.dumps({"texte": "C'est fait."}))
'@ -Encoding UTF8
        $avant = [Remplacant]::Script; $barre = New-Object SkyCraftBarre; $band = New-Object Bandeau; $null = $band.Handle
        try {
            [Remplacant]::Script = Join-Path $dossier 'remplacant.py'
            Set-ChampPrive $barre 'band' $band; Set-ChampPrive $barre 'saisie' (New-Object FenetreRonde); Set-ChampPrive $barre 'box' (New-Object SaisieVerre); Set-ChampPrive $barre 'cacheTimer' (New-Object Windows.Forms.Timer)
            Invoke-MethodePrivee $barre 'Trader' @($python, 'achète du bitcoin') | Out-Null
            $recu = Join-Path $dossier 'envoye.json'; $agi = $false; $m = [Diagnostics.Stopwatch]::StartNew(); $vue = 0
            while ($m.ElapsedMilliseconds -lt 12000) {
                [Windows.Forms.Application]::DoEvents(); Start-Sleep -Milliseconds 25
                $a = Get-ChampPrive $barre 'accordBourse'
                if ($a -and -not $vue) { $vue = $m.ElapsedMilliseconds }
                if ($a -and -not $agi -and $m.ElapsedMilliseconds - $vue -gt 900) {
                    $agi = $true
                    if ($Dit) { Invoke-MethodePrivee $barre 'OnPhrase' @($Dit) | Out-Null } else { [PosterTouche]::PostMessage($a.Handle, 0x100, [IntPtr]$Touche, [IntPtr]::Zero) | Out-Null }
                    $fin = $m.ElapsedMilliseconds + 1500
                }
                if ($agi -and $m.ElapsedMilliseconds -gt $fin) { break }
            }
            $agi | Should -BeTrue; Test-Path $recu | Should -Be $Envoye
            if ($Envoye) { (Get-Content $recu -Raw | ConvertFrom-Json).taille | Should -Be '3.1' }
            if ($Dit) { ($null -eq (Get-ChampPrive $barre 'accordBourse')) | Should -Be ([bool]$Ferme) }
        } finally {
            $a = Get-ChampPrive $barre 'accordBourse'; if ($a) { $a.Close() }
            [Remplacant]::Script = $avant; $band.Dispose()
        }
    }

    It 'la barre lit le graphique et le suivi dans le dossier où bourse.py les écrit' {
        $python = Join-Path $PSScriptRoot '..\..\.tools\freefall-python\cpython-3.12.13-windows-x86_64-none\python.exe'
        $fichier = Join-Path $TestDrive 'dossier.py'; Set-Content $fichier 'import sys; sys.path.insert(0, sys.argv[1]); import bourse; print(bourse.DOSSIER)' -Encoding UTF8
        & $python -B -X utf8 $fichier (Resolve-Path (Join-Path $PSScriptRoot '..\..\legacy')) | Should -Be ([Bourse]::Dossier)
    }

    It 'la bibliothèque du graphique est celle qui a été vérifiée' {
        (Get-FileHash (Join-Path $PSScriptRoot '..\..\legacy\lightweight-charts.js') -Algorithm SHA256).Hash | Should -Be 'C46C8CF0ECE6DBB2C827220AC3C4F530B839766B3F87EC604C6E4A4587F48CBD'
    }

    It "le remplaçant n'accepte jamais une commande de trading" {
        $python = Join-Path $PSScriptRoot '..\..\.tools\freefall-python\cpython-3.12.13-windows-x86_64-none\python.exe'
        $code = 'import sys; sys.path.insert(0, sys.argv[1]); import ordinaires as o
for c in ("python bourse.py placer", "python C:/dev/speakact/legacy/bourse.py placer", "echo x | python legacy/bourse.py placer"):
    try: print(o.ordinaire(c, sys.argv[2], sys.argv[2], False))
    except o.Refus: print(None)'
        $fichier = Join-Path $TestDrive 'essai.py'; Set-Content $fichier $code -Encoding UTF8
        @(& $python -B -X utf8 $fichier (Resolve-Path (Join-Path $PSScriptRoot '..\..\legacy')) (Resolve-Path (Join-Path $PSScriptRoot '..\..'))) | Should -Be @('None', 'None', 'None')
    }
}
