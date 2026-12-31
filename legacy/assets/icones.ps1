# Refait les fichiers d'icône à partir du dessin de la barre (classe Icone de skycraft.ps1). À relancer si ce dessin change.
. (Join-Path $PSScriptRoot '..\..\tests\legacy-harness.ps1'); Import-SkyCraft
function New-ImageIcone([int]$Taille) {
    $b = New-Object Drawing.Bitmap $Taille, $Taille; $g = [Drawing.Graphics]::FromImage($b)
    $c = $Taille * 64 / 51; [Icone]::Dessiner($g, -$c * 6.5 / 64, -$c * 6.5 / 64, $c, [Etat]::Pret, 0, 0)   # sans la marge
    $m = New-Object IO.MemoryStream; $b.Save($m, [Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $b.Dispose(); , $m.ToArray()
}
foreach ($t in 64, 256, 512, 1024) { [IO.File]::WriteAllBytes((Join-Path $PSScriptRoot "skycraft-$t.png"), (New-ImageIcone $t)) }
$tailles = 16, 20, 24, 32, 40, 48, 64, 128, 256; $images = @($tailles | ForEach-Object { , (New-ImageIcone $_) })
$m = New-Object IO.MemoryStream; $w = New-Object IO.BinaryWriter $m
$w.Write([uint16]0); $w.Write([uint16]1); $w.Write([uint16]$tailles.Count); $debut = 6 + 16 * $tailles.Count
for ($i = 0; $i -lt $tailles.Count; $i++) {
    $o = [byte]($tailles[$i] % 256); $w.Write($o); $w.Write($o); $w.Write([uint16]0); $w.Write([uint16]1); $w.Write([uint16]32)
    $w.Write([uint32]$images[$i].Length); $w.Write([uint32]$debut); $debut += $images[$i].Length
}
$images | ForEach-Object { $w.Write([byte[]]$_) }
[IO.File]::WriteAllBytes((Join-Path $PSScriptRoot 'skycraft.ico'), $m.ToArray())
