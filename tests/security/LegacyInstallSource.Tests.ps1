# F8 : install.ps1 n'installe que des fichiers posés à côté de lui. Il ne télécharge jamais SkyCraft depuis la
# branche main (ce qui s'y trouve à ce moment-là), et aucun document ne propose de le télécharger et l'exécuter d'un coup.

BeforeAll {
    $legacy = Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'legacy'
    $ps = [IO.File]::ReadAllText((Join-Path $legacy 'install.ps1'))
}

Describe 'F8 : installation depuis des fichiers locaux seulement' {
    It 'install.ps1 ne cite plus raw.githubusercontent.com' {
        $ps | Should -Not -Match 'raw\.githubusercontent\.com'
    }

    It 'install.ps1 seul, sans les fichiers de SkyCraft, s''arrête avant tout téléchargement' {
        $seul = Join-Path $TestDrive 'seul'
        New-Item -ItemType Directory -Force $seul | Out-Null
        Copy-Item (Join-Path $legacy 'install.ps1') $seul
        $script = Join-Path $seul 'install.ps1'
        # Faux réseau et faux msiexec : s'ils sont appelés, le test le voit et rien ne part.
        $commande = "function Invoke-WebRequest { Write-Output 'RESEAU-APPELE'; throw 'reseau interdit' }; " +
            "function Start-Process { Write-Output 'PROCESSUS-LANCE'; throw 'interdit' }; " +
            "try { & '$script' } catch { Write-Output ('ERREUR: ' + `$_.Exception.Message) }"
        $sortie = (powershell -NoProfile -NonInteractive -Command $commande | Out-String)
        $sortie | Should -Not -Match 'RESEAU-APPELE|PROCESSUS-LANCE'
        $sortie | Should -Match 'ERREUR: .*install\.ps1'
    }
}
