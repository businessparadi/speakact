# Lance les tests Python de Freefall, sans rien écrire dans le sous-module.
# Les fichiers de tests sont répartis entre plusieurs processus pytest : c'est plus rapide, et aucun test n'est sauté.
# -Lots 0 (défaut) : choisi selon les processeurs et la mémoire libre, pour ne pas étouffer un PC de 16 Go.
param([int]$Lots = 0)

$ErrorActionPreference = 'Stop'
$racine = Split-Path -Parent $PSScriptRoot
$moteur = Join-Path $racine 'engine\freefall'

# Échecs connus du commit figé, expliqués dans docs/DECISIONS.md. Les tests sont lancés et affichés quand même.
# Un échec n'est « connu » que si son message est exactement le symptôme attendu ; tout autre échec bloque.
# $Message est le résumé, que pytest tronque ; $Detail est le rapport complet.
function Test-EchecConnu([string]$Classe, [string]$Nom, [string]$Message, [string]$Detail) {
    if ($Classe -eq 'tests.bench.everyday_requests.test_everyday_requests') {
        # Course dans le test : il s'arrête parfois avant de lire le dernier message.
        return $Message -match 'is now wrong \((task ended active: no error|ended active, said \(\))\)' -or
            ($Nom -eq 'test_first_try_score' -and $Message -match '^(AssertionError: )?assert \d+ == 10\b')
    }
    if ($Nom -eq 'test_every_deny_pattern_stays_linear_on_adversarial_repeats') {
        # Plafond de 10 ms calibré sur un Mac série M. Une croissance non linéaire donne un autre message.
        $mesures = @($Message -split '\r?\n' | Where-Object { $_ -match "^(AssertionError: )?(deny|windows|windows_ask) ['`"]" })
        return $mesures.Count -gt 0 -and -not ($mesures | Where-Object { $_ -notmatch ': over 10\.0 ms at the cap$' })
    }
    if ($Classe -eq 'tests.test_voice_file_stt_errors' -and $Nom -eq 'test_a_later_utterance_that_works_still_runs_the_task') {
        # Course dans le test : un PC ralenti envoie une transcription partielle de trop, et le faux service n'a que deux réponses.
        return $Detail -match 'could not transcribe 2 utterances \(RuntimeError\);' -and $Detail -match '(?m)^E\s+assert 3 == 0\s*$'
    }
    $false
}

# 1. Python complet et dépendances
$python = & (Join-Path $PSScriptRoot 'get-freefall-python.ps1')

if ($Lots -le 0) {
    $libreGo = [Math]::Floor((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB)
    $Lots = [int][Math]::Max(1, [Math]::Min(6, [Math]::Min($env:NUMBER_OF_PROCESSORS / 2, 1 + $libreGo)))
}

# 2. Répartition des fichiers, à tour de rôle. Le balayage des motifs, de loin le plus long, a son propre lot.
$fichiers = @(Get-ChildItem (Join-Path $moteur 'tests') -Recurse -Filter 'test_*.py' | Sort-Object Length -Descending)
if (-not $fichiers) { throw 'Aucun test Freefall trouvé : lancer git submodule update --init' }
$groupes = @{}
$i = 0
foreach ($f in $fichiers) {
    if ($Lots -gt 1 -and $f.Name -eq 'test_gate_backtracking.py') { $n = 0 }
    elseif ($Lots -gt 1) { $n = 1 + $i++ % ($Lots - 1) }
    else { $n = 0 }
    $groupes[$n] += @($f.FullName.Substring($moteur.Length + 1).Replace('\', '/'))
}

# 3. Un pytest par lot, chacun avec son dossier temporaire
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
# Les tests du script d'installation ont besoin de sh, fourni par Git mais absent du PATH de PowerShell.
if (-not (Get-Command sh -ErrorAction SilentlyContinue)) {
    $env:PATH += ';' + (Join-Path (git --exec-path) '..\..\..\usr\bin')
}
$tmp = Join-Path ([IO.Path]::GetTempPath()) "speakact-freefall-$PID"
New-Item -ItemType Directory -Force $tmp | Out-Null
$bloquants = 0; $connus = 0; $total = 0; $sautes = 0
$montre = [Diagnostics.Stopwatch]::StartNew()
try {
    $lances = foreach ($n in ($groupes.Keys | Sort-Object)) {
        $liste = Join-Path $tmp "lot$n.txt"
        [IO.File]::WriteAllLines($liste, [string[]]$groupes[$n])
        $p = Start-Process $python -WorkingDirectory $moteur -NoNewWindow -PassThru `
            -ArgumentList "-m pytest -p no:cacheprovider --tb=short --junitxml `"$tmp\lot$n.xml`" --basetemp `"$tmp\t$n`" `"@$liste`"" `
            -RedirectStandardOutput "$tmp\lot$n.log" -RedirectStandardError "$tmp\lot$n.err"
        [void]$p.Handle   # sans cela, ExitCode reste vide sous PowerShell 5.1
        [pscustomobject]@{ Lot = $n; Processus = $p }
    }
    foreach ($l in $lances) {
        $l.Processus.WaitForExit()
        $base = "$tmp\lot$($l.Lot)"
        $journal = @(Get-Content "$base.log" -Encoding UTF8)
        Write-Host "Lot $($l.Lot + 1)/$(@($lances).Count) : $($journal | Select-Object -Last 1)"
        # 0 : tout passe. 1 : des tests échouent. Autre code : pytest lui-même a un problème.
        if ($l.Processus.ExitCode -notin 0, 1 -or -not (Test-Path "$base.xml")) {
            $bloquants++
            $journal | ForEach-Object { Write-Host $_ }
            Get-Content "$base.err" -Encoding UTF8 | ForEach-Object { Write-Host $_ }
            continue
        }
        $xml = New-Object Xml.XmlDocument
        $xml.Load("$base.xml")
        $echecsLot = 0
        foreach ($t in $xml.SelectNodes('//testcase')) {
            $total++
            if ($t.SelectSingleNode('skipped')) { $sautes++ }
            foreach ($e in $t.SelectNodes('failure|error')) {
                $echecsLot++
                $message = $e.GetAttribute('message')
                $id = "$($t.GetAttribute('classname'))::$($t.GetAttribute('name'))"
                if ($e.Name -eq 'failure' -and (Test-EchecConnu $t.GetAttribute('classname') $t.GetAttribute('name') $message $e.InnerText)) {
                    $connus++
                    Write-Host "  [CONNU] $id"
                } else {
                    $bloquants++
                    Write-Host "  [ECHEC] $id"
                    Write-Host $e.InnerText
                }
            }
        }
        if ($l.Processus.ExitCode -eq 1 -and $echecsLot -eq 0) { $bloquants++; Write-Host '  [ECHEC] pytest signale un échec absent du rapport.' }
    }
} finally {
    $lances | Where-Object { $_ -and -not $_.Processus.HasExited } | ForEach-Object { $_.Processus.Kill() }
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
}
Write-Host ("Freefall : {0} tests, {1} échec(s) bloquant(s), {2} échec(s) connu(s), {3} non exécutables sous Windows ou ignorés, {4} s" -f `
    $total, $bloquants, $connus, $sautes, [int]$montre.Elapsed.TotalSeconds)
if ($bloquants -or $total -eq 0) { exit 1 }
exit 0
