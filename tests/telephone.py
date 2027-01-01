"""Commander le PC depuis le téléphone (docs/10, J). Sortie : une ligne JSON par essai. Aucun vrai message n'est envoyé."""

import contextlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "legacy"))
os.environ["SPEAKACT_LANGUE"] = "fr"  # ces essais lisent les phrases du code ; l'anglais : tests/langue.py
import messages as msg  # noqa: E402

ENVOYES, APPELS = [], []


def faux(_cle, methode, attente=15, **corps):
    APPELS.append((methode, corps))
    if methode == "sendMessage":
        ENVOYES.append(corps["text"])
        return {"message_id": 1000 + len(ENVOYES)}
    if methode == "getUpdates":
        return [u for u in RECUS if u["update_id"] >= corps["offset"]]
    return {"file_path": CHEMIN[0]}


RECUS, CHEMIN = [], ["voice/file_1.oga"]
msg.appeler = faux


def neuf():
    d = Path(tempfile.mkdtemp())
    msg.LIEN, msg.ATTENTE, msg.CODE = d / "telegram.key", d / "attente.key", d / "telephone.key"
    for liste in (ENVOYES, APPELS, RECUS):
        liste.clear()
    msg.ranger(msg.LIEN, {"cle": "x", "bot": "b", "chat": 42})
    msg.choisir_code("4827")
    donnes = []
    return msg.Telephone(donnes.append), donnes


def ecrire(tel, texte="", qui=42, age=0, genre="private", **plus):
    n = (RECUS[-1]["update_id"] if RECUS else 0) + 1
    RECUS.append({"update_id": n, "message": {"message_id": n, "date": time.time() - age, "chat": {"id": qui, "type": genre}, "from": {"id": qui}, **({"text": texte} if texte else {}), **plus}})
    msg.relever(0, tel.recevoir)


def il_faut_le_code():
    tel, donnes = neuf()
    ecrire(tel, "ouvre la calculatrice")
    assert not donnes and "ton code" in ENVOYES[-1]
    ecrire(tel, "4827")
    assert donnes == [{"e": "ouvert"}] and ("deleteMessage", {"chat_id": 42, "message_id": 2}) in APPELS
    ecrire(tel, "ouvre la calculatrice")
    assert donnes[-1] == {"e": "ordre", "texte": "ouvre la calculatrice", "question": None}


def cinq_mauvais_codes():
    tel, donnes = neuf()
    for _ in range(4):
        ecrire(tel, "1111")
    assert not donnes
    ecrire(tel, "1111")
    assert donnes == [{"e": "bloque"}]


def un_autre_ne_commande_pas():
    tel, donnes = neuf()
    ecrire(tel, "4827")
    ecrire(tel, "ouvre la banque", qui=66)
    ecrire(tel, "ouvre la banque", genre="group")
    ecrire(tel, "ouvre la banque", forward_origin={"type": "user"})
    ecrire(tel, qui=66, voice={"file_id": "a", "duration": 2, "file_size": 10})
    assert donnes == [{"e": "ouvert"}], donnes


def un_vieux_message_ne_part_pas():
    tel, donnes = neuf()
    ecrire(tel, "4827", age=600)
    assert not donnes and "trop vieux" in ENVOYES[-1]
    ecrire(tel, "4827")
    ecrire(tel, "supprime le dossier", age=600)
    assert donnes == [{"e": "ouvert"}] and "renvoie-le" in ENVOYES[-1]


def se_referme_seul():
    tel, donnes = neuf()
    ecrire(tel, "4827")
    tel.vu -= msg.REPOS + 1
    ecrire(tel, "ouvre la calculatrice")
    assert donnes == [{"e": "ouvert"}] and "ton code" in ENVOYES[-1]


def vocal():
    tel, donnes = neuf()
    ecrire(tel, "4827")
    garde, msg.urllib.request.urlopen = msg.urllib.request.urlopen, lambda *a, **k: __import__("io").BytesIO(b"OggS...")
    try:
        ecrire(tel, voice={"file_id": "a", "duration": 2, "file_size": 10})
        assert donnes[-1]["e"] == "vocal" and donnes[-1]["son"] == "T2dnUy4uLg=="
        ecrire(tel, voice={"file_id": "a", "duration": 400, "file_size": 10})
        assert len(donnes) == 2 and "trop long" in ENVOYES[-1]
        CHEMIN[0] = "../../autre.oga"
        ecrire(tel, voice={"file_id": "a", "duration": 2, "file_size": 10})
        assert len(donnes) == 2 and "pas pu lire" in ENVOYES[-1]
    finally:
        msg.urllib.request.urlopen, CHEMIN[0] = garde, "voice/file_1.oga"


def question_de_l_agent():
    """Un vocal répond à la question de l'agent ; « SpeakAct, … » reste un ordre ; un texte ne part pas deux fois."""
    tel, donnes = neuf()
    ecrire(tel, "4827")
    with msg.boite() as b:
        b["ouvertes"]["1"] = ["1", time.time()]
    garde, msg.telecharger = msg.telecharger, lambda *_: b"x"
    try:
        ecrire(tel, voice={"file_id": "a", "duration": 2, "file_size": 10})
    finally:
        msg.telecharger = garde
    assert donnes[-1]["question"] == "1"
    msg.de_la_barre('{"question": "1", "texte": "Postgres"}')
    ecrire(tel, "SpeakAct, ouvre la calculatrice")
    assert donnes[-1]["texte"].startswith("SpeakAct") and len(donnes) == 3
    ecrire(tel, "SQLite")
    with msg.boite() as b:
        assert b["recus"] == [["1", "Postgres"], ["1", "SQLite"]] and len(donnes) == 3


def rien_de_secret_ne_part():
    neuf()
    for secret in ("4970 1012 3456 7890", "GH12 1234 5678 9012 3456", "sk-" + "a" * 30, "FR7630006000011234567890189"):
        msg.de_la_barre(json.dumps({"dire": f"Je lis {secret} ici"}))
        assert secret not in ENVOYES[-1] and "***" in ENVOYES[-1], ENVOYES[-1]
    msg.de_la_barre(json.dumps({"dire": "Terminé : 128 × 7 = 896."}))
    assert ENVOYES[-1] == "Terminé : 128 × 7 = 896."


def code_solide():
    neuf()
    assert b"4827" not in msg.CODE.read_bytes() and "4827" not in json.dumps(msg.lire(msg.CODE))
    for faible in ("0000", "1234", "123", "abcd", "123456789", "4321"):
        try:
            msg.choisir_code(faible)
        except msg.Echec:
            continue
        raise AssertionError(faible)
    with contextlib.redirect_stdout(None):
        msg.main(["oublier"])
    assert msg.telephone() == "relier" and not msg.CODE.exists()


for f in (il_faut_le_code, cinq_mauvais_codes, un_autre_ne_commande_pas, un_vieux_message_ne_part_pas, se_referme_seul, vocal, question_de_l_agent, rien_de_secret_ne_part, code_solide):
    try:
        f()
        erreur = ""
    except Exception as exc:
        erreur = f"{type(exc).__name__}: {exc}"
    print(json.dumps({"nom": f.__name__.replace("_", " "), "erreur": erreur}))
