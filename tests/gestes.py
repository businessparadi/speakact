"""Les gestes réflexes, avec de fausses fenêtres : rien n'est ouvert ni fermé. Une ligne JSON par essai."""

import importlib.util
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

LEGACY = Path(__file__).resolve().parent.parent / "legacy"
sys.path.insert(0, str(LEGACY))
import reflexes as r  # noqa: E402

spec = importlib.util.spec_from_file_location("lanceur", LEGACY / "lanceur.py")
lanceur = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lanceur)

OUI = {
    "Ouvre le bloc-notes.": ("ouvrir", "bloc notes"), "ferment la page bloc note": ("fermer", "bloc note"),
    "Ferme la page Bloc Mot.": ("fermer", "bloc mot"), "Open the calculator, please": ("ouvrir", "calculator"),
    "Close Chrome": ("fermer", "chrome"), "Mets le bloc-notes en plein écran": ("agrandir", "bloc notes"),
    "Ouvre les paramètres de Windows à la page Son": ("reglages", "sound"), "Ouvre les réglages du Bluetooth": ("reglages", "bluetooth"),
    "Open the settings": ("ouvrir", "settings"), "Réduis Chrome": ("reduire", "chrome"), "Passe à la calculatrice": ("aller", "calculatrice"),
}  # fmt: skip
NON = [
    "écris bonjour", "ferme l'onglet notes.txt", "ouvre le dossier factures", "ouvre le lien dans la description",
    "ouvre le bloc-notes et écris bonjour", "supprime le bloc-notes", "envoie le message", "ferme la porte de la cuisine et dors",
]  # fmt: skip


class Faux:
    """Remplace user32 : note ce qui est fermé."""

    def __init__(self, refuse=False):
        self.fermees, self.refuse = [], refuse

    def PostMessageW(self, h, message, *_):
        assert message == 0x0010
        self.fermees.append(h)

    def IsWindow(self, h):
        return self.refuse or h not in self.fermees

    IsWindowVisible = IsWindow

    def __getattr__(self, nom):
        return lambda *a: 0


def monde(*fenetres, refuse=False):
    r.u = Faux(refuse)
    r.fenetres = lambda: [{"h": i + 1, "programme": p, "titre": t} for i, (p, t) in enumerate(fenetres)]
    r.applications = lambda rafraichir=False: {"bloc notes": "note", "calculatrice": "calc", "google chrome": "chrome", "spotify": "spot"}
    r.mettre_devant = lambda h: True
    r.avoir_le_clavier = lambda h: True
    r.attendre = lambda vrai, s: bool(vrai())
    return r.u


def lancer(phrase):
    s = io.StringIO()
    with redirect_stdout(s):
        t = lanceur.essayer_les_reflexes("Task: " + phrase + " -- Earlier requests in this conversation are listed: ferme Chrome")
    return *t, s.getvalue()


def essai(nom, f):
    try:
        f()
        erreur = ""
    except Exception as exc:
        erreur = f"{type(exc).__name__}: {exc}"
    print(json.dumps({"nom": nom, "erreur": erreur}), flush=True)


def egal(a, b):
    assert a == b, f"{a!r} au lieu de {b!r}"


def comprises():
    for phrase, attendu in OUI.items():
        egal((phrase, r.comprendre(phrase)), (phrase, attendu))
    egal(r.comprendre("Monte le son")[0], "son")


def application_nommee():
    egal(r.lieu("Calcule 128 fois 7 avec la calculatrice"), "calculatrice")
    egal(r.lieu("mets le café sur la table"), None)
    monde(("calculatorapp", "Calculatrice"))
    tache, fini, _ = lancer("Calcule 128 fois 7 avec la calculatrice")
    assert not fini and "Calcule 128" in tache and "calculatrice is open and in front. Nothing else" in tache, tache


def clavier():
    """Une fenêtre qu'on ne voit pas a le clavier : il revient à l'application de devant. Un menu de Windows le garde."""
    monde(("notepad", "a - Bloc-notes"))
    rendus, classe = [], ["HwndWrapper[Autre]"]
    r.mettre_devant = lambda h: rendus.append(h) or True
    r.u.GetForegroundWindow = lambda: 99
    r.u.GetClassNameW = lambda h, tampon, n: setattr(tampon, "value", classe[0])
    r.garder_le_clavier()
    egal(rendus, [1])
    classe[0] = "Windows.UI.Core.CoreWindow"
    r.garder_le_clavier()
    egal(rendus, [1])


def pas_de_faux_succes():
    """L'application s'ouvre mais n'obtient pas le clavier : ce n'est pas « fait »."""
    monde()
    vues = [[], [], [{"h": 5, "programme": "calculatorapp", "titre": "Calculatrice"}]]
    r.fenetres = lambda: vues.pop(0) if len(vues) > 1 else vues[0]
    r.os.startfile = lambda x: None
    r.avoir_le_clavier = lambda h: False
    egal(r.faire("ouvrir", "calculatrice"), ("", ""))


def pages():
    for phrase, adresse in {
        "Ouvre lemonde.fr": "https://lemonde.fr", "va sur le site exemple point com": "https://exemple.com",
        "Cherche recette de ndolé et plantain sur YouTube": "https://www.youtube.com/results?search_query=recette+de+ndol%C3%A9+et+plantain",
        "Trouve l'article sur la forêt dans Wikipédia": "https://fr.wikipedia.org/w/index.php?search=for%C3%AAt",
        "Cherche la tour Eiffel sur Google Maps.": "https://www.google.com/maps/search/la+tour+Eiffel",
    }.items():  # fmt: skip
        egal((phrase, (r.page_web(phrase) or [None])[0]), (phrase, adresse))
        egal(r.comprendre(phrase), ("page", phrase))
    for phrase in ("ouvre notes.txt", "cherche Paul dans mes contacts", "ouvre le document", "ouvre javascript:alert(1)", "ouvre file:///c:/x"):
        egal((phrase, r.page_web(phrase)), (phrase, None))
    monde()
    vues = []
    r.ouvrir_page = lambda a: vues.append(a) or True
    egal(r.faire("ouvrir", "youtube"), ("done", "Youtube est ouvert."))
    egal(vues, ["https://www.youtube.com"])


def au_modele():
    for phrase in NON:
        egal((phrase, r.comprendre(phrase)), (phrase, None))


def suite():
    monde(("notepad", "Sans titre - Bloc-notes"))
    r.faire = lambda action, nom: ("done", "ok")
    tache, fini, _ = lancer("ouvre le bloc-notes et écris pain et lait")
    assert not fini and tache.startswith("Task: écris pain et lait -- Earlier") and "done just before: ouvre le bloc-notes." in tache and "Nothing else of the task is done yet" in tache, tache


def bonne_fenetre():
    u = monde(("chrome", "Météo - Google Chrome"), ("notepad", "courses.txt - Bloc-notes"), ("cursor", "banque - Cursor"))
    _, fini, sortie = lancer("ferme le bloc-notes")
    egal(u.fermees, [2])
    assert fini and "result: done after 0 turn(s), 1 command(s): Bloc notes est fermé." in sortie, sortie


def laquelle():
    u = monde(("cursor", "a - Cursor"), ("cursor", "b - Cursor"))
    _, fini, sortie = lancer("ferme Cursor")
    egal(u.fermees, [])
    assert fini and "result: asked" in sortie, sortie


def titre():
    u = monde(("cursor", "Lumiera Defence - Cursor"), ("cursor", "speakact - Cursor"))
    lancer("ferme Lumiera")
    egal(u.fermees, [1])


def enregistrer():
    monde(("notepad", "*lettre - Bloc-notes"), refuse=True)
    _, fini, sortie = lancer("ferme le bloc-notes")
    assert fini and "result: asked" in sortie, sortie


def inconnue():
    u = monde(("chrome", "x - Google Chrome"))
    tache, fini, _ = lancer("ferme la fusée")
    assert not fini and "ferme la fusée" in tache
    egal(u.fermees, [])


def mal_entendu():
    monde()
    egal(r.trouver_application("spotifi", r.applications()), "spot")
    egal(r.trouver_application("photoshop", r.applications()), None)


vrai_faire = r.faire
essai("phrases comprises", comprises)
essai("phrases laissées au modèle", au_modele)
essai("application nommée dans la phrase", application_nommee)
essai("premier geste puis la suite", suite)
r.faire = vrai_faire
essai("ne ferme que la bonne fenêtre", bonne_fenetre)
essai("deux fenêtres : demande laquelle", laquelle)
essai("un mot du titre suffit", titre)
essai("enregistrer d'abord : laisse l'application demander", enregistrer)
essai("application inconnue : au modèle", inconnue)
essai("nom mal entendu", mal_entendu)
essai("pages web et recherches", pages)
essai("rend le clavier à la fenêtre de devant", clavier)
essai("ouvert sans clavier : pas fait", pas_de_faux_succes)
