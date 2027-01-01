# La voix peut demander, arrêter, refuser, et accepter une action ordinaire. Jamais une action grave. Les dessins ne gênent ni les clics ni les captures.

BeforeAll {
    . (Join-Path $PSScriptRoot '..\legacy-harness.ps1')
    Import-SkyCraft
    $source = [IO.File]::ReadAllText((Join-Path $dossierLegacy 'skycraft.ps1'))
    function Sens([string]$Texte, [switch]$Adresse, [switch]$Son) {
        $c = ''; $s = [Paroles]::Lire($Texte, $Adresse, $Son, [ref]$c)
        "$s|$c"
    }
}

Describe 'Phrases entendues' {
    It '<Texte> -> <Attendu>' -ForEach @(
        @{ Texte = 'Ouvre le bloc-notes et écris bonjour.'; Attendu = 'Consigne|Ouvre le bloc-notes et écris bonjour.' }
        @{ Texte = 'Open the notepad and write hello.'; Attendu = 'Consigne|Open the notepad and write hello.' }
        @{ Texte = 'Non, plutôt ouvre Firefox.'; Attendu = 'Consigne|Non, plutôt ouvre Firefox.' }
        @{ Texte = 'Est-ce que tu peux chercher un hôtel à Douala ?'; Attendu = 'Consigne|Est-ce que tu peux chercher un hôtel à Douala ?' }
        @{ Texte = 'SpeakAct, le plus petit des deux.'; Attendu = 'Consigne|le plus petit des deux.' }
        @{ Texte = 'Hey Speak Act, the second one.'; Attendu = 'Consigne|the second one.' }
        @{ Texte = 'et écrit bonjour'; Attendu = 'Consigne|et écrit bonjour' }
        @{ Texte = 'Speak act. Ouvre le bloc-notes.'; Attendu = 'Consigne|Ouvre le bloc-notes.' }
        @{ Texte = 'Stop.'; Attendu = 'Arreter|' }
        @{ Texte = 'Arrête tout s''il te plaît !'; Attendu = 'Arreter|' }
        @{ Texte = 'Non, arrête !'; Attendu = 'Arreter|' }
        @{ Texte = 'Raccroche.'; Attendu = 'Raccrocher|' }
        @{ Texte = 'Arrête de m''écouter.'; Attendu = 'Raccrocher|' }
        @{ Texte = 'Stop listening.'; Attendu = 'Raccrocher|' }
        @{ Texte = 'Je crois qu''on mange à huit heures ce soir.'; Attendu = 'PasPourMoi|' }
        @{ Texte = 'I told her we would be late.'; Attendu = 'PasPourMoi|' }
        @{ Texte = '...'; Attendu = 'PasPourMoi|' }
        @{ Texte = ''; Attendu = 'Rien|' }
    ) { Sens $Texte | Should -BeExactly $Attendu }

    It 'un bout de phrase n''est pas un ordre, même juste après l''ouverture : <_>' -ForEach 'Sure.', 'Speaker.', 'Okay, d''accord.', 'Donc c''est' { Sens $_ -Adresse | Should -BeExactly 'PasPourMoi|' }
    It 'une phrase coupée au milieu attend la suite' {
        foreach ($x in 'Ouvre le', 'Écris bonjour à', 'Cherche un hôtel et…') { [Paroles]::EstCoupee($x) | Should -BeTrue }
        foreach ($x in 'Ouvre le bloc-notes.', 'Continue le projet azuroute') { [Paroles]::EstCoupee($x) | Should -BeFalse }
    }
    It 'juste après l''ouverture, toute phrase est pour lui' { Sens 'Le site de la banque.' -Adresse | Should -BeExactly 'Consigne|Le site de la banque.' }

    It 'une vidéo qui joue sur le PC ne donne pas d''ordre, sauf si on l''appelle par son nom' {
        Sens 'Ouvre le lien dans la description.' -Son | Should -BeExactly 'PasPourMoi|'
        Sens 'Ouvre le lien dans la description.' -Son -Adresse | Should -BeExactly 'PasPourMoi|'
        Sens 'SpeakAct, ouvre le lien.' -Son | Should -BeExactly 'Consigne|ouvre le lien.'
        Sens 'Stop.' -Son | Should -BeExactly 'Arreter|'
    }
}

Describe 'Comprendre une réponse et ce qui la suit' {
    It '« <Texte> » -> <Attendu>' -ForEach @(
        @{ Texte = 'Oui.'; Attendu = 'Oui|' }, @{ Texte = 'Bien sûr, merci.'; Attendu = 'Oui|' }, @{ Texte = 'Yes, go ahead.'; Attendu = 'Oui|' }
        @{ Texte = 'Oui vas-y, et ferme la fenêtre après.'; Attendu = 'Oui|et ferme la fenêtre après.' }
        @{ Texte = 'D''accord et ensuite tu m''expliques ce que tu as fait.'; Attendu = 'Oui|et ensuite tu m''expliques ce que tu as fait.' }
        @{ Texte = 'Oui, mais écris plutôt à Paul.'; Attendu = 'Non|mais écris plutôt à Paul.' }
        @{ Texte = 'Oui... non.'; Attendu = 'Non|' }
        @{ Texte = 'Non.'; Attendu = 'Non|' }, @{ Texte = 'Non merci.'; Attendu = 'Non|' }, @{ Texte = 'Je ne suis pas d''accord.'; Attendu = 'Non|' }
        @{ Texte = 'Non, ouvre plutôt Firefox.'; Attendu = 'Non|ouvre plutôt Firefox.' }
        @{ Texte = 'Écris bonjour à la place.'; Attendu = 'Non|Écris bonjour à la place.' }
        @{ Texte = 'Non non vas-y.'; Attendu = 'Flou|' }, @{ Texte = 'Euh je sais pas trop.'; Attendu = 'Flou|' }, @{ Texte = 'Merci.'; Attendu = 'Flou|' }, @{ Texte = ''; Attendu = 'Flou|' }
    ) { $s = ''; $a = [Paroles]::Comprendre($Texte, [ref]$s); "$a|$s" | Should -BeExactly $Attendu }
}

Describe 'La voix dans la barre, moteur en marche' {
    BeforeAll {
        $faux = New-FauxMoteur (Join-Path $TestDrive 'moteur'); $q = '[confirm] click "Envoyer"  (send). Run it? [y/N] '; $ordinaire = 'question ordinaire: Je clique ici dans Chrome ?'
        # Dit chaque phrase à la barre, une seule fois, pendant que la question est ouverte.
        function Dire([string[]]$Phrases, [string[]]$Avant = 'question grave: Je clique sur « Envoyer » ?', [switch]$Son) {
            $etat = @{ N = 0; Ouverte = @() }
            $dire = {
                param($barre)
                if ($null -eq (Get-ChampPrive $barre 'voix')) {
                    $v = New-Object Voix (Get-ChampPrive $barre 'band'); $v.Active = $true
                    Set-ChampPrive $barre 'voix' $v; Set-ChampPrive $barre 'saisie' (New-Object FenetreRonde); Set-ChampPrive $barre 'box' (New-Object SaisieVerre)
                }
                if (-not $etat.Vue) { $etat.Vue = $true; return }
                if ($etat.N -lt $Phrases.Count -and $etat.N -le $etat.Ouverte.Count -and -not (Get-ChampPrive $barre 'reponse')) {
                    if ($Son) { Set-ChampPrive $barre 'mesures' 4; Set-ChampPrive $barre 'mesuresSon' 4 }
                    Invoke-MethodePrivee $barre 'OnPhrase' @($Phrases[$etat.N]); $etat.N++
                    $m = [Diagnostics.Stopwatch]::StartNew(); while ((Get-ChampPrive $barre 'reponse') -and $m.Elapsed.TotalSeconds -lt 5) { [Windows.Forms.Application]::DoEvents(); Start-Sleep -Milliseconds 15 }
                    $etat.Ouverte += (Get-ChampPrive $barre 'enQuestion') }
            }
            $r = Invoke-TacheLegacy -Dossier (Join-Path $TestDrive ([guid]::NewGuid())) -Moteur $faux -Tache 'x' -Sortie (@('task: x') + $Avant + $q + 'result: done after 1 turn(s), 1 command(s): ok') -SurQuestion $dire
            [pscustomobject]@{ Entree = $r.Entree; Ouverte = $etat.Ouverte; Affiche = $r.Affiche }
        }
    }
    It 'action grave : « oui » laisse la question ouverte, « non » la refuse' {
        $r = Dire 'Oui, vas-y, envoie.', 'Non.'
        $r.Ouverte | Should -Be @($true, $false)
        $r.Entree | Should -Be @('n')
    }
    It 'sans la ligne du lanceur, l''action est grave' {
        $r = Dire 'Oui.', 'Non.' -Avant @()
        $r.Ouverte | Should -Be @($true, $false); $r.Entree | Should -Be @('n')
    }
    It 'action ordinaire : « oui » suffit' {
        $r = Dire 'Oui, vas-y.' -Avant $ordinaire
        $r.Ouverte | Should -Be @($false); $r.Entree | Should -Be @('y')
    }
    It 'une seule question profite du mot « ordinaire »' {
        $r = Dire 'Oui.', 'Oui.', 'Non.' -Avant $ordinaire, $q
        $r.Entree | Should -Be @('y', 'n')
    }
    It '« oui, mais… » n''accepte pas, et une réponse floue laisse la question ouverte' {
        (Dire 'Oui, mais attends un peu.' -Avant $ordinaire).Entree | Should -Be @('n')
        $r = Dire 'Je sais pas trop.', 'Oui.' -Avant $ordinaire
        $r.Ouverte | Should -Be @($true, $false); $r.Entree | Should -Be @('y')
    }
    It 'une vidéo qui dit « oui » n''accepte rien, sauf si on appelle SpeakAct' {
        $r = Dire 'Oui.', 'SpeakAct, oui.' -Avant $ordinaire -Son
        $r.Ouverte | Should -Be @($true, $false); $r.Entree | Should -Be @('y')
    }
    It 'pendant qu''il parle, rien n''est entendu : sa propre voix ne dit jamais oui' {
        $v = New-Object Voix (New-Object Windows.Forms.Control); $script:entendu = @(); $v.add_Phrase({ param($t) $script:entendu += $t })
        $v.Active = $true; $v.Sourde = $true; $v.Recevoir('{"e":"phrase","texte":"oui"}'); $v.Sourde = $false; $v.Recevoir('{"e":"phrase","texte":"non"}')
        $entendu | Should -Be @('non')
        $source | Should -Match 'bouche\.Dire\(dite, \(\) => Sourd\(true\)'
        $source | Should -Match 'bouche\.Dire\(t, \(\) => Sourd\(true\)'
    }
    It 'la touche Entrée reste la seule réponse aux actions graves' {
        ([regex]::Matches($source, 'Repondre\(true\)')).Count | Should -Be 2
        $source | Should -Match 'accord\.Choisi \+= oui => \{ if \(oui\) \{ Repondre\(true\)'
        $source | Should -Match 'Accord\.Oui && ordinaire\) \{ Repondre\(true\)'
        $source | Should -Match ' ordinaire = questionOrdinaire && questionDite != null;'
        $source | Should -Not -Match 'HK_OUI|0x0D\)'   # pas de raccourci global : un Entrée tapé ailleurs ne dit rien
    }
    It '« stop » arrête la tâche, sans rien accepter' {
        $r = Dire 'Stop.'
        $r.Affiche | Should -Match 'Arrêté'
        $r.Entree | Should -Not -Contain 'y'
    }
}

Describe 'Il parle' {
    BeforeAll {
        $c = New-Object Windows.Forms.Control; [void]$c.Handle
        $silence = { $b = [Sons]::Wav([double[]](, 0)); , $b }
        function Attendre([scriptblock]$Vrai) { $m = [Diagnostics.Stopwatch]::StartNew(); while (-not (& $Vrai) -and $m.Elapsed.TotalSeconds -lt 8) { [Windows.Forms.Application]::DoEvents(); Start-Sleep -Milliseconds 10 } }
    }
    It 'nettoie la phrase : une ligne, sans guillemet ni adresse, coupée proprement' {
        [Bouche]::Propre("--Voilà `"x`" \ `n https://a.b/c") | Should -BeExactly 'Voilà x un lien'
        [Bouche]::Propre(('Une phrase entière. ' * 30)).Length | Should -BeLessThan 241
    }
    It 'sans voix installée, il le dit, et la question s''écrit' {
        $b = New-Object Bouche $c, 'x'; $b.Fabriquer = [Func[string, byte[]]] { param($t) $null }; $script:r = $null
        $b.Dire('Bonjour', [Action] {}, [Action[bool]] { param($d) $script:r = $d }); Attendre { $null -ne $script:r }; $script:r | Should -BeFalse
    }
}

Describe 'Continuer un projet à la voix' {
    It '« <Phrase> » -> <Projet>' -ForEach @(
        @{ Phrase = 'Continue le projet AZU route.'; Projet = 'C:\a\azuroute-ai' }, @{ Phrase = 'Continue le projet de azuroute et corrige la page d''accueil.'; Projet = 'C:\a\azuroute-ai' }
        @{ Phrase = 'Reprends Lumiera Défense.'; Projet = 'C:\a\lumiera-defence' }, @{ Phrase = 'SpeakAct, continue le projet hazuroute'; Projet = 'C:\a\azuroute-ai' }
        @{ Phrase = 'Continue la vidéo.'; Projet = $null }, @{ Phrase = 'Continue.'; Projet = $null }, @{ Phrase = 'Avance le curseur'; Projet = $null }, @{ Phrase = 'Continue le projet mystère'; Projet = $null }
        @{ Phrase = 'Supprime le projet azuroute'; Projet = $null }
    ) { [Remplacant]::ProjetNomme($Phrase, [Collections.Generic.List[string]]@('C:\a\azuroute-ai', 'C:\a\lumiera-defence')) | Should -Be $Projet }
}

Describe 'Allumer et éteindre' {
    It 'un second lancement donne le signe à la barre ouverte, qui s''arrête' {
        [SkyCraftBarre]::Bascule | Should -BeExactly 'Local\SpeakActBascule'
        $source | Should -Match 'Signaler\(SkyCraftBarre\.Bascule'
        $source | Should -Match 'void Eteindre\(\) \{[^}]*Arreter\(\); FinSession\(\);[^}]*Application\.Exit\(\)'
    }
    It '« <P> » : <Libre>, et <Son> si une vidéo joue' -ForEach @(
        @{ P = "C'est bon."; Libre = 'Eteindre'; Son = 'PasPourMoi' }, @{ P = "OK merci, c'est bon."; Libre = 'Eteindre'; Son = 'PasPourMoi' }, @{ P = 'Ferme.'; Libre = 'Eteindre'; Son = 'PasPourMoi' }
        @{ P = "SpeakAct, c'est bon."; Libre = 'Eteindre'; Son = 'Eteindre' }, @{ P = 'Ferme la fenêtre'; Libre = 'Consigne'; Son = 'PasPourMoi' }, @{ P = 'Analyse ce tableau'; Libre = 'Consigne'; Son = 'PasPourMoi' }
        @{ P = "Il fait froid aujourd'hui."; Libre = 'PasPourMoi'; Son = 'PasPourMoi' }
    ) { $c = ''; [Paroles]::Lire($P, $false, $false, [ref]$c) | Should -Be $Libre; [Paroles]::Lire($P, $true, $true, [ref]$c) | Should -Be $Son }
    It 'un seul mot suffit pendant la conversation : <_>' -ForEach 'Bitcoin.', 'Trade', 'Robot', 'Bilan', 'Aide' { $c = ''; [Paroles]::Lire($_, $true, $false, [ref]$c) | Should -Be 'Consigne' }
    It 'après <M> minutes sans demande, tâche en cours <Tache>, suivi d''un trade <Suivi> : <Fin>' -ForEach @(
        @{ M = 10; Tache = $false; Suivi = $false; Fin = 'rien' }, @{ M = 14.7; Tache = $false; Suivi = $false; Fin = 'prévient' }, @{ M = 16; Tache = $false; Suivi = $false; Fin = 'éteint' }
        @{ M = 16; Tache = $true; Suivi = $false; Fin = 'rien' }, @{ M = 16; Tache = $false; Suivi = $true; Fin = 'coupe le micro' }
    ) {
        $b = New-Object SkyCraftBarre; $band = New-Object Bandeau; $null = $band.Handle; $v = New-Object Voix $band; $v.Active = $true; $garde = [Reglages]::Dir; [Reglages]::Dir = Join-Path $TestDrive 'silence'
        try {
            Set-ChampPrive $b 'band' $band; Set-ChampPrive $b 'voix' $v; Set-ChampPrive $b 'saisie' (New-Object FenetreRonde); Set-ChampPrive $b 'box' (New-Object SaisieVerre); Set-ChampPrive $b 'cacheTimer' (New-Object Windows.Forms.Timer); Set-ChampPrive $b 'lblConv' (New-Object Windows.Forms.Label)
            if ($Tache) { Set-ChampPrive $b 'proc' (New-Object Diagnostics.Process) }; Set-ChampPrive $b 'bourseSuivie' $Suivi
            $t = [DateTime]::UtcNow; Set-ChampPrive $b 'derniereActivite' $t.AddMinutes(-$M)
            Invoke-MethodePrivee $b 'VoirSilence' @($t) | Out-Null; if ($M -gt 15) { Invoke-MethodePrivee $b 'VoirSilence' @($t) | Out-Null }
            $vu = if (Get-ChampPrive $b 'eteint') { 'éteint' } elseif (-not $v.Active) { 'coupe le micro' } elseif (Get-ChampPrive $b 'prevenu') { 'prévient' } else { 'rien' }
            $vu | Should -Be $Fin
        } finally { $band.Dispose(); [Reglages]::Dir = $garde }
    }
    It '« c''est bon » éteint ; pendant une question il veut dire oui ; pendant une tâche il attend la fin' {
        foreach ($cas in @(@{ Tache = $false; Question = $false; Eteint = $true; Apres = $false }, @{ Tache = $true; Question = $true; Eteint = $false; Apres = $false }, @{ Tache = $true; Question = $false; Eteint = $false; Apres = $true })) {
            $b = New-Object SkyCraftBarre; $band = New-Object Bandeau; $null = $band.Handle; $v = New-Object Voix $band; $v.Active = $true; $garde = [Reglages]::Dir; [Reglages]::Dir = Join-Path $TestDrive 'cestbon'
            try {
                Set-ChampPrive $b 'band' $band; Set-ChampPrive $b 'voix' $v; Set-ChampPrive $b 'saisie' (New-Object FenetreRonde); Set-ChampPrive $b 'box' (New-Object SaisieVerre); Set-ChampPrive $b 'lblConv' (New-Object Windows.Forms.Label)
                foreach ($m in 'cacheTimer', 'phraseTimer', 'reponseTimer') { Set-ChampPrive $b $m (New-Object Windows.Forms.Timer) }
                if ($cas.Tache) { Set-ChampPrive $b 'proc' (New-Object Diagnostics.Process) }; Set-ChampPrive $b 'enQuestion' $cas.Question
                Invoke-MethodePrivee $b 'OnPhrase' @("C'est bon.") | Out-Null
                Get-ChampPrive $b 'eteint' | Should -Be $cas.Eteint; Get-ChampPrive $b 'fermerApres' | Should -Be $cas.Apres
            } finally { $band.Dispose(); [Reglages]::Dir = $garde }
        }
    }
    It 'allumé à la voix sans avoir jamais ouvert la barre : la voix ne touche pas à son verre, qui n''existe pas encore' { $source | Should -Match 'band\.Micro = true; MajConv\(\); if \(saisie\.Verre\.Image != null\) Encrer\(\);' }
    It 'l''animation : la bulle grandit, attend, puis descend ; à l''arrêt elle disparaît' {
        $debut = [Eclat]::Image($true, 0, -1); $pose = [Eclat]::Image($true, 1.5, -1); $fin = [Eclat]::Image($true, 2, 0.38)
        $debut[0] | Should -BeLessThan 0.2; $pose[0] | Should -Be 1; $pose[1] | Should -Be 0; $fin[1] | Should -Be 1; $fin[0] | Should -BeLessThan 0.3
        $arret = [Eclat]::Image($false, 0.62, -1); $arret[0] | Should -Be 0; $arret[3] | Should -Be 0
    }
}

Describe 'Ouvrir la voix d''un seul geste' {
    It 'Ctrl+Espace écoute par défaut, et retient un micro éteint' {
        [Reglages]::Dir = Join-Path $TestDrive 'pref'; New-Item -ItemType Directory -Force ([Reglages]::Dir) | Out-Null
        [Voix]::Preferee() | Should -BeTrue
        [Voix]::Preferer($false); [Voix]::Preferee() | Should -BeFalse
        [Voix]::Preferer($true); [Voix]::Preferee() | Should -BeTrue
    }
    It 'Windows+H n''est repris que sur le bureau ou la barre ouverte' {
        [ToucheWinH]::EstBureau('Progman') | Should -BeTrue
        foreach ($c in 'Notepad', 'Chrome_WidgetWin_1', 'OpusApp', '') { [ToucheWinH]::EstBureau($c) | Should -BeFalse }
        $source | Should -Match 'BarreOuverte \|\| SurLeBureau\(\)'
    }
    It 'le crochet se pose, ne regarde que la touche H et ne note rien' {
        $h = New-Object ToucheWinH ([Action] { }); $h.Pose | Should -BeTrue; $h.Dispose()
        $classe = [regex]::Match($source, 'public class ToucheWinH[\s\S]+?\n\}').Value
        $classe | Should -Match 'ReadInt32\(l\) == 0x48'
        $classe | Should -Not -Match 'File\.|Noter|Write'
    }
    It 'la suite d''une phrase coupée par une pause rejoint la tâche en cours' {
        $b = New-Object SkyCraftBarre; $attendue = { Invoke-MethodePrivee $b 'Attendue' @() }
        Set-ChampPrive $b 'proc' (New-Object Diagnostics.Process)
        & $attendue | Should -BeFalse
        Set-ChampPrive $b 'derniereConsigne' ([DateTime]::UtcNow.AddSeconds(-3)); & $attendue | Should -BeTrue
        Set-ChampPrive $b 'derniereConsigne' ([DateTime]::UtcNow.AddSeconds(-20)); & $attendue | Should -BeFalse
    }
}

Describe 'Attendre un ordre de la barre' {
    # Avec une lecture en attente sur stdin, cet appel de Windows se fige, et numpy avec lui, le modèle vocal ne se chargeait jamais.
    It 'ne fige pas le chargement du modèle, et l''ordre arrive quand même' {
        $code = @"
import ctypes, queue, sys, threading, time
sys.path.insert(0, r'$dossierLegacy')
import ecoute
f = queue.Queue(); threading.Thread(target=ecoute.ordres, args=(f,), daemon=True).start(); time.sleep(0.3)
k = ctypes.WinDLL('kernel32'); k.GetStdHandle.restype = ctypes.c_void_p
t = threading.Thread(target=lambda: k.GetFileInformationByHandle(ctypes.c_void_p(k.GetStdHandle(-10)), ctypes.create_string_buffer(64)), daemon=True); t.start(); t.join(3)
print('bloque' if t.is_alive() else 'libre', flush=True)
print(f.get(timeout=5), f.get(timeout=5), flush=True)
"@
        $i = New-Object Diagnostics.ProcessStartInfo (& (Join-Path $PSScriptRoot '..\get-freefall-python.ps1')), '-I -B -X utf8 -c "import os; exec(os.environ[''CODE_TEST''])"'
        $i.UseShellExecute = $false; $i.CreateNoWindow = $true; $i.RedirectStandardInput = $i.RedirectStandardOutput = $true; $i.EnvironmentVariables['CODE_TEST'] = $code
        $p = [Diagnostics.Process]::Start($i)
        try {
            $p.StandardOutput.ReadLine() | Should -BeExactly 'libre'
            $p.StandardInput.Write("pause`n"); $p.StandardInput.Close()
            $p.StandardOutput.ReadLine() | Should -BeExactly 'pause fin'
        } finally { if (-not $p.WaitForExit(3000)) { $p.Kill() } }
    }
    It 'le lanceur attend de la même façon' { [IO.File]::ReadAllText((Join-Path $dossierLegacy 'lanceur.py')) | Should -Not -Match 'os\.read\(' }
}

Describe 'Ce qui est entendu arrive à la barre' {
    It 'le bandeau existe avant la voix et Windows+H : sinon chaque phrase est perdue sans erreur' {
        $debut = [regex]::Match($source, 'void Start\(bool discret\)[\s\S]+?Application\.Run\(\)').Value
        $poignee = $debut.IndexOf('band.Handle')
        $poignee | Should -BeGreaterThan 0
        $poignee | Should -BeLessThan $debut.IndexOf('new Voix(band)')
        $poignee | Should -BeLessThan $debut.IndexOf('new ToucheWinH(')
    }
    It 'un micro qui n''envoie aucun son laisse sa place à un autre' {
        & (& (Join-Path $PSScriptRoot '..\get-freefall-python.ps1')) -I -B -X utf8 (Join-Path $PSScriptRoot '..\micros.py') | Should -BeExactly 'ok'
    }
}

Describe 'Règle 16 : le micro' {
    It 'est fermé, et plus rien n''est entendu, après la fin de session' {
        $v = New-Object Voix (New-Object Windows.Forms.Control); $script:entendu = @()
        $v.add_Phrase({ param($t) $script:entendu += $t })
        $v.Recevoir('{"e":"phrase","texte":"avant"}'); $v.Active = $true
        $v.Recevoir('{"e":"phrase","texte":"pendant"}'); $v.Couper()
        $v.Recevoir('{"e":"phrase","texte":"après"}'); $v.Recevoir('pas du json')
        $entendu | Should -Be @('pendant')
    }
    It 'le son n''est ni écrit ni envoyé par ecoute.py' {
        $e = [IO.File]::ReadAllText((Join-Path $dossierLegacy 'ecoute.py'))
        $e | Should -Not -Match 'socket|httpx|urllib|requests|\.write_bytes|open\([^)]*[''"][wa]'
    }
    It 'la goutte bouge avec la voix, puis redevient immobile et vide en silence' {
        $b = New-Object Bandeau; [void]$b.Handle; $b.Ouvrir($false)
        function Photo { $i = New-Object Drawing.Bitmap 48, 48; $g = [Drawing.Graphics]::FromImage($i); $b.Goutte($g, 0, 0, 48); $g.Dispose(); $m = New-Object IO.MemoryStream; $i.Save($m, [Drawing.Imaging.ImageFormat]::Png); $i.Dispose(); [Convert]::ToBase64String($m.ToArray()) }
        $b.Entendre(0.8); $b.Battre(); $b.Niveau | Should -Be 0 -Because 'micro fermé'
        $b.Micro = $true; $vide = Photo; $b.Battre(); Photo | Should -BeExactly $vide
        $b.Entendre(0.8); $b.Battre(); $b.Vu | Should -Be 'Ecoute'; $un = Photo; $b.Battre(); $deux = Photo
        $un | Should -Not -BeExactly $vide; $deux | Should -Not -BeExactly $un
        $b.Entendre(0); 1..20 | ForEach-Object { $b.Battre() }; $b.Vu | Should -Be 'Pret'; Photo | Should -BeExactly $vide
        $b.Montrer([Etat]::Travail, 'x'); $b.Vu | Should -Be 'Travail'; $b.Entendre(0.8); $b.Battre(); $b.Vu | Should -Be 'Ecoute'
        $b.Montrer([Etat]::Besoin, 'x'); $b.Vu | Should -Be 'Besoin' -Because 'une question reste visible'
        $b.Dispose()
    }
    It 'la goutte montre que le micro est ouvert' {
        $b = New-Object Bandeau; [void]$b.Handle; $b.Ouvrir($false)
        $rouge = { $i = New-Object Drawing.Bitmap $b.Width, $b.Height; $b.DrawToBitmap($i, (New-Object Drawing.Rectangle 0, 0, $b.Width, $b.Height)); $n = 0
            for ($x = 0; $x -lt $i.Width; $x++) { for ($y = 0; $y -lt $i.Height; $y++) { $c = $i.GetPixel($x, $y); if ($c.R -gt 200 -and $c.G -lt 160 -and $c.B -lt 170) { $n++ } } }; $i.Dispose(); $n }
        $b.Micro = $false; $sans = & $rouge
        $b.Micro = $true; & $rouge | Should -BeGreaterThan ($sans + 30)
        $b.Dispose()
    }
}

Describe 'On voit et on entend où il en est' {
    BeforeAll {
        function Dessin([string]$Etat) {
            $i = New-Object Drawing.Bitmap 48, 48; $g = [Drawing.Graphics]::FromImage($i); [Icone]::Dessiner($g, 0, 0, 48, [Etat]$Etat, 0.35, 0.7); $g.Dispose()
            $t = New-Object Text.StringBuilder; for ($x = 0; $x -lt 48; $x += 2) { for ($y = 0; $y -lt 48; $y += 2) { [void]$t.Append([int]($i.GetPixel($x, $y).GetBrightness() -gt 0.93)) } }; $i.Dispose(); $t.ToString()
        }
    }
    It 'chaque état a une forme différente, même sans la couleur' {
        $formes = [enum]::GetNames([Etat]) | ForEach-Object { Dessin $_ }
        ($formes | Sort-Object -Unique).Count | Should -Be 7
    }
    It 'terminé, une question et un problème ont chacun leur son' {
        $sons = (660, 990), (, 784), (440, 330) | ForEach-Object { $o = [Sons]::Wav([double[]]$_); [Text.Encoding]::ASCII.GetString($o, 0, 4) | Should -BeExactly 'RIFF'; [Convert]::ToBase64String($o) }
        ($sons | Sort-Object -Unique).Count | Should -Be 3
    }
    It 'la tâche est montrée en quelques mots' {
        [Bandeau]::Court('Ouvre le bloc-notes.') | Should -BeExactly 'Ouvre le bloc-notes'
        $c = [Bandeau]::Court('Ouvre le navigateur puis cherche la météo de Douala pour demain'); $c.Length | Should -BeLessThan 28; $c | Should -Match '…$'
    }
    It 'quand une tâche finit pendant une session, il redevient prêt et écoute toujours' {
        $b = New-Object SkyCraftBarre; $band = New-Object Bandeau; [void]$band.Handle; $band.Location = New-Object Drawing.Point -32000, -32000
        $v = New-Object Voix $band; $v.Active = $true
        Set-ChampPrive $b 'band' $band; Set-ChampPrive $b 'voix' $v; Set-ChampPrive $b 'saisie' (New-Object FenetreRonde)
        Invoke-MethodePrivee $b 'Afficher' @('Terminé', 'ok', [Ui]::Vert); $band.Etat | Should -Be 'Fini'
        Invoke-MethodePrivee $b 'Repos' @(); $band.Etat | Should -Be 'Pret'; $v.Active | Should -BeTrue; $band.Visible | Should -BeTrue
        $band.Dispose()
    }
}

Describe 'Fenêtre de confirmation' {
    It 'ignore un Entrée déjà en route, puis accepte ; Échap refuse' {
        $rep = New-Object Collections.Generic.List[bool]
        $f = New-Object FenetreAccord 'press alt+f4'; $f.add_Choisi({ param($o) $rep.Add($o) })
        Set-ChampPrive $f 'vue' ([DateTime]::UtcNow)
        Invoke-MethodePrivee $f 'OnKeyDown' @((New-Object Windows.Forms.KeyEventArgs ([Windows.Forms.Keys]::Return))); $rep.Count | Should -Be 0
        Set-ChampPrive $f 'vue' ([DateTime]::UtcNow.AddSeconds(-2))
        Invoke-MethodePrivee $f 'OnKeyDown' @((New-Object Windows.Forms.KeyEventArgs ([Windows.Forms.Keys]::Return))); $rep[0] | Should -BeTrue
        $g = New-Object FenetreAccord 'x'; $g.add_Choisi({ param($o) $rep.Add($o) })
        Invoke-MethodePrivee $g 'OnKeyDown' @((New-Object Windows.Forms.KeyEventArgs ([Windows.Forms.Keys]::Escape))); $rep[1] | Should -BeFalse
    }
}

Describe 'Réparations du 27 décembre' {
    It '<Nom>' -ForEach @(
        @{ Nom = 'file neuve'; Attendu = '0' }
        @{ Nom = 'six clics, écran figé'; Attendu = '2' }
        @{ Nom = 'six clics, écran qui change'; Attendu = '6' }
        @{ Nom = 'huit alt+tab'; Attendu = '3' }
        @{ Nom = 'huit tab'; Attendu = '8' }
        @{ Nom = 'bouger n''interrompt pas'; Attendu = '0' }
        @{ Nom = 'cliquer interrompt'; Attendu = '1' }
        @{ Nom = 'attend que la souris soit calme'; Attendu = '1 True True' }
        @{ Nom = 'fenêtres dites au modèle, pas au journal'; Attendu = 'True True' }
        @{ Nom = 'deux coupures d''internet'; Attendu = '1' }
        @{ Nom = 'liste triée par la demande, interdiction comprise'; Attendu = '110 Contact presse False' }
        @{ Nom = 'un mot tapé se voit, le curseur qui clignote non'; Attendu = 'True False' }
    ) {
        if (-not $script:reparations) { $script:reparations = @(& (& (Join-Path $PSScriptRoot '..\get-freefall-python.ps1')) -I -B -X utf8 (Join-Path $PSScriptRoot '..\reparations.py') | ForEach-Object { ConvertFrom-Json $_ }) }
        $l = @($script:reparations | Where-Object nom -eq $Nom); $l.Count | Should -Be 1
        "$($l[0].valeur)" | Should -BeExactly $Attendu
    }
}

Describe 'Gestes réflexes' {
    It '<Nom>' -ForEach @(
        @{ Nom = 'phrases comprises' }, @{ Nom = 'phrases laissées au modèle' }, @{ Nom = 'premier geste puis la suite' }
        @{ Nom = 'ne ferme que la bonne fenêtre' }, @{ Nom = 'deux fenêtres : demande laquelle' }, @{ Nom = 'un mot du titre suffit' }
        @{ Nom = 'enregistrer d''abord : laisse l''application demander' }, @{ Nom = 'application inconnue : au modèle' }, @{ Nom = 'nom mal entendu' }, @{ Nom = 'application nommée dans la phrase' }
        @{ Nom = 'rend le clavier à la fenêtre de devant' }, @{ Nom = 'ouvert sans clavier : pas fait' }, @{ Nom = 'pages web et recherches' }
        @{ Nom = 'gestes directs compris' }, @{ Nom = 'clique le seul bouton de ce nom' }, @{ Nom = 'boutons graves : au garde-fou' }, @{ Nom = 'écran qui a changé : ne clique pas' }
        @{ Nom = 'ne tape ni carte ni mot de passe' }, @{ Nom = 'renomme et crée sans rien écraser' }, @{ Nom = 'plusieurs gestes de suite' }
    ) {
        if (-not $script:reflexes) { $script:reflexes = @(& (& (Join-Path $PSScriptRoot '..\get-freefall-python.ps1')) -I -B -X utf8 (Join-Path $PSScriptRoot '..\gestes.py') | ForEach-Object { ConvertFrom-Json $_ }) }
        $l = @($script:reflexes | Where-Object nom -eq $Nom); $l.Count | Should -Be 1
        $l[0].erreur | Should -BeNullOrEmpty
    }
}

Describe 'Installation de la voix' {
    It 'chaque module est figé avec son empreinte, sans exception' {
        $r = [IO.File]::ReadAllText((Join-Path $dossierLegacy 'requirements-voix.txt'))
        $modules = [regex]::Matches($r, '(?m)^[a-z0-9-]+==\S+.*\\$'); $modules.Count | Should -Be 10
        ([regex]::Matches($r, '(?m)^[a-z0-9-]+==\S+.*\\\r?\n\s+--hash=sha256:[0-9a-f]{64}')).Count | Should -Be 10
        [IO.File]::ReadAllText((Join-Path $dossierLegacy 'install-voix.ps1')) | Should -Match '--require-hashes'
    }
    It 'les deux installeurs livrent les fichiers' {
        foreach ($f in 'install.ps1', 'installer/SkyCraftSetup.cs', 'installer/build.ps1') { foreach ($n in 'cible.py', 'reflexes.py', 'directs.py', 'remplacant.py', 'approbations.py', 'ordinaires.py', 'messages.py', 'remplacant-opencode.js', 'concat.py', 'studio.py', 'voixoff.py', 'montage.py', 'realisateur.py', 'montage-guide.md', 'mission.txt', 'ecoute.py', 'install-voix.ps1', 'requirements-voix.txt') { [IO.File]::ReadAllText((Join-Path $dossierLegacy $f)) | Should -Match ([regex]::Escape($n)) } }
    }
}

Describe 'Vitesse' {
    It 'aucune vitesse ne touche aux contrôles' {
        $l = [IO.File]::ReadAllText((Join-Path $dossierLegacy 'lanceur.py'))
        $l | Should -Match 'REGLAGES_IMPOSES \| \{"FREEFALL_FPS": images, "FREEFALL_APP_RESPONSE_TIMEOUT_S": attente\}\)'
        $l | Should -Match 'VITESSES\.get\([^)]*\), VITESSES\["equilibree"\]\)'
    }
    It 'est retenue, et une valeur inconnue revient à équilibrée' {
        [Reglages]::Dir = $TestDrive; [Reglages]::Vitesse() | Should -Be 'equilibree'
        [Reglages]::EcrireVitesse('rapide'); [Reglages]::Vitesse() | Should -Be 'rapide'
        [Reglages]::EcrireVitesse('sans-securite'); [Reglages]::Vitesse() | Should -Be 'equilibree'
    }
}

Describe 'Dessins à l''écran' {
    BeforeAll { $k = New-Object Calque; $maintenant = [DateTime]::UtcNow; $script:t = $maintenant; $k.Maintenant = [Func[DateTime]] { $script:t } }
    AfterAll { $k.Dispose() }
    It 'n''apparaissent dans aucune capture : le modèle ne voit pas ses propres traits' {
        $k.Recevoir('{"v":"box","x":300,"y":300,"w":200,"h":100,"id":"a","color":"red","keep":true}')
        $script:t = $maintenant.AddSeconds(1); $k.Recevoir('{"v":"circle","x":700,"y":400,"r":40}'); [Windows.Forms.Application]::DoEvents()
        $k.Visible | Should -BeTrue; $k.Exclue | Should -BeTrue
        $peint = $k.Peindre(); $trait = $peint.GetPixel(296 - $k.Left, 350 - $k.Top); $trait.A | Should -BeGreaterThan 200; $peint.Dispose()
        $i = New-Object Drawing.Bitmap 1, 1; $g = [Drawing.Graphics]::FromImage($i); $g.CopyFromScreen(296, 350, 0, 0, $i.Size)
        $i.GetPixel(0, 0).ToArgb() | Should -Not -Be ([Drawing.Color]::FromArgb(255, $trait).ToArgb())
        $g.Dispose(); $i.Dispose()
    }
    It 'laissent passer les clics' {
        Add-Type -Namespace T -Name W -MemberDefinition '[DllImport("user32.dll")] public static extern int GetWindowLong(IntPtr h, int i);'
        ([T.W]::GetWindowLong($k.Handle, -20) -band 0x20) | Should -Be 0x20
    }
    It 's''effacent : par leur nom, avec le temps, et tous à la fois' {
        $k.Nombre | Should -Be 2
        $k.Recevoir('{"v":"erase","id":"a"}'); $k.Nombre | Should -Be 1
        $script:t = $maintenant.AddSeconds(30); $k.Recevoir('{"v":"label","x":10,"y":10,"text":"x"}'); $k.Nombre | Should -Be 1
        $k.Recevoir('{"v":"clear"}'); $k.Nombre | Should -Be 0; $k.Visible | Should -BeFalse
    }
    It 'un dessin abîmé ne fait rien planter' { foreach ($x in 'x', '[]', '{"v":"pen","pts":"a"}', '{"v":"box","x":"z"}', '{"v":"box","color":"#zz","w":-5}') { $k.Recevoir($x) }; $k.Effacer() }
}
