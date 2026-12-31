# Chaîne d'approvisionnement : Freefall figé, dépendances avec hash, aucun secret évident.

BeforeAll {
    $racine = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
    $commitAudite = '67d375713405aab12cea4bc5eadab121d822af71'
    $motifSecret = 'sk-(ant|or|proj)-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY'

    # Dépendances d'un fichier pip qui ne sont pas figées (==) ou n'ont pas de hash.
    function Get-DependanceSansHash([string]$Texte) {
        $logique = $Texte -replace '\\\r?\n', ' '
        $logique -split '\r?\n' | Where-Object { $_.Trim() -and $_ -notmatch '^\s*#' } |
            Where-Object { $_ -notmatch '^\S+==\S+.*--hash=sha256:[0-9a-f]{64}' }
    }
}

Describe 'Freefall figé sur le commit audité' {
    It 'dans git' {
        "$(git -C $racine ls-files --stage engine/freefall)" | Should -BeLike "160000 $commitAudite*"
    }

    It 'sur le disque, sans fichier modifié ni manquant' {
        $moteur = Join-Path $racine 'engine/freefall'
        Join-Path $moteur '.git' | Should -Exist -Because 'il faut lancer : git submodule update --init'
        git -C $moteur rev-parse HEAD | Should -Be $commitAudite
        git -C $moteur status --porcelain | Should -BeNullOrEmpty
    }
}

Describe 'Dépendances Python de test' {
    It '<Fichier> : tout est figé avec un hash' -ForEach @(
        @{ Fichier = 'tests/requirements-freefall-dev.txt' }
        @{ Fichier = 'engine/freefall/scripts/brain-lock-windows.txt' }
    ) {
        $texte = [IO.File]::ReadAllText((Join-Path $racine $Fichier))
        $texte | Should -Match '--hash=sha256:'
        Get-DependanceSansHash $texte | Should -BeNullOrEmpty
    }

    It 'repère une dépendance sans hash' {
        Get-DependanceSansHash "pytest==9.2.0`n" | Should -Not -BeNullOrEmpty
    }
}

Describe 'Secrets' {
    It 'aucune clé évidente dans les fichiers suivis (affiche le fichier, jamais la clé)' {
        git -C $racine grep -l -I -E -e $motifSecret -- ':!tests/security/SupplyChain.Tests.ps1' | Should -BeNullOrEmpty
    }

    It 'repère une fausse clé' {
        ('sk-ant-' + ('a' * 24)) | Should -Match $motifSecret
        ('ghp_' + ('a' * 36)) | Should -Match $motifSecret
    }
}
