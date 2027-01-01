"""Les gestes réflexes, avec de fausses fenêtres : rien n'est ouvert ni fermé. Une ligne JSON par essai."""

import importlib.util
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

LEGACY = Path(__file__).resolve().parent.parent / "legacy"
sys.path.insert(0, str(LEGACY))
import directs as d  # noqa: E402
import reflexes as r  # noqa: E402

spec = importlib.util.spec_from_file_location("lanceur", LEGACY / "lanceur.py")
lanceur = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lanceur)

OUI = {
    "Ouvre le bloc-notes.": ("ouvrir", "bloc notes"), "ferment la page bloc note": ("fermer", "bloc note"),
    "Ferme la page Bloc Mot.": ("fermer", "bloc mot"), "Open the calculator, please": ("ouvrir", "calculator"),
    "Close Chrome": ("fermer", "chrome"), "Mets le bloc-notes en plein écran": ("agrandir", "bloc notes"),
    "Ouvre les paramètres de Windows à la page Son": ("reglages", "sound"), "Ouvre les réglages du Bluetooth": ("reglages", "bluetooth"),
    "Open sound settings": ("reglages", "sound"), "Show me the display settings, please": ("reglages", "display"), "Make the calculator full screen": ("agrandir", "calculator"),
    "Go back to the calculator": ("aller", "calculator"), "Switch to Chrome": ("aller", "chrome"),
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
    tache, fini, _ = lancer("ouvre le bloc-notes et écris un poème sur le lait")
    assert not fini and tache.startswith("Task: écris un poème sur le lait -- Earlier") and "done just before: ouvre le bloc-notes." in tache and "Nothing else of the task is done yet" in tache, tache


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
    egal(r.comprendre("Lance le logiciel contact."), ("ouvrir", "contact"))
    egal(r.trouver_application("contact", {"concat": "montage", "control panel": "x"}), "montage")


DIRECTS = {
    "Clique sur Enregistrer.": ("cliquer", ("", "enregistrer")), "clique sur le bouton Annuler": ("cliquer", ("bouton", "annuler")),
    "Click on the Settings tab": ("cliquer", ("tab", "settings")), "Descends un peu": ("defiler", -2), "va tout en bas": ("defiler", -99), "Remonte": ("defiler", 5),
    "ouvre un nouvel onglet": ("touches", "nouvel onglet"), "Ferme l'onglet.": ("touches", "fermer onglet"), "reviens en arrière": ("touches", "retour"),
    "tape bonjour tout le monde.": ("taper", "bonjour tout le monde"), "Écris « Un titre. »": ("taper", "Un titre."),
    "Dans ce dossier, renomme le fichier plage en mer": ("renommer", ("plage", "mer")), "Crée ici un nouveau dossier qui s'appelle Tri": ("dossier", "Tri"),
    # au modèle : rédiger, viser un endroit, enchaîner, valider
    "écris un poème sur la pluie": None, "écris à Paul que j'arrive": None, "tape bonjour et clique sur OK": None, "clique ici": None,
    "clique sur le premier lien": None, "appuie sur entrée": None, "écris bonjour dans le champ nom": None, "supprime le fichier plage": None,
}  # fmt: skip


def directs_compris():
    for phrase, attendu in DIRECTS.items():
        egal((phrase, d.comprendre(phrase)), (phrase, attendu))


def monde_direct(vus, dessous=None, titre="Page - Google Chrome", bouge=True):
    monde(("chrome", titre))
    clics = []
    d.devant = lambda: r.fenetres()[0]
    d.cible = type("C", (), {"elements": staticmethod(lambda: vus), "SAISIES": {"AXTextField"}, "sous_le_point": staticmethod(lambda x, y: dessous or {"role": "AXButton", "title": next((v[1] for v in vus if v[2:] == (x, y)), "")}), "au_clavier": staticmethod(lambda: {"role": "AXSecureTextField", "title": "x"})})
    d.souris = lambda x, y, clic=True: clics.append((x, y)) if clic else None
    d.photo, d.change = lambda c=None: 0, lambda a, c=None: bouge
    lanceur.preparer_les_directs()
    return clics


def un_seul_bouton():
    clics = monde_direct([("button", "Enregistrer (Ctrl+S)", 10, 20), ("text", "Enregistrer", 500, 20), ("button", "Annuler", 60, 20)])
    egal(d.faire("cliquer", ("", "enregistrer")), ("done", "J'ai cliqué sur « Enregistrer (Ctrl+S) »."))
    egal(clics, [(10, 20)])
    clics = monde_direct([("link", "Modifier", 10, 20), ("link", "Modifier", 10, 90)])
    egal((d.faire("cliquer", ("", "modifier")), clics), (("", ""), []))


def boutons_graves():
    """Envoyer, payer, supprimer, un « OK » sans contexte, ou une messagerie : jamais sans le garde-fou."""
    for nom in ("Envoyer", "Supprimer", "Payer 20 €", "Installer", "OK", "Continuer", "Se connecter", "Send"):
        clics = monde_direct([("button", nom, 10, 20)])
        egal((nom, d.faire("cliquer", ("", r.simple(nom))), clics), (nom, ("", ""), []))
    clics = monde_direct([("button", "Brouillon", 10, 20)], titre="WhatsApp - Google Chrome")
    egal((d.faire("cliquer", ("", "brouillon")), clics), (("", ""), []))
    clics = monde_direct([("button", "Suite", 10, 20)], dessous={"role": "AXButton", "title": "Suite", "help": "Supprimer le compte"})
    egal((d.faire("cliquer", ("", "suite")), clics), (("", ""), []))


def ecran_change():
    clics = monde_direct([("button", "Accueil", 10, 20)], dessous={"role": "AXButton", "title": "Publicité"})
    egal((d.faire("cliquer", ("", "accueil")), clics), (("", ""), []))
    monde_direct([("button", "Accueil", 10, 20)], bouge=False)
    egal(d.faire("cliquer", ("", "accueil"))[0], "asked")


def jamais_de_secret():
    tapes = []
    monde_direct([])
    r.taper = tapes.append
    egal(d.faire("taper", "4242 4242 4242 4242")[0], "asked")
    egal(d.faire("taper", "bonjour"), ("", ""))  # le champ actif est un mot de passe
    egal(tapes, [])


def dans_le_dossier():
    with tempfile.TemporaryDirectory() as t:
        p = Path(t)
        for n in ("plage.txt", "mer.txt", "port.txt"):
            (p / n).write_text(n)
        monde(("explorer", p.name))
        d.devant, d.dossier_ouvert = lambda: r.fenetres()[0], lambda f: p
        egal(d.faire("renommer", ("plage", "mer"))[0], "asked")
        egal((p / "mer.txt").read_text(), "mer.txt")
        egal(d.faire("renommer", ("plage", "sable"))[0], "done")
        assert (p / "sable.txt").exists() and not (p / "plage.txt").exists()
        egal(d.faire("dossier", "Tri")[0], "done")
        egal(d.faire("dossier", "..")[0], "")


def enchainement():
    monde()
    faits = []
    r.faire = lambda a, v: faits.append((a, v)) or ("done", "ok")
    d.faire = lambda a, v: faits.append((a, v)) or ("done", "fini")
    r.page_neuve = lambda nom: True
    _, fini, sortie = lancer("ouvre le bloc-notes et tape pain, lait et riz")
    egal(faits, [("ouvrir", "bloc notes"), ("taper", "pain, lait et riz")])
    assert fini and "result: done after 0 turn(s), 2 command(s): fini" in sortie, sortie


vrai_faire = r.faire
essai("gestes directs compris", directs_compris)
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
essai("clique le seul bouton de ce nom", un_seul_bouton)
essai("boutons graves : au garde-fou", boutons_graves)
essai("écran qui a changé : ne clique pas", ecran_change)
essai("ne tape ni carte ni mot de passe", jamais_de_secret)
essai("renomme et crée sans rien écraser", dans_le_dossier)
essai("plusieurs gestes de suite", enchainement)
