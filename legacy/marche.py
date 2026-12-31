"""Lit un marché : tendance, supports, résistances, et la seule situation où SpeakAct propose un trade de lui-même.

Aucun modèle d'IA ici : les mêmes bougies donnent toujours la même réponse, et `essai` rejoue exactement ces règles sur le
passé, frais compris. Une bougie n'est lue qu'une fois fermée, et rien ne regarde plus loin que la bougie jugée.

Une bougie : (heure en ms, ouverture, haut, bas, clôture, volume).
"""

from bisect import bisect_right

PIVOT, RECUL = 3, 200  # un sommet doit dépasser 3 bougies de chaque côté ; on cherche les zones sur 200 bougies
FRAIS = 0.0006 + 0.0002  # par passage : frais « taker » de BloFin, plus l'écart de prix à l'exécution
PORTAGE = 0.0001 / 8  # par heure tenue : le « funding », pris à son niveau habituel


def _lisse(v: list[float], n: int) -> list[float]:
    k, r = 2 / (n + 1), []
    for x in v:
        r.append(x if not r else r[-1] + k * (x - r[-1]))
    return r


def mesures(b: list[tuple]) -> dict:
    c = [x[4] for x in b]
    vrai = [b[0][2] - b[0][3]] + [max(b[i][2], c[i - 1]) - min(b[i][3], c[i - 1]) for i in range(1, len(b))]
    hausse = [0.0] + [max(c[i] - c[i - 1], 0) for i in range(1, len(b))]
    baisse = [0.0] + [max(c[i - 1] - c[i], 0) for i in range(1, len(b))]
    h, d = _lisse(hausse, 27), _lisse(baisse, 27)
    return {
        "e50": _lisse(c, 50), "e200": _lisse(c, 200), "atr": _lisse(vrai, 27),
        "rsi": [50.0 if x + y == 0 else 100 * x / (x + y) for x, y in zip(h, d)],
        "sommets": [i for i in range(PIVOT, len(b) - PIVOT) if b[i][2] == max(x[2] for x in b[i - PIVOT : i + PIVOT + 1])],
        "creux": [i for i in range(PIVOT, len(b) - PIVOT) if b[i][3] == min(x[3] for x in b[i - PIVOT : i + PIVOT + 1])],
    }


def tendance(m: dict, b: list[tuple], i: int) -> int:
    """1 : hausse, -1 : baisse, 0 : pas claire."""
    if m["e50"][i] > m["e200"][i] and b[i][4] > m["e200"][i]:
        return 1
    return -1 if m["e50"][i] < m["e200"][i] and b[i][4] < m["e200"][i] else 0


def zones(m: dict, b: list[tuple], i: int) -> list[dict]:
    """Les prix où le marché s'est retourné au moins deux fois, du plus bas au plus haut."""
    prix = sorted(b[j][k] for nom, k in (("sommets", 2), ("creux", 3)) for j in m[nom][bisect_right(m[nom], i - RECUL) : bisect_right(m[nom], i - PIVOT)])
    large, r = 0.6 * m["atr"][i], []
    for p in prix:
        if r and p - r[-1]["bas"] <= large:
            r[-1]["haut"] = p
            r[-1]["touches"] += 1
        else:
            r.append({"bas": p, "haut": p, "touches": 1})
    return [z for z in r if z["touches"] >= 2]


def signal(m: dict, b: list[tuple], i: int) -> dict | None:
    """Une cassure : la clôture dépasse les 55 bougies d'avant, dans le sens de la tendance. Presque toujours : rien.

    Le rebond sur un support a été essayé aussi : il perd une fois les frais payés (docs/11), donc il n'est jamais proposé.
    """
    t = tendance(m, b, i) if i >= RECUL else 0
    c, atr = b[i][4], m["atr"][i]
    if t == 0 or t * c <= max(t * x[2 if t > 0 else 3] for x in b[i - 55 : i]):
        return None
    return {"methode": "cassure", "sens": t, "entree": c, "stop": c - t * 2 * atr, "objectif": c + t * 6 * atr}


def essai(b: list[tuple], heures: float) -> list[dict]:
    """Rejoue les règles : entrée à l'ouverture suivante, un trade à la fois. Stop et objectif dans la même bougie : stop."""
    m, r, i = mesures(b), [], RECUL
    while i < len(b) - 1:
        s = signal(m, b, i)
        if s is None:
            i += 1
            continue
        t, entree = s["sens"], b[i + 1][1]
        risque = t * (entree - s["stop"])
        if risque <= 0 or t * (s["objectif"] - entree) <= 0:
            i += 1
            continue
        for j in range(i + 1, len(b)):
            perdu, gagne = t * b[j][3 if t > 0 else 2] <= t * s["stop"], t * b[j][2 if t > 0 else 3] >= t * s["objectif"]
            if perdu or gagne:
                sortie = (min if t > 0 else max)(s["stop"], b[j][1]) if perdu else s["objectif"]
                cout = FRAIS * (entree + sortie) + PORTAGE * heures * (j - i) * entree
                r.append({"heure": b[i][0], "fin": b[j][0], "methode": s["methode"], "sens": t, "r": (t * (sortie - entree) - cout) / risque})
                break
        else:
            break
        i = j
    return r


def bilan(r: list[dict]) -> dict:
    """En « R » : 1 R est la somme risquée. Un gain moyen de 0,10 R rapporte 10 centimes par euro risqué."""
    if not r:
        return {"n": 0, "gagnes": 0, "moyen": 0.0, "marge": 0.0, "total": 0.0, "creux": 0.0}
    v = [x["r"] for x in r]
    n, moyen = len(v), sum(v) / len(v)
    ecart = (sum((x - moyen) ** 2 for x in v) / max(n - 1, 1)) ** 0.5
    haut = somme = creux = 0.0
    for x in v:
        somme += x
        haut = max(haut, somme)
        creux = max(creux, haut - somme)
    return {"n": n, "gagnes": sum(x > 0 for x in v) / n, "moyen": moyen, "marge": 1.96 * ecart / n**0.5, "total": somme, "creux": creux}
