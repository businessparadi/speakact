# Le téléphone commande le PC, avec moins de droits que la voix : jamais une action grave, jamais un réglage, seulement après le code.

BeforeDiscovery { $essais = 'il faut le code', 'cinq mauvais codes', 'un autre ne commande pas', 'un vieux message ne part pas', 'se referme seul', 'vocal', 'question de l agent', 'rien de secret ne part', 'code solide' }
BeforeAll {
    . (Join-Path $PSScriptRoot '..\legacy-harness.ps1')
    Import-SkyCraft
    $python = & (Join-Path $PSScriptRoot '..\get-freefall-python.ps1')
    $avant = [Console]::OutputEncoding; [Console]::OutputEncoding = [Text.Encoding]::UTF8
    $resultats = @{}; & $python -I -B -X utf8 (Join-Path $PSScriptRoot '..\telephone.py') | ForEach-Object { $r = $_ | ConvertFrom-Json; $resultats[$r.nom] = $r.erreur }
    [Console]::OutputEncoding = $avant
    # Une barre dont on note ce qu'elle dit au téléphone, sans rien envoyer.
    function Barre {
        $b = New-Object SkyCraftBarre; $script:band = New-Object Bandeau; $null = $band.Handle; $t = New-Object Telephone $band
        Set-ChampPrive $t 'p' (New-Object Diagnostics.Process); Set-ChampPrive $b 'tel' $t; Set-ChampPrive $b 'band' $band; Set-ChampPrive $b 'saisie' (New-Object FenetreRonde); Set-ChampPrive $b 'box' (New-Object SaisieVerre)
        foreach ($m in 'cacheTimer', 'phraseTimer', 'reponseTimer') { Set-ChampPrive $b $m (New-Object Windows.Forms.Timer) }; $b
    }
    function Dit($b) { Get-ChampPrive $b 'dernierLoin' }
}

Describe 'Qui commande' {
    It '<_>' -ForEach $essais { $resultats.ContainsKey($_) | Should -BeTrue; $resultats[$_] | Should -BeNullOrEmpty }
}

Describe 'Ordres du téléphone' {
    BeforeEach { $garde = [Reglages]::Dir; [Reglages]::Dir = Join-Path $TestDrive ([guid]::NewGuid()); New-Item -ItemType Directory ([Reglages]::Dir) | Out-Null }
    AfterEach { $band.Dispose(); [Reglages]::Dir = $garde }
    It '« <T> » -> <R>' -ForEach @(@{ T = 'Stop'; R = 'Rien n''est en cours' }, @{ T = 'C''est bon'; R = 'Je reste là' }, @{ T = 'Raccourcis'; R = 'seulement sur ton PC' }, @{ T = 'Robot'; R = 'seulement sur ton PC' }, @{ T = 'Trading'; R = 'seulement sur ton PC' }, @{ T = 'Mode montage'; R = 'Quel dossier' }, @{ T = 'Ouvre la calculatrice'; R = 'ton accord' }) {
        $b = Barre; Invoke-MethodePrivee $b 'OrdreDeLoin' @($T) | Out-Null; Dit $b | Should -Match $R; Get-ChampPrive $b 'eteint' | Should -BeFalse
    }
    It 'PC verrouillé : il le dit, et n''essaie rien' { $b = Barre; Set-ChampPrive $b 'verrouille' $true; Invoke-MethodePrivee $b 'OrdreDeLoin' @('Ouvre la calculatrice') | Out-Null; Dit $b | Should -Match 'verrouillé' }
    It 'une action grave n''est pas acceptée depuis le téléphone, une ordinaire oui, et « non » refuse les deux' {
        foreach ($cas in @(@{ Ordinaire = $false; T = 'Oui, vas-y'; Ouverte = $true }, @{ Ordinaire = $false; T = 'Non'; Ouverte = $false }, @{ Ordinaire = $true; T = 'Oui'; Ouverte = $false })) {
            $b = Barre; $p = New-Object Diagnostics.Process; Set-ChampPrive $b 'proc' $p; Set-ChampPrive $b 'enQuestion' $true; Set-ChampPrive $b 'ordinaire' $cas.Ordinaire
            Invoke-MethodePrivee $b 'OrdreDeLoin' @($cas.T) | Out-Null; Get-ChampPrive $b 'enQuestion' | Should -Be $cas.Ouverte -Because "$($cas.T), ordinaire $($cas.Ordinaire)"; $band.Dispose()
        }
        $band = New-Object Bandeau
    }
    It 'un ordre de trading reste à la touche Entrée' {
        $b = Barre; $a = New-Object FenetreAccord 'Acheter', 'x'; $script:choix = $null; $a.add_Choisi({ param($o) $script:choix = $o }); Set-ChampPrive $b 'accordBourse' $a
        try { Invoke-MethodePrivee $b 'OrdreDeLoin' @('Oui, achète') | Out-Null; $script:choix | Should -BeNullOrEmpty; Dit $b | Should -Match 'Entrée' } finally { $a.Dispose() }
    }
}

Describe 'Messages vocaux' {
    It 'lit un message Ogg/Opus avec Windows, en mémoire' {
        $son = [Vocal]::Lire([IO.File]::ReadAllBytes((Join-Path $PSScriptRoot '..\donnees\note-la.oga')), 60)
        $son.Length | Should -BeGreaterThan 30000; $son.Length | Should -BeLessThan 36000
        $passages = 0; $avant = 0; for ($i = 8000; $i -lt 24000; $i += 2) { $v = [BitConverter]::ToInt16($son, $i); if (($v -ge 0) -ne ($avant -ge 0)) { $passages++ }; $avant = $v }
        $passages | Should -BeGreaterThan 430; $passages | Should -BeLessThan 450   # un la de 440 Hz passe 440 fois par zéro en une demi-seconde
    }
    It 'refuse un fichier abîmé sans tomber' { foreach ($x in @(1..40), @(0), [Text.Encoding]::ASCII.GetBytes('OggS' + 'x' * 60)) { { [Vocal]::Lire([byte[]]$x, 60) } | Should -Throw } }
    It 'le son n''est écrit nulle part' {
        $source = [IO.File]::ReadAllText((Join-Path $dossierLegacy 'skycraft.ps1')); [regex]::Match($source, 'public static class Vocal [\s\S]+?\n\}').Value | Should -Not -Match 'File\.|FileStream|Temp'
        [IO.File]::ReadAllText((Join-Path $dossierLegacy 'messages.py')) | Should -Not -Match 'write_bytes\(son|open\([^)]*wb'
    }
}
