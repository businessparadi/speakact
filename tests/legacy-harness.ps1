# Outils pour tester /legacy sans l'installer ni ouvrir la barre. À charger avec « . tests\legacy-harness.ps1 ».
# Le code testé est le vrai : il est lu dans les scripts, jamais recopié ici.

$env:SPEAKACT_LANGUE = 'fr'   # les tests lisent les phrases du code ; l'anglais a ses propres tests (LegacyLangue)
$script:dossierLegacy = Join-Path (Split-Path -Parent $PSScriptRoot) 'legacy'
$script:prives = [Reflection.BindingFlags]'Instance, Static, Public, NonPublic'

function Get-AstLegacy([string]$Fichier) {
    $jetons = $null; $erreurs = $null
    $ast = [Management.Automation.Language.Parser]::ParseFile((Join-Path $script:dossierLegacy $Fichier), [ref]$jetons, [ref]$erreurs)
    if ($erreurs) { throw "$Fichier : $($erreurs[0].Message)" }
    $ast
}

# Compile le C# contenu dans skycraft.ps1, sans exécuter le script.
function Import-SkyCraft {
    if ('SkyCraftBarre' -as [type]) { return }
    $codes = @((Get-AstLegacy 'skycraft.ps1').FindAll({ param($n)
        $n -is [Management.Automation.Language.StringConstantExpressionAst] -and
        $n.StringConstantType -eq 'SingleQuotedHereString' -and $n.Value -match 'class SkyCraftBarre\b' }, $true))
    if ($codes.Count -ne 1) { throw "skycraft.ps1 : un bloc C# attendu, $($codes.Count) trouvé(s)." }
    $references = 'System.Windows.Forms', 'System.Drawing', 'System.Security', 'System.Web.Extensions'
    Add-Type -AssemblyName $references
    Add-Type -ReferencedAssemblies $references -TypeDefinition $codes[0].Value
}

# Texte d'une fonction d'un script, même imbriquée : . ([scriptblock]::Create((Get-FonctionLegacy ...)))
function Get-FonctionLegacy([string]$Fichier, [string]$Nom) {
    $f = @((Get-AstLegacy $Fichier).FindAll({ param($n)
        $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $Nom }, $true))
    if ($f.Count -ne 1) { throw "$Fichier : une fonction $Nom attendue, $($f.Count) trouvée(s)." }
    $f[0].Extent.Text
}

# $Cible : un type (champ statique) ou un objet.
function Get-ChampPrive($Cible, [string]$Nom) {
    $type = if ($Cible -is [type]) { $Cible } else { $Cible.GetType() }
    $type.GetField($Nom, $script:prives).GetValue($Cible)
}
function Set-ChampPrive($Cible, [string]$Nom, $Valeur) {
    $type = if ($Cible -is [type]) { $Cible } else { $Cible.GetType() }
    $type.GetField($Nom, $script:prives).SetValue($Cible, $Valeur)
}
function Invoke-MethodePrivee($Objet, [string]$Nom, [object[]]$Parametres) {
    # .NET refuse les objets encore emballés par PowerShell.
    for ($i = 0; $i -lt $Parametres.Count; $i++) { $Parametres[$i] = $Parametres[$i].PSObject.BaseObject }
    $r = $Objet.GetType().GetMethod($Nom, $script:prives).Invoke($Objet, $Parametres)
    if ($null -ne $r) { $r }   # une méthode void ne doit rien ajouter à la sortie
}

# Compile un programme qui remplace le Python de Freefall. Il note ce qu'il reçoit à côté de lui et rejoue sortie.txt :
# une ligne finissant par « [y/N] » attend une réponse, la ligne ATTENDRE bloque, « CODE 3 » termine avec ce code.
function New-FauxMoteur([string]$Dossier) {
    New-Item -ItemType Directory -Force $Dossier | Out-Null
    $exe = Join-Path $Dossier 'faux-moteur.exe'
    Add-Type -OutputType ConsoleApplication -OutputAssembly $exe -TypeDefinition @'
using System; using System.IO; using System.Text; using System.Threading; using System.Collections;
static class FauxMoteur {
    static void Main(string[] args) {
        string d = AppDomain.CurrentDomain.BaseDirectory; UTF8Encoding utf8 = new UTF8Encoding(false);
        File.WriteAllText(Path.Combine(d, "arguments.txt"), string.Join("\0", args), utf8);
        StringBuilder noms = new StringBuilder();
        foreach (DictionaryEntry e in Environment.GetEnvironmentVariables()) noms.Append(e.Key).Append('\n');   // les noms, jamais les valeurs
        File.WriteAllText(Path.Combine(d, "environnement.txt"), noms.ToString(), utf8);
        StreamWriter o = new StreamWriter(Console.OpenStandardOutput(), utf8); o.AutoFlush = true;
        StreamReader i = new StreamReader(Console.OpenStandardInput(), utf8);
        File.WriteAllText(Path.Combine(d, "tache.txt"), i.ReadLine() ?? "", utf8);   // la tâche, en base64 sur la première ligne
        foreach (string l in File.ReadAllLines(Path.Combine(d, "sortie.txt"), utf8)) {
            if (l == "ATTENDRE") Thread.Sleep(60000);
            else if (l.StartsWith("JSONL ")) {   // comme le journal de Freefall : runs-dir\s1.jsonl, en clair pendant la tâche
                string rd = args[Array.IndexOf(args, "--runs-dir") + 1]; Directory.CreateDirectory(rd);
                File.AppendAllText(Path.Combine(rd, "s1.jsonl"), l.Substring(6) + "\n", utf8);
            }
            else if (l.StartsWith("CODE ")) { Thread.Sleep(300); Environment.Exit(int.Parse(l.Substring(5))); }
            else if (l.TrimEnd().EndsWith("[y/N]")) { o.Write(l); File.AppendAllText(Path.Combine(d, "entree.txt"), i.ReadLine() + "\n", utf8); }
            else o.WriteLine(l);
        }
        Thread.Sleep(300);   // laisse la barre lire les dernières lignes avant la fin du processus
    }
}
'@
    $exe
}

# Lance une tâche avec la vraie méthode SkyCraftBarre.Lancer et le faux moteur, puis rend ce qui a été envoyé et enregistré.
function Invoke-TacheLegacy {
    param(
        [Parameter(Mandatory)][string]$Dossier,
        [Parameter(Mandatory)][string]$Moteur,
        [Parameter(Mandatory)][string]$Tache,
        [string[]]$Sortie = @('result: ok'),
        [bool]$Reponse = $false,
        [bool]$Consentement = $true,
        [switch]$IgnorerPremiere,      # laisse la première question sans réponse (faux moteur seulement)
        [scriptblock]$SurQuestion,     # reçoit la barre quand une question est ouverte, à la place d'une réponse au clavier
        [switch]$Precharger,           # comme quand la barre s'ouvre, avant la tâche
        [string]$SpecAuPrechargement,  # modèle choisi à ce moment-là, s'il est différent
        [string]$Spec = 'openrouter:test/modele',
        [string]$Lanceur = (Join-Path $script:dossierLegacy 'lanceur.py'),
        [int]$DelaiSecondes = 20
    )
    $utf8 = New-Object Text.UTF8Encoding $false
    $dossierMoteur = Split-Path -Parent $Moteur
    New-Item -ItemType Directory -Force $Dossier | Out-Null
    Remove-Item (Join-Path $Dossier 'runs') -Recurse -Force -ErrorAction SilentlyContinue
    if ((Split-Path -Leaf $Moteur) -eq 'faux-moteur.exe') {
        Remove-Item (Join-Path $dossierMoteur '*.txt') -ErrorAction SilentlyContinue
        [IO.File]::WriteAllLines((Join-Path $dossierMoteur 'sortie.txt'), $Sortie, $utf8)
    }

    # Tout reste dans le dossier de test. Le cache de prix, récent, évite un appel réseau.
    [Reglages]::Dir = $Dossier
    Set-ChampPrive ([SkyCraftBarre]) 'Dir' $Dossier
    Set-ChampPrive ([SkyCraftBarre]) 'Lanceur' $Lanceur
    Set-ChampPrive ([Reglages]) 'CleDir' (Join-Path $Dossier 'cles')
    Set-ChampPrive ([Reglages]) 'AncienneCleDir' (Join-Path $Dossier 'anciennes-cles')
    [Reglages]::EcrireSpec($Spec)
    [IO.File]::WriteAllText((Join-Path $Dossier 'prix-cache.json'), '{}')
    [Memoire]::Charger()

    # Juste ce que Lancer et Fini utilisent, fenêtre hors de l'écran.
    $barre = New-Object SkyCraftBarre
    $bandeau = New-Object Bandeau
    $bandeau.Location = New-Object Drawing.Point -32000, -32000
    [void]$bandeau.Handle
    $minuteries = (New-Object Windows.Forms.Timer), (New-Object Windows.Forms.Timer)
    Set-ChampPrive $barre 'band' $bandeau
    Set-ChampPrive $barre 'lblConv' (New-Object Windows.Forms.Label)
    Set-ChampPrive $barre 'cacheTimer' $minuteries[0]
    Set-ChampPrive $barre 'tokTimer' $minuteries[1]
    # Remplace la fenêtre de consentement ; note chaque texte affiché.
    $consentements = New-Object Collections.Generic.List[string]
    Set-ChampPrive $barre 'Consentir' ([Func[string, string, bool]]{ param($tache, $texte) $consentements.Add($texte); $Consentement }.GetNewClosure())

    # USERPROFILE : Freefall y lit .config\freefall\config.toml ; le test ne doit pas lire celui de l'utilisateur.
    $avant = @{}
    foreach ($v in 'FREEFALL_PYTHON', 'OPENROUTER_API_KEY', 'USERPROFILE') { $avant[$v] = [Environment]::GetEnvironmentVariable($v) }
    try {
        $env:FREEFALL_PYTHON = $Moteur
        $env:OPENROUTER_API_KEY = 'fausse-cle'
        $env:USERPROFILE = $Dossier
        if ($IgnorerPremiere) { Set-ChampPrive $barre 'DelaiReponse' 500 }
        $pret = $null
        if ($Precharger) {
            if ($SpecAuPrechargement) { [Reglages]::EcrireSpec($SpecAuPrechargement) }
            Invoke-MethodePrivee $barre 'Precharger' @()
            $pret = Get-ChampPrive $barre 'pret'
            [Reglages]::EcrireSpec($Spec)
            # Chargé = plus aucun calcul pendant 0,6 s (une durée fixe ne suffit pas sur un PC occupé).
            $cpu = -1; $limite = [Diagnostics.Stopwatch]::StartNew()
            while ($pret -and -not $pret.HasExited -and $limite.Elapsed.TotalSeconds -lt 20) {
                Start-Sleep -Milliseconds 600; $pret.Refresh()
                $c = $pret.TotalProcessorTime.TotalMilliseconds
                if ($c -gt 100 -and $c -eq $cpu) { break }
                $cpu = $c
            }
        }
        $depart = [Diagnostics.Stopwatch]::StartNew(); $premiere = $null
        Invoke-MethodePrivee $barre 'Lancer' @($Tache)
        if (-not $Consentement -and $consentements.Count) {
            return [pscustomobject]@{ Demarre = $null -ne (Get-ChampPrive $barre 'proc'); Consentements = @($consentements) }
        }
        if ($null -eq (Get-ChampPrive $barre 'proc')) { throw "La tâche n'a pas démarré : $($bandeau.L2.Text)" }
        $idLance = (Get-ChampPrive $barre 'proc').Id
        $montre = [Diagnostics.Stopwatch]::StartNew()
        while ($null -ne (Get-ChampPrive $barre 'proc')) {
            if ($montre.Elapsed.TotalSeconds -gt $DelaiSecondes) { throw "Le moteur n'a pas fini en $DelaiSecondes s." }
            [Windows.Forms.Application]::DoEvents()
            if ($null -eq $premiere -and (Get-ChampPrive $barre 'enQuestion')) { $premiere = $depart.ElapsedMilliseconds }
            # Le faux moteur a reçu une première réponse : on répond normalement aux suivantes.
            if ($IgnorerPremiere) { $IgnorerPremiere = -not (Test-Path (Join-Path $dossierMoteur 'entree.txt')) }
            elseif ($SurQuestion -and (Get-ChampPrive $barre 'enQuestion')) { & $SurQuestion $barre }
            elseif (Get-ChampPrive $barre 'enQuestion') { Invoke-MethodePrivee $barre 'Repondre' @($Reponse) }
            Start-Sleep -Milliseconds 15
        }
    } finally {
        foreach ($v in $avant.Keys) { [Environment]::SetEnvironmentVariable($v, $avant[$v]) }
        Invoke-MethodePrivee $barre 'Relacher' @()
        $p = Get-ChampPrive $barre 'proc'
        if ($p) { $p.Kill(); $p.WaitForExit() }
        # Les derniers messages (dont Fini, qui ferme le journal) passent avant de détruire la fenêtre.
        $fin = [Diagnostics.Stopwatch]::StartNew()
        while ($null -ne (Get-ChampPrive $barre 'proc') -and $fin.Elapsed.TotalSeconds -lt 5) { [Windows.Forms.Application]::DoEvents(); Start-Sleep -Milliseconds 15 }
        $affiche = $bandeau.L1.Text + ' | ' + $bandeau.L2.Text
        $minuteries | ForEach-Object { $_.Dispose() }
        $bandeau.Dispose()
    }

    $lire = { param($nom) $f = Join-Path $dossierMoteur $nom; if (Test-Path $f) { [IO.File]::ReadAllText($f, $utf8) } else { '' } }
    [pscustomobject]@{
        Demarre       = $true
        Affiche       = $affiche
        PretUtilise   = $null -ne $pret -and $pret.Id -eq $idLance
        PretArrete    = $null -ne $pret -and $pret.HasExited
        PremiereMs    = $premiere
        Consentements = @($consentements)
        Tache         = $utf8.GetString([Convert]::FromBase64String((& $lire 'tache.txt')))
        Arguments     = (& $lire 'arguments.txt').Split([char]0)
        Entree        = (& $lire 'entree.txt').TrimEnd("`n").Split("`n")
        Environnement = (& $lire 'environnement.txt').TrimEnd("`n").Split("`n")
        Conversation  = [Memoire]::Courante
        Journal       = (Get-ChildItem (Join-Path $Dossier 'runs') -Filter *.dpapi | ForEach-Object { [Journal]::Lire($_.FullName) }) -join "`n"
    }
}
