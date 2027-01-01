"""Trading avec BloFin (docs/11) : analyse, ordre protégé, suivi, journal. Compte de démonstration ou vrai argent.

    bourse.py relier demo|reel     clé, secret et phrase secrète sur stdin, une par ligne
    bourse.py oublier demo|reel  |  compte demo|reel  |  veille oui|non  |  etat
    bourse.py demander             la phrase de l'utilisateur sur stdin : une analyse, ou un ordre à valider
    bourse.py placer               l'ordre validé par la touche Entrée, tel qu'il a été montré, sur stdin
    bourse.py suivre               trades finis, occasion à proposer

Chaque réponse est une ligne JSON : « texte » à dire, et « ordre » s'il faut la touche Entrée. Aucun ordre n'est envoyé
ailleurs que dans `placer`. Il part avec son stop, et si le stop manque, la position est refermée aussitôt.
Les clés sont chiffrées par Windows. Aucune fonction ici ne retire ni ne transfère d'argent.
"""

import base64
import contextlib
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import langue  # noqa: E402
import marche  # noqa: E402
from messages import lire, ranger  # noqa: E402

DOSSIER = Path(os.environ.get("APPDATA", ".")) / "SkyCraft"
SITE = {"demo": "https://demo-trading-openapi.blofin.com", "reel": "https://openapi.blofin.com"}
RISQUE, JOUR, LEVIER = 0.005, 0.02, 5  # part du compte risquée par trade, perte maximale du jour, levier maximal
GLISSE = 0.001  # au-delà de 0,1 % d'écart, l'ordre ne se fait pas du tout
VALABLE = 90  # secondes entre l'ordre montré et l'ordre envoyé
MONNAIES = {
    "BTC": "bitcoins?|btc", "ETH": "ethereum|éther|ether|eth", "SOL": "solana|sol", "XRP": "xrp|ripple", "DOGE": "dogecoin|doge", "LTC": "litecoin|ltc",
}
NOMS = {"BTC": "Bitcoin", "ETH": "Ethereum", "SOL": "Solana", "XRP": "XRP", "DOGE": "Dogecoin", "LTC": "Litecoin"}


class Echec(Exception):
    """Une phrase pour l'utilisateur, sans clé."""


class Incertain(Exception):
    """La demande est peut-être passée : il faut regarder, jamais renvoyer."""


# ---- BloFin


def signer(secret: str, chemin: str, methode: str, heure: str, unique: str, corps: str) -> str:
    h = hmac.new(secret.encode(), (chemin + methode + heure + unique + corps).encode(), hashlib.sha256).hexdigest()
    return base64.b64encode(h.encode()).decode()  # le texte hexadécimal, pas ses octets : ainsi le veut BloFin


RAISONS = {
    "152401": "BloFin ne connaît pas cette clé. Une clé de démonstration ne marche qu'en démonstration.",
    "152402": "Cette clé a expiré : crée-en une nouvelle sur BloFin.",
    "152404": "Cette clé n'a pas le droit de trader. Coche « Trade » sur BloFin.",
    "152405": "L'heure de ton PC est fausse : règle-la dans Windows.",
    "152411": "L'heure de ton PC est fausse : règle-la dans Windows.",
    "152406": "Cette clé n'accepte que certaines adresses internet, et pas la tienne.",
    "152408": "La phrase secrète n'est pas la bonne.",
    "152409": "Le secret n'est pas le bon.",
    "103003": "Il n'y a pas assez d'argent disponible sur le compte.",
    "150004": "Il n'y a pas assez d'argent disponible sur le compte.",
}


def appeler(compte: str, methode: str, chemin: str, cle: dict | None = None, corps=None, **demande):
    if demande:
        chemin += "?" + urllib.parse.urlencode(demande)
    texte = "" if corps is None else json.dumps(corps, separators=(",", ":"))
    entetes = {"Content-Type": "application/json"}
    if cle:
        heure, unique = str(int(time.time() * 1000)), secrets.token_hex(16)
        entetes |= {
            "ACCESS-KEY": cle["cle"], "ACCESS-PASSPHRASE": cle["phrase"], "ACCESS-TIMESTAMP": heure, "ACCESS-NONCE": unique,
            "ACCESS-SIGN": signer(cle["secret"], chemin, methode, heure, unique, texte),
        }
    try:
        r = urllib.request.Request(SITE[compte] + chemin, texte.encode() or None, entetes, method=methode)
        with urllib.request.urlopen(r, timeout=12) as h:
            d = json.load(h)
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 429):
            raise Echec("BloFin refuse les demandes pour l'instant. Réessaie dans 5 minutes.") from None
        raise Incertain from None
    except (OSError, ValueError):
        raise Incertain from None
    details = d.get("data")
    premier = details[0] if isinstance(details, list) and details else details
    code = str(d.get("code"))
    if code == "0" and methode == "POST" and isinstance(premier, dict):
        code = str(premier.get("code") or "0")  # BloFin répond « 0 » en haut même quand l'ordre est refusé
    if code != "0":
        raise Echec(RAISONS.get(code, f"BloFin a refusé (code {re.sub(r'[^0-9]', '', code)[:8] or 'inconnu'})."))
    return details


def coffre(compte: str) -> Path:
    return DOSSIER / f"blofin-{compte}.key"


def reglages() -> dict:
    return {"compte": "demo", "veille": False, "vus": {}} | (lire(DOSSIER / "bourse.dat") or {})


def regler(**k) -> None:
    ranger(DOSSIER / "bourse.dat", reglages() | k)


def journal() -> list[dict]:
    return (lire(DOSSIER / "bourse-journal.dat") or {}).get("trades", [])


def ecrire_journal(l: list[dict]) -> None:
    ranger(DOSSIER / "bourse-journal.dat", {"trades": l})


def cle_de(compte: str) -> dict:
    c = lire(coffre(compte))
    if not c:
        raise Echec("Ton compte BloFin " + ("réel" if compte == "reel" else "de démonstration") + " n'est pas encore relié. Dis « trading ».")
    return c


def relier(compte: str, texte: str) -> str:
    l = [x.strip() for x in texte.splitlines() if x.strip()]
    if len(l) != 3:
        raise Echec("Il faut la clé, le secret et la phrase secrète.")
    c = dict(zip(("cle", "secret", "phrase"), l))
    d = appeler(compte, "GET", "/api/v1/user/query-apikey", c)
    if (d[0] if isinstance(d, list) else d).get("readOnly") == 1:
        raise Echec("Cette clé peut seulement lire. Crée-en une avec « Read » et « Trade », sans « Transfer ».")
    argent(compte, c)
    ranger(coffre(compte), c)
    regler(compte=compte)
    return "ok"


# ---- le compte


def argent(compte: str, cle: dict) -> tuple[float, float]:
    """Valeur du compte et somme disponible, en USDT."""
    d = appeler(compte, "GET", "/api/v1/account/balance", cle)
    d = d[0] if isinstance(d, list) else d
    u = next((x for x in d.get("details", []) if x.get("currency") == "USDT"), {})
    return float(u.get("equity") or 0), float(u.get("available") or 0)


def positions(compte: str, cle: dict) -> list[dict]:
    return [p for p in appeler(compte, "GET", "/api/v1/account/positions", cle) or [] if float(p.get("positions") or 0)]


def minuit() -> int:
    j = time.localtime()
    return int(time.mktime((j.tm_year, j.tm_mon, j.tm_mday, 0, 0, 0, 0, 0, -1)) * 1000)


def resultats(compte: str, cle: dict, depuis: int, **k) -> tuple[float, int]:
    """Gains et pertes encaissés depuis cette heure, frais déduits, et nombre d'exécutions lues."""
    l = appeler(compte, "GET", "/api/v1/trade/fills-history", cle, begin=depuis, end=int(time.time() * 1000) + 60000, limit=100, **k) or []
    return sum(float(x.get("fillPnl") or 0) - abs(float(x.get("fee") or 0)) for x in l), len(l)


def reste_du_jour(compte: str, cle: dict, valeur: float, ouvertes: list[dict]) -> float:
    """Ce qu'on peut encore perdre aujourd'hui. Les stops des trades ouverts comptent comme déjà perdus."""
    fait, n = resultats(compte, cle, minuit())
    if n >= 100:
        raise Echec("Il y a déjà eu trop de mouvements aujourd'hui pour compter la perte du jour. On reprend demain.")
    inst = {p["instId"] for p in ouvertes}
    suivis = [t for t in journal() if t["compte"] == compte and not t.get("fin") and t["inst"] in inst]
    if inst - {t["inst"] for t in suivis}:
        raise Echec("Tu as une position que je n'ai pas ouverte : je ne connais pas son risque. Ferme-la d'abord, ou gère-la sur BloFin.")
    return JOUR * (valeur - min(fait, 0)) + min(fait, 0) - sum(t["risque"] for t in suivis)


# ---- lire le marché


def bougies(inst: str, unite: str = "4H", n: int = 600) -> list[tuple]:
    """Toujours les vrais prix, même en démonstration. La bougie en cours est laissée de côté."""
    d = appeler("reel", "GET", "/api/v1/market/candles", instId=inst, bar=unite, limit=n)
    b = sorted((int(x[0]), *(float(y) for y in x[1:6])) for x in d if x[8] == "1")
    if len(b) < marche.RECUL + 60:
        raise Echec("Il n'y a pas assez d'historique pour analyser ce marché.")
    return b


def dire(x: float) -> str:
    """48163.3 -> « 48 163 » ; 0.12345 -> « 0,1235 »."""
    n = 0 if abs(x) >= 1000 else 2 if abs(x) >= 10 else 4
    return f"{x:,.{n}f}" if langue.code() == "en" else f"{x:,.{n}f}".replace(",", " ").replace(".", ",")


def analyser(m: str) -> tuple[str, list[tuple], dict]:
    inst = m + "-USDT"
    b, jour = bougies(inst), bougies(inst, "1D", 400)
    k, kj = marche.mesures(b), marche.mesures(jour)
    i, prix = len(b) - 1, b[-1][4]
    t, tj = marche.tendance(k, b, i), marche.tendance(kj, jour, len(jour) - 1)
    z = marche.zones(k, b, i)
    bas, haut = [x for x in z if x["haut"] < prix], [x for x in z if x["bas"] > prix]
    s = marche.signal(k, b, i)
    mot = {1: "à la hausse", -1: "à la baisse", 0: "pas claire"}
    etapes = [f"Tendance : {mot[t]} sur 4 heures, {mot[tj]} sur la journée." + ("" if t == tj else " Les deux ne sont pas d'accord : prudence.")]
    if bas:
        etapes.append(f"Support : vers {dire(bas[-1]['haut'])}. Le prix s'y est retourné {bas[-1]['touches']} fois.")
    if haut:
        etapes.append(f"Résistance : vers {dire(haut[0]['bas'])}. Le prix y a buté {haut[0]['touches']} fois.")
    r = k["rsi"][i]
    etapes.append(f"Élan (RSI) : {r:.0f} sur 100, " + ("déjà très monté." if r > 70 else "déjà très descendu." if r < 30 else "rien d'extrême."))
    etapes.append(f"Mouvement habituel : {dire(k['atr'][i])} par bougie de 4 heures. Un stop plus serré saute pour rien.")
    fin = ("Une cassure vient de se faire : je peux te préparer un trade." if s else "Je ne vois pas de trade à prendre maintenant. Attendre est aussi une décision.")
    dessiner(m, b, k, z, etapes, s, guider(b, t, s))
    return f"{NOMS[m]} vaut {dire(prix)} dollars. " + etapes[0] + " " + " ".join(e.split(". ")[0].rstrip(".") + "." for e in etapes[1:3] if e[0] in "SR") + " " + fin, b, k


def guider(b: list[tuple], t: int, s: dict | None) -> dict:
    """Quoi faire maintenant, en mots simples, et le prix exact qui changerait la réponse. Les mêmes règles que marche.signal."""
    if s:
        mot = "au-dessus du plus haut" if t > 0 else "sous le plus bas"
        return {"etat": "achat" if t > 0 else "vente", "titre": "Achat possible" if t > 0 else "Vente possible", "texte": f"Le prix vient de fermer {mot} des 9 derniers jours, dans le sens de la tendance.",
                "quand": [f"Entrer : vers {dire(s['entree'])}, seulement si tu appuies sur Entrée.", f"Sortir si ça va mal : {dire(s['stop'])}.", f"Sortir si ça va bien : {dire(s['objectif'])}."]}  # fmt: skip
    if t == 0:
        return {"etat": "attendre", "titre": "Attends", "texte": "La tendance n'est pas claire. Dans ce cas, je ne propose jamais de trade.", "quand": ["Je regarderai de nouveau à la prochaine bougie de 4 heures."]}
    seuil = max(x[2] for x in b[-55:]) if t > 0 else min(x[3] for x in b[-55:])
    return {"etat": "attendre", "titre": "Attends", "texte": "La tendance est là, mais le prix n'a pas encore cassé. Entrer maintenant, c'est deviner.",
            "quand": [f"Si une bougie de 4 heures ferme {'au-dessus de' if t > 0 else 'sous'} {dire(seuil)}, {'un achat' if t > 0 else 'une vente'} devient possible."]}  # fmt: skip


def dessiner(m: str, b: list[tuple], k: dict, z: list[dict], etapes: list[str], ordre: dict | None, guide: dict) -> None:
    """La page du graphique est un fichier local : rien n'écoute sur le réseau. Elle relit ces données toutes les 5 secondes."""
    d = DOSSIER / "graphique"
    d.mkdir(parents=True, exist_ok=True)
    ici = Path(__file__).resolve().parent
    for f in ("graphique.html", "lightweight-charts.js"):
        if not (d / f).exists() or (d / f).read_bytes() != (ici / f).read_bytes():
            shutil.copyfile(ici / f, d / f)
    v = b[-300:]
    donnees = {
        "nom": NOMS[m], "heure": time.strftime("%H:%M"), "etapes": [langue.T(e) for e in etapes], "symbole": m, "prix": dire(b[-1][4]), "jour": round((b[-1][4] / b[-7][4] - 1) * 100, 2) if len(b) > 6 else 0,
        "guide": {"etat": guide["etat"], "titre": langue.T(guide["titre"]), "texte": langue.T(guide["texte"]), "quand": [langue.T(q) for q in guide["quand"]]},
        "mots": {x: langue.T(x) for x in ("moyenne 50", "moyenne 200", "support", "résistance", "entrée", "STOP", "OBJECTIF", "Bougies de 4 heures, lues à {}", "SpeakAct : le marché", "sur 24 heures", "Ce que je vois", "Les lignes", "Tu peux dire", "trade : je te prépare un ordre", "surveille : je te préviens au bon moment", "ferme : je prépare la sortie", "L'ordre part seulement avec ta touche Entrée.", "Voir sur TradingView", "le prix s'y est retourné vers le haut", "le prix y a buté", "la direction des derniers jours", "la direction de fond")}, "langue": langue.code(),
        "bougies": [{"time": x[0] // 1000, "open": x[1], "high": x[2], "low": x[3], "close": x[4]} for x in v],
        "e50": [{"time": x[0] // 1000, "value": y} for x, y in zip(v, k["e50"][-300:])],
        "e200": [{"time": x[0] // 1000, "value": y} for x, y in zip(v, k["e200"][-300:])],
        "zones": [{"prix": (x["bas"] + x["haut"]) / 2, "touches": x["touches"], "support": x["haut"] < b[-1][4]} for x in z],
        "ordre": ordre and {c: ordre[c] for c in ("entree", "stop", "objectif", "sens")},
    }
    neuf = d / "donnees.tmp"
    neuf.write_text("montrer(" + json.dumps(donnees).replace("<", "\\u003c") + ")", encoding="utf-8")
    os.replace(neuf, d / "donnees.js")


# ---- préparer un ordre


def arrondi(x: float, pas: str, vers=round) -> str:
    n = len(pas.rstrip("0").partition(".")[2]) if "." in pas else 0
    return f"{vers(x / float(pas) + (1e-9 if vers is math.floor else 0)) * float(pas):.{n}f}"


def nombre(phrase: str, mots: str) -> float | None:
    """Le chiffre dit après ce mot. Le mot sans chiffre compris : on demande, on n'invente pas."""
    if not re.search(rf"\b(?:{mots})\b", phrase, re.I):
        return None
    m = re.search(rf"\b(?:{mots})\b(?:\s+(?:à|a|de|vers|est|sur|at|to))*\s+(\d[\d\s\u00a0\u202f]*(?:[.,]\d+)?)", phrase, re.I)
    if not m:
        raise Echec("Je n'ai pas compris le prix. Redis-le en chiffres, par exemple « stop à 47000 ».")
    return float(re.sub(r"\s", "", m[1]).replace(",", "."))


def perte_au_stop(limite: float, stop: float, taille: float, contrat: float) -> float:
    return (abs(limite - stop) + marche.FRAIS * (limite + stop)) * contrat * taille


def preparer(m: str, sens: int, phrase: str = "", s: dict | None = None) -> dict:
    compte = reglages()["compte"]
    cle, inst = cle_de(compte), m + "-USDT"
    prise = appeler(compte, "GET", "/api/v1/market/instruments", instId=inst)[0]
    if prise.get("state") != "live" or prise.get("apiPermission", "full") != "full":
        raise Echec(f"BloFin ne laisse pas ouvrir de trade sur {NOMS[m]} en ce moment.")
    if appeler(compte, "GET", "/api/v1/account/position-mode", cle).get("multiPosition") in (True, "true"):
        raise Echec("Ton compte est en « positions multiples ». Choisis une seule position par marché dans les réglages de BloFin.")
    ouvertes = positions(compte, cle)
    if any(p["instId"] == inst for p in ouvertes):
        raise Echec(f"Tu as déjà une position sur {NOMS[m]}. Je n'en ouvre pas une deuxième.")
    k = s or {}
    if not s:
        b = bougies(inst)
        k = {"methode": "demande", "atr": marche.mesures(b)["atr"][-1]}
    t = appeler(compte, "GET", "/api/v1/market/tickers", instId=inst)[0]
    prix = float(t["askPrice" if sens > 0 else "bidPrice"])
    limite = float(arrondi(prix * (1 + sens * GLISSE), prise["tickSize"], math.floor if sens > 0 else math.ceil))
    stop = nombre(phrase, "stop|stop[- ]loss|sl") or k.get("stop") or prix - sens * 2 * k["atr"]
    objectif = nombre(phrase, "objectif|cible|take[- ]profit|tp|target") or k.get("objectif") or prix + sens * 3 * abs(prix - stop)
    stop, objectif = float(arrondi(stop, prise["tickSize"])), float(arrondi(objectif, prise["tickSize"]))
    if not (sens * (limite - stop) > 0 and sens * (objectif - limite) > 0):
        raise Echec(f"Ces prix ne vont pas ensemble : le prix est à {dire(prix)}, le stop à {dire(stop)}, l'objectif à {dire(objectif)}.")
    ecart = abs(limite - stop)
    if ecart / prix < 0.002:
        raise Echec("Le stop est trop près du prix : il sauterait tout de suite, et les frais mangeraient tout.")
    if ecart / prix > 0.5:
        raise Echec("Le stop est trop loin du prix.")
    valeur, libre = argent(compte, cle)
    if valeur <= 0:
        raise Echec("Il n'y a pas d'USDT sur ton compte Futures BloFin." + (" Demande de l'argent fictif sur la page de démonstration." if compte == "demo" else ""))
    part = min(RISQUE, (nombre(phrase, "risque|risk") or 100) / 100)
    risque, reste = valeur * part, reste_du_jour(compte, cle, valeur, ouvertes)
    if reste < risque:
        raise Echec("Stop pour aujourd'hui : avec ce trade, tu pourrais dépasser la perte maximale de 2 % par jour. On reprend demain.")
    contrat, pas = float(prise["contractValue"]), prise["lotSize"]
    levier = max(1, min(LEVIER, int(float(prise["maxLeverage"])), int(0.5 / (ecart / prix))))  # la liquidation reste bien plus loin que le stop
    taille = min(risque / perte_au_stop(limite, stop, 1, contrat), libre * 0.9 * levier / (limite * contrat), float(prise["maxLimitSize"]))
    ecrit = arrondi(taille, pas, math.floor)
    if float(ecrit) < float(prise["minSize"]):
        raise Echec(f"Ton compte est trop petit pour ce trade : le plus petit ordre possible risquerait plus que {dire(risque)} USDT.")
    perte = perte_au_stop(limite, stop, float(ecrit), contrat)
    gain = (abs(objectif - limite) - marche.FRAIS * (limite + objectif)) * contrat * float(ecrit)
    o = {
        "genre": "ouvrir", "compte": compte, "m": m, "inst": inst, "sens": sens, "taille": ecrit, "limite": arrondi(limite, prise["tickSize"]),
        "stop": arrondi(stop, prise["tickSize"]), "objectif": arrondi(objectif, prise["tickSize"]), "levier": levier, "risque": perte,
        "methode": k["methode"], "heure": int(time.time()), "numero": "SA" + secrets.token_hex(10),
    }
    somme = float(ecrit) * contrat * limite
    return {
        "ordre": o,
        "titre": ("VRAI ARGENT" if compte == "reel" else "Argent fictif") + " · " + ("Acheter " if sens > 0 else "Vendre à découvert ") + NOMS[m],
        "detail": f"{dire(somme)} USDT de {NOMS[m]}, levier {levier}, à {dire(limite)} au {'plus' if sens > 0 else 'moins'}\nStop à {dire(stop)} : tu perds environ {dire(perte)} USDT\nObjectif à {dire(objectif)} : tu gagnes environ {dire(gain)} USDT",
        "texte": f"{'Achat' if sens > 0 else 'Vente à découvert'} de {NOMS[m]}, {'avec du vrai argent' if compte == 'reel' else 'en argent fictif'}. Tu risques {dire(perte)} dollars pour en gagner {dire(gain)}. Appuie sur Entrée si tu es d'accord.",
    }


def preparer_fermeture(m: str | None) -> dict:
    compte = reglages()["compte"]
    l = positions(compte, cle_de(compte))
    l = [p for p in l if m is None or p["instId"] == m + "-USDT"]
    if not l:
        raise Echec("Tu n'as pas de position ouverte" + (f" sur {NOMS[m]}." if m else "."))
    if len(l) > 1:
        raise Echec("Tu as plusieurs positions : dis-moi laquelle fermer.")
    p, gain = l[0], float(l[0].get("unrealizedPnl") or 0)
    nom = NOMS.get(p["instId"].split("-")[0], p["instId"])
    return {
        "ordre": {"genre": "fermer", "compte": compte, "inst": p["instId"], "marge": p["marginMode"], "cote": p["positionSide"], "heure": int(time.time())},
        "titre": ("VRAI ARGENT" if compte == "reel" else "Argent fictif") + " · Fermer " + nom, "detail": f"Au prix du marché, tout de suite\nRésultat actuel : {'+' if gain >= 0 else '-'}{dire(abs(gain))} USDT, avant les frais",
        "texte": f"Je ferme {nom}, avec {'un gain' if gain >= 0 else 'une perte'} d'environ {dire(abs(gain))} dollars ? Appuie sur Entrée.",
    }


# ---- envoyer un ordre validé


def placer(o: dict) -> str:
    if abs(time.time() - o["heure"]) > VALABLE:
        raise Echec("Trop de temps a passé, le prix a pu bouger. Redemande-moi ce trade.")
    if o["compte"] != reglages()["compte"]:
        raise Echec("Le compte a changé entre-temps. Redemande-moi ce trade.")
    compte, inst = o["compte"], o["inst"]
    cle = cle_de(compte)
    if o["genre"] == "fermer":
        fermer(compte, cle, inst, o["marge"], o["cote"])
        return "C'est fermé."
    ouvertes = positions(compte, cle)
    valeur, _ = argent(compte, cle)
    contrat = float(appeler(compte, "GET", "/api/v1/market/instruments", instId=inst)[0]["contractValue"])
    perte = perte_au_stop(float(o["limite"]), float(o["stop"]), float(o["taille"]), contrat)  # recalculée ici, jamais crue sur parole
    juste = o["sens"] * (float(o["limite"]) - float(o["stop"])) > 0 and o["levier"] <= LEVIER and perte <= valeur * RISQUE * 1.01
    if any(p["instId"] == inst for p in ouvertes) or not juste or reste_du_jour(compte, cle, valeur, ouvertes) < perte:
        raise Echec("Ton compte a changé entre-temps. Je n'ai rien envoyé.")
    s = o["sens"]
    cote = "net" if appeler(compte, "GET", "/api/v1/account/position-mode", cle)["positionMode"] == "net_mode" else "long" if s > 0 else "short"
    reglage = {"instId": inst, "leverage": str(o["levier"]), "marginMode": "isolated"} | ({} if cote == "net" else {"positionSide": cote})
    try:
        appeler(compte, "POST", "/api/v1/account/set-leverage", cle, reglage)
    except Incertain:
        raise Echec("BloFin ne répond pas. Je n'ai rien envoyé.") from None
    ordre = {
        "instId": inst, "marginMode": "isolated", "positionSide": cote, "side": "buy" if s > 0 else "sell", "orderType": "fok",
        "price": o["limite"], "size": o["taille"], "clientOrderId": o["numero"],
        "attachAlgoOrders": [
            {"clientTpslId": o["numero"] + "tp", "tpTriggerPrice": o["objectif"], "tpOrderPrice": "-1", "size": o["taille"]},
            {"clientTpslId": o["numero"] + "sl", "slTriggerPrice": o["stop"], "slOrderPrice": "-1", "size": o["taille"]},
        ],
    }
    # Noté avant l'envoi : si le PC s'éteint au mauvais moment, le trade est quand même suivi.
    trade = {k: o[k] for k in ("compte", "inst", "sens", "taille", "limite", "stop", "objectif", "risque", "methode", "numero")} | {"debut": int(time.time() * 1000)}
    ecrire_journal([*journal(), trade])
    try:
        with contextlib.suppress(Incertain):  # jamais renvoyé : on regarde juste après s'il est passé
            appeler(compte, "POST", "/api/v1/trade/order", cle, ordre)
        etat = suivre_ordre(compte, cle, inst, o["numero"])
    except Echec:
        oublier_trade(o["numero"])
        raise
    if etat is None:
        return "Je n'arrive pas à savoir si l'ordre est passé. Regarde tout de suite tes positions sur BloFin."
    if etat.get("state") != "filled":
        oublier_trade(o["numero"])
        return "Le prix a bougé trop vite : rien n'a été acheté ni vendu."
    if not proteger(compte, cle, o, cote):
        try:
            fermer(compte, cle, inst, "isolated", cote)
            return "Le stop n'a pas pu être posé, alors j'ai refermé le trade aussitôt."
        except (Echec, Incertain):
            return "Attention : le trade est ouvert sans stop, et je n'arrive pas à le fermer. Va sur BloFin et ferme-le maintenant."
    return f"C'est fait, à {dire(float(etat.get('averagePrice') or o['limite']))}. Le stop et l'objectif sont posés chez BloFin : ils marchent même si ton PC est éteint."


def suivre_ordre(compte: str, cle: dict, inst: str, numero: str) -> dict | None:
    for _ in range(8):
        with contextlib.suppress(Incertain, Echec):
            d = appeler(compte, "GET", "/api/v1/trade/order-detail", cle, instId=inst, clientOrderId=numero)
            d = d[0] if isinstance(d, list) and d else d
            if d and d.get("state") in ("filled", "canceled", "partially_canceled"):
                return d if d["state"] != "partially_canceled" else d | {"state": "filled"}
        time.sleep(0.7)
    return None


def stop_pose(compte: str, cle: dict, inst: str, stop: str) -> bool:
    l = appeler(compte, "GET", "/api/v1/trade/orders-tpsl-pending", cle, instId=inst) or []
    return any(float(x.get("slTriggerPrice") or 0) == float(stop) and x.get("state", "live") == "live" for x in l)


def proteger(compte: str, cle: dict, o: dict, cote: str) -> bool:
    """Vrai seulement si le stop a été vu chez BloFin."""
    for essai in range(6):
        with contextlib.suppress(Incertain, Echec):
            if stop_pose(compte, cle, o["inst"], o["stop"]):
                return True
            if essai == 3:  # il n'est pas venu avec l'ordre : on le pose à part, pour toute la position
                appeler(compte, "POST", "/api/v1/trade/order-tpsl", cle, {
                    "instId": o["inst"], "marginMode": "isolated", "positionSide": cote, "side": "sell" if o["sens"] > 0 else "buy", "size": "-1",
                    "slTriggerPrice": o["stop"], "slOrderPrice": "-1", "tpTriggerPrice": o["objectif"], "tpOrderPrice": "-1",
                } | ({"reduceOnly": "true"} if cote == "net" else {}))
        time.sleep(0.7)
    return False


def fermer(compte: str, cle: dict, inst: str, marge: str, cote: str) -> None:
    with contextlib.suppress(Incertain):
        appeler(compte, "POST", "/api/v1/trade/close-position", cle, {"instId": inst, "marginMode": marge, "positionSide": cote})
    for _ in range(6):
        with contextlib.suppress(Incertain):
            if not any(p["instId"] == inst for p in positions(compte, cle)):
                return
        time.sleep(0.7)
    raise Echec("Je n'ai pas pu vérifier que c'est fermé. Regarde tes positions sur BloFin.")


def oublier_trade(numero: str) -> None:
    ecrire_journal([t for t in journal() if t["numero"] != numero])


# ---- suivre


def suivre() -> dict:
    """Appelé par la barre pendant que le trading est en marche. Ne passe aucun ordre."""
    l, dit = journal(), []
    for compte in ("demo", "reel"):
        encours = [t for t in l if t["compte"] == compte and not t.get("fin")]
        if not encours:
            continue
        cle = cle_de(compte)
        ouvertes = {p["instId"] for p in positions(compte, cle)}
        for t in encours:
            if t["inst"] in ouvertes or time.time() * 1000 - t["debut"] < 60000:
                continue
            gain, n = resultats(compte, cle, t["debut"], instId=t["inst"])
            t["fin"] = int(time.time() * 1000)
            if n:  # aucune exécution : l'ordre n'était jamais passé
                t["gain"] = gain
                dit.append(f"Ton trade sur {NOMS[t['inst'].split('-')[0]]} est fini : {'gain' if t['gain'] >= 0 else 'perte'} de {dire(abs(t['gain']))} dollars{'' if compte == 'reel' else ' fictifs'}.")
        ecrire_journal([t for t in l if not t.get("fin") or "gain" in t])
    r = reglages()
    if dit or not r["veille"]:
        return {"texte": " ".join(dit)} if dit else {}
    bougie = int(time.time() // 14400)
    if r["vus"].get("bougie") == bougie:
        return {}
    for m in MONNAIES:
        b = bougies(m + "-USDT")
        s = marche.signal(marche.mesures(b), b, len(b) - 1)
        if s and r["vus"].get(m) != b[-1][0]:
            regler(vus=r["vus"] | {m: b[-1][0]})  # une seule fois par occasion ; les autres marchés sont vus au tour suivant
            try:
                return occasion(m, s)
            except Echec as exc:
                return {"texte": f"Il y a une occasion sur {NOMS[m]}, mais je ne la prends pas. {exc}"}
    regler(vus=reglages()["vus"] | {"bougie": bougie})
    return {}


def occasion(m: str, s: dict) -> dict:
    analyser(m)
    return preparer(m, s["sens"], s=s)


def etat() -> dict:
    r, j = reglages(), journal()
    finis = [t for t in j if t.get("fin") and t["compte"] == r["compte"]]
    return {
        "compte": r["compte"], "veille": r["veille"], "demo": coffre("demo").exists(), "reel": coffre("reel").exists(),
        "suivi": r["veille"] or any(not t.get("fin") for t in j), "texte": resume(finis),
    }


def resume(finis: list[dict]) -> str:
    if not finis:
        return "Aucun trade fini pour l'instant."
    g = sum(t["gain"] > 0 for t in finis)
    total = sum(t["gain"] for t in finis)
    return f"{len(finis)} trades finis, {g} gagnants. Résultat : {'+' if total >= 0 else '-'}{dire(abs(total))} USDT." + (" C'est encore trop peu pour juger." if len(finis) < 50 else "")


# ---- comprendre la demande


def demander(phrase: str) -> dict:
    p = phrase.lower().replace("’", "'")
    m = next((k for k, v in MONNAIES.items() if re.search(rf"\b(?:{v})\b", p)), None)
    if re.search(r"\b(?:ne|n')\s*\w+\s+(?:pas|rien|plus)\b|\bdo not\b|\bdon't\b", p):
        return {"texte": "D'accord, je ne fais rien."}
    if re.search(r"\b(?:bilan|résultats?|combien j'ai|journal|results?|how much (?:have|did) i)\b", p):
        return {"texte": etat()["texte"]}
    if re.search(r"\b(?:arrête|stoppe|coupe|stop)\w*\b.*\b(?:surveill\w*|veille|trad(?!es?\b)\w*|watch\w*)|\b(?:arrête|stoppe|coupe)\w*\b.*\btrad\w*", p):
        regler(veille=False)
        return {"texte": "Je ne surveille plus le marché. Les stops déjà posés restent en place."}
    if re.search(r"\b(?:surveille|trade pour moi|cherche[- ]moi des trades|watch|trade for me)", p):
        cle_de(reglages()["compte"])
        regler(veille=True, vus={})
        return {"texte": "Je surveille six marchés, avec " + ("ton vrai argent" if reglages()["compte"] == "reel" else "de l'argent fictif") + ". Dès qu'une occasion se présente, je te la montre et tu décides avec Entrée."}
    if re.search(r"\b(?:ferme|clôture|cloture|sors|coupe|close)\w*\b", p):
        return preparer_fermeture(m)
    achat = re.search(r"\b(?:achète|achete|acheter|buy|long)\b", p)
    vente = re.search(r"\b(?:vends|vendre|sell|short|shorte|shorter)\b", p)
    if achat and vente:
        raise Echec("Acheter ou vendre ? Dis-moi un seul des deux.")
    if achat or vente:
        if not m:
            raise Echec("Sur quel marché ? Par exemple Bitcoin, Ethereum ou Solana.")
        # « Vends mon bitcoin » avec un achat ouvert veut dire : ferme-le.
        compte = reglages()["compte"]
        if vente and not re.search(r"short|découvert", p):
            if any(x["instId"] == m + "-USDT" for x in positions(compte, cle_de(compte))):
                return preparer_fermeture(m)
        o = preparer(m, 1 if achat else -1, p)
        analyser(m)
        return o
    if m:
        return {"texte": analyser(m)[0], "page": True}
    if re.search(r"\b(?:trade|occasion|marchés?|crypto)", p):
        for x in MONNAIES:
            b = bougies(x + "-USDT")
            s = marche.signal(marche.mesures(b), b, len(b) - 1)
            if s:
                return occasion(x, s)
        return {"texte": "J'ai regardé six marchés : aucun trade à prendre maintenant. Attendre est aussi une décision."}
    raise Echec("Dis-moi quel marché regarder, par exemple « analyse le Bitcoin ».")


def main(a: list[str]) -> dict:
    ordre = a[0] if a else ""
    entree = sys.stdin.buffer.read().decode("utf-8", "replace") if ordre in ("relier", "demander", "placer") else ""
    if ordre in ("relier", "oublier", "compte") and a[1] not in SITE:
        raise Echec("Compte inconnu.")
    if ordre == "relier":
        return {"texte": relier(a[1], entree)}
    if ordre == "oublier":
        coffre(a[1]).unlink(missing_ok=True)
        regler(compte="demo", veille=False)
    elif ordre == "compte":
        cle_de(a[1])
        regler(compte=a[1], veille=False)  # jamais de passage au vrai argent avec la surveillance déjà en marche
    elif ordre == "veille":
        if a[1] == "oui":
            cle_de(reglages()["compte"])
        regler(veille=a[1] == "oui", vus={})
    elif ordre == "demander":
        return demander(entree)
    elif ordre == "placer":
        return {"texte": placer(json.loads(entree))}
    elif ordre == "suivre":
        return suivre()
    elif ordre != "etat":
        raise Echec("Commande inconnue.")
    return etat()


if __name__ == "__main__":
    try:
        r = main(sys.argv[1:])
    except Echec as exc:
        r = {"texte": str(exc), "erreur": True}
    except Incertain:
        r = {"texte": "BloFin ne répond pas : vérifie ta connexion.", "erreur": True}
    except Exception as exc:  # noqa: BLE001 - jamais de détail technique ni de clé à l'écran
        r = {"texte": f"Quelque chose n'a pas marché ({type(exc).__name__}). Si tu venais de valider un ordre, regarde tes positions sur BloFin.", "erreur": True}
    print(json.dumps(r, ensure_ascii=False))
