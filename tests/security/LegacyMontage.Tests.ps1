# Le montage vidéo : ce que l'IA qui écrit la feuille ne peut pas faire, et les calculs du monteur.

Describe 'Montage vidéo' {
    It 'comprend les demandes, refuse tout fichier hors du dossier choisi, calcule juste' {
        $l = @(& (& (Join-Path $PSScriptRoot '..\get-freefall-python.ps1')) -I -B -X utf8 (Join-Path $PSScriptRoot '..\montage.py') | ForEach-Object { ConvertFrom-Json $_ })
        $LASTEXITCODE | Should -Be 0
        $l.Count | Should -BeGreaterThan 20
        ($l | Where-Object { -not $_.ok } | ForEach-Object { "$($_.nom) : $($_.detail)" }) -join "`n" | Should -BeNullOrEmpty
    }
    It 'n''ouvre aucun port et ne lit aucune adresse trouvée dans un rush' {
        $dossier = Join-Path $PSScriptRoot '..\..\legacy'
        [IO.File]::ReadAllText((Join-Path $dossier 'concat.py')) | Should -Match '"--mcp", "headless"'
        foreach ($f in 'concat.py', 'voixoff.py', 'montage.py', 'realisateur.py') { [IO.File]::ReadAllText((Join-Path $dossier $f)) | Should -Not -Match 'shell=True|0\.0\.0\.0|\.bind\(' }
        [IO.File]::ReadAllText((Join-Path $dossier 'montage.py')) | Should -Match 'file,pipe,crypto,data'
    }
    It 'l''expert reste chez le même fournisseur que le modèle choisi, et peut être éteint' {
        . (Join-Path $PSScriptRoot '..\legacy-harness.ps1'); Import-SkyCraft
        [Reglages]::Expert('openrouter:deepseek/deepseek-v4-flash') | Should -BeNullOrEmpty
        [Reglages]::Expert('ollama:gemma') | Should -BeNullOrEmpty
        (Get-Content (Join-Path $PSScriptRoot '..\..\legacy\skycraft.ps1') -Raw -Encoding UTF8) | Should -Match 'expert\.txt'
    }
}
