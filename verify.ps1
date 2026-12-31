# Vérification de SpeakAct. Lancer : powershell -ExecutionPolicy Bypass -File verify.ps1
#   -Suite tout      (défaut) contrôles de base + tests de sécurité + tests Freefall
#   -Suite securite  contrôles de base + tests de sécurité (rapide)
#   -Suite freefall  tests Freefall seulement
param([ValidateSet('tout', 'securite', 'freefall')][string]$Suite = 'tout')

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$script:echecs = 0

function Test-Regle([string]$Nom, [string[]]$Problemes) {
    if ($Problemes) {
        $script:echecs++
        Write-Host "[ECHEC] $Nom" -ForegroundColor Red
        $Problemes | ForEach-Object { Write-Host "        - $_" }
    } else {
        Write-Host "[OK]    $Nom" -ForegroundColor Green
    }
}

if ($Suite -ne 'freefall') {
    # 1. Les documents que CLAUDE.md demande de lire existent
    $docs = 'README.md', 'CLAUDE.md', 'CHANGELOG.md', 'LICENSE',
        'docs/01-AUDIT-FINDINGS.md', 'docs/02-ARCHITECTURE.md',
        'docs/03-THREAT-MODEL.md', 'docs/04-ROADMAP.md', 'docs/05-SECURITY-RELEASE-GATE.md',
        'docs/06-REA-AND-CLEAN-ROOM.md', 'docs/07-FIELD-TEST-LESSONS.md',
        'docs/08-SKYDIVE-PRESENTATION-SPEC.md',
        'docs/10-CODING-AGENT-AUTOPILOT.md'
    Test-Regle 'Documents obligatoires' @($docs | Where-Object { -not (Test-Path $_) })

    # 2. Les scripts PowerShell du projet n'ont pas d'erreur de syntaxe
    $scripts = @(git ls-files --cached --others --exclude-standard '*.ps1' | Where-Object { Test-Path $_ })
    $problemes = foreach ($s in $scripts) {
        $jetons = $null; $erreurs = $null
        [void][Management.Automation.Language.Parser]::ParseFile((Resolve-Path $s).Path, [ref]$jetons, [ref]$erreurs)
        $erreurs | ForEach-Object { "${s}:$($_.Extent.StartLineNumber) $($_.Message)" }
    }
    Test-Regle "Syntaxe de $($scripts.Count) scripts PowerShell" @($problemes)
}

# 3. Les suites de tests tournent l'une après l'autre : en parallèle, elles se disputent le processeur
#    et les tests de vitesse (Freefall, F4) échouent sans raison (docs/DECISIONS.md, 2026-12-22).
$suites = @()
if ($Suite -ne 'freefall') { $suites += @{ Nom = 'Tests de sécurité (tests/security)'; Script = 'tests\run-pester.ps1' } }
if ($Suite -ne 'securite') { $suites += @{ Nom = 'Tests Python de Freefall'; Script = 'tests\run-freefall.ps1' } }
# UTF-8 pour relire les accents des sorties ; la console est remise comme avant à la fin.
$encodage = [Console]::OutputEncoding
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
foreach ($s in $suites) {
    $sortie = [IO.Path]::GetTempFileName(); $erreur = [IO.Path]::GetTempFileName()
    $p = Start-Process powershell -NoNewWindow -PassThru -WorkingDirectory $PSScriptRoot `
        -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$(Join-Path $PSScriptRoot $s.Script)`"" `
        -RedirectStandardOutput $sortie -RedirectStandardError $erreur
    [void]$p.Handle   # sans cela, ExitCode reste vide sous PowerShell 5.1
    $l = @{ Nom = $s.Nom; Processus = $p; Sortie = $sortie; Erreur = $erreur }
    $l.Processus.WaitForExit()
    Write-Host "`n--- $($l.Nom)"
    Get-Content $l.Sortie, $l.Erreur -Encoding UTF8 | ForEach-Object { Write-Host $_ }
    Test-Regle $l.Nom @(if ($l.Processus.ExitCode -ne 0) { "code de sortie $($l.Processus.ExitCode), détails ci-dessus" })
    Remove-Item $l.Sortie, $l.Erreur -ErrorAction SilentlyContinue
}
[Console]::OutputEncoding = $encodage

if ($script:echecs) { Write-Host "`n$($script:echecs) vérification(s) en échec." -ForegroundColor Red; exit 1 }
Write-Host "`nTout est vert." -ForegroundColor Green
exit 0
