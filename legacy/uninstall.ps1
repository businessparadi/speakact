# SpeakAct (barre heritee de SkyCraft) - desinstalle tout ce que l'installation a pose.
# Depuis le dossier de SpeakAct (zip d'une version, decompresse) :
#   powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
# Pour garder le moteur Freefall (le programme officiel) et ne retirer que SpeakAct :
#   $env:FREEFALL_GARDER_MSI = '1'; powershell -ExecutionPolicy Bypass -File .\uninstall.ps1

function Uninstall-SkyCraft {
    $ErrorActionPreference = 'Stop'
    $Dir     = Join-Path $env:LOCALAPPDATA 'SkyCraft'
    $Keys    = Join-Path $env:APPDATA 'SkyCraft'
    $Cfg     = Join-Path $env:USERPROFILE '.config\freefall\config.toml'
    function Step($t) { Write-Host ''; Write-Host "> $t" -ForegroundColor Cyan }
    # F13 : n'arrete que NOTRE barre, decrite par son verrou (PID + heure de creation). Un PID reutilise par un autre
    # programme a une autre heure de creation : il n'est pas touche. Plus jamais de recherche dans la ligne de commande.
    function Stop-BarreSkyCraft([string]$Verrou) {
        if (-not (Test-Path -LiteralPath $Verrou)) { return $false }
        $lignes = @(Get-Content -LiteralPath $Verrou -ErrorAction SilentlyContinue)
        $id = 0; $ticks = 0L; $arrete = $false
        if ($lignes.Count -ge 2 -and [int]::TryParse("$($lignes[0])", [ref]$id) -and [long]::TryParse("$($lignes[1])", [ref]$ticks)) {
            $p = Get-Process -Id $id -ErrorAction SilentlyContinue
            $debut = $null; if ($p) { try { $debut = $p.StartTime.ToUniversalTime().Ticks } catch { } }
            if ($debut -eq $ticks) {
                Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
                $p.WaitForExit(5000) | Out-Null
                $arrete = $true
            }
        }
        Remove-Item -LiteralPath $Verrou -Force -ErrorAction SilentlyContinue
        return $arrete
    }
    # Le veilleur (SpeakAct eteint, il attend seulement la touche) s'arrete a ce signe.
    function Stop-Veilleur {
        $fin = $null; $m = $null
        if (-not [Threading.EventWaitHandle]::TryOpenExisting('Local\SpeakActVeilleurFin', [ref]$fin)) { return }
        $fin.Set() | Out-Null; $fin.Dispose()
        for ($i = 0; $i -lt 50 -and [Threading.Mutex]::TryOpenExisting('Local\SpeakActVeilleur', [ref]$m); $i++) { $m.Dispose(); Start-Sleep -Milliseconds 100 }
    }
    # Une barre toujours ouverte (ancienne version sans verrou) garde son mutex : on s'arrete en disant quoi faire.
    function Assert-AucuneBarre {
        $m = $null
        if ([Threading.Mutex]::TryOpenExisting('Local\SkyCraftCtrlEspace', [ref]$m)) {
            $m.Dispose()
            throw 'Une barre SpeakAct est encore ouverte. Ferme-la (ou ferme ta session Windows), puis relance.'
        }
    }

    Step 'Arret de SpeakAct'
    Stop-BarreSkyCraft (Join-Path $Dir 'barre.pid') | Out-Null; Stop-Veilleur
    Assert-AucuneBarre

    Step 'Raccourcis'
    foreach ($lnk in @(foreach ($n in 'SpeakAct.lnk', 'SkyCraft.lnk') { foreach ($d in 'Startup', 'Programs', 'Desktop') { Join-Path ([Environment]::GetFolderPath($d)) $n } })) {
        if (Test-Path $lnk) {
            $t = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk).Arguments
            if ($t -like '*SkyCraft*skycraft.ps1*') { Remove-Item $lnk -Force; Write-Host "  supprime : $lnk" }
        }
    }

    # Entree « Applications installees » posee par SkyCraft-Setup.exe
    Remove-Item 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\SkyCraft' -Recurse -Force -ErrorAction SilentlyContinue

    Step 'Reglages, historique des conversations et cles API chiffrees'
    foreach ($d in @($Dir, $Keys)) { if (Test-Path $d) { Remove-Item $d -Recurse -Force; Write-Host "  supprime : $d" } }

    if ((Test-Path $Cfg) -and ((Get-Content $Cfg -TotalCount 1) -like '*SkyCraft*')) {
        Remove-Item $Cfg -Force; Write-Host "  supprime : $Cfg"
    } elseif (Test-Path $Cfg) {
        Write-Host "  $Cfg n'a pas ete ecrit par install.ps1 : garde tel quel"
    }

    if ($env:FREEFALL_GARDER_MSI -eq '1') {
        Step 'Freefall (programme officiel) garde, comme demande'
    } else {
        $app = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
                               'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
                               'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue |
               Where-Object { $_.DisplayName -eq 'Freefall' -and $_.PSChildName -match '^\{[0-9A-Fa-f-]+\}$' } | Select-Object -First 1
        if ($app) {
            Step "Desinstallation de Freefall $($app.DisplayVersion) (accepte la demande de Windows)"
            $p = Start-Process msiexec.exe -ArgumentList @('/x', $app.PSChildName, '/qb', '/norestart') -Verb RunAs -Wait -PassThru
            if (@(0, 3010, 1605) -notcontains $p.ExitCode) { Write-Host "  msiexec a renvoye le code $($p.ExitCode)" -ForegroundColor Yellow }
        } else {
            Step 'Freefall (programme officiel) deja absent'
        }
    }
    Write-Host ''
    Write-Host 'Termine. Pense a supprimer ta cle API sur le site du fournisseur si tu ne t en sers plus.' -ForegroundColor Green
    Write-Host 'Modeles locaux : ils restent sur ton disque tant que tu ne desinstalles pas Ollama (Parametres Windows > Applications).' -ForegroundColor Gray
}

Uninstall-SkyCraft
