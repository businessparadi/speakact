"""Prévient l'utilisateur sur Telegram quand il est remplacé, et lit sa réponse à une question posée (docs/10, G).

Telegram n'est lu que pendant qu'une question attend, ou pendant que l'utilisateur commande son PC depuis le téléphone (docs/10, J).
Sinon, un message qui ne répond pas à une question ouverte ne fait rien.

    messages.py preparer    clé du bot sur stdin ; affiche un lien à usage unique
    messages.py attendre    attend que l'utilisateur ouvre ce lien, puis enregistre sa conversation
    messages.py essayer | oublier | etat
    messages.py envoyer     message sur stdin (appelé par remplacant.py)
    messages.py code        code choisi par l'utilisateur sur stdin ; seule son empreinte est gardée
    messages.py telephone   dit ce qui manque pour commander depuis le téléphone : relier, code ou rien
    messages.py ecouter     donne à la barre les ordres du téléphone, une ligne JSON chacun, tant qu'elle est ouverte

La clé est chiffrée par Windows pour cet utilisateur. Elle fait partie de l'adresse appelée : aucune adresse n'est affichée.
"""

import base64
import contextlib
import ctypes
import hashlib
import hmac
import json
import msvcrt
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import langue  # noqa: E402

LIEN = Path(os.environ.get("APPDATA", ".")) / "SkyCraft" / "telegram.key"
ATTENTE = LIEN.with_name("telegram-attente.key")
CLE = re.compile(r"\d{6,12}:[\w-]{30,50}")


class Echec(Exception):
    """Une phrase pour l'utilisateur, sans adresse ni clé."""


class _Bloc(ctypes.Structure):
    _fields_ = [("n", wintypes.DWORD), ("p", ctypes.POINTER(ctypes.c_char))]


def _windows(b: bytes, chiffrer: bool) -> bytes:
    entree, sortie = _Bloc(len(b), ctypes.create_string_buffer(b, len(b))), _Bloc()
    f = ctypes.windll.crypt32.CryptProtectData if chiffrer else ctypes.windll.crypt32.CryptUnprotectData
    if not f(ctypes.byref(entree), None, None, None, None, 0, ctypes.byref(sortie)):
        raise OSError("chiffrement refusé par Windows")
    try:
        return ctypes.string_at(sortie.p, sortie.n)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(sortie.p, ctypes.c_void_p))


def ranger(f: Path, d: dict) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    neuf = f.with_suffix(".tmp")
    neuf.write_bytes(_windows(json.dumps(d).encode(), True))
    os.replace(neuf, f)


def lire(f: Path) -> dict | None:
    with contextlib.suppress(OSError, ValueError):
        return json.loads(_windows(f.read_bytes(), False))
    return None


def appeler(cle: str, methode: str, attente: float = 15, **corps):
    r = urllib.request.Request(f"https://api.telegram.org/bot{cle}/{methode}", json.dumps(corps).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=attente) as h:
            return json.load(h)["result"]
    except urllib.error.HTTPError as exc:
        raison = {401: "Telegram ne reconnaît pas cette clé.", 404: "Telegram ne reconnaît pas cette clé.", 403: "Tu as bloqué le bot dans Telegram.", 409: "Ce bot est déjà utilisé par un autre programme : crée-en un nouveau."}
        raise Echec(raison.get(exc.code, "Telegram a refusé la demande.")) from None
    except (OSError, ValueError, KeyError):
        raise ConnectionError("Telegram est injoignable : vérifie ta connexion.") from None


def preparer(cle: str) -> str:
    cle = cle.strip()
    if not CLE.fullmatch(cle):
        raise Echec("Ce n'est pas une clé de bot. Elle ressemble à 123456789:AbC…")
    bot = appeler(cle, "getMe")["username"]
    code = secrets.token_urlsafe(16)
    ranger(ATTENTE, {"cle": cle, "bot": bot, "code": code, "fin": time.time() + 600})
    return f"https://t.me/{bot}?start={code}"


def attendre(duree: float = 120) -> str:
    """Seule la conversation privée qui envoie notre code est gardée. Tout autre message est ignoré."""
    d = lire(ATTENTE)
    if not d or time.time() > d["fin"]:
        raise Echec("Colle la clé du bot, puis clique sur Relier.")
    fin, suivant = time.time() + duree, 0
    while time.time() < fin:
        try:
            nouvelles = appeler(d["cle"], "getUpdates", 30, offset=suivant, timeout=10, allowed_updates=["message"])
        except ConnectionError:
            time.sleep(2)
            continue
        for n in nouvelles:
            suivant = n["update_id"] + 1
            m = n.get("message") or {}
            if m.get("text") == f"/start {d['code']}" and m["chat"]["type"] == "private":
                ranger(LIEN, {"cle": d["cle"], "bot": d["bot"], "chat": m["chat"]["id"]})
                ATTENTE.unlink(missing_ok=True)
                LIEN.with_name("telegram-recu.key").unlink(missing_ok=True)  # chaque bot a sa propre numérotation
                envoyer("SpeakAct est relié. Je t'écrirai ici quand ton agent t'attend ou a fini. Quand je te pose une question, réponds ici.")
                return "ok"
    raise Echec("Je n'ai pas vu ton clic sur Démarrer dans Telegram. Recommence avec Relier.")


def envoyer(texte: str) -> int:
    """Le numéro du message, donné par Telegram."""
    d = lire(LIEN)
    if not d:
        raise Echec("Telegram n'est pas relié.")
    for essai in range(4):
        try:
            return appeler(d["cle"], "sendMessage", chat_id=d["chat"], text=langue.T(texte)[:1500], link_preview_options={"is_disabled": True})["message_id"]
        except ConnectionError:
            if essai == 3:
                raise
            time.sleep(5 * 3**essai)


# ---- lire la réponse à une question. Plusieurs projets peuvent attendre en même temps : un seul lit Telegram à la fois,
# et range chaque réponse avec sa question dans un fichier chiffré.


@contextlib.contextmanager
def verrou(nom: str, patient: bool = True):
    """Vrai si le verrou est à nous. Windows le rend tout seul si le programme s'arrête."""
    with open(LIEN.with_name(f"telegram-{nom}.lock"), "a+b") as f:
        while True:
            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if not patient:
                    yield False
                    return
                time.sleep(0.05)
        try:
            yield True
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


@contextlib.contextmanager
def boite():
    """{suivant, ouvertes: {numéro de message: [question, vue à]}, recus: [[question, texte]]}"""
    f = LIEN.with_name("telegram-recu.key")
    with verrou("boite"):
        d = lire(f) or {"suivant": 0, "ouvertes": {}, "recus": []}
        d["ouvertes"] = {k: v for k, v in d["ouvertes"].items() if time.time() - v[1] < 180}  # celui qui attendait s'est arrêté
        yield d
        ranger(f, d)


def relever(duree: float, autre=None) -> None:
    """« autre » reçoit (message, question ouverte ou None) pour ce qui n'est pas une réponse écrite. Sans lui, c'est ignoré."""
    lien = lire(LIEN)
    if not lien:
        return time.sleep(1)
    with boite() as d:
        suivant = d["suivant"]
    try:
        nouvelles = appeler(lien["cle"], "getUpdates", duree + 15, offset=suivant, timeout=duree, allowed_updates=["message"])
    except (ConnectionError, Echec):
        return time.sleep(3)
    avis, ordres = set(), []
    with boite() as d:
        for n in nouvelles:
            d["suivant"] = max(d["suivant"], n["update_id"] + 1)
            m = n.get("message") or {}
            # Une conversation privée porte le numéro de la personne. Un message transféré vient de quelqu'un d'autre.
            if m.get("chat", {}).get("id") != lien["chat"] or m.get("from", {}).get("id") != lien["chat"] or m["chat"].get("type") != "private" or "forward_origin" in m:
                continue
            avant = {k: v[0] for k, v in d["ouvertes"].items() if int(k) < m["message_id"]}  # jamais une question posée après
            if not avant or autre and re.match(r"\W*speak\s?act\b", m.get("text") or "", re.IGNORECASE):
                ordres.append((m, None))
                continue
            vise = str(m["reply_to_message"]["message_id"]) if m.get("reply_to_message") else None
            if vise and vise not in avant:
                avis.add("Cette question est déjà réglée. Je n'ai rien transmis.")
            elif not vise and len(set(avant.values())) > 1:
                avis.add("Plusieurs questions t'attendent. Fais glisser celle que tu veux, puis réponds.")
            elif autre and "voice" in m:
                ordres.append((m, avant[vise] if vise else next(iter(avant.values()))))
            elif not (m.get("text") or "").strip():
                avis.add("Réponds avec du texte, s'il te plaît.")
            else:
                d["recus"].append([avant[vise] if vise else next(iter(avant.values())), m["text"].strip()[:2000]])
    for a in avis:
        with contextlib.suppress(Echec, ConnectionError):
            envoyer(a)
    for o in ordres if autre else ():
        autre(*o)


class Question:
    """Une question posée sur le téléphone, ouverte jusqu'à la fin du bloc « with »."""

    def __init__(self, texte: str):
        self.numero = str(envoyer(texte))

    def __enter__(self):
        self.garder(self.numero)
        return self

    def __exit__(self, *_):
        with boite() as d:
            d["ouvertes"] = {k: v for k, v in d["ouvertes"].items() if v[0] != self.numero}
            d["recus"] = [r for r in d["recus"] if r[0] != self.numero]

    def garder(self, message: str | None = None) -> str | None:
        """Dit que la question attend toujours, et rend la réponse si elle est là."""
        with boite() as d:
            for k in {self.numero, *(k for k, v in d["ouvertes"].items() if v[0] == self.numero), *([message] if message else [])}:
                d["ouvertes"][k] = [self.numero, time.time()]
            mienne = next((r for r in d["recus"] if r[0] == self.numero), None)
            if mienne:
                d["recus"].remove(mienne)
        return mienne[1] if mienne else None

    def dire(self, texte: str) -> None:
        self.garder(str(envoyer(texte)))  # répondre à ce message, c'est répondre à la question

    def attendre(self, encore, duree: float = 8) -> str | None:
        """La réponse, ou None si « encore » dit que la question n'attend plus."""
        while encore():
            if (t := self.garder()) is not None:
                return t
            with verrou("lecture", patient=False) as a_moi:
                if a_moi:
                    relever(duree)
            if not a_moi:
                time.sleep(1)
        return None


# ---- commander le PC depuis le téléphone (docs/10, J). La barre décide et agit ; ici on vérifie seulement qui parle.
CODE = LIEN.with_name("telephone.key")
AGE_MAX, ESSAIS_MAX, REPOS, VOCAL_S, VOCAL_OCTETS = 120, 5, 2 * 3600, 60, 2_000_000


def _empreinte(code: str, sel: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", code.encode(), bytes.fromhex(sel), 200_000).hex()


def choisir_code(code: str) -> str:
    code = code.strip()
    if not re.fullmatch(r"[0-9]{4,8}", code):
        raise Echec("Choisis un code de 4 à 8 chiffres.")
    if len(set(code)) == 1 or code in "0123456789" or code in "9876543210":
        raise Echec("Ce code est trop facile à deviner. Choisis-en un autre.")
    sel = secrets.token_hex(16)
    ranger(CODE, {"sel": sel, "empreinte": _empreinte(code, sel)})
    return "ok"


def telecharger(cle: str, fichier: str) -> bytes:
    """Le message vocal, en mémoire : le son n'est jamais écrit sur le disque."""
    chemin = appeler(cle, "getFile", file_id=fichier)["file_path"]
    if not re.fullmatch(r"[\w/-]{1,80}\.\w{2,4}", chemin):
        raise Echec("Je n'ai pas pu lire ce message vocal.")
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/file/bot{cle}/{chemin}", timeout=30) as h:
            son = h.read(VOCAL_OCTETS + 1)
    except OSError:
        raise ConnectionError("Telegram est injoignable : vérifie ta connexion.") from None
    if len(son) > VOCAL_OCTETS:
        raise Echec("Ce message vocal est trop long. Une minute au plus.")
    return son


class Telephone:
    """Fermé au départ : le code l'ouvre. Il se referme après deux heures sans message, ou au cinquième mauvais code."""

    def __init__(self, donner):
        self.donner, self.cle, self.code = donner, lire(LIEN)["cle"], lire(CODE)
        self.ouvert, self.vu, self.rates = False, 0.0, 0

    def recevoir(self, m: dict, question: str | None) -> None:
        with contextlib.suppress(Echec, ConnectionError):
            try:
                if dit := self.traiter(m, question):
                    envoyer(dit)
            except Echec as exc:
                envoyer(str(exc))

    def traiter(self, m: dict, question: str | None) -> str | None:
        texte = (m.get("text") or "").strip()
        if self.ouvert and time.time() - self.vu > REPOS:
            self.ouvert = False
        if not self.ouvert:
            if not re.fullmatch(r"[0-9]{4,8}", texte):
                return "Envoie d'abord ton code, celui que tu as choisi sur ton PC."
            with contextlib.suppress(Echec, ConnectionError):  # le code ne reste pas dans la conversation
                appeler(self.cle, "deleteMessage", chat_id=m["chat"]["id"], message_id=m["message_id"])
            if time.time() - m.get("date", 0) > AGE_MAX:
                return "Ce code est trop vieux. Envoie-le encore."
            if not hmac.compare_digest(_empreinte(texte, self.code["sel"]), self.code["empreinte"]):
                self.rates += 1
                if self.rates >= ESSAIS_MAX:
                    self.donner({"e": "bloque"})
                    return "Trop de mauvais codes. J'arrête d'écouter ce téléphone. Rallume-le sur ton PC."
                return "Ce n'est pas le bon code."
            self.ouvert, self.vu, self.rates = True, time.time(), 0
            self.donner({"e": "ouvert"})
            return "C'est bon. Dis-moi quoi faire, en message vocal ou par écrit. « Stop » arrête tout."
        if time.time() - m.get("date", 0) > AGE_MAX:
            return "Ce message est arrivé trop tard, je ne l'ai pas fait. Si tu le veux encore, renvoie-le."
        self.vu = time.time()
        if v := m.get("voice"):
            if v.get("duration", 0) > VOCAL_S or v.get("file_size", 0) > VOCAL_OCTETS:
                return "Ce message vocal est trop long. Une minute au plus."
            self.donner({"e": "vocal", "son": base64.b64encode(telecharger(self.cle, v["file_id"])).decode(), "question": question})
        elif texte:
            self.donner({"e": "ordre", "texte": texte[:2000], "question": question})
        else:
            return "Je comprends les messages vocaux et le texte."
        return None


def de_la_barre(ligne: str) -> None:
    """{"dire": texte} part au téléphone, sans secret. {"question", "texte"} : une réponse dite, transcrite sur ce PC."""
    d = json.loads(ligne)
    if "dire" in d:
        from remplacant import masquer

        # Ni clé, ni numéro de carte ou de compte, même si le modèle les a lus à l'écran.
        envoyer(re.sub(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{2,4}){3,8}\b|(?<!\d)(?:\d[ -]?){12,19}(?!\d)", "***", masquer(str(d["dire"]))))
    elif d.get("question"):
        with boite() as b:
            b["recus"].append([str(d["question"]), str(d["texte"])[:2000]])


def ecouter() -> None:
    if etat := telephone():
        raise Echec(etat)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    def donner(d: dict) -> None:
        print(json.dumps(d), flush=True)

    def barre() -> None:
        for ligne in sys.stdin.buffer:
            with contextlib.suppress(Echec, ConnectionError, ValueError):
                de_la_barre(ligne.decode("utf-8-sig"))
        os._exit(0)  # la barre est fermée

    threading.Thread(target=barre, daemon=True).start()
    tel = Telephone(donner)
    envoyer("SpeakAct est prêt sur ton PC. Envoie ton code pour commencer.")
    donner({"e": "pret"})
    while True:
        with verrou("lecture"):  # une question du remplaçant lit alors ses réponses dans la boîte
            relever(20, tel.recevoir)


def telephone() -> str:
    return "relier" if not lire(LIEN) else "code" if not lire(CODE) else ""


def prevenir(texte: str) -> None:
    """Envoie dans un programme à part : l'agent n'attend pas, même si la connexion est lente."""
    if not LIEN.exists():
        return
    p = subprocess.Popen(
        [sys.executable, "-I", "-X", "utf8", os.path.abspath(__file__), "envoyer"],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000 | 0x00000200, close_fds=True,
    )  # fmt: skip
    p.stdin.write(texte.encode())
    p.stdin.close()


def main(a: list[str]) -> int:
    try:
        if a == ["preparer"]:
            print(preparer(sys.stdin.buffer.read().decode("utf-8-sig")))
        elif a == ["attendre"]:
            print(attendre())
        elif a == ["essayer"]:
            envoyer("Essai de SpeakAct : tout fonctionne.")
            print("ok")
        elif a == ["envoyer"]:
            envoyer(sys.stdin.buffer.read().decode("utf-8"))
        elif a == ["oublier"]:
            LIEN.unlink(missing_ok=True)
            ATTENTE.unlink(missing_ok=True)
            LIEN.with_name("telegram-recu.key").unlink(missing_ok=True)
            CODE.unlink(missing_ok=True)
            print("ok")
        elif a == ["code"]:
            print(choisir_code(sys.stdin.buffer.read().decode("utf-8-sig")))
        elif a == ["telephone"]:
            print(telephone())
        elif a == ["ecouter"]:
            ecouter()
        elif a == ["etat"]:
            print("@" + lire(LIEN)["bot"] if lire(LIEN) else "")
        else:
            print(__doc__)
            return 2
    except (Echec, ConnectionError) as exc:
        print(exc)
        return 1
    except Exception:
        print("Quelque chose n'a pas marché avec Telegram.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
