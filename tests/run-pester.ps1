# Lance les tests Pester d'un dossier. Code de sortie 1 au moindre échec, ou si aucun test n'est trouvé.
param([string]$Dossier = (Join-Path $PSScriptRoot 'security'))

$ErrorActionPreference = 'Stop'
Import-Module (& (Join-Path $PSScriptRoot 'get-pester.ps1')) -Force

$config = New-PesterConfiguration
$config.Run.Path = $Dossier
$config.Run.PassThru = $true
$config.Output.Verbosity = 'Detailed'
$resultat = Invoke-Pester -Configuration $config
if ($resultat.Result -ne 'Passed' -or $resultat.PassedCount -eq 0) { exit 1 }
exit 0
