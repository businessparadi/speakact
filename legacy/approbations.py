"""Les deux seules commandes que le remplaçant accepte sans l'utilisateur (docs/10, D6 et D7) :

- installer un paquet dans le projet, après avoir demandé au registre officiel s'il existe et depuis quand ;
- supprimer des fichiers du projet nommés un par un, après une copie vérifiée. « annuler » les remet en place.

Une commande est acceptée seulement si elle est comprise en entier. Un signe inconnu, un joker, une variable, deux
commandes à la suite : on ne dit rien, et Claude Code attend l'utilisateur.
"""

import contextlib
import hashlib
import json
import os
import re
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

COPIES = Path(os.environ.get("LOCALAPPDATA", ".")) / "SpeakAct" / "autopilot-backups"
PLAFOND = 2 * 1024**3  # par mission
GARDE = 7 * 86400
TEMPS_MAX = 55  # secondes de copie : le hook doit répondre avant 90 s
PROTEGES = re.compile(r"(?:^|/)(?:\.git|\.claude|\.ssh|\.github|\.env[^/]*|CLAUDE(?:\.local)?\.md|[^/]*\.(?:pem|key|pfx|p12))(?:/|$)", re.IGNORECASE)
# Ce qui commande l'agent, l'éditeur ou git, ou porte un accès : le changer desserrerait ses propres limites.
COMMANDES = re.compile(
    r"(?:^|/)(?:\.git|\.claude|\.ssh|\.github|\.env[^/]*|\.opencode|opencode\.jsonc?|\.mcp\.json|CLAUDE\.local\.md|\.husky|\.vscode|"
    r"\.npmrc|\.pypirc|\.netrc|\.git-credentials|credentials\.json|id_(?:rsa|dsa|ecdsa|ed25519)|[^/]*\.(?:pem|key|pfx|p12))(?:/|$)", re.IGNORECASE,
)  # fmt: skip
PAQUET = r"(?:@[a-z0-9][\w.-]*/)?[A-Za-z0-9][\w.-]*"
CONNUS = {
    "npm": "react react-dom next vue svelte express axios lodash typescript eslint prettier vite webpack jest vitest tailwindcss zod dotenv chalk commander moment dayjs uuid cors mongoose prisma electron puppeteer playwright three rxjs redux socket.io nodemon postcss autoprefixer".split(),
    "pypi": "requests numpy pandas flask django fastapi pydantic scipy matplotlib pillow sqlalchemy pytest httpx uvicorn beautifulsoup4 selenium tensorflow torch transformers openai anthropic cryptography boto3 celery redis jinja2 click rich opencv-python scikit-learn".split(),
    "crates": "serde serde_json tokio rand clap anyhow thiserror reqwest regex log tracing hyper axum chrono syn quote libc futures itertools rayon".split(),
}


def reserve(relatif: str) -> bool:
    """Vrai si ce chemin du projet reste à l'utilisateur. Windows ignore un point ou une espace à la fin d'un nom, et « : » ouvre un flux caché."""
    noms = "/".join(n.rstrip(". ") for n in relatif.replace("\\", "/").split("/"))
    return ":" in noms or bool(COMMANDES.search(noms))


class Refus(Exception):
    """La raison, dite à l'utilisateur. Rien n'est accepté."""


def mots(commande: str, windows: bool) -> list[str]:
    """Découpe une commande simple. Tout ce qui a un sens spécial pour le terminal est refusé, même entre guillemets doubles."""
    if re.search(r"[\r\n;&|<>`$(){}*?\[\]~!^%#]", commande):
        raise Refus("commande trop complexe pour être vérifiée")
    if not windows and re.search(r"\\(?![\w. -])", commande.replace("\\\\", "")):
        raise Refus("commande trop complexe pour être vérifiée")
    sortie, reste = [], commande.strip()
    while reste:
        # Une barre inverse sans guillemets disparaît dans Bash : « rm a\b » supprimerait « ab ».
        m = re.match(r"""(?:"([^"]*)"|'([^']*)'|([^\s"']+))(?=\s|$)\s*""", reste)
        if not m or (m[3] and "\\" in m[3] and not windows) or (m[1] and "\\\\" in m[1]):
            raise Refus("commande trop complexe pour être vérifiée")
        sortie.append(next(x for x in m.groups() if x is not None))
        reste = reste[m.end() :]
    return sortie


def separer_cd(commande: str, ici: str, windows: bool) -> tuple[str, str]:
    """« cd dossier && commande » : Claude l'écrit souvent. Rend (commande, dossier)."""
    m = re.match(r"""\s*(?:cd|Set-Location)\s+("[^"]*"|'[^']*'|[^\s"';&]+)\s*(?:&&|;)\s*(.+)$""", commande, re.DOTALL)
    if not m:
        return commande, ici
    return m[2], os.path.join(ici, chemin_windows(mots(m[1], windows)[0]))


def chemin_windows(c: str) -> str:
    """/c/dev/x (Git Bash) → C:/dev/x."""
    m = re.match(r"^/([a-zA-Z])(/.*)?$", c)
    if m:
        return f"{m[1]}:{m[2] or '/'}"
    if c.startswith("/"):
        raise Refus("chemin hors du projet")
    return c


def dedans(chemin: str, projet: str) -> str | None:
    """Le chemin réel, s'il est strictement dans le projet. Un lien qui en sort n'y est pas."""
    vrai, base = os.path.realpath(chemin), os.path.realpath(projet)
    return vrai if os.path.normcase(vrai).startswith(os.path.normcase(base) + os.sep) else None


def dossier_du_projet(ici: str, projet: str) -> None:
    if os.path.normcase(os.path.realpath(ici)) != os.path.normcase(os.path.realpath(projet)) and not dedans(ici, projet):
        raise Refus("hors du dossier du projet")


# ---- D6 : installer un paquet


def lire_installation(commande: str, ici: str, projet: str, windows: bool) -> tuple[str, list[str]] | None:
    """(registre, paquets) si c'est une installation dans le projet. None si ce n'en est pas une."""
    if not re.search(r"\b(?:install|i|add|ci|get)\b", commande):
        return None
    commande, ici = separer_cd(commande, ici, windows)
    m = mots(commande, windows)
    dossier_du_projet(ici, projet)
    outil = m[0].replace("\\", "/")
    nom = re.sub(r"\.(?:exe|cmd)$", "", outil.rsplit("/", 1)[-1].lower())
    if nom.startswith("python") and m[1:3] == ["-m", "pip"]:
        m, nom = [m[0], *m[3:]], "pip"
    if nom == "uv" and m[1:2] == ["pip"]:
        raise Refus("installation hors du projet possible")
    formes = {
        "npm": ("npm", {"install", "i", "add", "ci"}, {"-D", "--save-dev", "-S", "--save", "-E", "--save-exact", "--no-audit", "--no-fund", "--legacy-peer-deps"}),
        "pnpm": ("npm", {"install", "i", "add"}, {"-D", "--save-dev", "-E", "--save-exact", "--frozen-lockfile"}),
        "yarn": ("npm", {"install", "add"}, {"-D", "--dev", "-E", "--exact", "--frozen-lockfile"}),
        "pip": ("pypi", {"install"}, {"-U", "--upgrade", "-q", "--quiet"}),
        "uv": ("pypi", {"add"}, {"--dev"}),
        "poetry": ("pypi", {"add"}, set()),
        "cargo": ("crates", {"add"}, {"--dev", "--build"}),
        "go": ("go", {"get"}, {"-u"}),
    }
    if nom not in formes or m[1] not in formes[nom][1]:
        return None
    registre, _, options = formes[nom]
    if "/" in outil and not dedans(os.path.join(ici, chemin_windows(outil)), projet):
        raise Refus("installation hors du projet")
    if nom == "pip" and "/" not in outil:
        raise Refus("pip hors d'un environnement du projet installerait pour tout le PC")
    paquets, suite = [], iter(m[2:])
    for x in suite:
        if nom == "pip" and x in ("-r", "--requirement"):
            f = next(suite, "")
            if not f or not dedans(os.path.join(ici, chemin_windows(f)), projet):
                raise Refus("liste de paquets hors du projet")
        elif x.startswith("-"):
            if x not in options:
                raise Refus(f"option non prévue : {x}")
        elif nom == "go" and re.fullmatch(r"[a-z0-9.-]+\.[a-z]+(?:/[\w.-]+)+(?:@[\w.-]+)?", x):
            paquets.append(x.split("@")[0])
        elif nom != "go" and (p := re.fullmatch(rf"({PAQUET})(?:\[[\w,]+\])?(?:(?:@|==|~=)[\w.-]+)?", x)) and not os.path.exists(os.path.join(ici, x)):
            paquets.append(p[1])
        else:
            raise Refus("paquet donné par une adresse ou un dossier")
    return registre, paquets


def distance(a: str, b: str) -> int:
    ligne = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        avant, ligne = ligne, [i]
        for j, y in enumerate(b, 1):
            ligne.append(min(avant[j] + 1, ligne[-1] + 1, avant[j - 1] + (x != y)))
    return ligne[-1]


def naissance(registre: str, nom: str) -> datetime:
    """La date de première publication. Seul le nom du paquet est envoyé au registre officiel."""
    adresse = {"npm": "https://registry.npmjs.org/", "pypi": "https://pypi.org/pypi/", "crates": "https://crates.io/api/v1/crates/"}[registre]
    r = urllib.request.Request(adresse + urllib.parse.quote(nom, safe="@") + ("/json" if registre == "pypi" else ""), headers={"User-Agent": "package-check/1.0"})
    with urllib.request.urlopen(r, timeout=8) as h:
        d = json.load(h)
    if registre == "npm":
        t = d["time"]["created"]
    elif registre == "crates":
        t = d["crate"]["created_at"]
    else:
        t = min(f["upload_time_iso_8601"] for v in d["releases"].values() for f in v)
    return datetime.fromisoformat(t.replace("Z", "+00:00"))


def examiner(registre: str, nom: str) -> str:
    """Un avertissement, ou une chaîne vide. N'empêche jamais l'installation (choix de l'utilisateur)."""
    court = nom.lower().replace("_", "-") if registre == "pypi" else nom.lower()
    connus = CONNUS.get(registre, [])
    if court not in connus:
        for c in connus:
            if len(c) > 3 and 0 < distance(court, c) <= (1 if len(c) < 7 else 2):
                return f"« {nom} » ressemble à « {c} » : vérifie que ce n'est pas un faux"
    if registre == "go":
        return ""
    try:
        age = (datetime.now(timezone.utc) - naissance(registre, nom)).days
    except urllib.error.HTTPError as exc:
        return f"« {nom} » n'existe pas dans le registre officiel" if exc.code == 404 else f"« {nom} » : registre injoignable, non vérifié"
    except (OSError, ValueError, KeyError, TypeError):
        return f"« {nom} » : registre injoignable, non vérifié"
    return f"« {nom} » a été publié il y a moins de 7 jours" if age < 7 else ""


def installation(commande: str, ici: str, projet: str, windows: bool) -> str | None:
    """La phrase pour l'utilisateur si l'installation est acceptée, avertissement en premier."""
    lue = lire_installation(commande, ici, projet, windows)
    if lue is None:
        return None
    registre, paquets = lue
    with ThreadPoolExecutor(8) as t:
        alertes = [a for a in t.map(lambda p: examiner(registre, p), paquets[:12]) if a]
    quoi = "Installer " + (", ".join(paquets) if paquets else "les paquets déjà prévus par le projet")
    return ("ATTENTION : " + " ; ".join(alertes) + ". " if alertes else "") + quoi


# ---- D7 : supprimer, après une copie


def lire_suppression(commande: str, ici: str, projet: str, windows: bool) -> tuple[str, list[Path]] | None:
    """(genre, cibles exactes) si c'est une suppression comprise en entier. None si ce n'en est pas une."""
    if not re.search(r"(?i)\b(?:rm|del|erase|rmdir|rd|unlink|Remove-Item|ri|restore|checkout)\b", commande):
        return None
    commande, ici = separer_cd(commande, ici, windows)
    m = mots(commande.replace("-Confirm:$false", ""), windows)
    dossier_du_projet(ici, projet)
    nom, suite, genre = m[0].lower(), m[1:], "supprimer"
    if nom == "git" and suite[:1] == ["rm"]:
        suite, permis = suite[1:], {"-r", "-f", "-rf", "-q", "--"}
    elif nom == "git" and suite[:1] == ["restore"]:
        genre, suite, permis = "rétablir", suite[1:], {"--"}
    elif nom == "git" and suite[:2] == ["checkout", "--"]:
        genre, suite, permis = "rétablir", suite[2:], set()
    elif nom in ("remove-item", "ri") or windows and nom in ("rm", "del", "erase", "rmdir", "rd"):
        permis = {"-recurse", "-force", "-path", "-literalpath", "-r", "-fo"}
    elif not windows and nom in ("rm", "rmdir", "unlink"):
        permis = {"-r", "-f", "-rf", "-fr", "-R", "-v", "--"}
    else:
        return None
    cibles = []
    for x in suite:
        if x.startswith("-"):
            if x not in permis and not (windows and x.lower() in permis):
                raise Refus(f"option non prévue : {x}")
            continue
        for bout in x.split(",") if windows and "," in x and not os.path.lexists(os.path.join(ici, x)) else [x]:
            brut = os.path.abspath(os.path.join(ici, chemin_windows(bout.strip())))
            vrai = dedans(brut, projet)
            if not vrai or os.path.normcase(vrai) != os.path.normcase(brut):
                raise Refus("cible hors du projet, ou lien vers ailleurs")
            relatif = os.path.relpath(vrai, os.path.realpath(projet)).replace(os.sep, "/")
            if PROTEGES.search(relatif) or reserve(relatif):
                raise Refus("fichier protégé (git, réglages, secrets)")
            if not os.path.lexists(vrai):
                raise Refus("une cible n'existe pas : impossible d'en faire une copie")
            cibles.append(Path(vrai))
    if not cibles:
        raise Refus("aucune cible nommée")
    return genre, cibles


def empreinte(f: Path) -> str:
    with f.open("rb") as h:
        return hashlib.file_digest(h, "sha256").hexdigest()


def copier(cibles: list[Path], projet: str, deja: int = 0, plafond: int = PLAFOND) -> tuple[str, int, int]:
    """Copie et relit chaque fichier. Rend (nom de la copie, nombre de fichiers, octets). Rien n'est gardé si un seul échoue."""
    fin, fichiers, dossiers, taille = time.monotonic() + TEMPS_MAX, [], [], 0
    for c in cibles:
        for f in (c, *(c.rglob("*") if c.is_dir() else ())):
            if f.is_symlink() or f.is_junction():
                raise Refus("un lien se trouve dans le dossier à supprimer")
            if f.name == ".git" or PROTEGES.search("/" + f.name):
                raise Refus("le dossier contient un fichier protégé (git, réglages, secrets)")
            if f.is_dir():
                dossiers.append(str(f))
            else:
                taille += f.stat().st_size
                fichiers.append(f)
            if deja + taille > plafond or time.monotonic() > fin:
                raise Refus("trop gros pour être copié avant")
    if shutil.disk_usage(COPIES.anchor or ".").free < taille + 1024**3:
        raise Refus("plus assez de place pour une copie")
    nom = time.strftime("%Y-%m-%d_%Hh%M%S") + f"_{time.time_ns() % 10**9:09d}"
    lieu = COPIES / nom
    lieu.mkdir(parents=True)
    try:
        liste = []
        for i, f in enumerate(fichiers):
            avant = empreinte(f)
            shutil.copy2(f, lieu / f"{i:06d}")
            if empreinte(lieu / f"{i:06d}") != avant or time.monotonic() > fin:
                raise Refus("la copie n'a pas pu être vérifiée")
            liste.append({"origine": str(f), "copie": f"{i:06d}", "sha256": avant})
        (lieu / "liste.json").write_text(json.dumps({"projet": os.path.realpath(projet), "t": time.time(), "dossiers": dossiers, "fichiers": liste}, ensure_ascii=False), encoding="utf-8")
    except (OSError, Refus):
        shutil.rmtree(lieu, ignore_errors=True)
        raise Refus("la copie n'a pas pu être vérifiée") from None
    return nom, len(fichiers), taille


def commande_exacte(genre: str, cibles: list[Path], projet: str, windows: bool) -> str:
    """La commande réécrite avec les chemins complets : ce qui est supprimé est exactement ce qui a été copié."""
    cite = (lambda c: "'" + str(c).replace("'", "''") + "'") if windows else (lambda c: "'" + str(c).replace("\\", "/").replace("'", "'\\''") + "'")
    noms = [cite(c) for c in cibles]
    if genre == "rétablir":
        return f"git -C {cite(Path(os.path.realpath(projet)))} restore -- {' '.join(noms)}"
    return f"Remove-Item -Recurse -Force -LiteralPath {','.join(noms)}" if windows else f"rm -rf -- {' '.join(noms)}"


def suppression(commande: str, ici: str, projet: str, windows: bool, deja: int = 0) -> dict | None:
    lue = lire_suppression(commande, ici, projet, windows)
    if lue is None:
        return None
    genre, cibles = lue
    menage()
    nom, nombre, taille = copier(cibles, projet, deja)
    noms = ", ".join(c.name for c in cibles[:4]) + ("…" if len(cibles) > 4 else "")
    return {"copie": nom, "taille": taille, "commande": commande_exacte(genre, cibles, projet, windows), "dit": f"{genre.capitalize()} {noms} ({nombre} fichier{'s' if nombre > 1 else ''}, copie gardée 7 jours)"}


def menage() -> None:
    for d in COPIES.glob("*_*"):
        with contextlib.suppress(OSError):
            if time.time() - d.stat().st_mtime > GARDE:
                shutil.rmtree(d, ignore_errors=True)


def annuler(nom: str) -> str:
    """Remet les fichiers à leur place. Un fichier changé depuis est d'abord mis de côté dans la copie."""
    if not re.fullmatch(r"[\w-]+", nom) or not (COPIES / nom / "liste.json").is_file():
        return "Cette copie n'existe plus."
    lieu = COPIES / nom
    d = json.loads((lieu / "liste.json").read_text(encoding="utf-8"))
    if any(not dedans(f["origine"], d["projet"]) for f in d["fichiers"]) or any(empreinte(lieu / f["copie"]) != f["sha256"] for f in d["fichiers"]):
        return "La copie a été abîmée : je n'ai rien remis."
    for x in d["dossiers"]:
        os.makedirs(x, exist_ok=True)
    for f in d["fichiers"]:
        o = Path(f["origine"])
        if o.is_file():
            if empreinte(o) == f["sha256"]:
                continue
            shutil.copy2(o, lieu / f"{f['copie']}-remplace")
        o.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(lieu / f["copie"], o)
        if empreinte(o) != f["sha256"]:
            return f"« {o.name} » n'a pas pu être remis correctement."
    return "ok"
