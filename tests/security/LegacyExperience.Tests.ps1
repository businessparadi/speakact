# Règle 3 (jamais de carte ni d'IBAN), arrêt propre, et fins de tâche dites clairement.

BeforeAll {
    . (Join-Path $PSScriptRoot '..\legacy-harness.ps1')
    Import-SkyCraft
    $python = & (Join-Path $PSScriptRoot '..\get-freefall-python.ps1')
    $script = (Resolve-Path (Join-Path $PSScriptRoot '..\secrets-bancaires.py')).Path
    $faux = New-FauxMoteur (Join-Path $TestDrive 'moteur')
}

Describe 'Règle 3 : jamais de numéro de carte ni d''IBAN tapé' {
    BeforeAll {
        # Numéros d'exemple publics (cartes de test, IBAN des documentations).
        $cas = [ordered]@{
            'carte'                 = '|4111 1111 1111 1111'
            'carte collée'          = '|voici 5555555555554444 merci'
            'carte tapée en deux'   = '4111 1111 |1111 1111'
            'IBAN'                  = '|FR1420041010050500013M02606'
            'IBAN espacé'           = '|GB82 WEST 1234 5698 7654 32'
            'IBAN en minuscules'    = '|fr1420041010050500013m02606'
            'bonjour'               = '|bonjour'
            'téléphone'             = '|+33 6 12 34 56 78'
            'numéro sans clé juste' = '|4111 1111 1111 1112'
        }
        $sortie = @(($cas.Values -join "`n") | & $python -I -B -X utf8 $script)
        $verdicts = @{}; $i = 0; foreach ($n in $cas.Keys) { $verdicts[$n] = $sortie[$i++] }
    }
    It 'refuse, sans même poser la question : <_>' -ForEach 'carte', 'carte collée', 'carte tapée en deux', 'IBAN', 'IBAN espacé', 'IBAN en minuscules' {
        $verdicts[$_] | Should -Match '^deny bank'
    }
    It 'laisse passer : <_>' -ForEach 'bonjour', 'téléphone', 'numéro sans clé juste' {
        $verdicts[$_] | Should -Not -Match 'bank'
    }
}

Describe 'Fin de tâche' {
    It 'une erreur n''est jamais présentée comme une réussite' {
        $b = [Bilan]::Lire('error after 1 turn(s), 0 command(s) [HTTP 400]', 'provider error: Your credit balance is too low', '', $false, 1)
        $b.Titre | Should -Be 'Pas abouti'
        $b.Texte | Should -Match 'plus de crédit'
        $b.Couleur | Should -Be ([Ui]::Rouge)
    }
    It 'explique : <Erreur>' -ForEach @(
        @{ Erreur = 'provider error: HTTP 401 invalid x-api-key'; Mot = 'clé API' }, @{ Erreur = 'provider error: HTTP 429 rate_limit_error'; Mot = 'Trop de demandes' }
        @{ Erreur = 'provider error: ConnectError getaddrinfo failed'; Mot = 'internet' }, @{ Erreur = 'n_ctx is too small'; Mot = 'trop longue' }
    ) { [Bilan]::Lire('', $Erreur, '', $false, 1).Texte | Should -Match $Mot }
    It 'une erreur inconnue est montrée telle quelle, jamais cachée' {
        [Bilan]::Lire('', 'error: truc bizarre', '', $false, 2).Texte | Should -Match 'truc bizarre'
        [Bilan]::Lire('', '', '', $false, 7).Texte | Should -Match 'code 7'
    }
    It 'réussi, à vérifier, arrêté' {
        [Bilan]::Lire('done after 3 turn(s), 2 command(s): fini', '', 'Bonjour est écrit', $false, 0).Texte | Should -Be 'Bonjour est écrit'
        [Bilan]::Lire('done after 3 turn(s), 2 command(s): fini', '', '', $false, 1).Titre | Should -Be 'Pas abouti'
        [Bilan]::Lire('unverified after 3 turn(s), 2 command(s); model claimed: fini', '', '', $false, 1).Titre | Should -Be 'À vérifier'
        [Bilan]::Lire('done after 3 turn(s), 2 command(s): fini', '', '', $true, 0).Titre | Should -Be 'Arrêté'
    }
    It 'la barre garde l''erreur du fournisseur jusqu''à la fin' {
        $r = Invoke-TacheLegacy -Dossier (Join-Path $TestDrive 'e') -Moteur $faux -Tache 'x' -Sortie '[  1.0] provider error: credit balance is too low', 'result: error after 1 turn(s), 0 command(s)', 'CODE 1'
        $r.Conversation.Echanges[-1].Statut | Should -Be 'failed'
        $r.Affiche | Should -Match 'plus de crédit'
    }
}

Describe 'Arrêt et durée' {
    It 'une touche restée enfoncée est relâchée' {
        # F24 : aucun clavier courant ne l'a et aucun logiciel ne l'écoute.
        Add-Type -Namespace Test -Name Clavier -MemberDefinition '[DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint f, System.UIntPtr e);'
        try {
            [Test.Clavier]::keybd_event(0x87, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 80
            [Entrees]::Enfoncee(0x87) | Should -BeTrue
            [Entrees]::Relacher() | Should -Contain 0x87; Start-Sleep -Milliseconds 80
            [Entrees]::Enfoncee(0x87) | Should -BeFalse
        } finally { [Test.Clavier]::keybd_event(0x87, 0, 2, [UIntPtr]::Zero) }
    }
    It 'le lanceur donne 15 minutes par tâche et garde LM Studio sur ce PC' {
        $l = [IO.File]::ReadAllText((Join-Path $dossierLegacy 'lanceur.py'))
        $l | Should -Match '"FREEFALL_MAX_SECONDS": "900"'
        $l | Should -Match '"FREEFALL_LMSTUDIO_BASE_URL": "http://127\.0\.0\.1:1234/v1"'
    }
}

Describe 'llama.cpp et LFM3-Omni' {
    BeforeAll {
        $code = [IO.File]::ReadAllText((Join-Path $dossierLegacy 'skycraft.ps1')); $i = $code.IndexOf('public static class LlamaCpp'); $classe = $code.Substring($i, $code.IndexOf('public class ModeleOllama') - $i)
        $props = { param($m, $n) '{"model_path":"C:/x/' + $m + '","default_generation_settings":{"n_ctx":' + $n + '}}' }
        $garde = [LlamaCpp]::Cache
    }
    AfterAll { [LlamaCpp]::Cache = $garde }
    It 'reste sur ce PC, et le moteur ne peut pas viser une autre adresse' {
        $classe | Should -Match '--host 127\.0\.0\.1'; $classe | Should -Match '--offline'; $classe | Should -Not -Match '-hf \\"'
        [IO.File]::ReadAllText((Join-Path $dossierLegacy 'lanceur.py')) | Should -Match '"FREEFALL_OPENAI_COMPATIBLE_BASE_URL": "http://127\.0\.0\.1:9931/v1"'
        [Consentement]::Texte('llamacpp:LFM3-Omni-2B') | Should -Match 'restent sur ce PC'
        [Prix]::TexteRun('llamacpp:LFM3-Omni-2B', 0) | Should -Match 'gratuit'
        [SkyCraftBarre].GetMethod('Arguments', $prives).Invoke($null, [object[]]@('llamacpp:LFM3-Omni-2B')) | Should -Match '--provider "openai-compatible:LFM3-Omni-2B"'
    }
    It 'vérifie l''empreinte avant de charger' { $classe.IndexOf('!Intact(i') | Should -BeGreaterThan 0; $classe.IndexOf('!Intact(i') | Should -BeLessThan $classe.IndexOf('serveur = Ouvrir(') }
    It 'un téléchargement en cours n''est jamais pris pour un modèle prêt' {
        [LlamaCpp]::Cache = Join-Path $TestDrive 'hub'; $d = Join-Path ([LlamaCpp]::Cache) 'models--IndrasMirror--LFM3-Omni-2B-XQ-Uncensored'
        [LlamaCpp]::Present() | Should -BeFalse; [LlamaCpp]::PourCent() | Should -Be 0
        New-Item -ItemType Directory -Force "$d\blobs", "$d\snapshots\1" | Out-Null; [IO.File]::WriteAllText("$d\snapshots\1\LFM3-Omni-2B-Uncensored-Q8_0.gguf", 'court')
        [LlamaCpp]::Present() | Should -BeFalse
    }
    It 'utilise un serveur déjà ouvert seulement s''il convient' {
        [LlamaCpp]::Refus((& $props 'LFM3-Omni-2B-Uncensored-Q8_0.gguf' 16384)) | Should -BeNullOrEmpty
        [LlamaCpp]::Refus((& $props 'LFM3-Omni-2B-Uncensored-Q8_0.gguf' 8192)) | Should -Match 'trop petite'
        [LlamaCpp]::Refus((& $props 'autre.gguf' 16384)) | Should -Match 'autre modèle'; [LlamaCpp]::Refus('panne') | Should -Match 'inattendue'
    }
    It 'choisit la vraie carte graphique' {
        [LlamaCpp]::Carte("Available devices:`n  Vulkan0: Intel(R) Iris(R) Xe Graphics (8042 MiB)`n  Vulkan1: NVIDIA GeForce RTX 3050 (3965 MiB)") | Should -Be 'Vulkan1'
        [LlamaCpp]::Carte("Available devices:`n  Vulkan0: Intel(R) Iris(R) Xe Graphics") | Should -BeNullOrEmpty
    }
}

Describe 'LM Studio' {
    It 'ne propose que les modèles qui voient l''écran et sont sur ce PC' {
        $json = 'Starting...' + "`n" + '[{"modelKey":"a/voit","vision":true,"deviceIdentifier":null},{"modelKey":"a/aveugle","vision":false},{"modelKey":"a/ailleurs","vision":true,"deviceIdentifier":"autre-pc"},{"modelKey":"texte"}]'
        [LmStudio]::LireModeles($json) | Should -Be 'a/voit'
        [LmStudio]::LireModeles('panne').Count | Should -Be 0
    }
    It 'un seul lancement, après vérification de la signature de l''éditeur' {
        $code = [IO.File]::ReadAllText((Join-Path $dossierLegacy 'skycraft.ps1'))
        $i = $code.IndexOf('public static class LmStudio'); $classe = $code.Substring($i, $code.IndexOf('public class FenetreConfirm') - $i)
        [regex]::Matches($classe, 'Process\.Start\(').Count | Should -Be 1
        $classe.IndexOf('if (!Fiable(Exe())) throw') | Should -BeGreaterThan 0
        $classe.IndexOf('if (!Fiable(Exe())) throw') | Should -BeLessThan $classe.IndexOf('Process.Start(')
        [LmStudio]::Fiable("$env:SystemRoot\System32\notepad.exe") | Should -BeFalse   # signé, mais par un autre
        [LmStudio]::Fiable((Join-Path $TestDrive 'absent.exe')) | Should -BeFalse
    }
    It 'est annoncé comme local, et gratuit' {
        [Consentement]::Texte('lmstudio:a/voit') | Should -Match 'restent sur ce PC'
        [Prix]::TexteRun('lmstudio:a/voit', 0) | Should -Match 'gratuit'
    }
}

Describe 'Verre liquide' {
    BeforeAll {
        Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System; using System.Drawing;
public static class FondTest { public static Color A, B;
    static Bitmap Faire(Rectangle r) { Bitmap b = new Bitmap(r.Width, r.Height, System.Drawing.Imaging.PixelFormat.Format32bppRgb);
        using (Graphics g = Graphics.FromImage(b)) using (SolidBrush s = new SolidBrush(B)) { g.Clear(A); g.FillRectangle(s, r.Width / 2, 0, r.Width, r.Height); } return b; }
    public static Func<Rectangle, Bitmap> F() { return Faire; } }
'@
        $capture = [Verre]::Capturer; [Verre]::Capturer = [FondTest]::F()
        $zone = New-Object Drawing.Rectangle 0, 0, 300, 64
    }
    AfterAll { [Verre]::Capturer = $capture }

    It 'le texte reste lisible (4,5:1 partout) sur <A> et <B>' -ForEach @(
        @{ A = 'White'; B = 'White' }, @{ A = 'Black'; B = 'Black' }, @{ A = 'White'; B = 'Black' }, @{ A = 'Gray'; B = 'Gray' }
        @{ A = 'Red'; B = 'Cyan' }, @{ A = 'Yellow'; B = 'Navy' }, @{ A = 'DodgerBlue'; B = 'OrangeRed' }
    ) {
        [FondTest]::A = $A; [FondTest]::B = $B
        foreach ($force in $false, $true) {
            $v = New-Object Verre; $v.Rafraichir($zone, 32, $force) | Should -BeTrue
            $pire = (30, 90, 140, 150, 160, 210, 270 | ForEach-Object { $c = $v.Image.GetPixel($_, 32); [Verre]::Contraste($v.Encre, $c); [Verre]::Contraste($v.EncreDouce, $c) } | Measure-Object -Minimum).Minimum
            $pire | Should -BeGreaterOrEqual 4.5
        }
    }
    It 'un fond qui n''a pas changé n''est pas redessiné' {
        [FondTest]::A = 'Teal'; [FondTest]::B = 'Teal'; $v = New-Object Verre
        $v.Rafraichir($zone, 32, $false) | Should -BeTrue
        $v.Rafraichir($zone, 32, $false) | Should -BeFalse
    }
    It 'la goutte laisse passer les clics, et s''ouvre au même endroit' {
        Add-Type -Namespace Test -Name Fenetre -MemberDefinition '[DllImport("user32.dll")] public static extern int GetWindowLong(System.IntPtr h, int i);'
        $b = New-Object Bandeau
        try {
            [void]$b.Handle; $bas = $b.Bottom; $centre = $b.Left + $b.Width / 2
            $b.Ouvrir($false)
            $b.Width | Should -BeLessThan 60; $b.Bottom | Should -Be $bas; ($b.Left + $b.Width / 2) | Should -Be $centre
            ([Test.Fenetre]::GetWindowLong($b.Handle, -20) -band 0x20) | Should -Be 0x20
            $b.Ouvrir($true)
            $b.Bottom | Should -Be $bas; ($b.Left + $b.Width / 2) | Should -Be $centre
            ([Test.Fenetre]::GetWindowLong($b.Handle, -20) -band 0x20) | Should -Be 0
        } finally { $b.Dispose() }
    }
}
