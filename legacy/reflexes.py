"""Les gestes que SpeakAct fait seul, sans modèle ni image : ouvrir, fermer, réduire, agrandir une application, passer à
une autre, régler le son. Chaque geste vise une fenêtre précise et est vérifié. Une phrase qui n'est pas exactement l'un
d'eux est laissée au modèle.

Fermer demande à la fenêtre de se fermer, comme sa croix : l'application propose elle-même d'enregistrer.
"""

import contextlib
import ctypes
import difflib
import json
import os
import re
import subprocess
import time
import unicodedata
import urllib.parse
from ctypes import wintypes
from pathlib import Path

u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
k.OpenProcess.restype = ctypes.c_void_p
u.GetForegroundWindow.restype = wintypes.HWND
u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
u.SetForegroundWindow.argtypes = [wintypes.HWND]
u.FindWindowW.restype = wintypes.HWND
# Le chemin complet : Windows cherche d'abord dans le dossier courant, où n'importe qui peut avoir posé un faux.
POWERSHELL = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), r"System32\WindowsPowerShell\v1.0\powershell.exe")

# Le même programme sous ses noms français, anglais, et comme la voix l'entend.
NOMS = [
    {"bloc notes", "bloc note", "block notes", "block note", "bloc mote", "bloc mot", "notepad", "notes windows"},
    {"calculatrice", "calculette", "calculator", "calc", "calculatorapp"},
    {"parametres", "reglages windows", "settings", "systemsettings"},
    {"explorateur", "explorateur de fichiers", "mes fichiers", "file explorer", "explorer"},
    {"chrome", "google chrome"},
    {"edge", "microsoft edge", "msedge"},
    {"paint", "mspaint"},
    {"terminal", "terminal windows", "windows terminal", "windowsterminal"},
    {"word", "winword", "microsoft word"},
    {"excel", "microsoft excel"},
    {"powerpoint", "powerpnt", "microsoft powerpoint"},
    {"vs code", "visual studio code", "vscode", "code"},
    {"gestionnaire des taches", "task manager", "taskmgr"},
    {"concat", "contact", "con cat", "conquat", "contacte", "conkat"},  # le logiciel de montage, comme la voix l'entend
]
POLI = r"(?:(?:s il te plait|stp|please|peux tu|tu peux|est ce que tu peux|can you|could you|ok|alors|maintenant|now|speakact)\s+)*"
ARTICLE = r"(?:(?:le|la|les|l|mon|ma|mes|un|une|the|my|l application|application|l appli|appli|app|le logiciel|logiciel|le programme|programme|software|la page|page|la fenetre|fenetre|window)\s+)*"
FIN = r"(?:\s+(?:s il te plait|stp|please|maintenant|now|merci|window))*$"
VERBES = [
    ("agrandir", r"(?:agrandi[st]?|agrandir|maximise[rz]?|maximize)"),
    ("reduire", r"(?:redui[st]?|reduire|minimise[rz]?|minimize)"),
    ("ouvrir", r"(?:ouvre[sz]?|ouvrir|lance[sz]?|lancer|demarre[sz]?|open|launch|start)"),
    ("fermer", r"(?:ferme[sz]?|ferment|fermer|quitte[sz]?|close|quit)"),
    ("aller", r"(?:passe (?:a|sur)|va (?:sur|a|dans)|reviens (?:a|sur)|bascule (?:sur|vers)|switch (?:back )?to|go (?:back )?to)"),
]
SON = [
    (r"(?:coupe|coupe[rz]) le son|mute|mute the sound", 0xAD, 1, "Son coupé ou remis."),
    (r"(?:remets|remet|remettre) le son|unmute", 0xAD, 1, "Son coupé ou remis."),
    (r"(?:monte|augmente)[rz]? le (?:son|volume)|volume up|turn (?:it|the volume) up", 0xAF, 5, "Son monté."),
    (r"(?:baisse|diminue)[rz]? le (?:son|volume)|volume down|turn (?:it|the volume) down", 0xAE, 5, "Son baissé."),
    (r"(?:mets? le )?(?:son|volume) (?:au )?(?:maximum|max|a fond)|max(?:imum)? volume", 0xAF, 50, "Son au maximum."),
]

# Les pages de réglages de Windows. Les ouvrir ne change rien.
PAGES = {
    "sound": "son|audio|volume|sound", "bluetooth": "bluetooth", "network-wifi": "wi ?fi", "network": "reseau|internet|network",
    "display": "affichage|ecran|display", "personalization-background": "fond d ecran|arriere plan|wallpaper|background",
    "notifications": "notifications?", "batterysaver": "batterie|battery", "powersleep": "veille|alimentation|power|sleep",
    "storagesense": "stockage|storage", "appsfeatures": "applications?|apps", "mousetouchpad": "souris|mouse",
    "printers": "imprimantes?|printers?", "windowsupdate": "mises? a jour|windows update|updates?", "dateandtime": "date|heure|date et heure|time",
    "privacy-microphone": "micro|microphone", "easeofaccess-display": "accessibilite|accessibility",
}  # fmt: skip

# Les sites que l'on nomme sans leur adresse. Une application installée du même nom passe avant.
SITES = {
    "youtube": "www.youtube.com", "google": "www.google.com", "gmail": "mail.google.com", "google maps": "www.google.com/maps",
    "maps": "www.google.com/maps", "google drive": "drive.google.com", "drive": "drive.google.com", "google docs": "docs.google.com",
    "wikipedia": "fr.wikipedia.org", "facebook": "www.facebook.com", "instagram": "www.instagram.com", "tiktok": "www.tiktok.com",
    "twitter": "x.com", "linkedin": "www.linkedin.com", "whatsapp web": "web.whatsapp.com", "whatsapp": "web.whatsapp.com",
    "github": "github.com", "netflix": "www.netflix.com", "amazon": "www.amazon.fr", "twitch": "www.twitch.tv", "reddit": "www.reddit.com",
    "chatgpt": "chatgpt.com", "claude": "claude.ai", "canva": "www.canva.com", "notion": "www.notion.so", "spotify": "open.spotify.com",
    "deepl": "www.deepl.com/translator", "google traduction": "translate.google.com",
}  # fmt: skip
RECHERCHES = {
    "google": "www.google.com/search?q=", "youtube": "www.youtube.com/results?search_query=", "wikipedia": "fr.wikipedia.org/w/index.php?search=",
    "google maps": "www.google.com/maps/search/", "maps": "www.google.com/maps/search/", "la carte": "www.google.com/maps/search/",
    "amazon": "www.amazon.fr/s?k=", "github": "github.com/search?q=", "internet": "www.google.com/search?q=", "le web": "www.google.com/search?q=",
}  # fmt: skip
NAVIGATEURS = {"chrome", "msedge", "firefox", "brave", "opera", "vivaldi"}
FICHIERS = {"txt", "pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "zip", "exe", "png", "jpg", "jpeg", "mp3", "mp4", "mov", "py", "js", "md", "json", "csv", "html"}
AVANT = r"^\s*(?:(?:speak\s?act|ok|alors|please|stp|peux[- ]tu|tu peux|can you)[\s,]+)*"


def page_web(phrase: str) -> tuple[str, str] | None:
    """« ouvre lemonde.fr », « cherche recette de ndolé sur YouTube » -> (adresse, ce qu'on en dit). Rien d'autre."""
    p = phrase.strip().rstrip(".!? ").replace("’", "'")
    m = re.match(AVANT + r"(?:re)?(?:cherche[sz]?|chercher|trouve[sz]?|search(?: for)?|look up|find)(?:[- ]moi)?\s+(.{2,120}?)\s+(?:sur|dans|on)\s+([\w' ]{3,16})$", p, re.IGNORECASE)
    if m and simple(m[2]) in RECHERCHES:
        quoi = re.sub(r"^(?:l'article|la page|une? vid[ée]os?|des vid[ée]os?|des? infos?|des informations)\s+(?:sur|de|du|à propos de)\s+", "", m[1].strip(" «»\""), flags=re.IGNORECASE)
        if simple(m[2]) == "wikipedia":  # le titre d'un article n'a pas d'article défini : « Mont Cameroun » s'ouvre directement
            quoi = re.sub(r"^(?:le |la |les |l')", "", quoi, flags=re.IGNORECASE)
        return "https://" + RECHERCHES[simple(m[2])] + urllib.parse.quote_plus(quoi), f"Recherche ouverte : {quoi}"
    m = re.match(AVANT + r"(?:ouvre[sz]?|ouvrir|va(?:s)?(?: sur)?|affiche|open|go to)\s+(?:(?:le|la|the)\s+)?(?:(?:site|page|website)\s+)?(?:de\s+)?(\S+(?:\s+(?:point|dot)\s+\S+)*)$", p, re.IGNORECASE)
    if m:
        a = re.sub(r"\s+(?:point|dot)\s+", ".", m[1], flags=re.IGNORECASE)
        a = re.sub(r"^https?://", "", a, flags=re.IGNORECASE)
        d = re.fullmatch(r"((?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+([a-z]{2,12}))(/[\w./%~+-]*)?", a, re.IGNORECASE)
        if d and d[2].lower() not in FICHIERS:
            return "https://" + a, f"{d[1]} est ouvert."
    return None


class _Touche(ctypes.Structure):
    _fields_ = [("vk", wintypes.WORD), ("code", wintypes.WORD), ("etat", wintypes.DWORD), ("t", wintypes.DWORD), ("x", ctypes.c_size_t)]


class _Entree(ctypes.Structure):
    _fields_ = [("genre", wintypes.DWORD), ("touche", _Touche), ("reste", ctypes.c_ulonglong)]


def taper(texte: str) -> None:
    unites = texte.encode("utf-16-le")
    e = [_Entree(1, _Touche(0, int.from_bytes(unites[i : i + 2], "little"), 4 | haut, 0, 0), 0) for i in range(0, len(unites), 2) for haut in (0, 2)]
    u.SendInput(len(e), (_Entree * len(e))(*e), ctypes.sizeof(_Entree))


def raccourci(*touches: int) -> None:
    for t in touches:
        u.keybd_event(t, 0, 0, 0)
    for t in reversed(touches):
        u.keybd_event(t, 0, 2, 0)


def ouvrir_page(adresse: str) -> bool:
    """Dans un nouvel onglet du navigateur qu'on regarde, sinon dans le navigateur par défaut. Fait quand il est devant, a
    le clavier et montre une autre page."""
    vues = fenetres()
    avant = {f["h"]: f["titre"] for f in vues}
    if vues and vues[0]["programme"] in NAVIGATEURS and not u.IsIconic(vues[0]["h"]) and avoir_le_clavier(vues[0]["h"]):
        raccourci(0x11, 0x54)  # Ctrl+T
        time.sleep(0.5)
        taper(adresse)
        time.sleep(0.15)
        raccourci(0x0D)
        time.sleep(0.8)  # « Nouvel onglet » n'est pas encore la page
        avant[vues[0]["h"]] = fenetres()[0]["titre"] if "onglet" in simple(fenetres()[0]["titre"]) or "new tab" in simple(fenetres()[0]["titre"]) else avant[vues[0]["h"]]
    else:
        os.startfile(adresse)
    ou: list = []

    def changee() -> bool:
        ou[:] = [f["h"] for f in fenetres()[:3] if f["programme"] in NAVIGATEURS and avant.get(f["h"]) != f["titre"]]
        return bool(ou)

    return attendre(changee, 12) and avoir_le_clavier(ou[0])


def page_de_reglages(t: str) -> str | None:
    """« Ouvre les paramètres de Windows à la page Son », « ouvre les réglages du Bluetooth » -> la page."""
    m = re.fullmatch(
        POLI + r"(?:ouvre[sz]?|ouvrir|va dans|affiche|montre|open|show)(?: moi)? (?:les |the )?(?:parametres?|reglages?|settings)(?: (?:de |du )?windows)?"
        r"(?: (?:a la page|page|a|de la|de l|des|du|de|sur|for|to))?(?: (?:le|la|les|l|the))? (.{2,30}?)" + FIN, t,
    ) or re.fullmatch(POLI + r"(?:open|show|go to)(?: me)? (?:the |my )?(.{2,30}?) settings" + FIN, t)  # « open sound settings »  # fmt: skip
    return next((p for p, mots in PAGES.items() if m and re.fullmatch(mots, m[1])), None)


def simple(texte: str) -> str:
    t = unicodedata.normalize("NFD", texte.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9+#]+", " ", t).split())


def noms_de(nom: str) -> set[str]:
    return next((g for g in NOMS if nom in g), {nom})


def comprendre(phrase: str) -> tuple[str, str] | None:
    """« Ferme le bloc-notes. » -> ("fermer", "bloc notes"). None si ce n'est pas exactement un geste connu."""
    if page_web(phrase):
        return "page", phrase
    t = simple(phrase)
    for motif, *_ in SON:
        if re.fullmatch(POLI + f"(?:{motif})" + FIN, t):
            return "son", motif
    if page := page_de_reglages(t):
        return "reglages", page
    m = re.fullmatch(POLI + r"(?:mets?|passe) " + ARTICLE + r"(.+?) en (?:plein ecran|grand)" + FIN, t)
    if m:
        return "agrandir", m[1]
    m = re.fullmatch(POLI + r"(?:make|put) " + ARTICLE + r"(.+?) (?:in )?full ?screen" + FIN, t)
    if m:
        return "agrandir", m[1]
    for action, verbe in VERBES:
        m = re.fullmatch(POLI + verbe + r"\s+" + ARTICLE + r"(.{2,40}?)" + FIN, t)
        # « ouvre le bloc-notes et écris… », « ferme l'onglet notes » : ce n'est pas une application.
        if m and not re.search(r"\b(?:et|puis|and|then|onglets?|tab|fichier|file|document|dossier|folder|dans|in|sur|on|with|avec|site|lien|link|page)\b", m[1]):
            return action, m[1]
    return None


def decouper(phrase: str) -> tuple[str, str]:
    """Sépare le premier geste du reste : « ouvre X et écris Y » -> ("ouvre X", "écris Y")."""
    m = re.match(r"(.+?)\s*(?:,\s*(?:puis|et|then|and)?|\bet\b|\bpuis\b|\bthen\b|\band\b)\s+(.+)$", phrase.strip(), re.IGNORECASE | re.DOTALL)
    return (m[1], m[2]) if m else (phrase, "")


def lieu(phrase: str) -> str | None:
    """« Calcule 128 fois 7 avec la calculatrice » -> "calculatrice" : l'application où travailler, si elle est connue."""
    m = re.search(r"\b(?:avec|dans|sur|with|in|on|using)\s+" + ARTICLE + r"([a-z0-9 ]{3,30}?)" + FIN, simple(phrase))
    return m[1] if m and any(m[1] in g for g in NOMS) else None


def fenetres() -> list[dict]:
    """Les fenêtres de l'utilisateur, de l'avant vers l'arrière. Celles de SpeakAct n'y sont pas."""
    d, liste = ctypes.WinDLL("dwmapi"), []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def voir(h, _):
        if not u.IsWindowVisible(h) or u.GetWindowLongW(h, -20) & 0x80:
            return True
        cachee, protegee, pid = wintypes.DWORD(), wintypes.DWORD(), wintypes.DWORD()
        d.DwmGetWindowAttribute(h, 14, ctypes.byref(cachee), 4)
        u.GetWindowDisplayAffinity(h, ctypes.byref(protegee))
        titre = ctypes.create_unicode_buffer(300)
        u.GetWindowTextW(h, titre, 300)
        if cachee.value or protegee.value or not titre.value or titre.value == "Program Manager":
            return True
        u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        nom, taille = ctypes.create_unicode_buffer(260), wintypes.DWORD(260)
        p = k.OpenProcess(0x1000, False, pid.value)
        if p:
            k.QueryFullProcessImageNameW(ctypes.c_void_p(p), 0, nom, ctypes.byref(taille))
            k.CloseHandle(ctypes.c_void_p(p))
        programme = simple(nom.value.rpartition("\\")[2].removesuffix(".exe"))
        liste.append({"h": h, "programme": programme, "titre": titre.value})
        return True

    u.EnumWindows(voir, 0)
    return liste


def correspond(f: dict, nom: str) -> bool:
    noms = noms_de(nom)
    if f["programme"] in noms:
        return True
    # Les applications du Store ont toutes le même programme : seul leur titre dit laquelle c'est.
    fin = simple(re.split(r" [-–—|] ", f["titre"])[-1])
    if f["programme"] == "applicationframehost" or f["programme"] not in {n for g in NOMS for n in g}:
        return fin in noms or f["programme"].startswith(nom.replace(" ", ""))
    return False


def cache() -> Path:
    return Path(os.environ.get("LOCALAPPDATA", ".")) / "SkyCraft" / "applications.json"


def applications(rafraichir: bool = False) -> dict[str, str]:
    """Nom simple -> identifiant du menu Démarrer. Gardé un jour : la lecture prend une seconde."""
    c = cache()
    with contextlib.suppress(OSError, ValueError):
        if not rafraichir and time.time() - c.stat().st_mtime < 86400:
            return json.loads(c.read_text(encoding="utf-8"))
    r = subprocess.run(
        [POWERSHELL, "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-StartApps | ConvertTo-Json -Compress"],
        capture_output=True, stdin=subprocess.DEVNULL, creationflags=0x08000000, timeout=20,
    )  # fmt: skip
    vues = json.loads(r.stdout.decode("utf-8", "replace") or "[]")
    apps = {simple(a["Name"]): a["AppID"] for a in vues if a.get("AppID")}
    with contextlib.suppress(OSError):
        c.write_text(json.dumps(apps), encoding="utf-8")
    return apps


def trouver_application(nom: str, apps: dict[str, str]) -> str | None:
    for n in noms_de(nom):
        if n in apps:
            return apps[n]
    if len(nom) < 4:
        return None
    # Un nom mal entendu (« crome ») : seulement s'il ressemble nettement à une seule application.
    proches = difflib.get_close_matches(nom, list(apps), n=2, cutoff=0.8)
    if len(proches) == 1:
        return apps[proches[0]]
    debut = [a for a in apps if a.split()[0] == nom or a.endswith(" " + nom)]
    return apps[debut[0]] if len(debut) == 1 else None


def attendre(vrai, secondes: float) -> bool:
    fin = time.monotonic() + secondes
    while time.monotonic() < fin:
        if vrai():
            return True
        time.sleep(0.05)
    return bool(vrai())


def mettre_devant(h) -> bool:
    if u.IsIconic(h):
        u.ShowWindow(h, 9)
    devant = lambda: u.GetForegroundWindow() == h  # noqa: E731
    if devant():
        return True
    moi, lui = k.GetCurrentThreadId(), u.GetWindowThreadProcessId(u.GetForegroundWindow(), None)
    lie = bool(lui and lui != moi and u.AttachThreadInput(moi, lui, True))
    u.SetForegroundWindow(h)
    u.BringWindowToTop(h)
    if lie:
        u.AttachThreadInput(moi, lui, False)
    if attendre(devant, 0.4):
        return True
    # Windows ne laisse passer devant que le programme qui vient de recevoir une touche : une touche sans effet suffit.
    u.keybd_event(0xE8, 0, 0, 0)
    u.keybd_event(0xE8, 0, 2, 0)
    u.SetForegroundWindow(h)
    if attendre(devant, 0.3):
        return True
    if h == u.FindWindowW("Progman", None):  # le bureau ne se réduit pas
        return False
    grande = u.IsZoomed(h)
    u.ShowWindow(h, 6)  # Windows refuse parfois : réduire puis rétablir la met toujours devant
    u.ShowWindow(h, 3 if grande else 9)
    return attendre(devant, 1.0)


def avoir_le_clavier(h) -> bool:
    """La fenêtre a le clavier, et le garde : une application qui s'ouvre peut encore le perdre un instant après."""
    for _ in range(3):
        if mettre_devant(h):
            time.sleep(0.25)
            if u.GetForegroundWindow() == h:
                return True
    return False


# Ce qui peut avoir le clavier sans être une fenêtre ordinaire : menu Démarrer, recherche, barre des tâches, menus, dialogues.
SYSTEME = ("Windows.UI", "Shell_", "Xaml", "#32768", "#32770", "Progman", "WorkerW", "ApplicationFrame", "TopLevelWindow")


def clavier_vole() -> bool:
    """Une petite fenêtre d'un autre logiciel, ou aucune, a le clavier à la place de l'application qu'on voit."""
    h = u.GetForegroundWindow()
    if not h:
        return True
    affinite, classe = wintypes.DWORD(), ctypes.create_unicode_buffer(80)
    u.GetWindowDisplayAffinity(h, ctypes.byref(affinite))
    u.GetClassNameW(h, classe, 80)
    return not affinite.value and not classe.value.startswith(SYSTEME) and h not in {f["h"] for f in fenetres()}


def garder_le_clavier() -> None:
    """Avant de taper : rend le clavier à la fenêtre qu'on voit devant, s'il a été pris par une autre qu'on ne voit pas."""
    if clavier_vole():
        vues = [f for f in fenetres() if not u.IsIconic(f["h"])]
        # Tout est réduit : le bureau. Sans lui, la touche Windows n'ouvre rien.
        mettre_devant(vues[0]["h"] if vues else u.FindWindowW("Progman", None))


def page_neuve(nom: str) -> bool:
    """Le Bloc-notes rouvre les notes non enregistrées : écrire se fait dans un onglet neuf, jamais dans l'une d'elles."""
    if "notepad" not in noms_de(nom):
        return False
    devant = fenetres()[:1]
    if not devant or devant[0]["programme"] != "notepad" or not mettre_devant(devant[0]["h"]):
        return False
    for touche, etat in ((0x11, 0), (0x4E, 0), (0x4E, 2), (0x11, 2)):  # Ctrl+N
        u.keybd_event(touche, 0, etat, 0)
    time.sleep(0.6)
    return True


def faire(action: str, nom: str) -> tuple[str, str]:
    """Fait le geste et le vérifie. Rend ("done" | "asked" | "", phrase courte). "" : laisser le modèle essayer."""
    if action == "son":
        touche, fois, dit = next((v, n, d) for m, v, n, d in SON if m == nom)
        for _ in range(fois):
            u.keybd_event(touche, 0, 0, 0)
            u.keybd_event(touche, 0, 2, 0)
        return "done", dit
    if action == "page":
        adresse, dit = page_web(nom)
        return ("done", dit) if ouvrir_page(adresse) else ("", "")
    toutes = fenetres()
    if action == "reglages":
        os.startfile("ms-settings:" + nom)
        # La fenêtre s'appelle « Paramètres » ou « Settings » quelle que soit la page.
        trouvee: list = []
        ouverte = lambda: trouvee.extend(f["h"] for f in fenetres() if correspond(f, "settings")) or bool(trouvee)  # noqa: E731
        return ("done", "Les réglages sont ouverts à la bonne page.") if attendre(ouverte, 8) and avoir_le_clavier(trouvee[0]) else ("", "")
    miennes = [f for f in toutes if correspond(f, nom)]
    if action != "ouvrir" and not miennes and len(nom) >= 4:
        # Un mot du titre (« ferme Lumiera »), s'il ne désigne qu'une seule fenêtre.
        par_titre = [f for f in toutes if re.search(rf"\b{re.escape(nom)}\b", simple(f["titre"]))]
        miennes = par_titre if len(par_titre) == 1 else []
    propre = nom.capitalize()
    if action == "ouvrir":
        ident = trouver_application(nom, applications())
        if ident is None:
            ident = trouver_application(nom, applications(rafraichir=True))
        if ident is None:
            site = SITES.get(nom)
            return ("done", f"{nom.capitalize()} est ouvert.") if site and ouvrir_page("https://" + site) else ("", "")
        connues = {f["h"] for f in fenetres()}
        os.startfile("shell:AppsFolder\\" + ident)
        ou: list = []

        def ouverte() -> bool:  # une fenêtre nouvelle, ou l'application déjà ouverte qui passe devant
            vues = fenetres()
            ou[:] = [f["h"] for f in vues if f["h"] not in connues] or [f["h"] for f in vues[:1] if correspond(f, nom)]
            return bool(ou)

        # Vue devant ne suffit pas : une fenêtre invisible d'un autre logiciel peut garder le clavier.
        return ("done", f"{propre} est ouvert.") if attendre(ouverte, 8) and avoir_le_clavier(ou[0]) else ("", "")
    if not miennes:
        connue = action == "fermer" and trouver_application(nom, applications()) is not None
        return ("done", f"{propre} n'est pas ouvert.") if connue else ("", "")
    if action == "fermer":
        if len(miennes) > 1:
            return "asked", f"{len(miennes)} fenêtres {propre} sont ouvertes. Laquelle ? Donne-moi un mot de son titre."
        h = miennes[0]["h"]
        u.PostMessageW(h, 0x0010, 0, 0)  # WM_CLOSE : la croix
        if attendre(lambda: not u.IsWindow(h) or not u.IsWindowVisible(h), 3):
            return "done", f"{propre} est fermé."
        mettre_devant(h)
        return "asked", f"{propre} attend ta réponse avant de se fermer : regarde sa fenêtre."
    h = miennes[0]["h"]
    if action == "reduire":
        u.ShowWindow(h, 6)
        return ("done", f"{propre} est réduit.") if attendre(lambda: u.IsIconic(h), 1.5) else ("", "")
    devant = mettre_devant(h)
    if action == "agrandir":
        u.ShowWindow(h, 3)
        ok = attendre(lambda: u.IsZoomed(h), 1.5) and mettre_devant(h)
        return ("done", f"{propre} est en grand.") if ok else ("", "")
    return ("done", f"{propre} est devant.") if devant else ("", "")
