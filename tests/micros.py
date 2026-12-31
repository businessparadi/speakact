"""Le choix du micro d'ecoute.py, avec de faux micros. Affiche « ok » ou l'erreur."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "legacy"))
import ecoute  # noqa: E402

RIEN, SON = b"\0" * 960, b"\x00\x10" * 480


class Faux:
    ouverts: list = []

    def __init__(self, vivants, appareil):
        self.appareil = max(appareil, 0)
        self.nom, self.son = f"micro {self.appareil}", SON if self.appareil in vivants else RIEN
        Faux.ouverts.append(self.appareil)

    def lire(self, attente=0.3):
        return self.son

    def fermer(self):
        Faux.ouverts.remove(self.appareil)


def essai(vivants: set, nombre: int, duree: float = 2.0):
    Faux.ouverts, dits = [], []
    ecoute.dire = lambda e, **v: dits.append((e, v.get("texte")))
    c = ecoute.ChoixMicro(lambda n: Faux(vivants, n), lambda: nombre)
    t = 0.0
    while t < duree:
        c.lire(t)
        t += 0.03
    return c, dits


c, dits = essai({0, 1}, 2)
assert dits == [("micro", "micro 0")] and Faux.ouverts == [0], "le micro par défaut, vivant, doit rester"

c, dits = essai({1}, 3)
assert dits == [("micro", "micro 1")] and Faux.ouverts == [1], "un micro muet laisse sa place, les autres sont refermés"
c.fermer()
assert Faux.ouverts == [], "en pause, aucun micro ouvert"
c.rouvrir()
assert Faux.ouverts == [1], "à la reprise, le bon micro tout de suite"

c, dits = essai(set(), 2, 8.0)
assert dits == [("muet", None)], "tout est muet : le dire une fois"
c.fermer()
assert Faux.ouverts == [], "aucun micro oublié"
# L'animation : rien pour un bruit régulier, même présent dès l'ouverture du micro ; la voix, elle, se voit.
d = ecoute.Decoupeur(None)
d.vider()
bruit = [d.voix(-35.0 + n % 3) for n in range(200)]
assert not any(bruit), "un ventilateur ne fait pas bouger la goutte"
assert d.voix(-18.0) > 0.4, "une voix par-dessus le ventilateur se voit"
assert d.voix(-35.0) == 0, "elle s'arrête : plus rien"
print("ok")
