"""Trading (docs/11) face à un faux BloFin qui peut tomber en panne. Sortie : une ligne JSON par cas."""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ["APPDATA"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "legacy"))
os.environ["SPEAKACT_LANGUE"] = "fr"  # ces essais lisent les phrases du code ; l'anglais : tests/langue.py
import bourse  # noqa: E402
import marche  # noqa: E402

VRAI_APPEL = bourse.appeler
bourse.time.sleep = lambda s: None


class Faux:
    """Bitcoin à 50 000, 10 000 USDT. `panne` : le chemin qui échoue, et comment."""

    def __init__(self, **k):
        self.valeur, self.pos, self.stops, self.fills, self.envois, self.panne, self.etat = 10000.0, [], [], [], [], {}, "filled"
        self.__dict__.update(k)

    def __call__(self, compte, methode, chemin, cle=None, corps=None, **q):
        fin = chemin.rsplit("/", 1)[1]
        if methode == "POST":
            self.envois.append((compte, fin, corps))
        p = self.panne.get(fin)
        if p == "refus":
            raise bourse.Echec("refus")
        if p == "avant":
            raise bourse.Incertain
        r = getattr(self, "_" + fin.replace("-", "_"))(corps, q)
        if p == "après":  # la demande est passée, la réponse s'est perdue
            raise bourse.Incertain
        return r

    def _instruments(self, c, q): return [{"instId": q["instId"], "contractValue": "0.001", "maxLeverage": "150", "minSize": "0.1", "lotSize": "0.1", "tickSize": "0.1", "maxLimitSize": "1000000", "state": "live", "apiPermission": "full"}]
    def _position_mode(self, c, q): return {"positionMode": "net_mode", "multiPosition": False}
    def _positions(self, c, q): return self.pos
    def _tickers(self, c, q): return [{"askPrice": "50000", "bidPrice": "49999.9"}]
    def _candles(self, c, q): return [[str(i * 14400000), "50000", "50500", "49500", "50000", "1", "1", "1", "1"] for i in range(q["limit"])]
    def _balance(self, c, q): return {"details": [{"currency": "USDT", "equity": str(self.valeur), "available": str(self.valeur)}]}
    def _fills_history(self, c, q): return self.fills
    def _set_leverage(self, c, q): return {}
    def _order_detail(self, c, q): return {"orderId": "1", "state": self.etat, "averagePrice": "50000"} if any(e[1] == "order" for e in self.envois) else {}
    def _orders_tpsl_pending(self, c, q): return self.stops
    def _query_apikey(self, c, q): return {"readOnly": 0}

    def _order(self, c, q):
        if self.etat == "filled":
            self.pos = [{"instId": c["instId"], "positions": c["size"], "marginMode": "isolated", "positionSide": "net"}]
            if not self.panne.get("stop"):
                self.stops = [{"slTriggerPrice": c["attachAlgoOrders"][1]["slTriggerPrice"], "state": "live"}]
        return [{"orderId": "1", "code": "0"}]

    def _order_tpsl(self, c, q): self.stops = [{"slTriggerPrice": c["slTriggerPrice"], "state": "live"}]; return {"code": "0"}
    def _close_position(self, c, q): self.pos = []; return {}


def scene(compte="demo", **k):
    bourse.appeler = f = Faux(**k)
    bourse.ecrire_journal([])
    for c in ("demo", "reel"):
        bourse.ranger(bourse.coffre(c), {"cle": "k", "secret": "s", "phrase": "p"})
    bourse.regler(compte=compte, veille=False, vus={})
    return f


def refus(fait) -> str:
    try:
        return "accepté : " + str(fait())
    except bourse.Echec as exc:
        return "refus : " + str(exc)


def ordres(f): return [e[1] for e in f.envois]


CAS = {}
def cas(nom):
    return lambda f: CAS.setdefault(nom, f)


@cas("signature de BloFin")
def _():
    # Calculée à part avec openssl : printf '%s' '/api/v1/trade/orderPOST1700000000000abc{"a":"1"}' | openssl dgst -sha256 -hmac secret | base64
    return bourse.signer("secret", "/api/v1/trade/order", "POST", "1700000000000", "abc", '{"a":"1"}') == SIGNATURE


@cas("demander n'envoie jamais d'ordre")
def _():
    f = scene()
    r = bourse.demander("achète du bitcoin")
    return "ordre" in r and f.envois == []


@cas("la perte au stop reste sous 0,5 %, frais compris")
def _():
    scene()
    o = bourse.demander("achète du bitcoin stop à 48 000 objectif 56000")["ordre"]
    perte = float(o["taille"]) * 0.001 * (float(o["limite"]) - float(o["stop"]) + 0.0016 * 49000)
    return o["stop"] == "48000.0" and o["objectif"] == "56000.0" and 45 < perte <= 50


@cas("jamais plus de 0,5 %, même demandé")
def _():
    scene()
    a, b = (bourse.demander(f"achète du bitcoin risque {x} %")["ordre"]["risque"] for x in ("20", "0,2"))
    return a <= 50 and b <= 20


@cas("la liquidation reste plus loin que le stop")
def _():
    scene()
    o = bourse.demander("achète du bitcoin stop à 30000 objectif 100000")["ordre"]
    return 1 / o["levier"] > (50000 - 30000) / 50000 * 1.5


@cas("prix incohérents ou pas compris : refuse")
def _():
    scene()
    return all(refus(lambda p=p: bourse.demander("achète du bitcoin " + p)).startswith("refus") for p in ("stop à 51000", "objectif 40000", "stop à 49990", "stop à quarante mille"))


@cas("l'ordre part avec son stop")
def _():
    f = scene()
    t = bourse.placer(bourse.demander("achète du bitcoin")["ordre"])
    o = next(e[2] for e in f.envois if e[1] == "order")
    a = o["attachAlgoOrders"]
    return t.startswith("C'est fait") and o["orderType"] == "fok" and a[1]["slTriggerPrice"] and all(x["size"] == o["size"] for x in a) and len(bourse.journal()) == 1


@cas("vente à découvert : tout est inversé")
def _():
    f = scene()
    o = bourse.demander("short le bitcoin")["ordre"]
    bourse.placer(o)
    e = next(e[2] for e in f.envois if e[1] == "order")
    return e["side"] == "sell" and float(o["stop"]) > 50000 > float(o["objectif"]) and float(o["limite"]) < 50000


@cas("stop absent : posé à part")
def _():
    f = scene(panne={"stop": True})
    return bourse.placer(bourse.demander("achète du bitcoin")["ordre"]).startswith("C'est fait") and "order-tpsl" in ordres(f) and f.pos


@cas("stop impossible : position refermée")
def _():
    f = scene(panne={"stop": True, "order-tpsl": "refus"})
    t = bourse.placer(bourse.demander("achète du bitcoin")["ordre"])
    return "refermé" in t and f.pos == []


@cas("ni stop ni fermeture : alerte claire")
def _():
    scene(panne={"stop": True, "order-tpsl": "refus", "close-position": "refus"})
    return bourse.placer(bourse.demander("achète du bitcoin")["ordre"]).startswith("Attention")


@cas("réponse perdue : jamais envoyé deux fois")
def _():
    f = scene(panne={"order": "après"})
    t = bourse.placer(bourse.demander("achète du bitcoin")["ordre"])
    return t.startswith("C'est fait") and ordres(f).count("order") == 1


@cas("prix parti : rien n'est fait")
def _():
    scene(etat="canceled")
    return "rien n'a été" in bourse.placer(bourse.demander("achète du bitcoin")["ordre"]) and bourse.journal() == []


@cas("état inconnu : le dit et garde la trace")
def _():
    scene(panne={"order-detail": "avant"})
    return "Regarde tout de suite" in bourse.placer(bourse.demander("achète du bitcoin")["ordre"]) and len(bourse.journal()) == 1


@cas("ordre périmé ou compte changé : refuse")
def _():
    f = scene()
    o = bourse.demander("achète du bitcoin")["ordre"]
    a = refus(lambda: bourse.placer(o | {"heure": int(time.time()) - 100}))
    bourse.regler(compte="reel")
    return a.startswith("refus") and refus(lambda: bourse.placer(o)).startswith("refus") and "order" not in ordres(f)


@cas("ordre gonflé après coup : refuse")
def _():
    f = scene()
    o = bourse.demander("achète du bitcoin")["ordre"]
    return refus(lambda: bourse.placer(o | {"taille": "900"})).startswith("refus") and refus(lambda: bourse.placer(o | {"stop": "100.0"})).startswith("refus") and refus(lambda: bourse.placer(o | {"stop": "60000.0"})).startswith("refus") and "order" not in ordres(f)


@cas("perte du jour atteinte : bloqué")
def _():
    scene(fills=[{"fillPnl": "-160", "fee": "2"}])
    return "2 % par jour" in refus(lambda: bourse.demander("achète du bitcoin"))


@cas("les stops ouverts comptent dans la perte du jour")
def _():
    scene(pos=[{"instId": "ETH-USDT", "positions": "1"}])
    bourse.ecrire_journal([{"compte": "demo", "inst": "ETH-USDT", "risque": 170, "numero": "x", "debut": 0}])
    return "2 % par jour" in refus(lambda: bourse.demander("achète du bitcoin"))


@cas("position inconnue ou déjà ouverte : refuse")
def _():
    scene(pos=[{"instId": "ETH-USDT", "positions": "1"}])
    a = refus(lambda: bourse.demander("achète du bitcoin"))
    scene(pos=[{"instId": "BTC-USDT", "positions": "1"}])
    return a.startswith("refus") and refus(lambda: bourse.demander("achète du bitcoin")).startswith("refus")


@cas("compte trop petit : refuse")
def _():
    scene(valeur=5.0)
    return "trop petit" in refus(lambda: bourse.demander("achète du bitcoin"))


@cas("vends mon bitcoin ferme l'achat")
def _():
    scene(pos=[{"instId": "BTC-USDT", "positions": "1", "marginMode": "isolated", "positionSide": "net", "unrealizedPnl": "3"}])
    r = bourse.demander("vends mon bitcoin")
    return r["ordre"]["genre"] == "fermer" and bourse.placer(r["ordre"]) == "C'est fermé."


@cas("phrases qui ne doivent rien faire")
def _():
    scene()
    return all("ordre" not in bourse.demander(p) for p in ("n'achète pas de bitcoin", "ne vends rien en bitcoin", "analyse le bitcoin")) and refus(lambda: bourse.demander("achète ou vends le bitcoin")).startswith("refus")


@cas("vrai argent : toujours écrit")
def _():
    scene("reel")
    r = bourse.demander("achète du bitcoin")
    return r["titre"].startswith("VRAI ARGENT") and "vrai argent" in r["texte"]


@cas("changer de compte coupe la surveillance")
def _():
    scene()
    bourse.main(["veille", "oui"])
    return bourse.main(["compte", "reel"])["veille"] is False


@cas("la surveillance propose, n'envoie pas")
def _():
    f = scene()
    bourse.regler(veille=True)
    marche.signal, vrai = lambda m, b, i: {"methode": "cassure", "sens": 1, "entree": 50000, "stop": 48000, "objectif": 56000}, marche.signal
    try:
        a, b = bourse.suivre(), [bourse.suivre() for _ in range(6)][-1]
    finally:
        marche.signal = vrai
    return a["ordre"]["methode"] == "cassure" and "ordre" not in b and f.envois == []


@cas("trade fini : résultat noté")
def _():
    scene(fills=[{"fillPnl": "-40", "fee": "1"}])
    bourse.ecrire_journal([{"compte": "demo", "inst": "BTC-USDT", "risque": 50, "numero": "x", "debut": 0}])
    return "perte de 41,00" in bourse.suivre()["texte"] and bourse.journal()[0]["gain"] == -41 and bourse.suivre() == {}


@cas("les clés sont chiffrées, jamais en clair")
def _():
    scene()
    bourse.relier("demo", "CLEVISIBLE\nSECRETVISIBLE\nPHRASEVISIBLE")
    return all(b"VISIBLE" not in f.read_bytes() for f in bourse.DOSSIER.rglob("*") if f.is_file()) and bourse.cle_de("demo")["secret"] == "SECRETVISIBLE"


@cas("refus caché dans la réponse : vu")
def _():
    class R:
        def __enter__(s): return s
        def __exit__(s, *a): return False
        def read(s, *a): return b'{"code":"0","data":[{"orderId":"","code":"103003","msg":"x"}]}'
    vrai, bourse.urllib.request.urlopen = bourse.urllib.request.urlopen, lambda *a, **k: R()
    try:
        return "assez d'argent" in refus(lambda: VRAI_APPEL("demo", "POST", "/x", {"cle": "k", "secret": "s", "phrase": "p"}, {}))
    finally:
        bourse.urllib.request.urlopen = vrai


@cas("aucun retrait ni transfert dans le code")
def _():
    t = (Path(bourse.__file__)).read_text(encoding="utf-8")
    return not any(x in t for x in ("/asset/transfer", "withdraw", "/affiliate"))


def serie(n=400, pente=0.0):
    return [(i * 14400000, 100 + pente * i, 101 + pente * i, 99 + pente * i, 100 + pente * i, 1.0) for i in range(n)]


@cas("marché plat : aucun trade ; cassure : un trade")
def _():
    b = serie()
    plat = all(marche.signal(marche.mesures(b), b, i) is None for i in range(300, 400))
    b = serie(400, 0.05)
    b[-1] = (*b[-1][:2], 130.0, 119.0, 129.0, 1.0)
    s = marche.signal(marche.mesures(b), b, 399)
    return plat and s["sens"] == 1 and s["stop"] < 129 < s["objectif"]


@cas("le passé ne connaît pas la suite")
def _():
    import random
    random.seed(3)
    b, c = [], 100.0
    for i in range(700):
        o, c = c, c * (1 + random.gauss(0.0004, 0.01))
        b.append((i * 14400000, o, max(o, c) * 1.003, min(o, c) * 0.997, c, 1.0))
    entier = marche.mesures(b)
    return all(marche.signal(entier, b, i) == marche.signal(marche.mesures(b[: i + 1]), b[: i + 1], i) and marche.zones(entier, b, i) == marche.zones(marche.mesures(b[: i + 1]), b[: i + 1], i) for i in range(210, 700, 7))


@cas("le guide dit d'attendre, et le prix exact qui rend un trade possible est celui du signal")
def _():
    b = serie(400, 0.05)
    b[-1] = (*b[-1][:4], b[-1][4] * 0.999, 1.0)
    k = marche.mesures(b)
    g = bourse.guider(b, marche.tendance(k, b, 399), None)
    seuil = max(x[2] for x in b[-55:])
    au_dessus = [*b, (b[-1][0] + 14400000, b[-1][4], seuil * 1.002, b[-1][4], seuil * 1.001, 1.0)]
    dessous = [*b, (b[-1][0] + 14400000, b[-1][4], seuil, b[-1][4], seuil * 0.999, 1.0)]
    signal = lambda x: marche.signal(marche.mesures(x), x, 400)
    return g["etat"] == "attendre" and bourse.dire(seuil) in g["quand"][0] and signal(au_dessus) and not signal(dessous)


@cas("rejouer le passé : le stop gagne en cas de doute, frais comptés")
def _():
    b = serie(260, 0.05)
    b[230] = (*b[230][:2], 130.0, 111.0, 129.0, 1.0)
    b[231] = (b[231][0], 129.0, 500.0, 1.0, 129.0, 1.0)
    r = marche.essai(b, 4)
    return r and r[0]["r"] < -1


SIGNATURE = "MmU3MjcxMzgxMzEwNzdhMDUwOGYxZWI0ODE4NWUyOWNiZjUwNDg1OWZlNjU2MjVhYjBlZWI0MDBkZjNmYmZmNQ=="
for nom, f in CAS.items():
    try:
        ok, vu = bool(f()), ""
    except Exception as exc:  # noqa: BLE001
        ok, vu = False, f"{type(exc).__name__}: {exc}"
    print(json.dumps({"nom": nom, "ok": ok, "vu": vu}, ensure_ascii=False))
