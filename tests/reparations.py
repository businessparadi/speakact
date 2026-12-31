"""Les réparations du lot 1, dans le vrai cerveau de Freefall. Rien n'est cliqué. Sortie : une ligne JSON par scénario."""

import asyncio
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

import httpx
from freefall import tasks
from freefall.act.executor import Executor
from freefall.act.quartz import DryRunBackend
from freefall.brain import Brain, BrainConfig
from freefall.capture.ring import FrameRing
from freefall.clock import SessionClock
from freefall.decide.local import LocalDecider
from freefall.providers.fake import FakeProvider
from freefall.safety.gate import SafetyGate
from freefall.safety.killswitch import KillSwitch
from freefall.types import DisplayGeometry, Frame

spec = importlib.util.spec_from_file_location("lanceur", Path(__file__).resolve().parent.parent / "legacy" / "lanceur.py")
lanceur = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lanceur)
lanceur.proteger_les_boutons()
lanceur.file_neuve()
lanceur.partager_la_souris()
lanceur.cesser_de_repeter()
lanceur.montrer_les_fenetres()
lanceur.patienter_sans_reseau()
lanceur.voir_les_petits_changements()
import cible  # noqa: E402

cible.sous_le_point = lambda x, y: None
cible.au_clavier = lambda: None
cible.fenetres = lambda: ['notepad "courses.txt"', "chrome (minimized)"]


class Journal:
    def __init__(self):
        self.lignes = []

    def log(self, *a, **k):
        self.lignes.append(repr((a, k)))

    def __getattr__(self, nom):
        return lambda *a, **k: self.lignes.append(repr((a, k)))


async def jouer(lignes, ecran_bouge=False, pendant=None, calme=None):
    horloge, anneau, gestes, arret = SessionClock(), FrameRing(), DryRunBackend(), KillSwitch()
    ecran = DisplayGeometry(1, 0, 0, 1280, 800, 1.0)
    anneau.push(Frame(b"\xff\xd8a", 1280, 800, horloge.now(), display=ecran))
    fournisseur = FakeProvider(script=[lignes, 'done "ok"\n'], chunk=5, delay_s=0)
    dits = []
    c = Brain(
        provider=fournisseur, decider=None, ring=anneau, executor=Executor(gestes, horloge, arret),
        gate=SafetyGate(LocalDecider(), platform="windows", live=True), clock=horloge, killswitch=arret,
        config=BrainConfig(max_turns=2, platform="windows", dry_run=True, app_client=True), printer=dits.append,
    )  # fmt: skip
    if calme:
        c.user_idle = calme
    if ecran_bouge:
        agir = c.executor.execute

        async def execute(cmd, frame):
            r = await agir(cmd, frame)
            anneau.push(Frame(b"\xff\xd8b", 1280, 800, horloge.now(), display=ecran))
            return r

        c.executor.execute = execute
    if pendant:
        asyncio.get_running_loop().call_later(0.0, pendant, c)
    await c.run("Task: essai")
    return c, sum(e.kind == "mouse_down" for e in gestes.posted), gestes, dits, fournisseur


def dire(nom, valeur):
    print(json.dumps({"nom": nom, "valeur": valeur}), flush=True)


async def main():
    with tempfile.TemporaryDirectory() as d:
        a = tasks.TaskStore(Path(d) / "tasks.sqlite")
        a.add("vieille tâche")
        a.close()
        b = tasks.TaskStore(Path(d) / "tasks.sqlite")
        dire("file neuve", len(b.list()))
        b.close()

    six = "click 100 100\nwait 1\n" * 6
    dire("six clics, écran figé", (await jouer(six))[1])
    dire("six clics, écran qui change", (await jouer(six, ecran_bouge=True))[1])
    touches = lambda g: sum(e.kind == "key_down" and e.key == "tab" for e in g.posted)  # noqa: E731
    dire("huit alt+tab", touches((await jouer("press alt+tab\nwait 1\n" * 8, ecran_bouge=True))[2]))
    dire("huit tab", touches((await jouer("press tab\nwait 1\n" * 8))[2]))

    c = (await jouer("click 100 100\n", pendant=lambda b: b.interrupt("user mouse_move")))[0]
    dire("bouger n'interrompt pas", c.takeovers)
    c = (await jouer("click 100 100\n", pendant=lambda b: b.interrupt("user mouse_down")))[0]
    dire("cliquer interrompt", c.takeovers)

    t0 = asyncio.get_running_loop().time()
    _, clics, _, dits, _ = await jouer("click 100 100\n", calme=lambda: asyncio.get_running_loop().time() - t0)
    attente = asyncio.get_running_loop().time() - t0
    dire("attend que la souris soit calme", [clics, attente >= lanceur.CALME_S, any("moving the mouse" in x for x in dits)])

    # Une page chargée : ce dont parle la demande reste dans la liste, même tout en bas.
    vus = [("link", f"lien {i}", i, i) for i in range(300)] + [("link", "Contact presse", 5, 5)]
    pris = lanceur.choisir(vus, "Task: ouvre la page contact")
    sans = lanceur.NEGATION.sub(" ", "remplis tout, n'envoie rien")
    dire("liste triée par la demande, interdiction comprise", [len(pris), pris[-1][1], "envoie" in sans])

    # Un mot tapé doit donner une image neuve ; le curseur qui clignote, non.
    from freefall.capture.gate import ChangeGate
    from PIL import Image, ImageDraw, ImageFont

    page = Image.new("RGB", (1680, 1050), "white")
    mot, trait = page.copy(), page.copy()
    ImageDraw.Draw(mot).text((300, 300), "Pomme", fill="black", font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 19))
    ImageDraw.Draw(trait).rectangle((300, 300, 301, 320), fill="black")
    vus = []
    for apres in (mot, trait):
        g = ChangeGate()
        g.check(page, 0.0)
        vus.append(g.check(apres, 0.2)[1])
    dire("un mot tapé se voit, le curseur qui clignote non", vus)

    # Deux coupures d'internet, puis la réponse : la tâche continue.

    coupures = [2]
    flux = FakeProvider.stream

    async def coupe(self, *a, **k):
        if coupures[0]:
            coupures[0] -= 1
            raise httpx.ConnectError("réseau coupé")
        async for x in flux(self, *a, **k):
            yield x

    FakeProvider.stream = coupe
    dire("deux coupures d'internet", (await jouer("click 100 100\n"))[1])
    FakeProvider.stream = flux

    c, *_ = await jouer("wait 1\n")
    dire("fenêtres dites au modèle, pas au journal", ["courses.txt" in " ".join(c.hints), c.hints == c.private_hints])


sys.exit(asyncio.run(main()))
