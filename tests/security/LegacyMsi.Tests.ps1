# F7 : l'empreinte du MSI Freefall est figée dans notre code, jamais téléchargée à côté du MSI. Un MSI modifié est refusé.

BeforeAll {
    . (Join-Path $PSScriptRoot '..\legacy-harness.ps1')
    . ([scriptblock]::Create((Get-FonctionLegacy 'install.ps1' 'Assert-EmpreinteMsi')))
    $legacy = Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'legacy'
    $ps = [IO.File]::ReadAllText((Join-Path $legacy 'install.ps1'))
    $cs = [IO.File]::ReadAllText((Join-Path $legacy 'installer\SkyCraftSetup.cs'))
    $figePs = [regex]::Match($ps, "\`$MsiSha256 = '([^']*)'").Groups[1].Value
    $figeCs = [regex]::Match($cs, 'const string msiSha256 = "([^"]*)"').Groups[1].Value
    function New-FauxMsi([string]$Nom, [string]$Texte) {
        $f = Join-Path $TestDrive $Nom; [IO.File]::WriteAllText($f, $Texte); $f
    }
    function Get-Sha([string]$f) { (Get-FileHash -Algorithm SHA256 -LiteralPath $f).Hash.ToLower() }
}

Describe 'F7 : empreinte figée dans le code' {
    It 'install.ps1 et SkyCraftSetup.cs figent la même empreinte SHA-256' {
        $figePs | Should -Match '^[0-9a-f]{64}$'
        $figeCs | Should -Be $figePs
    }
    It '<Fichier> ne télécharge plus SHA256SUMS' -ForEach @(@{ Fichier = 'install.ps1' }, @{ Fichier = 'installer\SkyCraftSetup.cs' }) {
        [IO.File]::ReadAllText((Join-Path $legacy $Fichier)) | Should -Not -Match 'SHA256SUMS'
    }
    It 'install.ps1 vérifie le MSI avec l''empreinte figée, avant de le lancer' {
        $verif = $ps.IndexOf('Assert-EmpreinteMsi $msi $MsiSha256'); $lance = $ps.IndexOf('Start-Process msiexec.exe')
        $verif | Should -BeGreaterThan 0
        $verif | Should -BeLessThan $lance
    }
    It 'SkyCraftSetup.cs compare le MSI à l''empreinte figée, avant de le lancer' {
        $cs | Should -Match 'string attendu = msiSha256;'
        $cs.IndexOf('attendu != recu') | Should -BeLessThan $cs.IndexOf('new ProcessStartInfo("msiexec.exe"')
    }
}

Describe 'F7 : un MSI modifié est refusé (critère c de la Phase 1)' {
    It 'accepte le fichier dont l''empreinte est celle attendue' {
        $f = New-FauxMsi 'bon.msi' 'contenu officiel'
        Assert-EmpreinteMsi $f (Get-Sha $f) | Should -Be (Get-Sha $f)
        $f | Should -Exist
    }
    It 'refuse et supprime un fichier modifié' {
        $attendu = Get-Sha (New-FauxMsi 'ref.msi' 'contenu officiel')
        $f = New-FauxMsi 'modifie.msi' 'contenu officiel!'
        { Assert-EmpreinteMsi $f $attendu } | Should -Throw '*MSI supprime*'
        $f | Should -Not -Exist
    }
    It 'refuse le vrai nom du MSI s''il ne correspond pas à l''empreinte figée' {
        $f = New-FauxMsi 'Freefall-windows-x64.msi' 'pas le vrai MSI'
        { Assert-EmpreinteMsi $f $figePs } | Should -Throw
        $f | Should -Not -Exist
    }
    It 'refuse si l''empreinte attendue n''est pas une empreinte (« <Attendu> »)' -ForEach @(
        @{ Attendu = '' }, @{ Attendu = 'A_REMPLIR' }, @{ Attendu = ('0' * 63) }
    ) {
        $f = New-FauxMsi 'x.msi' 'x'
        { Assert-EmpreinteMsi $f $Attendu } | Should -Throw
        $f | Should -Not -Exist
    }
}
