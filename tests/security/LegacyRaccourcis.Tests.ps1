# Les raccourcis : chacun se change, aucun ne vole une touche utile, et la voix de fond ne prend pas la main.

BeforeAll {
    . (Join-Path $PSScriptRoot '..\legacy-harness.ps1')
    Import-SkyCraft
    $source = [IO.File]::ReadAllText((Join-Path $dossierLegacy 'skycraft.ps1'))
    $garde = [Reglages]::Dir; [Reglages]::Dir = Join-Path $TestDrive 'touches'
    # Joue une suite comme « +C +A -A » : Ctrl, Alt, Alt Gr (G), Maj, ou une lettre. Rend le nombre de fois ou l'action part.
    function Jouer([uint32]$Voulu, [string]$Suite, [int]$Ms = 60) {
        $d = New-Object DeuxTouches $Voulu; $t = [DateTime]::UtcNow; $n = 0; $vk = @{ C = 0xA2; A = 0xA4; G = 0xA5; M = 0xA0; T = 0x54 }
        foreach ($x in $Suite.Split(' ')) { $t = $t.AddMilliseconds($Ms); if ($d.Voir($vk[$x.Substring(1)], $x[0] -eq '+', $t)) { $n++ } }; $n
    }
    function Barre {
        $b = New-Object SkyCraftBarre; $script:band = New-Object Bandeau; $null = $band.Handle; $script:v = New-Object Voix $band; $v.Active = $true
        Set-ChampPrive $b 'band' $band; Set-ChampPrive $b 'voix' $v; Set-ChampPrive $b 'saisie' (New-Object FenetreRonde); Set-ChampPrive $b 'box' (New-Object SaisieVerre); Set-ChampPrive $b 'lblConv' (New-Object Windows.Forms.Label)
        foreach ($m in 'cacheTimer', 'phraseTimer', 'reponseTimer') { Set-ChampPrive $b $m (New-Object Windows.Forms.Timer) }; $b
    }
}
AfterAll { [Reglages]::Dir = $garde }

Describe 'Raccourcis de départ' {
    It '<Id> : <Nom>' -ForEach @(@{ Id = 'voix'; Nom = 'Ctrl + Alt' }, @{ Id = 'barre'; Nom = 'Ctrl + Espace' }, @{ Id = 'montage'; Nom = 'Ctrl + 1' }, @{ Id = 'bourse'; Nom = 'Ctrl + 2' }, @{ Id = 'remplacant'; Nom = 'Ctrl + 3' }, @{ Id = 'expliquer'; Nom = 'Ctrl + 4' }) {
        [Raccourcis]::Nom([Raccourcis]::Lire()[$Id]) | Should -BeExactly $Nom
        [Raccourcis]::Probleme([Raccourcis]::Defaut($Id)) | Should -BeNullOrEmpty
    }
    It 'un choix se garde, une ligne abîmée revient à la touche de départ, une touche retirée le reste' {
        $d = [Raccourcis]::Lire(); $d['montage'] = 'ctrl+maj+M'; $d['bourse'] = ''; [Raccourcis]::Ecrire($d)
        [Raccourcis]::Lire()['montage'] | Should -BeExactly 'ctrl+maj+M'; [Raccourcis]::Nom([Raccourcis]::Lire()['bourse']) | Should -BeExactly 'Aucune'
        Set-Content (Join-Path ([Reglages]::Dir) 'raccourcis.txt') 'montage=n''importe quoi', 'voix=ctrl+C', 'inconnu=ctrl+D9'
        [Raccourcis]::Lire()['montage'] | Should -BeExactly 'ctrl+D1'; [Raccourcis]::Lire()['voix'] | Should -BeExactly 'ctrl+alt'
        Remove-Item (Join-Path ([Reglages]::Dir) 'raccourcis.txt')
    }
    It 'refuse <_> : cette touche sert déjà, ou empêcherait d''écrire' -ForEach 'ctrl+C', 'ctrl+V', 'ctrl+S', 'alt+F4', 'win+L', 'A', 'maj+A', 'Space', 'ctrl', 'win+alt', 'ctrl+alt+Delete' { [Raccourcis]::Probleme($_) | Should -Not -BeNullOrEmpty }
    It 'accepte <_>' -ForEach 'F8', 'ctrl+M', 'ctrl+maj', 'alt+D1', 'win+J' { [Raccourcis]::Probleme($_) | Should -BeNullOrEmpty }
}

Describe 'Ctrl+Alt seul' {
    It '<Suite> : <N> fois' -ForEach @(
        @{ Suite = '+C +A -A -C'; N = 1 }, @{ Suite = '+A +C -C -A'; N = 1 }, @{ Suite = '+C +A +A +A -C -A'; N = 1 }
        @{ Suite = '+C +A +T -T -A -C'; N = 0 }, @{ Suite = '+C +G -G -C'; N = 0 }, @{ Suite = '+C +M +A -A -M -C'; N = 0 }, @{ Suite = '+C -C +A -A'; N = 0 }, @{ Suite = '+T +C +A -T -A -C'; N = 1 }
    ) { Jouer 3 $Suite | Should -Be $N }
    It 'tenu longtemps, ce n''est pas un appui ; et un relâchement perdu ne bloque pas la suite' {
        Jouer 3 '+C +A -A -C' 900 | Should -Be 0
        $d = New-Object DeuxTouches 3; $t = [DateTime]::UtcNow; $d.Voir(0xA2, $true, $t) | Out-Null; $d.Voir(0xA4, $true, $t) | Out-Null; $t = $t.AddSeconds(30)
        $d.Voir(0xA2, $true, $t) | Out-Null; $d.Voir(0xA4, $true, $t) | Out-Null; $d.Voir(0xA4, $false, $t.AddMilliseconds(80)) | Should -BeTrue
    }
    It 'les touches envoyées par un programme ne comptent pas, et rien n''est noté' {
        $classe = [regex]::Match($source, 'public class Touches [\s\S]+?\n\}').Value
        $classe | Should -Match '& 0x10\) == 0'; $classe | Should -Not -Match 'File\.|Noter|Write'
    }
}

Describe 'Veilleur' {
    It 'n''ouvre ni micro, ni écran, ni réseau' {
        $classe = [regex]::Match($source, 'public static class Veilleur [\s\S]+?\n\}').Value
        $classe | Should -Not -BeNullOrEmpty; $classe | Should -Not -Match 'Voix|CopyFromScreen|WebRequest|WebClient|Socket|Bouche'
    }
    It 'se coupe dans les réglages, et ne revient pas tout seul' {
        New-Item -ItemType Directory -Force ([Reglages]::Dir) | Out-Null
        [Veilleur]::Voulu | Should -BeTrue; [Veilleur]::Voulu = $false; [Veilleur]::Voulu | Should -BeFalse; [Veilleur]::Voulu = $true
        $source | Should -Match 'if \(!Voulu \|\|'
    }
}

Describe 'Écran des raccourcis' {
    It 'change une touche, et refuse celle d''une autre fonction' {
        $f = New-Object FenetreRaccourcis (New-Object Windows.Forms.Form), $null, 'x', 'x'
        try {
            $f.Choisir('ctrl+maj+F9') | Should -BeFalse
            Invoke-MethodePrivee $f 'Attendre' @('montage') | Out-Null; $f.Choisir('ctrl+D2') | Should -BeFalse; (Get-ChampPrive $f 'etat').Text | Should -Match 'Trading'
            $f.Choisir('ctrl+maj+F9') | Should -BeTrue; [Raccourcis]::Lire()['montage'] | Should -BeExactly 'ctrl+maj+F9'
        } finally { $f.Dispose(); Remove-Item (Join-Path ([Reglages]::Dir) 'raccourcis.txt') -ErrorAction SilentlyContinue }
    }
}

Describe 'Modes' {
    It '« <P> » -> <M>' -ForEach @(@{ P = 'Montage.'; M = 'montage' }, @{ P = 'Mode trading'; M = 'bourse' }, @{ P = 'Mode normal.'; M = '' }, @{ P = 'Trading.'; M = $null }, @{ P = 'Monte le son'; M = $null }, @{ P = 'Normal.'; M = $null }) { [Modes]::Demande($P) | Should -Be $M }
    It 'montage : « <P> » -> <T>' -ForEach @(
        @{ P = 'Vacances.'; T = 'Monte les vidéos du dossier Vacances' }, @{ P = 'le dossier Vacances en vertical'; T = 'Monte les vidéos : le dossier Vacances en vertical' }
        @{ P = 'Monte les vidéos du dossier Vacances'; T = 'Monte les vidéos du dossier Vacances' }, @{ P = 'Ouvre YouTube'; T = 'Ouvre YouTube' }
    ) { [Modes]::Montage($P) | Should -BeExactly $T }
    It 'trading : « <P> » -> <B>' -ForEach @(@{ P = 'le Bitcoin'; B = $true }, @{ P = 'Achète'; B = $true }, @{ P = 'Ouvre le bloc-notes'; B = $false }) { [Modes]::PourLaBourse($P) | Should -Be $B }
    It 'la touche d''un mode l''ouvre, la même le referme, et la fin de la session aussi' {
        $b = Barre
        try {
            Invoke-MethodePrivee $b 'Mode' @('bourse') | Out-Null; Get-ChampPrive $b 'mode' | Should -Be 'bourse'; (Invoke-MethodePrivee $b 'Pret' @()) | Should -Match 'Trading'
            Invoke-MethodePrivee $b 'Mode' @('bourse') | Out-Null; Get-ChampPrive $b 'mode' | Should -BeNullOrEmpty
            Invoke-MethodePrivee $b 'Mode' @('montage') | Out-Null; Invoke-MethodePrivee $b 'FinSession' @() | Out-Null; Get-ChampPrive $b 'mode' | Should -BeNullOrEmpty
        } finally { $band.Dispose() }
    }
}

Describe 'Voix de fond' {
    It 'une personne qui parle à côté ne lance rien, même longtemps' {
        $b = Barre
        try {
            Invoke-MethodePrivee $b 'Converser' @($true) | Out-Null; $n = 0
            foreach ($p in 'And the Lord said unto Moses that the people of Israel shall walk in the desert for many years', 'We are gathered here today because of what happened in that city so long ago', 'The people were tired and they had no water', 'And they cried out in the night') { if (Invoke-MethodePrivee $b 'Acceptee' @($p)) { $n++; Set-ChampPrive $b 'parLibre' $true; Invoke-MethodePrivee $b 'Converser' @($false) | Out-Null } }
            $n | Should -Be 0
        } finally { $band.Dispose() }
    }
    It 'une phrase courte sans verbe est prise une fois, juste après ; un ordre clair, toujours' {
        $b = Barre
        try {
            Invoke-MethodePrivee $b 'Converser' @($true) | Out-Null
            Invoke-MethodePrivee $b 'Acceptee' @('le site de la banque') | Should -BeTrue; Invoke-MethodePrivee $b 'Acceptee' @('le deuxième en bleu') | Should -BeFalse
            foreach ($p in 'Ouvre le bloc-notes', 'SpeakAct, le deuxième', 'Quelle heure est-il ?', 'Bitcoin', 'Montage') { Invoke-MethodePrivee $b 'Acceptee' @($p) | Should -BeTrue -Because $p }
        } finally { $band.Dispose() }
    }
}
