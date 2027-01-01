"""La session vocale de SpeakAct : écoute le micro en continu et transcrit sur ce PC (Parakeet v3, français et anglais).

Usage : python -I ecoute.py --paquets DOSSIER [--installer | --verifier | --fichier x.wav]

Sortie, une ligne JSON par événement :
  {"e":"pret"}  {"e":"niveau","v":0.4,"voix":0.6}  {"e":"partiel","texte":"ouvre"}  {"e":"phrase","texte":"Ouvre Chrome","ms":210}
  {"e":"erreur","texte":"..."}
Entrée : « pause » coupe le micro, « reprise » le rouvre, « fin » (ou la fermeture de stdin) arrête tout. « son » puis du PCM en
base64 (un message vocal du téléphone) rend {"e":"dictee","texte":"..."}. Avec --muet, le micro reste fermé jusqu'à « reprise ».
Le son n'est jamais écrit sur le disque ni envoyé. Le micro est fermé dès que ce programme s'arrête.
"""

import argparse
import base64
import collections
import contextlib
import ctypes
import dataclasses
import json
import msvcrt
import os
import queue
import re
import sys
import threading
import time
import wave
from ctypes import wintypes

MODELE = "parakeet:v3"
# La version nommée par Freefall 67d3757 n'existe plus chez l'éditeur. Celle-ci, du même dépôt, contient les mêmes
# fichiers : leurs tailles et empreintes SHA-256 restent celles écrites dans Freefall, et sont vérifiées par lui.
REVISION = "676e7dfc730a954fba4463b3c03611ab513fa273"
FREQUENCE = 16_000
MORCEAU = FREQUENCE * 30 // 1000  # 30 ms, comme le détecteur de voix de Freefall
SILENCE_FIN_MS = 650  # une pause plus courte au milieu d'une phrase ne la coupe pas
PARTIEL_S = 0.6
MUET_DB = -90.0  # plus bas, ce n'est pas une pièce calme mais un micro qui n'envoie rien (micro virtuel, coupé)
MUET_S = 0.3
MUET_DIRE_S = 6.0
FERMER = object()


def dire(evenement: str, **valeurs) -> None:
    sys.stdout.write(json.dumps({"e": evenement, **valeurs}, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def nettoyer(texte: str) -> str:
    """Hésitations et bruits transcrits retirés. Vide s'il ne reste aucun mot."""
    texte = re.sub(r"\b(?:euh+|heu+|hum+|hmm+|um+|uh+|ben)\b[ ,.]*", "", texte, flags=re.IGNORECASE)
    texte = re.sub(r"\s+", " ", texte).strip(" ,;-")
    return texte if re.search(r"\w", texte) else ""


class Micro:
    """Le micro par défaut de Windows (winmm), en 16 kHz mono. Aucun module à installer."""

    class Format(ctypes.Structure):
        _fields_ = [
            ("tag", wintypes.WORD), ("canaux", wintypes.WORD), ("freq", wintypes.DWORD), ("octets_s", wintypes.DWORD),
            ("bloc", wintypes.WORD), ("bits", wintypes.WORD), ("suite", wintypes.WORD),
        ]  # fmt: skip

    class Tampon(ctypes.Structure):
        _fields_ = [
            ("donnees", ctypes.c_void_p), ("taille", wintypes.DWORD), ("recus", wintypes.DWORD), ("libre", ctypes.c_size_t),
            ("etat", wintypes.DWORD), ("boucles", wintypes.DWORD), ("suivant", ctypes.c_void_p), ("reserve", ctypes.c_size_t),
        ]  # fmt: skip

    @staticmethod
    def combien() -> int:
        return ctypes.WinDLL("winmm").waveInGetNumDevs()

    def __init__(self, appareil: int = -1, nombre: int = 12):  # -1 : le micro par défaut de Windows
        self.mm = ctypes.WinDLL("winmm")
        self.h = ctypes.c_void_p()
        self.signal = threading.Event()
        f = self.Format(1, 1, FREQUENCE, FREQUENCE * 2, 2, 16, 0)
        self._rappel = ctypes.WINFUNCTYPE(None, ctypes.c_void_p, wintypes.UINT, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t)(
            lambda *_: self.signal.set()
        )
        code = self.mm.waveInOpen(ctypes.byref(self.h), ctypes.c_uint(appareil & 0xFFFFFFFF), ctypes.byref(f), self._rappel, 0, 0x30000)
        if code:
            raise OSError(
                "Aucun micro utilisable. Branche un micro, ou autorise-le dans Paramètres > Confidentialité > Microphone."
            )
        infos, quel = ctypes.create_string_buffer(80), wintypes.UINT()  # WAVEINCAPSW : le nom commence à l'octet 8
        self.mm.waveInGetID(self.h, ctypes.byref(quel))
        self.mm.waveInGetDevCapsW(ctypes.c_size_t(quel.value), infos, 80)
        self.appareil, self.nom = quel.value, infos.raw[8:72].decode("utf-16-le", "replace").split("\0")[0].strip()
        self.tampons = []
        for _ in range(nombre):
            octets = ctypes.create_string_buffer(MORCEAU * 2)
            t = self.Tampon(ctypes.addressof(octets), MORCEAU * 2)
            self.mm.waveInPrepareHeader(self.h, ctypes.byref(t), ctypes.sizeof(t))
            self.mm.waveInAddBuffer(self.h, ctypes.byref(t), ctypes.sizeof(t))
            self.tampons.append((t, octets))
        self.i = 0
        self.mm.waveInStart(self.h)

    def lire(self, attente: float = 0.3) -> bytes:
        """Le morceau suivant, ou b"" si rien n'est arrivé à temps."""
        t, octets = self.tampons[self.i]
        fin = time.monotonic() + attente
        while not t.etat & 1:  # WHDR_DONE
            self.signal.clear()
            if t.etat & 1:
                break
            if not self.signal.wait(max(0.0, fin - time.monotonic())):
                return b""
        son = octets.raw[: t.recus]
        t.etat &= ~1
        t.recus = 0
        self.mm.waveInAddBuffer(self.h, ctypes.byref(t), ctypes.sizeof(t))
        self.i = (self.i + 1) % len(self.tampons)
        return son

    def fermer(self) -> None:
        if not self.h:
            return
        self.mm.waveInStop(self.h)
        self.mm.waveInReset(self.h)
        for t, _ in self.tampons:
            self.mm.waveInUnprepareHeader(self.h, ctypes.byref(t), ctypes.sizeof(t))
        self.mm.waveInClose(self.h)
        self.h = ctypes.c_void_p()


class ChoixMicro:
    """Le micro par défaut, sauf s'il n'envoie qu'un silence total : les autres sont alors ouverts aussi, et le premier
    qui envoie du son est gardé. Les autres sont refermés aussitôt."""

    def __init__(self, ouvrir=Micro, combien=Micro.combien, force=None):
        from freefall.audio.vad import rms_dbfs

        self.ouvrir, self.combien, self.force = ouvrir, combien, force or rms_dbfs
        self.prefere, self.micro, self.autres = -1, None, []
        self.rouvrir()

    def rouvrir(self) -> None:
        self.micro, self.vivant, self.debut, self.dit = self.ouvrir(self.prefere), False, None, False

    def fermer(self) -> None:
        for m in [*self.autres, *([self.micro] if self.micro else [])]:
            m.fermer()
        self.micro, self.autres = None, []

    def lire(self, maintenant: float) -> bytes:
        son = self.micro.lire()
        if self.vivant or not son:
            return son
        self.debut = maintenant if self.debut is None else self.debut
        for m, s in [(self.micro, son), *((m, m.lire(0)) for m in self.autres)]:
            if s and self.force(s) > MUET_DB:
                for autre in {self.micro, *self.autres} - {m}:
                    autre.fermer()
                self.micro, self.autres, self.vivant, self.prefere = m, [], True, m.appareil
                dire("micro", texte=m.nom)
                return s
        if not self.autres and maintenant - self.debut >= MUET_S:
            for n in range(self.combien()):
                if n != self.micro.appareil:
                    with contextlib.suppress(OSError):
                        self.autres.append(self.ouvrir(n))
        if not self.dit and maintenant - self.debut >= MUET_DIRE_S:
            self.dit = True
            dire("muet")  # aucun micro n'envoie de son ; on continue quand même d'écouter
        return son


class Transcripteur(threading.Thread):
    """Transcrit à part, pour que le micro ne perde rien. Une phrase finie passe toujours avant un texte partiel."""

    def __init__(self, transcrire):
        super().__init__(daemon=True)
        self.transcrire = transcrire
        self.travaux: queue.Queue = queue.Queue()
        self.numero = 0  # phrase en cours : un partiel d'une phrase finie est jeté
        self.occupe = False

    def partiel(self, son: bytes) -> None:
        if not self.occupe and self.travaux.empty():
            self.travaux.put((self.numero, son, False))

    def phrase(self, son: bytes) -> None:
        self.travaux.put((self.numero, son, True))
        self.numero += 1

    def run(self) -> None:
        while (travail := self.travaux.get()) is not FERMER:
            numero, son, finie = travail
            self.occupe = True
            t0 = time.perf_counter()
            try:
                if finie == "dictee":
                    dire("dictee", texte=nettoyer(" ".join(self.transcrire(bout, FREQUENCE) for bout in bouts(son))))
                    continue
                texte = nettoyer(self.transcrire(son, FREQUENCE))
                if finie:
                    dire("phrase", texte=texte, ms=round((time.perf_counter() - t0) * 1000))
                elif texte and numero == self.numero:
                    dire("partiel", texte=texte)
            except Exception as exc:
                dire("erreur", texte=f"Transcription impossible : {type(exc).__name__}")
            finally:
                self.occupe = False


def bouts(son: bytes, maximum: int = 25) -> list[bytes]:
    """Un long message, coupé aux endroits les plus calmes : le modèle comprend mal plus de 30 secondes d'un coup."""
    from freefall.audio.vad import rms_dbfs

    morceaux, pas = [], MORCEAU * 2
    while len(son) > maximum * FREQUENCE * 2:
        fin = maximum * FREQUENCE * 2 // pas
        calme = min(range(fin - 5000 // 30, fin), key=lambda i: rms_dbfs(son[i * pas : (i + 1) * pas]))
        morceaux.append(son[: calme * pas])
        son = son[calme * pas :]
    return [*morceaux, son]


class Decoupeur:
    """Suit la voix dans le flux et confie les phrases au transcripteur."""

    def __init__(self, transcripteur: Transcripteur):
        self.t = transcripteur
        self.vider()

    def vider(self) -> None:
        from freefall.audio.vad import EnergyVAD

        self.vad = EnergyVAD(rate=FREQUENCE, hangover_ms=SILENCE_FIN_MS, max_utterance_s=30.0)
        self.dernier = 0.0
        self.niveaux = collections.deque(maxlen=3 * FREQUENCE // MORCEAU)

    def morceau(self, son: bytes, maintenant: float) -> None:
        du = maintenant - self.dernier >= PARTIEL_S
        for ev in self.vad.feed(son, emit_speech=du):
            if ev.kind == "start":
                self.dernier = maintenant
            elif ev.kind == "speech":
                self.dernier = maintenant
                self.t.partiel(ev.pcm)
            elif ev.kind == "end":
                self.t.phrase(ev.pcm)

    def voix(self, force: float) -> float:
        """Pour l'animation : 0 sans voix, sinon sa force. Une voix monte et descend sans cesse, un ventilateur reste
        égal : le bruit de la pièce est donc le niveau le plus bas des 3 dernières secondes."""
        self.niveaux.append(force)
        calme = sorted(self.niveaux)[len(self.niveaux) // 10]
        dessus = force - max(self.vad.min_db, calme + 9)
        return round(min(1.0, 0.25 + dessus / 25), 2) if dessus > 0 else 0.0

    def finir(self) -> None:
        for ev in self.vad.flush():
            self.t.phrase(ev.pcm)


def lignes_recues():
    """Les lignes écrites par la barre, sans jamais rester bloqué dans une lecture : sous Windows, une lecture en attente
    sur stdin fige le chargement des DLL (numpy, onnxruntime), et le modèle ne se chargeait jamais."""
    k32 = ctypes.WinDLL("kernel32")
    tube = ctypes.c_void_p(msvcrt.get_osfhandle(0))
    dispo, reste = ctypes.c_ulong(), b""
    while k32.PeekNamedPipe(tube, None, 0, None, ctypes.byref(dispo), None):
        if not dispo.value:
            time.sleep(0.05)
            continue
        *lignes, reste = (reste + os.read(0, dispo.value)).split(b"\n")
        yield from lignes


def ordres(file: queue.Queue) -> None:
    for ligne in lignes_recues():
        file.put(ligne.decode("utf-8", "replace").strip().lstrip("\ufeff"))
    file.put("fin")  # la barre est fermée


def ecouter(transcrire, muet: bool = False) -> int:
    from freefall.audio.vad import rms_dbfs

    file: queue.Queue = queue.Queue()
    threading.Thread(target=ordres, args=(file,), daemon=True).start()
    t = Transcripteur(transcrire)
    d = Decoupeur(t)
    try:
        choix = None if muet else ChoixMicro()
    except OSError as exc:
        dire("erreur", texte=str(exc))
        return 3
    # Le micro s'ouvre d'abord : on peut parler tout de suite, le modèle se charge pendant la première phrase.
    dire("pret")
    t.travaux.put((-1, b"\0" * FREQUENCE, False))
    t.start()
    dernier_niveau = voix = 0.0
    try:
        while True:
            try:
                ordre = file.get(block=choix is None or choix.micro is None)
            except queue.Empty:
                ordre = None
            if ordre == "fin":
                return 0
            if ordre and ordre.startswith("son "):
                t.travaux.put((-1, base64.b64decode(ordre[4:]), "dictee"))
                continue
            if choix is None:
                if ordre != "reprise":
                    continue
                choix = ChoixMicro()
            elif ordre == "pause" and choix.micro is not None:
                choix.fermer()  # vraiment coupé : le témoin de Windows s'éteint aussi
                d.vider()
            elif ordre == "reprise" and choix.micro is None:
                choix.rouvrir()
            if choix.micro is None:
                continue
            son = choix.lire(time.monotonic())
            if not son:
                continue
            maintenant = time.monotonic()
            force = rms_dbfs(son)
            d.morceau(son, maintenant)
            voix = max(voix, d.voix(force))
            if maintenant - dernier_niveau >= 0.08:
                dernier_niveau = maintenant
                dire("niveau", v=round(max(0.0, min(1.0, (force + 55) / 40)), 2), voix=voix)
                voix = 0.0
    except OSError as exc:
        dire("erreur", texte=str(exc))
        return 3
    finally:
        if choix is not None:
            choix.fermer()


def transcrire_fichier(chemin: str, transcrire) -> int:
    """Pour les tests : le même découpage que le micro, à partir d'un fichier WAV 16 kHz mono."""
    with wave.open(chemin, "rb") as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (FREQUENCE, 1, 2):
            dire("erreur", texte="WAV attendu : 16 kHz, mono, 16 bits")
            return 2
        son = w.readframes(w.getnframes())
    t = Transcripteur(transcrire)
    t.start()
    d = Decoupeur(t)
    for i in range(0, len(son), MORCEAU * 2):
        d.morceau(son[i : i + MORCEAU * 2], i / 2 / FREQUENCE)
    d.finir()
    t.travaux.put(FERMER)
    t.join()
    return 0


def main() -> int:
    p = argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument("--paquets", required=True)
    p.add_argument("--installer", action="store_true")
    p.add_argument("--verifier", action="store_true")
    p.add_argument("--fichier")
    p.add_argument("--muet", action="store_true")
    a = p.parse_args()
    sys.path.insert(0, a.paquets)
    from freefall.audio import local_speech as parole

    parole.MODELS[MODELE] = dataclasses.replace(parole.MODELS[MODELE], revision=REVISION)
    if a.installer:
        vu = [-1]

        def avance(part: float) -> None:
            if int(part * 20) != vu[0]:
                vu[0] = int(part * 20)
                print(f"  {vu[0] * 5} %", flush=True)

        try:
            parole.install(MODELE, avance)
        except parole.LocalSpeechError as exc:
            print(f"  {exc}")
            return 1
        return 0
    if parole.problem(MODELE):
        dire("erreur", texte="La voix n'est pas encore installée.")
        return 4
    if a.verifier:
        dire("pret")
        return 0

    def transcrire(son: bytes, frequence: int) -> str:
        return parole._run(MODELE, son, frequence)

    return transcrire_fichier(a.fichier, transcrire) if a.fichier else ecouter(transcrire, a.muet)


if __name__ == "__main__":
    sys.exit(main())
