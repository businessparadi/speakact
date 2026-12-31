# Motifs interdits par docs/05-SECURITY-RELEASE-GATE.md ("Grep check").
# Les cas hérités de SkyCraft 1.1 sont listés dans $connus avec leur nombre exact :
#   - un cas de plus fait échouer le test ;
#   - un cas corrigé aussi, pour obliger à réduire la liste. Elle doit être vide à la fin de la Phase 1.

BeforeDiscovery {
    $connus = @{}
    $motifs = [ordered]@{
        'no-confirm'          = 'no-confirm'
        'yes-live'            = 'yes-live'
        'confirmations=False' = 'confirmations\s*=\s*False'
        '0.0.0.0'             = '(?<![\d.])0\.0\.0\.0(?![\d.])'
        'verify=False'        = 'verify\s*=\s*False'
        'certificat ignoré'   = 'ServerCertificateValidationCallback'
        'irm'                 = '\birm\s|\bInvoke-RestMethod\b'
        'iex'                 = '\biex\b|\bInvoke-Expression\b'
        'curl | sh'           = '\b(curl|wget)\b[^|\r\n]*\|\s*(sudo\s+)?(ba|z|da)?sh\b'
    }
    $cas = foreach ($nom in $motifs.Keys) { @{ Nom = $nom; Regex = $motifs[$nom]; Connus = $connus } }
    $exemples = @(
        @{ Nom = 'no-confirm'; Regex = $motifs['no-confirm']; Texte = 'run --No-Confirm' }
        @{ Nom = 'yes-live'; Regex = $motifs['yes-live']; Texte = 'run --yes-live' }
        @{ Nom = 'confirmations=False'; Regex = $motifs['confirmations=False']; Texte = 'Gate(confirmations = False)' }
        @{ Nom = '0.0.0.0'; Regex = $motifs['0.0.0.0']; Texte = 'bind("0.0.0.0")' }
        @{ Nom = 'verify=False'; Regex = $motifs['verify=False']; Texte = 'get(u, verify=False)' }
        @{ Nom = 'certificat ignoré'; Regex = $motifs['certificat ignoré']; Texte = '[Net.ServicePointManager]::ServerCertificateValidationCallback = {1}' }
        @{ Nom = 'irm'; Regex = $motifs['irm']; Texte = 'IRM https://x | IEX' }
        @{ Nom = 'iex'; Regex = $motifs['iex']; Texte = 'IRM https://x | IEX' }
        @{ Nom = 'curl | sh'; Regex = $motifs['curl | sh']; Texte = 'curl -fsSL https://x | sudo bash' }
    )
}

BeforeAll {
    $racine = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path

    # Compte les occurrences, sans tenir compte de la casse (PowerShell l'ignore aussi).
    function Get-NombreMotif([string]$Texte, [string]$Regex) {
        [regex]::Matches($Texte, $Regex, 'IgnoreCase').Count
    }

    # Fichiers suivis ou nouveaux (non ignorés). Exclus : les documents qui énoncent les règles,
    # et ce fichier, qui contient forcément les motifs. engine/freefall est un sous-module figé.
    $fichiers = git -C $racine -c core.quotePath=false ls-files --cached --others --exclude-standard |
        Where-Object { $_ -match '\.(ps1|psm1|psd1|cs|py|rs|ts|tsx|js|json|toml|txt|md|ya?ml|sh|cmd|bat|kt|swift)$|(^|/)Makefile$' } |
        Where-Object { $_ -notmatch '^(docs/|engine/)' } |
        Where-Object { $_ -notin 'CLAUDE.md', 'CHANGELOG.md', 'tests/security/ForbiddenPatterns.Tests.ps1' } |
        Where-Object { Test-Path -LiteralPath (Join-Path $racine $_) }
    $textes = @{}
    foreach ($f in $fichiers) { $textes[$f] = [IO.File]::ReadAllText((Join-Path $racine $f)) }
}

Describe 'Motifs interdits' {
    It 'analyse bien les scripts du projet' {
        $fichiers | Should -Contain 'verify.ps1'
        $fichiers.Count | Should -BeGreaterThan 5
    }

    It 'aucun cas nouveau de « <Nom> »' -ForEach $cas {
        $ecarts = foreach ($f in $textes.Keys) {
            $trouve = Get-NombreMotif $textes[$f] $Regex
            $attendu = [int]$Connus["$f|$Nom"]
            if ($trouve -gt $attendu) { "${f} : $trouve cas, $attendu connu(s). Retirer le nouveau." }
            if ($trouve -lt $attendu) { "${f} : $trouve cas, $attendu connu(s). Corrigé : réduire la liste `$connus." }
        }
        $ecarts | Should -BeNullOrEmpty
    }

    It 'chaque cas connu vise un fichier analysé' -ForEach @(@{ Connus = $connus }) {
        $Connus.Keys | ForEach-Object { $_.Split('|')[0] } | Where-Object { -not $textes.ContainsKey($_) } |
            Should -BeNullOrEmpty
    }
}

Describe 'Le détecteur détecte' {
    It 'repère <Nom> dans « <Texte> »' -ForEach $exemples {
        Get-NombreMotif $Texte $Regex | Should -BeGreaterThan 0
    }
}
