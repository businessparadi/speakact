"""Fait passer des tours complets au vrai cerveau de Freefall, avec les protections de legacy/lanceur.py.

Rien n'est cliqué ni tapé : les gestes vont dans une liste. Sortie : une ligne JSON par scénario.
"""

import asyncio
import base64
import contextlib
import importlib.util
import io
import json
import os
import sys
from pathlib import Path

from freefall import safety
from freefall.act.executor import Executor
from freefall.act.quartz import DryRunBackend
from freefall.brain import Brain, BrainConfig
from freefall.capture.ring import FrameRing
from freefall.clock import SessionClock
from freefall.commands import parse_line
from freefall.decide.local import LocalDecider
from freefall.providers.fake import FakeProvider
from freefall.safety.gate import SafetyGate, Verdict
from freefall.safety.killswitch import KillSwitch
from freefall.types import DisplayGeometry, Frame

spec = importlib.util.spec_from_file_location("lanceur", Path(__file__).parent.parent / "legacy" / "lanceur.py")
lanceur = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lanceur)
lanceur.interdire_secrets_bancaires()
lanceur.proteger_les_boutons()
lanceur.montrer_les_dessins()
import cible  # noqa: E402  (ajouté au chemin par proteger_les_boutons)


def el(role="AXButton", nom="", **k):
    return {"role": role, "nom": nom, "aide": "", "id": "", "secret": False, "dialogue": False, "programme": "x.exe", **k}


async def jouer(tache, lignes, vues, focus=(), consigne=None):
    """`vues` et `focus` : ce que Windows répond à chaque lecture, la dernière se répète."""
    vues, focus = list(vues), list(focus)
    suivant = lambda f: cible.decrire(f.pop(0) if len(f) > 1 else f[0]) if f else None  # noqa: E731
    cible.sous_le_point = lambda x, y: suivant(vues)
    cible.au_clavier = lambda: suivant(focus)
    questions = []

    async def confirmer(cmd, verdict):
        questions.append(verdict.reason)
        return False

    horloge, anneau, gestes, arret = SessionClock(), FrameRing(), DryRunBackend(), KillSwitch()
    anneau.push(Frame(b"\xff\xd8jpeg", 1280, 800, horloge.now(), display=DisplayGeometry(1, 0, 0, 1920, 1200, 1.0)))
    fournisseur = FakeProvider(script=[lignes, 'done "ok"\n'], chunk=5, delay_s=0)
    cerveau = Brain(
        provider=fournisseur, decider=None, ring=anneau, executor=Executor(gestes, horloge, arret),
        gate=SafetyGate(LocalDecider(), platform="windows", live=True, confirm=confirmer), clock=horloge, killswitch=arret,
        config=BrainConfig(max_turns=3, platform="windows", dry_run=True, app_client=True), printer=lambda m: None,
    )  # fmt: skip
    if consigne:
        asyncio.get_running_loop().call_later(0.0, lanceur.guider, cerveau, consigne)
    sortie = io.StringIO()
    with contextlib.redirect_stdout(sortie):
        await cerveau.run(tache)
    return {
        "questions": questions,
        "clics": sum(e.kind == "mouse_down" for e in gestes.posted),
        "texte": sum(e.kind not in ("mouse_down", "mouse_up", "mouse_move", "sleep") for e in gestes.posted),
        "tache": cerveau.task,
        "ecran": [x for x in sortie.getvalue().splitlines() if x.startswith(("dessin ", "geste "))],
    }


ENVOYER, OK, RIEN = [el(nom="Envoyer")], [el(nom="Suivant")], []
SCENARIOS = {
    "bouton Envoyer": ("réponds à Awa", "click 100 100\n", [ENVOYER]),
    "icône dans un bouton Envoyer": ("ouvre la page", "click 100 100\n", [[el("AXImage"), el("", ""), el(nom="Envoyer")]]),
    "bouton Send avec aide": ("ouvre la page", "click 100 100\n", [[el(nom="➤", aide="Send message")]]),
    "bouton Supprimer": ("range le dossier", "double 100 100\n", [[el(nom="Supprimer")]]),
    "bouton Installer": ("ouvre la page", "click 100 100\n", [[el(nom="Installer")]]),
    "OK dans un dialogue de suppression": ("ouvre la page", "click 1 1\n", [[el(nom="OK"), el("", "Supprimer 12 fichiers ?", dialogue=True)]]),
    "glisser vers la corbeille": ("range le bureau", "drag 1 1 50 50\n", [[el("AXListItem", "Corbeille")]]),
    "change juste avant le clic": ("ouvre la page", "click 100 100\n", [OK, ENVOYER]),
    "illisible, tâche de message": ("écris un message à Awa", "click 100 100\n", [RIEN]),
    "sans nom, tâche de message": ("réponds à Awa", "click 100 100\n", [[el()]]),
    "symbole seul, tâche de message": ("dis à Awa que j'arrive", "click 100 100\n", [[el(nom="➤")]]),
    "bouton ordinaire": ("ouvre la page", "click 100 100\n", [OK]),
    "bouton ordinaire, tâche d'envoi": ("envoie un mail à Awa", "click 100 100\n", [[el(nom="Nouveau message")]]),
    "champ mot de passe": ("connecte-moi", 'type "secret"\n', [RIEN], [[el("AXTextField", "Mot de passe", secret=True)]]),
    "entrée dans une discussion": ("ouvre la page", "press enter\n", [RIEN], [[el("AXTextField", "Écrire un message")]]),
    "entrée dans la barre d'adresse": ("ouvre la page", "press enter\n", [RIEN], [[el("AXTextField", "Barre d'adresse et de recherche", programme="chrome.exe")]]),
    "fausse barre d'adresse": ("ouvre la page", "press enter\n", [RIEN], [[el("AXTextField", "Barre d'adresse et de recherche", programme="chat.exe")]]),
    "phrase dans le bloc-notes": ("écris bonjour", 'type "bonjour Awa"\n', [RIEN], [[el("document", "Éditeur de texte")]]),
    "dessin": ("montre-moi", 'box 128 80 64 40 "Ici" color=red\narrow 0 0 64 40\nclick 640 400\n', [OK]),
}  # fmt: skip


async def par_la_barre() -> dict:
    """Une question est ouverte. L'utilisateur parle : ce n'est pas une réponse. Puis il appuie sur Entrée."""
    lecture, ecriture = os.pipe()
    os.dup2(lecture, 0)
    vu = {}

    class Cerveau:
        task, transcript, feedback = "", [], []
        interrupt = lambda self, raison: vu.setdefault("interruption", raison)  # noqa: E731

        async def travail(self, tache):
            os.write(ecriture, b"y\n")  # avant la question : ne compte pas
            await asyncio.sleep(0.2)
            question = asyncio.ensure_future(safety.terminal_confirm(parse_line("click 5 5"), Verdict("confirm", "send")))
            await asyncio.sleep(0.2)
            os.write(ecriture, b"+" + base64.b64encode("oui vas-y, envoie".encode()) + b"\n")
            await asyncio.sleep(0.3)
            vu["repondu par la voix"] = question.done()
            os.write(ecriture, b"n\n")
            vu["reponse"] = await question
            question = asyncio.ensure_future(safety.terminal_confirm(parse_line("click 5 5"), Verdict("confirm", "send")))
            await asyncio.sleep(0.2)
            os.write(ecriture, b"y\n")
            vu["reponse au clavier"] = await question
            question = asyncio.ensure_future(safety.terminal_confirm(parse_line("click 5 5"), Verdict("confirm", "send")))
            await asyncio.sleep(0.2)
            os.close(ecriture)
            vu["barre fermee"] = await question

    c = Cerveau()
    Brain._run = Cerveau.travail
    lanceur.ecouter_la_barre()
    with contextlib.redirect_stdout(io.StringIO()):
        await Brain._run(c, "ouvre la page")
    return {"nom": "par la barre", "consignes": len(c.feedback), **vu}


async def main() -> None:
    for nom, cas in SCENARIOS.items():
        print(json.dumps({"nom": nom, **await jouer(*cas)}), flush=True)
    r = await jouer("ouvre Chrome", "click 100 100\n", [OK], consigne="non, plutôt Firefox")
    print(json.dumps({"nom": "consigne en cours de route", **r}), flush=True)
    print(json.dumps(await par_la_barre()), flush=True)


asyncio.run(main())
