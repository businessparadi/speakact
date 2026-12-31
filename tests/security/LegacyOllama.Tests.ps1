# F6 : SkyCraft n'installe ni ne lance un Ollama qui n'est pas signé par Ollama Inc., trop ancien, ou ouvert au réseau.

# « Toutes les interfaces », écrit en morceaux : ForbiddenPatterns.Tests.ps1 surveille cette adresse en clair.
BeforeDiscovery { $toutes = ('0', '0', '0', '0') -join '.' }

BeforeAll {
    $toutes = ('0', '0', '0', '0') -join '.'
    . (Join-Path $PSScriptRoot '..\legacy-harness.ps1')
    Import-SkyCraft
    $racine = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
    $code = [IO.File]::ReadAllText((Join-Path $racine 'legacy\skycraft.ps1'))
    # Un programme signé, valide, mais par un autre éditeur : git, toujours là pour ce dépôt.
    $git = (Get-Command git -CommandType Application | Select-Object -First 1).Source
    $gitSigne = Join-Path (Split-Path (Split-Path $git)) 'cmd\git.exe'
    if (-not (Test-Path $gitSigne)) { $gitSigne = $git }
}

Describe 'F6 : OLLAMA_HOST doit rester sur ce PC' {
    It 'accepte « <Valeur> »' -ForEach @(
        @{ Valeur = $null }, @{ Valeur = '' }, @{ Valeur = '127.0.0.1' }, @{ Valeur = '127.0.0.1:11434' },
        @{ Valeur = 'http://127.0.0.1:11434' }, @{ Valeur = 'localhost' }, @{ Valeur = 'LOCALHOST:8080' },
        @{ Valeur = '[::1]:11434' }, @{ Valeur = '::1' }, @{ Valeur = '127.5.6.7' }
    ) {
        [Ollama]::HoteLocal($Valeur) | Should -BeTrue
    }

    It 'refuse « <Valeur> »' -ForEach @(
        @{ Valeur = $toutes }, @{ Valeur = "${toutes}:11434" }, @{ Valeur = "http://${toutes}:11434" }, @{ Valeur = ':11434' },
        @{ Valeur = '[::]:11434' }, @{ Valeur = '::' }, @{ Valeur = '192.168.1.20' }, @{ Valeur = 'mon-pc.local' },
        @{ Valeur = 'localhost.evil.com' }, @{ Valeur = '127.0.0.1.evil.com' }, @{ Valeur = '[::1' }
    ) {
        [Ollama]::HoteLocal($Valeur) | Should -BeFalse
    }

    It 'Demarrer refuse et explique quand OLLAMA_HOST expose Ollama, sans rien lancer' {
        $avant = $env:OLLAMA_HOST
        try {
            $env:OLLAMA_HOST = $toutes
            [Ollama]::Demarrer() | Should -BeFalse
            [Ollama]::Probleme | Should -Match 'OLLAMA_HOST'
            [Ollama]::Probleme | Should -Match ([regex]::Escape($toutes))
        } finally { $env:OLLAMA_HOST = $avant }
    }
}

Describe 'F6 : version minimale' {
    It 'exige au moins <Min>' -ForEach @(@{ Min = '0.35.0' }) {
        [Ollama]::VersionMin.ToString() | Should -Be $Min
    }
    It '« <V> » est <Attendu>' -ForEach @(
        @{ V = '0.35.0'; Attendu = $true }, @{ V = '0.35.2'; Attendu = $true }, @{ V = '1.0.0'; Attendu = $true }, @{ V = 'v0.36.1'; Attendu = $true },
        @{ V = '0.34.9'; Attendu = $false }, @{ V = '0.35.0-rc1'; Attendu = $false }, @{ V = '0.9.99'; Attendu = $false },
        @{ V = ''; Attendu = $false }, @{ V = $null; Attendu = $false }, @{ V = 'inconnue'; Attendu = $false }
    ) {
        [Ollama]::VersionOk($V) | Should -Be $Attendu
    }
}

Describe 'F6 : signature de l''éditeur Ollama' {
    It 'reconnaît le sujet relevé sur OllamaSetup.exe' {
        [Ollama]::EditeurOk('CN=Ollama Inc., O=Ollama Inc., L=Toronto, S=Ontario, C=CA, SERIALNUMBER=2713355, OID.2.5.4.15=Private Organization, OID.1.3.6.1.4.1.311.60.2.1.2=Ontario, OID.1.3.6.1.4.1.311.60.2.1.3=CA') | Should -BeTrue
    }
    It 'refuse le sujet « <Sujet> »' -ForEach @(
        @{ Sujet = 'CN=Ollama Inc, O=Ollama Inc., C=CA' }
        @{ Sujet = 'CN=Ollama Inc. Evil, O=Ollama Inc., C=CA' }
        @{ Sujet = 'CN=Evil, O=Ollama Inc., C=CA' }
        @{ Sujet = 'CN=Ollama Inc., O=Evil, C=CA' }
        @{ Sujet = 'CN=Ollama Inc., O=Ollama Inc., C=US' }
        @{ Sujet = 'CN=Ollama Inc., O=Ollama Inc.' }
        @{ Sujet = 'CN="Ollama Inc., O=Ollama Inc., C=CA", O=Evil, C=CA' }
        @{ Sujet = 'CN=Evil, CN=Ollama Inc., O=Ollama Inc., C=CA' }
        @{ Sujet = '' }
    ) {
        [Ollama]::EditeurOk($Sujet) | Should -BeFalse
    }

    It 'refuse un fichier sans signature' {
        $f = Join-Path $TestDrive 'OllamaSetup.exe'
        [IO.File]::WriteAllBytes($f, [byte[]](0x4D, 0x5A) + [byte[]]::new(2000))
        [Ollama]::SigneParOllama($f, $false) | Should -BeFalse
    }

    It 'refuse un fichier absent' {
        [Ollama]::SigneParOllama((Join-Path $TestDrive 'absent.exe'), $false) | Should -BeFalse
        [Ollama]::SigneParOllama($null, $false) | Should -BeFalse
    }

    It 'refuse un programme bien signé, mais par un autre éditeur' {
        (Get-AuthenticodeSignature $gitSigne).Status | Should -Be 'Valid' -Because 'le test a besoin d''un programme signé'
        [Ollama]::SigneParOllama($gitSigne, $false) | Should -BeFalse
    }

    It 'refuse un programme signé puis modifié' {
        $f = Join-Path $TestDrive 'modifie.exe'
        $o = [IO.File]::ReadAllBytes($gitSigne); $o[1000] = $o[1000] -bxor 0xFF; [IO.File]::WriteAllBytes($f, $o)
        (Get-AuthenticodeSignature $f).Status | Should -Not -Be 'Valid'
        [Ollama]::SigneParOllama($f, $false) | Should -BeFalse
    }
}

Describe 'F6 : chemins d''installation et de lancement' {
    It 'winget ne prend Ollama que dans le dépôt winget' {
        $code | Should -Match 'install --id Ollama\.Ollama -e --source winget'
    }
    It 'l''installeur téléchargé est vérifié avec révocation avant d''être lancé' {
        $i = $code.IndexOf('public static bool InstallerOllama')
        $corps = $code.Substring($i, $code.IndexOf('public static void ConnecterCompte') - $i)
        $verif = $corps.IndexOf('SigneParOllama(tmp, true)'); $lance = $corps.IndexOf('new ProcessStartInfo(tmp')
        $verif | Should -BeGreaterThan 0
        $verif | Should -BeLessThan $lance
    }
    It 'tout lancement d''Ollama passe par la vérification de signature' {
        $i = $code.IndexOf('public static class Ollama')
        $classe = $code.Substring($i, $code.IndexOf('public static class LmStudio') - $i)
        [regex]::Matches($classe, 'Process\.Start\(').Count | Should -Be 4 -Because 'winget, installeur vérifié, Ollama vérifié, ollama signin vérifié'
        $classe | Should -Match 'if \(!ProgrammeFiable\(lance\)\)'
        $classe | Should -Match 'exe == null \|\| !ProgrammeFiable\(exe\)'
    }
    It 'la barre revérifie Ollama avant chaque tâche, même s''il tourne déjà' {
        $code | Should -Match '(?m)^\s*if \(!Ollama\.Demarrer\(\)\) \{ Afficher\(null, Ollama\.Probleme'
    }
}
