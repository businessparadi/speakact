# F10 : journaux et conversations chiffrés par Windows (DPAPI), gardés 7 jours, secrets masqués, « Tout effacer ».

BeforeAll {
    . (Join-Path $PSScriptRoot '..\legacy-harness.ps1')
    Import-SkyCraft
    $faux = New-FauxMoteur (Join-Path $TestDrive 'moteur')
    function New-Dossier { $d = Join-Path $TestDrive ([guid]::NewGuid()); New-Item -ItemType Directory $d | Out-Null; $d }
    # Tout ce qui est écrit sur le disque, octets lus comme du texte : rien de lisible ne doit y être.
    function Get-Brut($d) {
        (Get-ChildItem $d -Recurse -File | ForEach-Object { [Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes($_.FullName)) }) -join "`n"
    }
    $session = 'freefall 0.3.0 | mode=LIVE | session s1'
    $carte = '4111 1111 1111 1111'           # numéro de test, Luhn valide
}

Describe 'F10 : journaux chiffrés' {
    It 'aucun fichier ne garde la tâche, la sortie ou le journal de Freefall en clair' {
        $d = New-Dossier
        $r = Invoke-TacheLegacy -Dossier $d -Moteur $faux -Tache 'TACHE_SECRETE' -Sortie $session, 'JSONL {"type": "type", "text": "TAPE_SECRET"}', 'result: done after 1 turn(s), 1 command(s): SORTIE_SECRETE'
        $brut = Get-Brut $d
        $brut | Should -Not -Match 'TACHE_SECRETE|TAPE_SECRET|SORTIE_SECRETE'
        Get-ChildItem (Join-Path $d 'runs') -File | ForEach-Object { $_.Name | Should -BeLike '*.dpapi' }
        $r.Journal | Should -Match 'TACHE_SECRETE'
        $r.Journal | Should -Match 'SORTIE_SECRETE'
        $r.Journal | Should -Match 'TAPE_SECRET'
    }

    It 'la conversation est chiffrée sur le disque et se relit' {
        $d = New-Dossier
        [void](Invoke-TacheLegacy -Dossier $d -Moteur $faux -Tache 'ouvre TACHE_A')
        $r = Invoke-TacheLegacy -Dossier $d -Moteur $faux -Tache 'continue'
        $r.Tache | Should -Match 'TACHE_A'
        Get-Brut $d | Should -Not -Match 'TACHE_A'
        [Memoire]::Liste(10).Count | Should -Be 1
    }

    It 'un autre compte Windows ne peut pas lire un journal : DPAPI lié au compte' {
        $f = Join-Path (New-Dossier) 'x.log'
        [Journal]::Ecrire($f, 'bonjour')
        $o = [IO.File]::ReadAllBytes("$f.dpapi")
        { [Security.Cryptography.ProtectedData]::Unprotect($o, $null, 'LocalMachine') } | Should -Throw
        [Journal]::Lire("$f.dpapi") | Should -Be 'bonjour'
    }
}

Describe 'F10 : secrets masqués à l''écriture' {
    It '<Nom> est masqué dans le journal et la conversation' -ForEach @(
        @{ Nom = 'une carte bancaire'; Secret = '4111 1111 1111 1111' }
        @{ Nom = 'une carte collée'; Secret = '5500005555555559' }
        @{ Nom = 'un IBAN'; Secret = 'FR76 3000 6000 0112 3456 7890 189' }
        @{ Nom = 'une clé API'; Secret = 'sk-test-0123456789abcdef0123456789abcdef' }
    ) {
        $d = New-Dossier
        $r = Invoke-TacheLegacy -Dossier $d -Moteur $faux -Tache "paie avec $Secret" -Sortie $session, "say: `"$Secret`"", "JSONL {`"text`": `"$Secret`"}", 'result: ok'
        $r.Journal | Should -Not -BeLike "*$Secret*"
        $r.Journal | Should -Match '\[masqué\]'
        $r.Conversation.Echanges[0].Tache | Should -Not -BeLike "*$Secret*"
    }

    It 'un nombre ordinaire n''est pas masqué' {
        [Journal]::Masquer('commande 1234567890123 et 4111 1111 1111 1112') | Should -Be 'commande 1234567890123 et 4111 1111 1111 1112'
    }
}

Describe 'F10 : 7 jours, anciens fichiers, Tout effacer' {
    BeforeEach {
        $d = New-Dossier
        [Reglages]::Dir = $d
        $runs = New-Item -ItemType Directory (Join-Path $d 'runs')
    }

    It 'les journaux de plus de 7 jours sont supprimés, les récents gardés' {
        foreach ($n in 'vieux.log', 'recent.log') { [Journal]::Ecrire((Join-Path $runs $n), 'x') }
        [IO.File]::WriteAllText((Join-Path $runs 'vieux.jsonl'), 'x')
        foreach ($n in 'vieux.log.dpapi', 'vieux.jsonl') { (Get-Item (Join-Path $runs $n)).LastWriteTime = (Get-Date).AddDays(-8) }
        [Journal]::Nettoyer()
        (Get-ChildItem $runs).Name | Should -Be 'recent.log.dpapi'
    }

    It 'les journaux et conversations en clair des versions d''avant sont chiffrés, et lisibles' {
        [IO.File]::WriteAllText((Join-Path $runs 'barre-1.log'), "tache: ANCIEN_LOG $carte")
        [IO.File]::WriteAllText((Join-Path $runs 's0.jsonl'), '{"text": "ANCIEN_JSONL"}')
        $c = New-Item -ItemType Directory (Join-Path $d 'conversations')
        [IO.File]::WriteAllText((Join-Path $c 'a.json'), '{"Id":"a","Debut":"x","Echanges":[{"Tache":"ANCIENNE_TACHE","Statut":"done","Date":"x"}]}')
        [Journal]::Nettoyer(); [Memoire]::Charger()
        Get-Brut $d | Should -Not -Match 'ANCIEN'
        [Journal]::Lire((Join-Path $runs 'barre-1.log.dpapi')) | Should -Match 'ANCIEN_LOG'
        [Journal]::Lire((Join-Path $runs 'barre-1.log.dpapi')) | Should -Not -Match '4111'
        [Memoire]::Lire('a').Echanges[0].Tache | Should -Be 'ANCIENNE_TACHE'
    }

    It 'Tout effacer vide les journaux et les conversations, puis repart de zéro' {
        [Journal]::Ecrire((Join-Path $runs 'r.log'), 'x')
        [Memoire]::Charger()
        [Memoire]::Ajouter((New-Object Echange -Property @{ Tache = 't'; Date = 'x'; Statut = 'done' }))
        [Journal]::ToutEffacer()
        @(Get-ChildItem $runs).Count | Should -Be 0
        @(Get-ChildItem (Join-Path $d 'conversations')).Count | Should -Be 0
        [Memoire]::Courante.Echanges.Count | Should -Be 0
        [Memoire]::Liste(10).Count | Should -Be 0
    }

    It 'la barre fait le ménage au démarrage et avant chaque tâche' {
        $src = Get-Content (Join-Path $PSScriptRoot '..\..\legacy\skycraft.ps1') -Raw
        ([regex]::Matches($src, 'Journal\.Nettoyer\(\)')).Count | Should -BeGreaterOrEqual 2
    }
}
