"""Les gestes dictés mot pour mot, faits sans modèle ni image envoyée : cliquer sur un bouton par son nom, défiler, changer
d'onglet, taper un texte exact, copier, renommer. La place d'un bouton vient de Windows (UI Automation), jamais d'une
supposition.

Prudence d'abord : un bouton dont le nom peut engager l'utilisateur (envoyer, payer, supprimer, « OK »…), un nom porté par
deux boutons, un champ secret, ou le moindre doute rendent la main au modèle, qui passe par le garde-fou et la question.
Chaque geste est vérifié à l'écran. Un clic sans effet est dit, jamais recommencé.
"""

import ctypes
import difflib
import re
import time
from ctypes import wintypes

import cible
import reflexes as r

# Le lanceur les remplace par ses vrais contrôles. Sans eux, rien n'est permis.
sensible = lambda nom: True  # noqa: E731
secret = lambda texte: "contrôle absent"  # noqa: E731

GENRES = {
    "bouton": {"button"}, "button": {"button"}, "lien": {"link"}, "link": {"link"}, "onglet": {"tab"}, "tab": {"tab"}, "menu": {"menu", "button"},
    "champ": {"field"}, "field": {"field"}, "element": {"item"}, "case": {"checkbox"}, "checkbox": {"checkbox"}, "option": {"radio", "item"},
}  # fmt: skip
CLIC = re.compile(
    r.POLI + r"(?:clique[sz]?|cliquer|appuie[sz]?|appuyer|click|tap|press|selectionne[sz]?|select|choisi[st]?|choose)(?: (?:sur|on))?\s+"
    r"(?:(?:le|la|les|l|un|une|the)\s+)?(?:(bouton|button|lien|link|onglet|tab|menu|champ|field|element|case|option)\s+)?(?:(?:le|la|les|l|the|de|du|d)\s+)?(.{2,60}?)" + r.FIN
)
# Ces mots décrivent un endroit ou une touche, pas le nom d'un bouton.
PAS_UN_NOM = re.compile(r"\b(?:entree|enter|return|echap|escape|touche|key|espace|space|ctrl|control|alt|shift|premier|premiere|deuxieme|second|dernier|derniere|first|last|gauche|droite|haut|bas|left|right|ici|la bas|here|there|ca|cela|it|this|that|tout|all|et|puis|and|then|dans|avec|en cliquant)\b")
# Seuls, ces noms ne disent pas à quoi l'on consent : la fenêtre qui les porte peut supprimer ou payer.
FLOUS = re.compile(r"^(?:ok|oui|yes|non|no|continuer|continue|suivant|next|terminer|finish|done|accepter|j accepte|accept|agree|i agree|autoriser|allow|appliquer|apply|partager|share|suivre|follow|s abonner|subscribe|j aime|like|rejoindre|join|appeler|call|executer|run|start|demarrer|redemarrer|restart|activer|desactiver|enable|disable)$")

DEFILER = [
    (r"(?:descends|descend|defile|scroll)(?: (?:vers le bas|la page|down))*", -5),
    (r"(?:descends|descend|defile|scroll)(?: (?:vers le bas|down))? (?:un peu|a bit|a little)", -2),
    (r"(?:monte|remonte|scroll up)(?: (?:vers le haut|la page))*|defile vers le haut", 5),
    (r"(?:monte|remonte|scroll up) (?:un peu|a bit|a little)", 2),
    (r"(?:va |descends |descend |scroll )?(?:tout )?(?:en bas|a la fin)(?: de (?:la |cette )?page)?|(?:go|scroll) to the (?:bottom|end)", -99),
    (r"(?:va |monte |remonte |retourne |scroll )?(?:tout )?(?:en haut|au debut)(?: de (?:la |cette )?page)?|(?:go|scroll) to the top", 99),
]
CTRL, MAJ, ALT = 0x11, 0x10, 0x12
# geste : (phrases, touches, seulement dans un navigateur, ce qui est dit)
TOUCHES = {
    "nouvel onglet": (r"(?:ouvre |open )?(?:un |a )?(?:nouvel|nouveau|new) (?:onglet|tab)", (CTRL, 0x54), True, "Nouvel onglet ouvert."),
    "fermer onglet": (r"(?:ferme|close) (?:l |cet |this |the )?(?:onglet|tab)", (CTRL, 0x57), True, "Onglet fermé."),
    "rouvrir onglet": (r"(?:rouvre|reopen) (?:l |le |the )?(?:dernier |last )?(?:onglet|tab)(?: ferme)?", (CTRL, MAJ, 0x54), True, "Onglet rouvert."),
    "onglet suivant": (r"(?:passe a |va a |go to )?(?:l |the )?(?:onglet suivant|next tab)", (CTRL, 0x09), True, "Onglet suivant."),
    "onglet précédent": (r"(?:passe a |va a |go to )?(?:l |the )?(?:onglet precedent|previous tab)", (CTRL, MAJ, 0x09), True, "Onglet précédent."),
    "retour": (r"(?:reviens|retourne|va) en arriere|(?:la )?page (?:precedente|d avant)|go back|previous page", (ALT, 0x25), True, "Page précédente."),
    "avancer": (r"(?:la )?page suivante|go forward|next page", (ALT, 0x27), True, "Page suivante."),
    "actualiser": (r"(?:actualise|recharge|rafraichis)(?: (?:la|cette) page)?|(?:refresh|reload)(?: (?:the|this) page)?", (0x74,), True, "Page actualisée."),
    "zoom avant": (r"(?:zoome|zoom in|agrandis le texte)(?: (?:la|cette) page)?", (CTRL, 0xBB), True, "Page agrandie."),
    "zoom arrière": (r"(?:dezoome|zoom out|reduis le texte)(?: (?:la|cette) page)?", (CTRL, 0xBD), True, "Page réduite."),
    "tout sélectionner": (r"(?:selectionne|select) (?:tout|all|everything)", (CTRL, 0x41), False, "Tout est sélectionné."),
    "copier": (r"(?:copie|copy)(?: (?:ca|le texte|la selection|this|it))?", (CTRL, 0x43), False, "Copié."),
}  # fmt: skip

ECRIRE = re.compile(r"^\s*(?:(?:speak\s?act|ok|alors|et|puis|s'il te plaît|please)[\s,]+)*(tape[sz]?|taper|type|écri[st]|écrire|write)\s*:?\s+(.+?)\s*$", re.IGNORECASE | re.DOTALL)
GUILLEMETS = re.compile(r"^[«\"“]\s*(.+?)\s*[»\"”]\.?$", re.DOTALL)
# Demande de rédiger, ou texte suivi d'une autre consigne : c'est au modèle.
A_REDIGER = re.compile(
    r"^(?:une?|des|du|de|les?|la|l'|mon|ma|mes|ton|ta|tes|son|sa|ses|cette|ces|ce|à|au|aux|en|dans|sur|pour|avec|que|comment|pourquoi|quand|quel\w*|quelque\w*|plus|moins|moi|lui|leur|nous|me|te|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|tout\w*|\d+|"
    r"an?|the|my|your|some|to|in|on|how|why|what|me|him|her|them|two|three|four|five)\b|"
    r"(?:\bet|\bpuis|\band|\bthen|,)\s+(?:clique|ouvre|appuie|ferme|va|enregistre|envoie|valide|tape|descends|cherche|copie|colle|click|open|press|close|go|save|send|search|copy|paste)\w*\b|"
    r"\b(?:dans|sur|in|on|into)\s+(?:le|la|l'|the|ce|cette)\b", re.IGNORECASE,
)  # fmt: skip
RENOMMER = re.compile(r"^\s*(?:dans ce dossier[\s,]+|ici[\s,]+)?(?:renomme[sz]?|rename)\s+(?:(?:le|la|l'|the)\s*)?(?:(?:fichier|dossier|file|folder)\s+)?[«\"]?(.{1,60}?)[»\"]?\s+(?:en|to|as)\s+[«\"]?([^\\/:*?\"<>|]{1,60}?)[»\"]?\s*[.!]?\s*$", re.IGNORECASE)
DOSSIER = re.compile(r"^\s*(?:dans ce dossier[\s,]+|ici[\s,]+)?(?:crée[sz]?|créer|fais|create|make)\s+(?:ici\s+|here\s+)?(?:un|a)\s+(?:nouveau\s+|new\s+)?(?:dossier|folder)\s+(?:ici\s+|here\s+)?(?:(?:qui s'appelle|appelé|nommé|called|named)\s+)?[«\"]?([^\\/:*?\"<>|]{1,60}?)[»\"]?\s*[.!]?\s*$", re.IGNORECASE)


def comprendre(phrase: str) -> tuple[str, object] | None:
    """La phrase entière est l'un de ces gestes, ou None."""
    p = phrase.strip().replace("’", "'")
    if m := RENOMMER.match(p):
        return "renommer", (m[1].strip(), m[2].strip())
    if m := DOSSIER.match(p):
        return "dossier", m[1].strip()
    if m := ECRIRE.match(p):
        cite = GUILLEMETS.match(m[2])
        texte = cite[1] if cite else m[2]
        if "\n" in texte or not cite and A_REDIGER.search(texte):
            return None
        # La dictée ajoute un point final : il n'est pas dans le texte demandé, sauf entre guillemets.
        return "taper", texte if cite or texte.count(".") != 1 else texte.rstrip(". ")
    t = r.simple(p)
    for motif, crans in DEFILER:
        if re.fullmatch(r.POLI + f"(?:{motif})" + r.FIN, t):
            return "defiler", crans
    for nom, (motif, *_) in TOUCHES.items():
        if re.fullmatch(r.POLI + f"(?:{motif})" + r.FIN, t):
            return "touches", nom
    m = CLIC.fullmatch(t)
    if m and not PAS_UN_NOM.search(m[2]):
        apres = re.fullmatch(r"(.{2,}) (button|link|tab|menu|field|checkbox)", m[2])  # l'anglais met le genre à la fin
        return "cliquer", (apres[2], apres[1]) if apres and not m[1] else (m[1] or "", m[2])
    return None


def trouver(genre: str, nom: str, vus: list) -> tuple[str, str, int, int] | None:
    """Le seul élément qui porte ce nom. Deux endroits différents : None, on ne devine pas."""
    permis = GENRES.get(genre)
    noms = [(r.simple(v[1]), v) for v in vus if v[1] and "(disabled)" not in v[0] and v[0] != "text" and (permis is None or v[0] in permis)]
    mots = f" {nom} "
    niveaux = (
        [v for n, v in noms if n == nom],
        [v for n, v in noms if n.startswith(nom + " ")],
        [v for n, v in noms if mots in f" {n} " and len(n) <= 3 * len(nom) + 10],
        [v for n, v in noms if len(nom) >= 5 and difflib.SequenceMatcher(None, n, nom).ratio() >= 0.84],
    )
    for trouves in niveaux:
        places: list = []
        for v in trouves:  # un lien et le texte qu'il contient sont au même endroit
            if not any(abs(v[2] - q[2]) <= 14 and abs(v[3] - q[3]) <= 14 for q in places):
                places.append(v)
        if places:
            return places[0] if len(places) == 1 else None
    return None


def photo(cadre: tuple[int, int, int, int] | None = None):
    """Une petite image gardée en mémoire un instant, seulement pour voir si quelque chose a changé. Rien n'est envoyé."""
    from PIL import ImageGrab

    return ImageGrab.grab(cadre, all_screens=True).convert("L").resize((320, 200))


def change(avant, cadre=None) -> bool:
    from PIL import ImageChops

    d = ImageChops.difference(avant, photo(cadre)).resize((40, 25))
    return d.getextrema()[1] >= 6


def rectangle(h) -> tuple[int, int, int, int]:
    c = wintypes.RECT()
    ctypes.WinDLL("user32").GetWindowRect(wintypes.HWND(h), ctypes.byref(c))
    return c.left, c.top, c.right, c.bottom


def souris(x: int, y: int, clic: bool = True) -> None:
    r.u.SetCursorPos(x, y)
    if clic:
        time.sleep(0.12)
        r.u.mouse_event(2, 0, 0, 0, 0)
        time.sleep(0.03)
        r.u.mouse_event(4, 0, 0, 0, 0)


def devant() -> dict | None:
    """La fenêtre de l'utilisateur qui a le clavier. Juste après un ordre, la barre met un instant à disparaître."""
    trouvee: list = []

    def prete() -> bool:
        f = next((f for f in r.fenetres() if not r.u.IsIconic(f["h"])), None)
        trouvee[:] = [f] if f and r.u.GetForegroundWindow() == f["h"] else []
        return bool(trouvee)

    if r.attendre(prete, 0.6):
        return trouvee[0]
    f = next((f for f in r.fenetres() if not r.u.IsIconic(f["h"])), None)
    return f if f and r.avoir_le_clavier(f["h"]) else None


def champ_actif() -> dict | None:
    for _ in range(4):
        if vue := cible.au_clavier():
            return vue if vue["role"] in cible.SAISIES | {"AXSearchField"} else None
        time.sleep(0.15)
    return None


def cliquer(genre: str, nom: str) -> tuple[str, str]:
    f = devant()
    if f is None or sensible(nom) or sensible(f["titre"]) or FLOUS.match(nom):
        return "", ""
    v = trouver(genre, nom, cible.elements())
    if v is None or sensible(v[1]) or FLOUS.match(r.simple(v[1])):
        return "", ""
    _, vrai, x, y = v
    # L'écran a pu bouger depuis la lecture : ce qui est sous ce point est relu juste avant.
    dessous = cible.sous_le_point(x, y)
    noms = " ".join(str(a) for k, a in (dessous or {}).items() if k != "role")
    if not dessous or r.simple(vrai) not in r.simple(noms) or sensible(noms):
        return "", ""
    souris(x, y, clic=False)
    time.sleep(0.2)  # le survol change parfois la couleur : ce n'est pas encore un effet
    avant, titre = photo(), f["titre"]
    souris(x, y)
    vu = lambda: change(avant) or (r.fenetres() or [f])[0]["titre"] != titre  # noqa: E731
    if r.attendre(vu, 2.5):
        time.sleep(0.3)
        return "done", f"J'ai cliqué sur « {vrai[:50]} »."
    return "asked", f"J'ai cliqué sur « {vrai[:50]} », mais rien n'a changé à l'écran."


def defiler(crans: int) -> tuple[str, str]:
    f = devant()
    if f is None:
        return "", ""
    g, h, d, b = cadre = rectangle(f["h"])
    souris((g + d) // 2, (h + b) // 2, clic=False)
    sens, bougé = (120 if crans > 0 else -120), False
    for _ in range(40 if abs(crans) == 99 else 1):
        avant = photo(cadre)
        for _ in range(12 if abs(crans) == 99 else abs(crans)):
            r.u.mouse_event(0x0800, 0, 0, sens, 0)
            time.sleep(0.015)
        if not r.attendre(lambda: change(avant, cadre), 0.7):  # noqa: B023
            break
        bougé = True
        time.sleep(0.12)
    fin = "en haut" if crans > 0 else "en bas"
    if not bougé:
        return "done", f"La page est déjà tout {fin}, ou ne défile pas."
    return "done", f"C'est tout {fin}." if abs(crans) == 99 else "C'est fait."


def touches(nom: str) -> tuple[str, str]:
    _, combinaison, web, dit = TOUCHES[nom]
    f = devant()
    if f is None or web and f["programme"] not in r.NAVIGATEURS:
        return "", ""
    if nom == "copier":
        avant = r.u.GetClipboardSequenceNumber()
        r.raccourci(*combinaison)
        fait = r.attendre(lambda: r.u.GetClipboardSequenceNumber() != avant, 1.5)
        return ("done", dit) if fait else ("asked", "Rien n'est sélectionné : je n'ai rien copié.")
    image, titre = photo(), f["titre"]
    r.raccourci(*combinaison)
    fait = r.attendre(lambda: change(image) or (r.fenetres() or [f])[0]["titre"] != titre, 2.5)
    return ("done", dit) if fait else ("asked", "Je l'ai demandé, mais rien n'a changé à l'écran.")


def taper(texte: str) -> tuple[str, str]:
    if raison := secret(texte):
        return ("asked", "Je ne tape jamais un numéro de carte ni de compte : écris-le toi-même.") if "number" in raison else ("", "")
    f = devant()
    if f is None or champ_actif() is None:  # aucun champ, ou un mot de passe
        return "", ""
    image = photo()
    r.taper(texte)
    return ("done", "C'est écrit.") if r.attendre(lambda: change(image), 1.5) else ("asked", "J'ai tapé le texte, mais je ne le vois pas à l'écran.")


def dossier_ouvert(f: dict):
    """Le dossier que montre l'Explorateur de devant, demandé à Windows et non lu dans son titre."""
    import json
    import subprocess
    from pathlib import Path

    code = (
        "[Console]::OutputEncoding=[Text.Encoding]::UTF8;$t=$null;foreach($w in (New-Object -ComObject Shell.Application).Windows()){"
        f"if($w.HWND -eq {int(f['h'])}){{$t=@($t)+$w.Document.Folder.Self.Path}}}};ConvertTo-Json -Compress @($t|?{{$_}})"
    )
    s = subprocess.run(["powershell", "-NoProfile", "-Command", code], capture_output=True, stdin=subprocess.DEVNULL, creationflags=0x08000000, timeout=15)
    chemins = [Path(c) for c in json.loads(s.stdout.decode("utf-8", "replace") or "[]") if c]
    nom = r.simple(re.split(r" [-–—] ", f["titre"])[0])
    bons = [c for c in chemins if c.is_dir() and (len(chemins) == 1 or nom.startswith(r.simple(c.name)))]
    return bons[0] if len(bons) == 1 else None


INTERDITS = re.compile(r"^(?:con|prn|aux|nul|com\d|lpt\d)$", re.IGNORECASE)


def fichiers(action: str, valeur) -> tuple[str, str]:
    """Renommer ou créer, seulement dans le dossier ouvert devant. Rien n'est jamais écrasé."""
    f = devant()
    ici = dossier_ouvert(f) if f and f["programme"] == "explorer" else None
    neuf = valeur if action == "dossier" else valeur[1]
    if ici is None or INTERDITS.match(neuf) or neuf.strip(". ") != neuf:
        return "", ""
    if action == "dossier":
        cible_ = ici / neuf
        if cible_.exists():
            return "asked", f"« {neuf} » existe déjà ici."
        cible_.mkdir()
        return ("done", f"Le dossier « {neuf} » est créé.") if cible_.is_dir() else ("", "")
    voulu = r.simple(valeur[0])
    trouves = [x for x in ici.iterdir() if voulu in (r.simple(x.name), r.simple(x.stem))]
    if len(trouves) != 1:
        return ("asked", f"Je vois {len(trouves)} fichiers « {valeur[0]} » ici. Donne-moi le nom complet.") if trouves else ("", "")
    ancien = trouves[0]
    fin = "" if ancien.is_dir() or neuf.lower().endswith(ancien.suffix.lower()) else ancien.suffix  # le type du fichier ne change pas
    cible_ = ici / (neuf + fin)
    if cible_.exists():
        return "asked", f"« {cible_.name} » existe déjà : je n'ai rien changé."
    ancien.rename(cible_)
    return ("done", f"« {ancien.name} » s'appelle maintenant « {cible_.name} ».") if cible_.exists() and not ancien.exists() else ("", "")


def faire(action: str, valeur) -> tuple[str, str]:
    """Comme reflexes.faire : (« done » | « asked » | «  », phrase). Vide : le modèle essaie."""
    if action == "cliquer":
        return cliquer(*valeur)
    if action == "defiler":
        return defiler(valeur)
    if action == "touches":
        return touches(valeur)
    if action == "taper":
        return taper(valeur)
    return fichiers(action, valeur)
