"""La langue de SpeakAct : le code parle français, l'écran parle la langue choisie (anglais par défaut).

T("Je m'en occupe.") -> "I'm on it." Les phrases sont dans langue.en.json ; « {} » y tient la place d'un nom ou d'un chiffre.
La barre (classe Langue de skycraft.ps1) suit exactement les mêmes règles. Une phrase inconnue est rendue telle quelle :
ce que l'utilisateur, un site ou l'IA a écrit n'est donc jamais changé.
"""

import json
import os
import re
from functools import lru_cache
from pathlib import Path


@lru_cache(1)
def code() -> str:
    c = os.environ.get("SPEAKACT_LANGUE")
    if not c:
        try:
            c = (Path(os.environ["LOCALAPPDATA"]) / "SkyCraft" / "langue.txt").read_text(encoding="utf-8").strip()
        except (OSError, KeyError):
            c = ""
    return "fr" if c == "fr" else "en"


@lru_cache(1)
def _phrases():
    try:
        d = json.loads((Path(__file__).resolve().parent / "langue.en.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, []
    formes = sorted((k for k in d if "{}" in k), key=lambda k: (-len(k.replace("{}", "")), k))
    return d, [(re.compile(re.escape(k).replace(re.escape("{}"), "(.*?)") + r"\Z", re.DOTALL), d[k]) for k in formes]


def _une(x: str, fond: int):
    exacts, formes = _phrases()
    if x in exacts:
        return exacts[x]
    if x.endswith(" ?") and (r := _une(x[:-2], fond)) is not None:
        return r + "?"
    if fond < 3:
        for motif, forme in formes:
            if m := motif.match(x):
                bouts = forme.split("{}")
                return bouts[0] + "".join(T(g or "", fond + 1) + b for g, b in zip(m.groups(), bouts[1:]))
    return None


def T(texte: str, fond: int = 0) -> str:  # noqa: N802 - court, car il est partout
    x = texte.strip()
    if code() == "fr" or not x:
        return texte
    avant, apres = texte[: texte.index(x[0])], texte[len(texte.rstrip()) :]
    if (r := _une(x, fond)) is None:
        # Plusieurs phrases bout à bout : la plus longue suite connue d'abord.
        p = re.split(r"((?<=[.!?…])[ ]+|\n+)", x)
        i, r = 0, ""
        while i < len(p):
            for j in range(len(p), i, -2):
                if (j - i < len(p) or i) and (t := _une("".join(p[i:j]), fond)) is not None:
                    break
            else:
                j, t = i + 1, p[i]
            r += t + (p[j] if j < len(p) else "")
            i = j + 1
    return avant + r + apres
