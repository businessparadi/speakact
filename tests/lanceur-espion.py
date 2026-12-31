"""Lance le vrai legacy/lanceur.py : vraies options, vraie configuration, vrai consentement de Freefall.

Seule la boucle de l'agent est remplacée, donc rien n'agit sur le PC.
"""

import base64
import runpy
import sys
from pathlib import Path

from freefall import cli
from freefall.safety.terminal import ask_line


class Entree:
    """stdin, en notant si Freefall était déjà chargé quand le lanceur a commencé à attendre la tâche."""

    def __init__(self, flux):
        self.flux = flux
        self.charge = None

    def readline(self, *args):
        if self.charge is None:
            self.charge = all(f"freefall.{m}" in sys.modules for m in ("brain", "capture", "safety.gate"))
        return self.flux.readline(*args)

    def __getattr__(self, nom):
        return getattr(self.flux, nom)


entree = sys.stdin = Entree(sys.stdin)


async def espion(args, cfg) -> int:
    print(f"charge avant la tache : {entree.charge}")
    print("recu " + base64.b64encode(args.text.encode("utf-8")).decode("ascii"))
    demande = cfg.confirmations and not args.no_confirm
    print(f"reglages confirmations={demande} risk_check={cfg.risk_check} risk_threshold={cfg.risk_threshold}")
    reponse = ask_line("\n[confirm] test. Run it? [y/N] ")
    print("reponse " + ascii(reponse))
    return 0


cli._run_async = espion
runpy.run_path(str(Path(__file__).parent.parent / "legacy" / "lanceur.py"), run_name="__main__")
