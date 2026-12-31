"""Passe des commandes au vrai garde-fou de Freefall, avec le refus ajouté par legacy/lanceur.py. Rien n'est tapé.

Entrée : une ligne par cas, « déjà tapé|texte à taper ». Sortie : la décision, une par ligne.
"""

import asyncio
import importlib.util
import json
import sys
from pathlib import Path

from freefall.commands import parse_line
from freefall.decide.local import LocalDecider
from freefall.safety.gate import SafetyGate

spec = importlib.util.spec_from_file_location("lanceur", Path(__file__).parent.parent / "legacy" / "lanceur.py")
lanceur = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lanceur)
lanceur.interdire_secrets_bancaires()


async def main() -> None:
    for ligne in sys.stdin.read().splitlines():
        avant, texte = ligne.removeprefix("\ufeff").split("|")
        garde = SafetyGate(LocalDecider(), platform="windows", live=True)
        garde.typed_line = avant
        verdict = await garde.assess(parse_line("type " + json.dumps(texte)), None, "Task: remplis le formulaire")
        print(f"{verdict.action} {verdict.reason}")


asyncio.run(main())
