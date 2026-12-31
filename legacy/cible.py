"""Ce qu'il y a sous un point de l'écran, ou ce qui a le clavier, lu par l'accessibilité de Windows (UI Automation).

Freefall ne sait pas le faire sous Windows : sans cela, un clic sur « Envoyer » n'est qu'un clic en 812, 640.
Aucun module à installer : les interfaces COM sont appelées par ctypes. Le texte rendu vient d'une autre application :
il sert à demander l'accord, jamais à donner un ordre.
"""

import ctypes
import os
import queue
import re
import threading
import time
from ctypes import wintypes

ATTENTE_S = 0.5  # au-delà, l'application ne répond pas : la cible est inconnue

# Numéros UIA_*ControlTypeId de Windows -> rôles que Freefall connaît.
ROLES = {
    50000: "AXButton", 50002: "AXCheckBox", 50003: "AXComboBox", 50004: "AXTextField", 50005: "AXLink",
    50007: "AXListItem", 50011: "AXMenuItem", 50013: "AXRadioButton", 50015: "AXSlider", 50016: "AXSpinner",
    50019: "AXTab", 50020: "AXStaticText", 50006: "AXImage", 50024: "AXTreeItem", 50029: "AXCell",
    50030: "document", 50031: "AXSplitButton", 50035: "AXHeader",
}  # fmt: skip
# Ce que la liste donnée au modèle contient, sous des noms simples.
LISTES = {
    50000: "button", 50002: "checkbox", 50003: "list box", 50004: "field", 50005: "link", 50007: "item", 50011: "menu",
    50013: "radio", 50015: "slider", 50019: "tab", 50020: "text", 50024: "item", 50030: "field", 50031: "button",
}  # fmt: skip
CLIQUABLES = {"AXButton", "AXLink", "AXMenuItem", "AXSplitButton", "AXCheckBox", "AXRadioButton", "AXTab", "AXListItem"}
SAISIES = {"AXTextField", "AXComboBox", "document"}
# Barres d'adresse des navigateurs en français (Freefall connaît les noms anglais).
ADRESSES = {"barre d'adresse et de recherche", "rechercher ou saisir une adresse", "rechercher avec google ou saisir une adresse"}
NAVIGATEURS = {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "vivaldi.exe"}
RECHERCHE_WINDOWS = {"searchhost.exe", "startmenuexperiencehost.exe", "searchapp.exe"}


class GUID(ctypes.Structure):
    _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]


def _guid(texte: str) -> GUID:
    g = GUID()
    ctypes.oledll.ole32.CLSIDFromString("{" + texte + "}", ctypes.byref(g))
    return g


def _appel(objet, index: int, *args):
    """Méthode numéro `index` d'un objet COM. Lève OSError si elle échoue."""
    table = ctypes.cast(objet, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    types = [type(a) if isinstance(a, ctypes.Structure) else ctypes.c_void_p for a in args]
    return ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *types)(table[index])(objet, *args)


def _lacher(objet) -> None:
    if objet:
        table = ctypes.cast(objet, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(table[2])(objet)


def _texte(element, index: int) -> str:
    b = ctypes.c_void_p()
    try:
        _appel(element, index, ctypes.byref(b))
        return " ".join((ctypes.wstring_at(b) if b else "").split())[:300]
    except OSError:
        return ""
    finally:
        ctypes.windll.oleaut32.SysFreeString(b)


class Variante(ctypes.Structure):
    _fields_ = [("genre", ctypes.c_ushort), ("reserve", ctypes.c_ushort * 3), ("entier", ctypes.c_longlong), ("suite", ctypes.c_longlong)]

    def __init__(self, genre: int, entier: int):
        super().__init__()
        self.genre, self.entier = genre, entier


def _reveiller(u, h) -> None:
    """Chrome, Edge et les applications faites avec eux ne décrivent leur page que si un outil d'accessibilité le demande."""
    u.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM, wintypes.UINT, wintypes.UINT, ctypes.c_void_p]

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def voir(enfant, _):
        classe = ctypes.create_unicode_buffer(80)
        u.GetClassNameW(wintypes.HWND(enfant), classe, 80)
        if classe.value.startswith("Chrome_RenderWidget"):
            for quoi in (1, -25, -4):  # WM_GETOBJECT : lecteur d'écran, UI Automation, client
                u.SendMessageTimeoutW(enfant, 0x3D, 0, quoi, 2, 300, None)
        return True

    u.EnumChildWindows(wintypes.HWND(h), voir, 0)


def _methode(objet, index: int, *types):
    table = ctypes.cast(objet, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    return ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *types)(table[index])


def _prop(demande, propriete: int) -> None:
    _methode(demande, 3, ctypes.c_int)(demande, propriete)  # AddProperty


def _descendants(racine, condition, demande, tableau) -> None:  # FindAllBuildCache, TreeScope_Descendants
    _methode(racine, 8, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(racine, 4, condition, demande, ctypes.byref(tableau))


def _element(tableau, i: int, e) -> None:
    _methode(tableau, 4, ctypes.c_int, ctypes.c_void_p)(tableau, i, ctypes.byref(e))


def _entier(element, index: int) -> int:
    n = ctypes.c_int()
    try:
        _appel(element, index, ctypes.byref(n))
    except OSError:
        return 0
    return n.value


def _programme(pid: int) -> str:
    k = ctypes.WinDLL("kernel32")
    k.OpenProcess.restype = wintypes.HANDLE
    h = k.OpenProcess(0x1000, False, pid)
    if not h:
        return ""
    try:
        nom, taille = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        ok = k.QueryFullProcessImageNameW(wintypes.HANDLE(h), 0, nom, ctypes.byref(taille))
        return os.path.basename(nom.value).lower() if ok else ""
    finally:
        k.CloseHandle(wintypes.HANDLE(h))


def decrire(chaine: list[dict]) -> dict | None:
    """La cible au format de Freefall, à partir de l'élément et de ses parents (le plus proche d'abord).

    None si rien n'a de nom utile : Freefall juge alors sur la tâche, et demande au moindre doute. Un élément sans nom
    ne doit jamais passer pour « connu ».
    """
    if not chaine:
        return None
    premier = chaine[0]
    if premier["secret"]:
        return {"role": "AXSecureTextField", "title": premier["nom"] or "password"}
    # Le texte ou l'image à l'intérieur d'un bouton : c'est le bouton qui compte. Son nom et celui du texte sont gardés.
    vise = premier
    if premier["role"] not in SAISIES:
        vise = next((e for e in chaine[:5] if e["role"] in CLIQUABLES), premier)
    if not vise["role"]:
        return None
    if vise["programme"] == "calculatorapp.exe" and vise["role"] in CLIQUABLES:
        return {"role": vise["role"], "title": "calculator key"}  # « Effacer » n'y efface qu'un nombre
    noms = [vise["nom"], vise["aide"], vise["id"] if vise["role"] in CLIQUABLES | SAISIES else ""]
    if vise is not premier:
        noms += [premier["nom"], premier["aide"]]
    noms = list(dict.fromkeys(n for n in noms if n))
    if not re.search(r"[^\W\d_]{2}", " ".join(noms)) and vise["role"] not in SAISIES:
        return None  # rien, ou seulement un symbole (« ➤ ») : on ne sait pas ce que fait ce bouton
    role = vise["role"]
    if role == "AXTextField" and (
        (vise["programme"] in NAVIGATEURS and vise["nom"].lower().replace("’", "'") in ADRESSES)
        or (vise["programme"] in RECHERCHE_WINDOWS and vise["id"] == "SearchTextBox")
    ):
        role = "AXSearchField"
    cible = {"role": role, **dict(zip(("title", "label", "placeholder", "help", "id"), noms))}
    if len(noms) > 5:
        cible["id"] = " ".join(noms[4:])
    fenetre = next((e for e in chaine if e["dialogue"] and e["nom"]), None)
    if fenetre is not None and fenetre is not vise:
        cible["dialog"] = fenetre["nom"]
    return cible


class _Lecteur(threading.Thread):
    """COM vit dans ce fil : une application bloquée ne bloque jamais l'agent."""

    def __init__(self):
        super().__init__(daemon=True)
        self.demandes: queue.Queue = queue.Queue()
        self.reveillees: set = set()

    def run(self) -> None:
        ctypes.oledll.ole32.CoInitializeEx(None, 0)
        uia, arbre = ctypes.c_void_p(), ctypes.c_void_p()
        classe, interface = _guid("ff48dba4-60ef-4201-aa87-54103eef594e"), _guid("30cbe57d-d9d0-452a-ab13-7ac5ac4825ee")
        try:
            ctypes.oledll.ole32.CoCreateInstance(ctypes.byref(classe), None, 1, ctypes.byref(interface), ctypes.byref(uia))
            _appel(uia, 14, ctypes.byref(arbre))  # ControlViewWalker
        except OSError:
            uia = None
        while True:
            point, reponse = self.demandes.get()
            try:
                if isinstance(point, str):
                    reponse.put(self.lister(uia) if uia else [])
                else:
                    reponse.put(self.lire(uia, arbre, point) if uia else [])
            except OSError:
                reponse.put([])

    def lister(self, uia) -> list[tuple[str, str, int, int]]:
        """Les éléments visibles et nommés de la fenêtre de devant. Windows fait le tri : une page web a des milliers
        d'éléments, dont une centaine à l'écran."""
        u = ctypes.WinDLL("user32")
        u.GetForegroundWindow.restype = wintypes.HWND
        h, affinite = u.GetForegroundWindow(), wintypes.DWORD()
        u.GetWindowDisplayAffinity(wintypes.HWND(h), ctypes.byref(affinite))
        if not h or affinite.value:  # aucune, ou l'une des nôtres
            return []
        classe = ctypes.create_unicode_buffer(80)
        u.GetClassNameW(wintypes.HWND(h), classe, 80)
        page = classe.value.startswith(("Chrome_WidgetWin", "MozillaWindowClass"))
        neuve = page and h not in self.reveillees
        if neuve:
            self.reveillees.add(h)
            _reveiller(u, h)
        vus = self.chercher(uia, h, page)
        for _ in range(4):  # la page met un instant à se décrire la première fois
            if not neuve or len(vus) > 30:
                break
            time.sleep(0.4)
            vus = self.chercher(uia, h, page)
        return vus

    def chercher(self, uia, h, page: bool) -> list[tuple[str, str, int, int]]:
        genres = [g for g, nom in LISTES.items() if not (page and nom == "text")]
        racine, demande, tableau = (ctypes.c_void_p() for _ in range(3))
        conditions: list = []

        def condition(propriete: int, valeur: Variante):
            c = ctypes.c_void_p()
            _methode(uia, 23, ctypes.c_int, Variante, ctypes.c_void_p)(uia, propriete, valeur, ctypes.byref(c))
            conditions.append(c)
            return c

        trouves: list[tuple[str, str, int, int]] = []
        try:
            _appel(uia, 6, ctypes.c_void_p(h), ctypes.byref(racine))  # ElementFromHandle
            _appel(uia, 20, ctypes.byref(demande))  # CreateCacheRequest
            for propriete in (30001, 30003, 30005, 30010, 30019):  # cadre, genre, nom, actif, secret
                _prop(demande, propriete)
            un_genre, filtre = ctypes.c_void_p(), ctypes.c_void_p()
            liste = (ctypes.c_void_p * len(genres))(*[condition(30003, Variante(3, entier=g)) for g in genres])
            _methode(uia, 30, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p)(uia, liste, len(genres), ctypes.byref(un_genre))  # Or
            conditions.append(un_genre)
            _appel(uia, 25, condition(30022, Variante(11, entier=0)), un_genre, ctypes.byref(filtre))  # And : pas hors écran
            conditions.append(filtre)
            _descendants(racine, filtre, demande, tableau)
            n = ctypes.c_int()
            _appel(tableau, 3, ctypes.byref(n))
            for i in range(min(n.value, 400)):
                e = ctypes.c_void_p()
                _element(tableau, i, e)
                try:
                    role = LISTES.get(_entier(e, 53))
                    nom, cadre = _texte(e, 55)[:60].replace('"', "'"), wintypes.RECT()
                    _appel(e, 75, ctypes.byref(cadre))
                    if role is None or _entier(e, 67) or (not nom and role != "field"):
                        continue
                    if cadre.right - cadre.left < 4 or cadre.bottom - cadre.top < 4:
                        continue
                    etat = "" if _entier(e, 60) else " (disabled)"
                    trouves.append((role + etat, nom, (cadre.left + cadre.right) // 2, (cadre.top + cadre.bottom) // 2))
                finally:
                    _lacher(e)
        finally:
            for o in (tableau, demande, racine, *conditions):
                _lacher(o)
        return trouves

    def lire(self, uia, arbre, point) -> list[dict]:
        e = ctypes.c_void_p()
        if point is None:
            _appel(uia, 8, ctypes.byref(e))  # GetFocusedElement
        else:
            _appel(uia, 7, wintypes.POINT(*point), ctypes.byref(e))  # ElementFromPoint
        chaine: list[dict] = []
        while e and len(chaine) < 12:
            try:
                genre = _entier(e, 21)
                chaine.append(
                    {
                        "role": ROLES.get(genre, ""), "nom": _texte(e, 23), "aide": _texte(e, 31), "id": _texte(e, 29),
                        "secret": bool(_entier(e, 35)), "dialogue": genre == 50032 and _texte(e, 30) == "#32770",
                        "programme": "" if chaine else _programme(_entier(e, 20)),
                    }  # fmt: skip
                )
                parent = ctypes.c_void_p()
                try:
                    _appel(arbre, 3, e, ctypes.byref(parent))  # GetParentElement
                except OSError:
                    parent = None
            finally:
                _lacher(e)
            e = parent
        _lacher(e)
        for element in chaine[1:]:
            element["programme"] = chaine[0]["programme"]
        return chaine


_lecteur: _Lecteur | None = None


def _demander(point: tuple[int, int] | None) -> dict | None:
    chaine = _brut(point, ATTENTE_S)
    return decrire(chaine) if chaine is not None else None


def _brut(point, attente: float) -> list | None:
    global _lecteur
    if _lecteur is None or not _lecteur.is_alive():
        _lecteur = _Lecteur()
        _lecteur.start()
    reponse: queue.Queue = queue.Queue()
    _lecteur.demandes.put((point, reponse))
    try:
        return reponse.get(timeout=attente)
    except queue.Empty:
        _lecteur = None  # celui-ci attend une application bloquée : le suivant repart à neuf
        return None


def elements() -> list[tuple[str, str, int, int]]:
    """(genre, nom, x, y) de ce qui est visible dans la fenêtre de devant, en pixels d'écran. Vide si elle ne dit rien."""
    r = _brut("liste", 3.0)
    return r if r is not None else []


def sous_le_point(x: float, y: float) -> dict | None:
    return _demander((int(x), int(y)))


def au_clavier() -> dict | None:
    return _demander(None)


def fenetres(maximum: int = 12) -> list[str]:
    """Les fenêtres ouvertes, de l'avant vers l'arrière : « Bloc-notes "courses.txt" ». Une fenêtre réduite est donnée
    sans son titre. Les nôtres, invisibles dans les captures, n'y sont pas."""
    u, d, k = ctypes.WinDLL("user32"), ctypes.WinDLL("dwmapi"), ctypes.WinDLL("kernel32")
    k.OpenProcess.restype = ctypes.c_void_p
    trouvees: list[str] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def voir(h, _):
        if len(trouvees) >= maximum:
            return False
        if not u.IsWindowVisible(h) or u.GetWindowLongW(h, -20) & 0x80:  # WS_EX_TOOLWINDOW
            return True
        cachee, protegee = wintypes.DWORD(), wintypes.DWORD()
        d.DwmGetWindowAttribute(h, 14, ctypes.byref(cachee), 4)  # DWMWA_CLOAKED : application endormie, autre bureau
        u.GetWindowDisplayAffinity(h, ctypes.byref(protegee))
        titre = ctypes.create_unicode_buffer(120)
        u.GetWindowTextW(h, titre, 120)
        if cachee.value or protegee.value or not titre.value.strip():
            return True
        pid, nom, taille = wintypes.DWORD(), ctypes.create_unicode_buffer(260), wintypes.DWORD(260)
        u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        p = k.OpenProcess(0x1000, False, pid.value)
        if p:
            k.QueryFullProcessImageNameW(ctypes.c_void_p(p), 0, nom, ctypes.byref(taille))
            k.CloseHandle(ctypes.c_void_p(p))
        programme = nom.value.rpartition("\\")[2].removesuffix(".exe") or "?"
        if titre.value == "Program Manager":
            return True
        propre = " ".join(titre.value.replace('"', "'").split())[:80]
        trouvees.append(f"{programme} (minimized)" if u.IsIconic(h) else f'{programme} "{propre}"')
        return True

    u.EnumWindows(voir, 0)
    return trouvees
