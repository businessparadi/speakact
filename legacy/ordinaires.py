"""Les commandes de tous les jours que le remplaçant accepte sans l'utilisateur (accord du 2026-12-28) :

tests, compilation, vérification du code, lecture de git, et commit local. Seulement dans le projet de la mission.

Même règle que approbations.py : une commande est acceptée si chacun de ses mots est compris. Sinon Refus ou None, et
l'agent attend. « git push », publier, déployer et changer l'historique n'y sont pas, même cachés dans un script du projet.
Limite connue : un test exécute le code du projet, que l'agent a pu écrire.
"""

import json
import os
import re
from pathlib import Path

from approbations import Refus, chemin_windows, dedans

NU = r"[\w@%+=:,./^~%s-]+"  # un mot sans guillemets : rien que le terminal interprète
SECRET = re.compile(r"(?:^|/)(?:\.git|\.ssh|\.env(?!\.(?:example|sample|template)$)[^/]*|\.netrc|\.pypirc|\.git-credentials|credentials\.json|id_(?:rsa|dsa|ecdsa|ed25519)|[^/]*\.(?:pem|key|pfx|p12))(?:/|$)", re.IGNORECASE)
# Ce qui sort du PC, ou touche des données : un script qui en contient n'est plus un simple test.
SORTIE = re.compile(
    r"\b(?:push|publish|deploy\w*|vercel|netlify|firebase|wrangler|surge|gh-pages|heroku|flyctl|railway|supabase|twine|kubectl|terraform|"
    r"aws|gcloud|scp|rsync|ssh|s?ftp|curl|wget|i(?:rm|wr|ex)|Invoke-(?:WebRequest|RestMethod|Expression)|sendmail|migrate|seed|"
    r"no-verify|reset --hard|clean -\w*[fdx]|Set-ExecutionPolicy|reg add|runas|sudo)\b|\bgh (?:pr|release|repo|api)\b",
    re.IGNORECASE,
)
SCRIPT = re.compile(r"(?:tests?|build|lint|type-?check|check|format|fmt|compile|coverage|unit|e2e|verify|validate)(?:[:._-][\w:.-]+)?")
OUTILS_NODE = {"tsc", "vue-tsc", "eslint", "prettier", "biome", "stylelint", "vitest", "jest", "mocha", "vite build", "next build", "next lint", "astro check", "astro build", "playwright test", "svelte-check", "tsup", "rollup", "esbuild", "webpack"}  # fmt: skip
OUTILS_PYTHON = {"pytest", "unittest", "ruff", "mypy", "pyright", "black", "isort", "flake8", "compileall", "tox", "nox"}
SOUS_COMMANDES = {
    "cargo": {"test", "build", "check", "clippy", "fmt", "nextest"},
    "go": {"test", "build", "vet", "fmt"},
    "dotnet": {"test", "build", "format"},
    "mvn": {"test", "compile", "verify"},
    "gradle": {"test", "build", "check", "lint", "assemble"},
    "flutter": {"test", "analyze"},
    "dart": {"test", "analyze", "format"},
    "deno": {"test", "check", "lint", "fmt"},
}
GIT_LIRE = {"status", "diff", "log", "show", "blame", "rev-parse", "ls-files", "describe", "shortlog", "merge-base", "cat-file"}
GIT_REFUS = re.compile(r"--(?:o(?!neline|thers)|ext|textc|no-ind|exe|upl|filt)|-O")  # git accepte un nom d'option coupé
LIRE = {"ls", "dir", "pwd", "cat", "type", "head", "tail", "wc", "grep", "rg", "tree", "file", "stat", "which", "echo", "sort", "uniq",
        "get-childitem", "gci", "get-content", "gc", "select-string", "sls", "test-path", "get-location", "select-object", "resolve-path", "measure-object"}  # fmt: skip

# sort et uniq savent aussi écrire un fichier ou lancer un programme : seulement les options qui trient.
TRIER = re.compile(r"-[bdfghiMnRrVuzs]+|-k[\w.,]*|-t.?|-(?:Unique|Descending|Property)", re.IGNORECASE | re.ASCII)

# « echo "exit=$?" » en fin de ligne : l'agent affiche si la commande a réussi. C'est un nombre, il ne peut rien lancer.
CODE_BASH = re.compile(r"""(?:;|&&|\n)\s*echo[ ]+(?:"[\w =:.-]*\$\?[\w =:.-]*"|\$\?)\s*\Z""", re.ASCII)
CODE_POWERSHELL = re.compile(
    r"""(?:;|\n)\s*(?:(?:echo|Write-Output|Write-Host)[ ]+)?(?:"[\w =:.-]*\$LASTEXITCODE(?:[ =.-][\w =:.-]*)?"|\$LASTEXITCODE|\('[\w =:.-]*' \+ \$LASTEXITCODE\))\s*\Z""", re.ASCII | re.IGNORECASE
)


def decouper(commande: str, windows: bool) -> list[tuple[bool, list[str]]]:
    """Les commandes simples d'une ligne : (reçoit la sortie de la précédente, mots). Refus si un signe n'est pas compris."""
    if "\x00" in commande:
        raise Refus("commande trop complexe pour être vérifiée")
    simples, mot, i, blocs = [(False, [])], None, 0, []
    muet = r"2>(?:&1|\$null)(?=[\s;]|$)" if windows else r"2>\s?(?:&1|/dev/null)(?=[\s;]|$)"
    while i < len(commande):
        reste = commande[i:]
        # Claude Code écrit ses messages de commit dans un bloc : Bash y prend le texte tel quel. Lu seulement hors des guillemets.
        if mot is None and not windows and (m := re.match(r"(?:-F|--file)[ =]?-[ ]+<<[ ]?'(\w+)'([^\n'\"]*)\n(?:(.*?)\n)??\1(?=\n|$)", reste, re.DOTALL)):
            blocs.append(m[3] or "")
            commande = f"{commande[:i]}\x00{len(blocs) - 1}\x00{m[2]}{reste[m.end() :]}"
            continue
        if m := re.match(r"\x00(\d+)\x00", reste):
            mot = "--message=" + blocs[int(m[1])]
        elif mot is None and not windows and (m := re.match(r"\"\$\(cat <<[ ]?'(\w+)'\n(.*?)\n\1\n\s*\)\"", reste, re.DOTALL)):
            mot = m[2]
        elif mot is None and (m := re.match(muet, reste)):
            pass
        elif m := re.match(r"[ \t]*(?:&&|;|\|(?!\|)|\r?\n)\s*|[ \t]+", reste):
            if mot is not None:
                simples[-1][1].append(mot)
                mot = None
            if signe := m[0].strip(" \t"):
                simples.append((signe.startswith("|"), []))
        elif m := re.match(r"'([^']*)'", reste):
            if windows and re.search("[\u2018\u2019\u201a\u201b]", m[1]):
                raise Refus("guillemets ambigus")
            mot = (mot or "") + m[1]
        elif m := re.match(r'"([^"]*)"', reste):
            if re.search("[$`]" + ("|[\u201c\u201d\u201e]" if windows else r"|\\(?=[\\\n]|$)|!"), m[1]):
                raise Refus("commande trop complexe pour être vérifiée")
            mot = (mot or "") + m[1]
        elif m := re.match(NU.replace("%s", r"\\" if windows else ""), reste):
            if mot is None and m[0][0] in "~@":
                raise Refus("commande trop complexe pour être vérifiée")
            mot = (mot or "") + m[0]
        else:
            raise Refus("commande trop complexe pour être vérifiée")
        i += len(m[0])
    if mot is not None:
        simples[-1][1].append(mot)
    if any(recoit and not m for recoit, m in simples):
        raise Refus("commande trop complexe pour être vérifiée")
    return [(recoit, m) for recoit, m in simples if m]


def chemins_surs(args: list[str], ici: str, projet: str) -> None:
    """Aucun argument ne désigne un endroit hors du projet, ni un fichier de secrets."""
    for a in args:
        for v in {a, a.split("=", 1)[-1], a.rsplit(":", 1)[-1] if not re.match(r"[A-Za-z]:", a) else a, re.sub(r"^-[A-Za-z]", "", a)}:
            p = v.replace("\\", "/")
            if SECRET.search(p):
                raise Refus("fichier de secrets")
            if (p.startswith("/") or re.match(r"[A-Za-z]:", p) or ".." in p.split("/")) and not dans(p, ici, projet):
                raise Refus("hors du dossier du projet")


def dans(chemin: str, ici: str, projet: str) -> bool:
    vrai = os.path.realpath(os.path.join(ici, chemin_windows(chemin)))
    return os.path.normcase(vrai) == os.path.normcase(os.path.realpath(projet)) or dedans(vrai, projet) is not None


def lire_fichier(f: str) -> str:
    try:
        return Path(f).read_text(encoding="utf-8", errors="replace")[:400_000]
    except OSError:
        raise Refus("script introuvable") from None


def script_npm(nom: str, ici: str, vus: set[str]) -> None:
    """Le script existe, et ni lui ni ceux qu'il appelle ne sortent du PC."""
    try:
        scripts = json.loads(lire_fichier(os.path.join(ici, "package.json"))).get("scripts") or {}
    except (ValueError, AttributeError):
        raise Refus("package.json illisible") from None
    if nom not in scripts:
        raise Refus(f"le script « {nom} » n'existe pas")
    for n in (f"pre{nom}", nom, f"post{nom}"):
        contenu = scripts.get(n)
        if contenu is None or n in vus:
            continue
        vus.add(n)
        if SORTIE.search(str(contenu)) or SORTIE.search(n):
            raise Refus(f"le script « {n} » fait plus que tester ou compiler")
        for m in re.finditer(r"\b(?:npm|pnpm|yarn|bun)(?: run)? ([\w:.-]+)", str(contenu)):
            if m[1] in scripts:
                script_npm(m[1], ici, vus)


def git(args: list[str], ici: str, projet: str) -> str | None:
    if args[:1] == ["-C"] and len(args) > 2:
        if not dans(args[1], ici, projet):
            raise Refus("hors du dossier du projet")
        ici, args = os.path.join(ici, chemin_windows(args[1])), args[2:]
    if not args:
        return None
    nom, suite = args[0], args[1:]
    if nom in GIT_LIRE:
        if any(GIT_REFUS.match(a) for a in suite):
            raise Refus("option de git non prévue")
        chemins_surs(suite, ici, projet)
        return "lire"
    if nom == "branch" and all(a in {"-a", "-v", "-vv", "-r", "--list", "--show-current", "--all"} for a in suite):
        return "lire"
    if (nom, *suite[:1]) in {("remote", "-v"), ("stash", "list"), ("tag", "--list"), ("tag", "-l")} and len(suite) == 1:
        return "lire"
    if nom == "add":
        if not suite or any(a.startswith("-") and a not in {"-A", "--all", "-u", "-v", "--"} for a in suite):
            raise Refus("option de git non prévue")
        chemins_surs(suite, ici, projet)
        secret_oublie(projet)
        return "commit"
    if nom == "commit":
        attend_texte = message = False
        for a in suite:
            if attend_texte:
                attend_texte = False
            elif a == "--message" or re.fullmatch(r"-[qas]*m", a):
                attend_texte = message = True
            elif a.startswith("--message="):
                message = True
            elif a not in {"--all", "--quiet", "--signoff"} and not re.fullmatch(r"-[qas]+", a):
                raise Refus("option de commit non prévue")
        if not message or attend_texte:
            raise Refus("commit sans message")
        secret_oublie(projet)
        return "commit"
    return None


def secret_oublie(projet: str) -> None:
    """Un fichier de secrets à la racine, que .gitignore ne cite pas, partirait dans le commit."""
    try:
        ignores = {x.strip().strip("/") for x in Path(projet, ".gitignore").read_text(encoding="utf-8", errors="replace").splitlines()}
    except OSError:
        ignores = set()
    for f in os.listdir(projet):
        if f != ".git" and SECRET.search(f) and not ignores & {f, ".env*", "*" + os.path.splitext(f)[1]} and not (f.startswith(".env.") and ".env.*" in ignores):
            raise Refus(f"« {f} » contient peut-être des secrets et n'est pas dans .gitignore")


def une(m: list[str], ici: str, projet: str) -> str | None:
    """« test », « commit » ou « lire » si la commande simple est comprise. None si elle n'est pas de ce genre."""
    outil, args = m[0].replace("\\", "/"), m[1:]
    nom = re.sub(r"\.(?:exe|cmd|bat)$", "", outil.rsplit("/", 1)[-1].lower())
    if "/" in outil and not dans(outil, ici, projet):
        raise Refus("programme hors du projet")
    if nom == "git" and "/" not in outil:
        return git(args, ici, projet)
    chemins_surs(args, ici, projet)
    if any(re.fullmatch(r"--watch(?:=.*)?|--watchAll|--ui|--script-shell.*|--prefix.*|--basetemp.*|--global|-g", a) for a in args):
        return None
    if nom not in LIRE and any(re.search(r'[&|<>"%\n]', a) or re.match(r"--?(?:tool)?exec\b", a) for a in args):
        raise Refus("commande trop complexe pour être vérifiée")  # les programmes .cmd de Windows relisent leurs arguments
    premier = args[0] if args else ""
    if nom in {"npm", "pnpm", "yarn", "bun"}:
        if nom == "bun" and premier == "test":
            return "test"
        if premier in {"run", "run-script"} and len(args) > 1:
            premier, apres = args[1], args[2:]
        elif premier in {"test", "t"} or nom in {"yarn", "pnpm"} and SCRIPT.fullmatch(premier):
            premier, apres = "test" if premier == "t" else premier, args[1:]
        else:
            return None
        if not SCRIPT.fullmatch(premier):
            return None
        if apres and apres[0] != "--" and any(a not in {"--silent", "-s", "--if-present"} for a in apres):
            return None
        script_npm(premier, ici, set())
        return "test"
    if nom in {"npx", "bunx"} or (nom in {"pnpm", "yarn"} and premier == "exec"):
        reste = [a for a in (args if nom in {"npx", "bunx"} else args[1:]) if a != "--no-install"]
        if not reste or not ({reste[0], " ".join(reste[:2])} & OUTILS_NODE):
            return None
        if not any(Path(d, "node_modules", ".bin", reste[0]).exists() for d in (ici, projet)):
            raise Refus(f"« {reste[0]} » n'est pas installé dans le projet : il serait téléchargé")
        return "test"
    if re.fullmatch(r"python[\d.]*|py", nom) and premier == "-m" and len(args) > 1:
        return "test" if args[1] in OUTILS_PYTHON else None
    if nom in OUTILS_PYTHON - {"unittest", "compileall"}:
        return "test"
    if nom in {"gradlew", "mvnw"}:
        nom = {"gradlew": "gradle", "mvnw": "mvn"}[nom]
    if nom in SOUS_COMMANDES:
        cibles = [a for a in args if not a.startswith("-")] if nom in {"gradle", "mvn"} else [premier]
        return "test" if cibles and all(c.split(":")[-1] in SOUS_COMMANDES[nom] for c in cibles) else None
    if nom == "make":
        if len(args) != 1 or not SCRIPT.fullmatch(premier):
            return None
        regle = re.search(rf"^{re.escape(premier)}\s*:.*(?:\n(?:[\t ].*)?)*", lire_fichier(os.path.join(ici, "Makefile")), re.MULTILINE)
        if not regle or SORTIE.search(regle[0]):
            raise Refus("cette cible du Makefile fait plus que tester ou compiler")
        return "test"
    fichier = None
    if nom in {"powershell", "pwsh"}:
        bas = [a.lower() for a in args]
        if "-file" in bas and all(a in {"-noprofile", "-executionpolicy", "bypass", "-noninteractive"} for a in bas[: bas.index("-file")]):
            fichier = args[bas.index("-file") + 1] if len(args) > bas.index("-file") + 1 else None
    elif nom in {"bash", "sh"} and premier and not premier.startswith("-"):
        fichier = premier
    elif re.search(r"\.(?:sh|ps1)$", outil) and "/" in outil:
        fichier = outil
    if fichier:
        if not SCRIPT.fullmatch(re.sub(r"\.(?:sh|ps1)$", "", os.path.basename(fichier.replace("\\", "/")))) or not dans(fichier, ici, projet):
            return None
        if SORTIE.search(lire_fichier(os.path.join(ici, chemin_windows(fichier.replace("\\", "/"))))):
            raise Refus("ce script fait plus que tester ou compiler")
        return "test"
    if nom in LIRE and "/" not in outil:
        if any(re.match(r"--(?:pre|output|hostname-bin|compress-program)\b|-o$", a) for a in args):
            return None
        if nom == "sort" and any(a.startswith("-") and not TRIER.fullmatch(a) for a in args) or nom == "uniq" and sum(not a.startswith("-") for a in args) > 1:
            return None
        if nom == "file" and any(re.match(r"-\w*C|--compile", a) for a in args):
            return None
        return "lire"
    if args in (["--version"], ["-v"], ["-V"], ["version"]) and "/" not in outil:
        return "lire"
    return None


def ordinaire(commande: str, ici: str, projet: str, windows: bool) -> str | None:
    """« test », « commit » ou « lire » si toute la ligne est ordinaire, le plus fort l'emporte. None sinon."""
    if not dans(ici, ici, projet):
        raise Refus("hors du dossier du projet")
    genres = set()
    # Pris dans des guillemets ouverts, le morceau retiré laisse un guillemet seul : decouper refuse alors la ligne.
    for recoit, m in decouper((CODE_POWERSHELL if windows else CODE_BASH).sub("", commande), windows):
        if recoit and m[0].lower() not in LIRE:
            return None  # la sortie ne va que vers un affichage, jamais vers un programme qui l'exécuterait
        if m[0] in {"cd", "Set-Location"} and len(m) == 2:
            if not dans(m[1].replace("\\", "/"), ici, projet):
                raise Refus("hors du dossier du projet")
            ici = os.path.join(ici, chemin_windows(m[1].replace("\\", "/")))
            genres.add("lire")
            continue
        g = une(m, ici, projet)
        if g is None:
            return None
        genres.add(g)
    return next((g for g in ("commit", "test", "lire") if g in genres), None)
