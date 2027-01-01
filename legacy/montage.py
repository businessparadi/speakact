"""Monte une vidéo comme un monteur : regarder les rushes, écrire une feuille de montage, l'exécuter, contrôler.

    montage.py --paquets DOSSIER analyser SORTIE FICHIER...     scènes, paroles, silences, rythme, planches d'images
    montage.py --paquets DOSSIER monter FEUILLE.json            monte dans Concat, exporte, contrôle
    montage.py --paquets DOSSIER lut FICHIER.cube               ajoute une LUT à Concat

Tout se passe sur ce PC. Les fichiers reçus ne sont jamais modifiés ; chaque montage va dans un dossier neuf.
La feuille de montage est expliquée dans montage-guide.md.
"""

import argparse
import contextlib
import dataclasses
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SANS_FENETRE = 0x08000000
VIDEOS = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".mts", ".m2ts", ".3gp"}
SONS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".wma"}
IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
BALAYAGES = ("whip-pan", "zoom-blur-transition", "zoom-transition", "push", "slide", "spin", "swirl", "cube", "glitch-transition")
VOLUME_FINAL = -14.0  # LUFS : le niveau des plateformes vidéo


class ErreurMontage(ValueError):
    pass


def outil(nom: str) -> str:
    os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"  # jamais un ffmpeg.exe posé dans le dossier courant
    if p := shutil.which(nom):
        return p
    raise ErreurMontage(f"{nom} n'est pas installé (paquet FFmpeg).")


def ffmpeg(*args, entree: Path | None = None, depuis: float = 0, brut: bool = False, delai: float = 900):
    """Lance ffmpeg sur un fichier local. Une liste de lecture piégée ne peut pas ouvrir une adresse : seuls les fichiers sont permis."""
    source = [*(["-ss", f"{depuis:.3f}"] if depuis else []), "-protocol_whitelist", "file,pipe,crypto,data", "-i", str(entree)] if entree else []
    r = subprocess.run([outil("ffmpeg"), "-hide_banner", "-nostdin", "-y", *source, *map(str, args)], capture_output=True, timeout=delai, creationflags=SANS_FENETRE)
    if r.returncode:
        raise ErreurMontage("ffmpeg : " + (r.stderr.decode("utf-8", "replace").strip().splitlines() or ["erreur"])[-1][:300])
    return r.stdout if brut else r.stderr.decode("utf-8", "replace")


def genre(f: Path) -> str:
    s = f.suffix.lower()
    return "video" if s in VIDEOS else "son" if s in SONS else "image" if s in IMAGES else ""


def sonder(f: Path) -> dict:
    r = subprocess.run(
        [outil("ffprobe"), "-v", "error", "-protocol_whitelist", "file,pipe,crypto,data", "-show_format", "-show_streams", "-of", "json", str(f)],
        capture_output=True, timeout=60, creationflags=SANS_FENETRE,
    )  # fmt: skip
    if r.returncode:
        raise ErreurMontage(f"{f.name} est illisible.")
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    infos = {"fichier": str(f), "genre": genre(f), "duree": round(float(d["format"].get("duration", 0)), 3), "son": any(s["codec_type"] == "audio" for s in d["streams"])}
    if v:
        l, h = v["width"], v["height"]
        tour = next((abs(int(x.get("rotation", 0))) for x in v.get("side_data_list", []) if "rotation" in x), 0)
        if tour % 180 == 90:
            l, h = h, l
        n, m = map(int, v.get("avg_frame_rate", "0/1").split("/"))
        infos.update(largeur=l, hauteur=h, ips=round(n / m, 3) if m else 0, hdr=v.get("color_transfer") in ("smpte2084", "arib-std-b67"))
    return infos


# --- Les yeux ----------------------------------------------------------------------------------------------------------


def regarder(f: Path, duree: float) -> list[dict]:
    """Les scènes d'une vidéo : leurs limites, et pour chacune la lumière, le mouvement, la netteté et le meilleur moment."""
    import numpy as np

    sortie = ffmpeg("-an", "-vf", "scale=320:-2,scdet=threshold=9", "-f", "null", "-", entree=f)
    coupes = [float(x) for x in re.findall(r"lavfi\.scd\.time: ([\d.]+)", sortie)]
    cadence = 4 if duree < 600 else 1
    l, h = 96, 54
    brut = ffmpeg("-an", "-vf", f"fps={cadence},scale={l}:{h}:flags=area,format=gray", "-f", "rawvideo", "-", entree=f, brut=True)
    im = np.frombuffer(brut, np.uint8)
    im = im[: len(im) // (l * h) * (l * h)].reshape(-1, h, l).astype(np.float32)
    if not len(im):
        return [{"de": 0, "a": duree}]
    lumiere = im.mean((1, 2))
    mouvement = np.r_[0, np.abs(np.diff(im, axis=0)).mean((1, 2))] if len(im) > 1 else np.zeros(1)
    nettete = np.abs(np.diff(im, axis=2)).mean((1, 2)) + np.abs(np.diff(im, axis=1)).mean((1, 2))
    bornes, scenes = [0.0, *[c for c in coupes if 0.3 < c < duree - 0.3], duree], []
    for de, a in zip(bornes, bornes[1:]):
        if a - de < 0.25 and scenes:
            scenes[-1]["a"] = round(a, 3)
            continue
        i, j = min(len(im) - 1, int(de * cadence)), max(int(de * cadence) + 1, int(a * cadence))
        note = nettete[i:j] / (nettete[i:j].max() + 1e-6) - 0.5 * np.clip(mouvement[i:j] / 40, 0, 1)
        scenes.append({
            "de": round(de, 3), "a": round(a, 3), "lumiere": round(float(lumiere[i:j].mean())), "mouvement": round(float(mouvement[i:j].mean()), 1),
            "nettete": round(float(nettete[i:j].mean()), 1), "meilleur": round(min(a - 0.05, max(de + 0.05, (i + int(note.argmax())) / cadence)), 2),
        })  # fmt: skip
    return scenes


def planche(f: Path, temps: list[float], sortie: Path, colonnes: int = 4) -> None:
    """Une image par moment demandé, avec son heure, pour que l'IA (ou une personne) voie les rushes d'un coup d'œil."""
    import tempfile

    from PIL import Image, ImageDraw

    vues = []
    with tempfile.TemporaryDirectory() as d:
        for k in range(0, len(temps), 8):  # huit images par lancement : lancer FFmpeg coûte plus cher que lire l'image
            args: list = []
            for t in temps[k : k + 8]:
                args += ["-ss", f"{t:.3f}", "-protocol_whitelist", "file,pipe,crypto,data", "-i", f]
            for n in range(len(temps[k : k + 8])):
                args += ["-map", f"{n}:v:0", "-frames:v", "1", "-vf", "scale=360:360:force_original_aspect_ratio=decrease", Path(d) / f"{k + n}.png"]
            with contextlib.suppress(ErreurMontage):
                ffmpeg(*args)
        for n, t in enumerate(temps):
            if (vue := Path(d) / f"{n}.png").exists():
                with Image.open(vue) as im:
                    vues.append((t, im.convert("RGB")))
    if not vues:
        return
    l, h = max(v.width for _, v in vues), max(v.height for _, v in vues)
    colonnes = min(colonnes, len(vues))
    fond = Image.new("RGB", (colonnes * (l + 6), -(-len(vues) // colonnes) * (h + 24)), "#101014")
    crayon = ImageDraw.Draw(fond)
    for i, (t, v) in enumerate(vues):
        x, y = i % colonnes * (l + 6), i // colonnes * (h + 24)
        fond.paste(v, (x, y + 20))
        crayon.text((x + 4, y + 4), f"{t:.2f} s", fill="#ffd75a")
    fond.save(sortie, quality=82)


def bandes(f: Path, s: dict) -> dict | None:
    """Les bandes noires déjà présentes dans le rush (film large, vidéo verticale recopiée), en fractions du cadre."""
    if s["genre"] != "video":
        return None
    trouve = []
    for part in (0.2, 0.5, 0.8):
        with contextlib.suppress(ErreurMontage):
            r = ffmpeg("-an", "-frames:v", "12", "-vf", "cropdetect=limit=20:round=2:reset=0:skip=0", "-f", "null", "-", entree=f, depuis=s["duree"] * part)
            if c := re.findall(r"crop=(-?\d+):(-?\d+):(\d+):(\d+)", r):
                trouve.append(tuple(map(int, c[-1])))
    l, h = s["largeur"], s["hauteur"]
    trouve = [(x, y, x + a, y + b) for a, b, x, y in trouve if a > l * 0.3 and b > h * 0.3]
    if len(trouve) < 2:
        return None
    x1, y1, x2, y2 = min(t[0] for t in trouve), min(t[1] for t in trouve), max(t[2] for t in trouve), max(t[3] for t in trouve)
    c = {"left": x1 / l, "right": 1 - x2 / l, "top": y1 / h, "bottom": 1 - y2 / h}
    # De vraies bandes sont égales des deux côtés ; une scène sombre d'un seul côté n'en est pas une.
    droites = [(c[a] + c[b]) > 0.04 and abs(c[a] - c[b]) < 0.02 for a, b in (("left", "right"), ("top", "bottom"))]
    for ok, cotes in zip(droites, (("left", "right"), ("top", "bottom"))):
        for k in cotes:
            c[k] = round(c[k] + 0.002, 4) if ok else 0.0
    return c if any(droites) else None


# --- Les oreilles ------------------------------------------------------------------------------------------------------


def onde(f: Path, frequence: int):
    import numpy as np

    return np.frombuffer(ffmpeg("-vn", "-ac", "1", "-ar", frequence, "-f", "s16le", "-", entree=f, brut=True), np.int16).astype(np.float32) / 32768


def silences(x, frequence: int, minimum: float = 0.35) -> list[tuple[float, float]]:
    """Les passages sans son utile, jugés par rapport au niveau de ce fichier : une pièce bruyante reste comprise."""
    import numpy as np

    pas = frequence // 50
    n = len(x) // pas
    if not n:
        return []
    db = 20 * np.log10(np.sqrt((x[: n * pas].reshape(n, pas) ** 2).mean(1)) + 1e-6)
    seuil = max(-55.0, np.percentile(db, 95) - 26)
    vides, debut = [], None
    for i, v in enumerate([*(db < seuil), False]):
        if v and debut is None:
            debut = i
        elif not v and debut is not None:
            if (i - debut) / 50 >= minimum:
                vides.append((round(debut / 50, 2), round(i / 50, 2)))
            debut = None
    return vides


def ecouter_paroles(x, vides: list[tuple[float, float]]) -> list[dict]:
    """Chaque mot avec son début et sa fin, transcrit sur ce PC par Parakeet v3 (français, anglais et 23 autres langues)."""
    from freefall.audio import local_speech as parole

    import ecoute

    parole.MODELS[ecoute.MODELE] = dataclasses.replace(parole.MODELS[ecoute.MODELE], revision=ecoute.REVISION)
    if parole.problem(ecoute.MODELE):
        return []
    f, total = 16_000, len(x) / 16_000
    modele = parole.Model(ecoute.MODELE).asr.with_timestamps()
    # Des morceaux de 25 s au plus, coupés au milieu d'un silence : jamais dans un mot.
    points, coupes = [(a + b) / 2 for a, b in vides], [0.0]
    while total - coupes[-1] > 25:
        possibles = [p for p in points if coupes[-1] + 5 < p <= coupes[-1] + 25]
        coupes.append(possibles[-1] if possibles else coupes[-1] + 25)
    mots: list[dict] = []
    for de, a in zip(coupes, [*coupes[1:], total]):
        r = modele.recognize(x[int(de * f) : int(a * f)], sample_rate=f)
        for jeton, t in zip(r.tokens or [], r.timestamps or []):
            if jeton.startswith((" ", "▁")) or not mots or mots[-1]["fin"] is not None:
                mots.append({"mot": "", "de": round(de + t, 2), "dernier": de + t, "fin": None})
            mots[-1]["mot"] += jeton.replace("▁", " ").strip()
            mots[-1]["dernier"] = de + t
        for m in mots:
            m["fin"] = m["fin"] or 1.0
    for m, suivant in zip(mots, [*mots[1:], None]):
        fin = m.pop("dernier") + 0.24
        m["a"] = round(min(fin, suivant["de"] if suivant else total), 2)
        del m["fin"]
    return [m for m in mots if m["mot"]]


def rythme(x, frequence: int) -> dict:
    """Le tempo, chaque temps et les moments forts d'une musique."""
    import numpy as np

    n, pas = 1024, 256
    if len(x) < frequence * 4:
        return {"bpm": 0, "temps": [], "forts": []}
    cadres = np.lib.stride_tricks.sliding_window_view(x, n)[::pas]
    spectre = np.concatenate([np.log1p(60 * np.abs(np.fft.rfft(c * np.hanning(n), axis=1))) for c in np.array_split(cadres, max(1, len(cadres) // 4000))])
    attaque = np.maximum(0, np.diff(spectre, axis=0)).mean(1)
    par_s = frequence / pas
    large = max(3, int(par_s * 0.8))
    attaque = np.maximum(0, attaque - np.convolve(attaque, np.ones(large) / large, "same"))
    attaque /= attaque.std() + 1e-9
    auto = np.fft.irfft(np.abs(np.fft.rfft(attaque, 2 * len(attaque))) ** 2)[: int(par_s * 2)]
    ecarts = np.arange(1, len(auto))
    bpm = 60 * par_s / ecarts
    poids = auto[1:] * np.exp(-0.5 * (np.log2(bpm / 118) / 0.75) ** 2) * ((bpm > 55) & (bpm < 200))
    periode = float(ecarts[poids.argmax()])
    if 1 < periode < len(auto) - 1:  # entre deux mesures
        g, c, d = auto[int(periode) - 1 : int(periode) + 2]
        periode += 0.5 * (g - d) / (g - 2 * c + d + 1e-9)
    # Suivi des temps (programmation dynamique) : chaque temps prolonge au mieux les précédents.
    score, avant = attaque.copy(), np.full(len(attaque), -1)
    fenetre = np.arange(-int(periode * 1.6), -int(periode * 0.6))
    cout = -400 * np.log(-fenetre / periode) ** 2
    for i in range(-fenetre[0], len(attaque)):
        s = score[i + fenetre] + cout
        k = s.argmax()
        score[i], avant[i] = attaque[i] + s[k], i + fenetre[k]
    i, temps = len(score) - int(periode) + int(score[-int(periode) :].argmax()), []
    while i >= 0:
        temps.append(round((i + 1) / par_s + n / 2 / frequence, 3))
        i = avant[i]
    temps = temps[::-1]
    m = len(x) // frequence
    energie = np.sqrt((x[: m * frequence].reshape(m, frequence) ** 2).mean(1))
    saut = np.r_[0, 0, energie[2:] - (energie[1:-1] + energie[:-2]) / 2] if m > 2 else np.zeros(m)
    forts = sorted(int(k) for k in np.argsort(saut)[-3:] if saut[k] > 0.15 * energie.max())
    return {"bpm": round(60 * par_s / periode, 1), "temps": temps, "forts": [min(temps, key=lambda b: abs(b - k)) for k in forts] if temps else []}


def phrases(mots: list[dict]) -> list[dict]:
    sortie: list[dict] = []
    for m in mots:
        if sortie and m["de"] - sortie[-1]["a"] < 0.7 and sortie[-1]["texte"][-1] not in ".?!":
            sortie[-1]["texte"] += " " + m["mot"]
            sortie[-1]["a"] = m["a"]
        else:
            sortie.append({"de": m["de"], "a": m["a"], "texte": m["mot"]})
    return sortie


def analyser(fichiers: list[Path], dossier: Path, dire=print) -> dict:
    dossier.mkdir(parents=True, exist_ok=True)
    resultat = {"rushes": []}
    for n, f in enumerate(fichiers, 1):
        dire(f"montage: watching {n}/{len(fichiers)}")
        r = sonder(f)
        if r["genre"] == "video":
            r["scenes"] = regarder(f, r["duree"])
            choix = r["scenes"] if len(r["scenes"]) >= 4 else [{"meilleur": r["duree"] * k / 8} for k in range(1, 8)]
            choix = choix[:: max(1, -(-len(choix) // 24))]
            r["planche"] = str(dossier / f"planche-{n}.jpg")
            planche(f, [s["meilleur"] for s in choix], Path(r["planche"]))
        if r["son"]:
            x = onde(f, 16_000)
            vides = silences(x, 16_000)
            r["silences"] = vides
            r["mots"] = ecouter_paroles(x, vides) if len(x) and abs(x).max() > 0.01 else []
            parle = sum(m["a"] - m["de"] for m in r["mots"])
            r["voix"] = bool(r["mots"]) and parle > 0.08 * r["duree"]
            if r["genre"] == "son":
                r["musique"] = rythme(onde(f, 22_050), 22_050)
                calme = sum(b - a for a, b in vides) / max(1, r["duree"])
                r["voix"] = r["voix"] and calme > 0.06  # une chanson a des paroles, mais presque jamais de silence
            r["phrases"] = phrases(r["mots"])
        resultat["rushes"].append(r)
    (dossier / "analyse.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=1), encoding="utf-8")
    return resultat


# --- Les mains ---------------------------------------------------------------------------------------------------------

STYLES = {
    # style du titre, hauteur (fraction du cadre, 0 = milieu), entrée, sortie
    "cinema": (dict(fontFamily="Bebas Neue", fontSize=0.15, tracking=0.03, textCase="upper", shadow=True), 0.0, ("fade", 0.7), ("fade", 0.6)),
    "impact": (dict(fontFamily="Anton", fontSize=0.14, textCase="upper", strokeColor="#000000", strokeWidth=0.01), 0.0, ("pop", 0.25), ("fade", 0.2)),
    "elegant": (dict(fontFamily="DM Serif Display", fontSize=0.095, shadow=True), 0.0, ("rise", 0.8), ("fade", 0.6)),
    "moderne": (dict(fontFamily="Montserrat", fontWeight=800, fontSize=0.085, shadow=True), 0.0, ("slide-up", 0.45), ("fade", 0.3)),
    "bandeau": (dict(fontFamily="Montserrat", fontWeight=700, fontSize=0.042, background="#101014d9", backgroundRadius=0.25, backgroundPaddingX=0.6, backgroundPaddingY=0.35), 0.32, ("slide-right", 0.4), ("fade", 0.3)),
}  # fmt: skip
CADRES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350), "4k": (3840, 2160)}


def nombre(d: dict, cle: str, defaut: float, bas: float, haut: float) -> float:
    v = d.get(cle, defaut)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
        raise ErreurMontage(f"« {cle} » doit être un nombre.")
    return min(haut, max(bas, float(v)))


def verifier_feuille(feuille: dict, effets: dict[str, str]) -> dict:
    """Refuse avant de commencer ce qui ferait échouer le montage au milieu, avec une explication qui permet de corriger."""
    if not isinstance(feuille.get("plans"), list) or not feuille["plans"]:
        raise ErreurMontage("La feuille de montage n'a aucun plan.")
    sources: dict[str, dict] = {}

    def source(d: dict, ou: str) -> dict:
        f = Path(str(d.get("source", "")))
        if not f.is_absolute() or not f.is_file() or not genre(f):
            raise ErreurMontage(f"{ou} : fichier introuvable ou non pris en charge : {f}")
        if str(f) not in sources:
            sources[str(f)] = sonder(f)
        return sources[str(f)]

    for ou, liste in (("plan", feuille["plans"]), ("insert", feuille.get("inserts", [])), ("voix", feuille.get("voix_off", []))):
        for i, p in enumerate(liste):
            s = source(p, f"{ou} {i}")
            fin = s["duree"] if s["genre"] != "image" else 60.0
            p["de"], p["a"] = nombre(p, "de", 0, 0, fin), nombre(p, "a", fin if s["genre"] != "image" else 4, 0, fin)
            if p["a"] - p["de"] < 0.1:
                raise ErreurMontage(f"{ou} {i} : « de » {p['de']} et « a » {p['a']} ne laissent rien (le fichier dure {fin} s).")
    for m in feuille.get("musique", []):
        source(m, "musique")
    for i, p in enumerate(feuille["plans"]):
        if t := p.get("transition"):
            t["id"] = "concat." + str(t.get("id", "")).removeprefix("concat.")
            if effets.get(t["id"]) != "transition":
                raise ErreurMontage(f"plan {i} : transition inconnue « {t['id']} ».")
        for e in p.get("effets", []):
            if effets.get(e.get("id")) not in ("effect", "filter"):
                raise ErreurMontage(f"plan {i} : effet inconnu « {e.get('id')} ».")
    n = len(feuille["plans"])
    for cle in ("titres", "bruitages", "inserts"):
        for i, d in enumerate(feuille.get(cle, [])):
            if "plan" in d and not (isinstance(d["plan"], int) and 0 <= d["plan"] < n):
                raise ErreurMontage(f"{cle} {i} : le plan {d['plan']} n'existe pas (0 à {n - 1}).")
    return sources


def parler(feuille: dict, dossier: Path, lecteur=None) -> dict[str, str]:
    """Fait lire les textes de la voix off par la voix de synthèse. Rend {fichier son: texte lu}."""
    import voixoff

    lus = {}
    for i, x in enumerate(feuille.get("voix_off") or []):
        if texte := str(x.get("texte") or "").strip():
            langue = str(x.get("langue", "fr"))
            f = dossier / f"voix-{i}.wav"
            lecteur = voixoff.ecrire(texte[:3000], f, str(x.get("voix") or voixoff.defaut(langue)), langue, nombre(x, "vitesse", 1, 0.7, 1.5), lecteur)
            x.update(source=str(f), de=0)
            x.pop("a", None)
            lus[str(f)] = texte[:3000]
    return lus


def verifier_voix(places: list[tuple[int, float, float]], total: float) -> None:
    """Une voix de synthèse n'est jamais coupée ni superposée : mieux vaut refuser en donnant sa vraie durée."""
    for (i, debut, duree), suite in zip(places, [*places[1:], None]):
        limite = min(total, suite[1]) if suite else total
        if debut + duree > limite + 0.05:
            raise ErreurMontage(f"voix_off {i} : elle dure {duree:.1f} s et commence à {debut:.1f} s, mais n'a la place que jusqu'à {limite:.1f} s. Raccourcis le texte, déplace-la ou allonge les plans.")


def caler(plans: list[dict], temps: list[float], ips: int, sources: dict) -> None:
    """Déplace la fin des plans sans parole sur le temps de musique le plus proche, sans jamais dépasser le rush."""
    t = 0.0
    for p in plans:
        v = nombre(p, "vitesse", 1, 0.1, 10)
        duree = (p["a"] - p["de"]) / v
        proches = sorted((b for b in temps if b > t + 0.4), key=lambda b: abs(b - (t + duree)))
        if not p.get("voix") and proches and abs(proches[0] - (t + duree)) < 0.45:
            s = sources[p["source"]]
            voulu = p["de"] + (proches[0] - t) * v
            if voulu <= (60 if s["genre"] == "image" else s["duree"]) + 1e-6:
                p["a"], duree = voulu, proches[0] - t
        t += round(duree * ips) / ips


def en_place(mots: list[dict], source: str, morceaux: list[tuple]) -> list[dict]:
    """Les mots d'un rush, à leur moment dans le montage. `morceaux` : (source, de, a, vitesse, début)."""
    return [
        {"mot": m["mot"], "de": debut + (max(m["de"], de) - de) / v, "a": debut + (min(m["a"], a) - de) / v}
        for s, de, a, v, debut in morceaux if s == source for m in mots if de - 0.05 <= m["de"] < a - 0.05
    ]  # fmt: skip


def en_lignes(mots: list[dict], par_ligne: int) -> list[list[dict]]:
    lignes: list[list[dict]] = []
    for m in sorted(mots, key=lambda m: m["de"]):
        c = lignes[-1] if lignes else None
        if c and len(c) < par_ligne and m["de"] - c[-1]["a"] < 0.5 and c[-1]["mot"][-1] not in ".?!…" and sum(len(x["mot"]) + 1 for x in c) + len(m["mot"]) < par_ligne * 8:
            c.append(m)
        else:
            lignes.append([m])
    return lignes


def monter(feuille: dict, lieu: Path, dire=print) -> dict:
    import concat
    import studio

    nom = re.sub(r"[^\w \-]+", "", str(feuille.get("nom") or "Montage")).strip()[:60] or "Montage"
    nom += time.strftime(" %Y-%m-%d %Hh%M%S")
    lieu.mkdir(parents=True, exist_ok=True)
    largeur, hauteur = CADRES.get(str(feuille.get("format", "16:9")).lower(), CADRES["16:9"])
    ips = int(nombre(feuille, "ips", 30, 12, 60))

    def image(t: float) -> float:
        return round(t * ips) / ips

    look = feuille.get("look") or {}
    lut = None
    if look.get("lut"):
        d = concat.dossier_effets()
        choix = str(look["lut"])
        if choix in studio.LOOKS:
            lut = studio.installer_look(d, choix)
        elif Path(choix).suffix.lower() == ".cube" and Path(choix).is_file():
            lut = studio.installer_lut(d, Path(choix).read_text(encoding="utf-8-sig", errors="replace"), Path(choix).stem)
        else:
            raise ErreurMontage(f"LUT inconnue « {choix} ». Au choix : {', '.join(studio.LOOKS)}, ou un fichier .cube.")

    with concat.Concat() as c, tempfile.TemporaryDirectory() as tampon:
        liste = c.outil("effects_list")
        effets = {e["id"]: e["kind"] for e in (liste if isinstance(liste, list) else liste.get("effects", []))}
        if any(x.get("texte") for x in feuille.get("voix_off") or []):
            dire("montage: reading the voice-over")
        lus = parler(feuille, Path(tampon))
        sources = verifier_feuille(feuille, effets)
        plans = feuille["plans"]
        musique = feuille.get("musique", [])
        if musique and musique[0].get("caler"):
            m0 = musique[0]
            r = rythme(onde(Path(m0["source"]), 22_050), 22_050)
            decalage = nombre(m0, "debut", 0, 0, 1e5) - nombre(m0, "de", 0, 0, 1e5)
            caler(plans, [b + decalage for b in r["temps"]], ips, sources)

        p = concat.Projet(c, lieu, nom, largeur, hauteur, ips)
        for x in feuille.get("voix_off") or []:
            if (f := x["source"]) in lus:  # rangée avec le projet, pour pouvoir le rouvrir plus tard
                (p.chemin / "audio").mkdir(exist_ok=True)
                x["source"] = str(shutil.copy(f, p.chemin / "audio" / Path(f).name))
                sources[x["source"]], lus[x["source"]] = sources.pop(f), lus.pop(f)
        base, dessus, p_look, p_titres = p.pistes[-1], p.pistes[-2], p.pistes[-3], p.pistes[-4]

        # 1. Les plans, bout à bout
        dire(f"montage: cutting {len(plans)} shots")
        t, debuts, morceaux, parole = 0.0, [], [], []
        for x in plans:
            s, v = sources[x["source"]], nombre(x, "vitesse", 1, 0.1, 10)
            duree = max(2, round((x["a"] - x["de"]) / v * ips)) / ips
            ident = p.poser(x["source"], base, t, 0 if s["genre"] == "image" else x["de"], duree if s["genre"] == "image" else min(s["duree"], x["de"] + duree * v))
            if v != 1:
                p.geste("setClipSpeed", clipId=ident, speed=v)
            if x.get("rampe"):
                p.geste("setClipSpeedCurve", clipId=ident, curve=[{"at": a, "speed": b} for a, b in x["rampe"]])
            habiller(p, ident, x, s, largeur, hauteur, sources)
            fin = p.clip(ident)
            debuts.append(t)
            morceaux.append((x["source"], x["de"], x["a"], v, t))
            if x.get("voix"):
                parole.append((t, fin["end"]))
            t = image(fin["end"])
        total = t

        ouverture, fermeture = nombre(feuille, "ouverture", 0, 0, 5), nombre(feuille, "fermeture", 0.6, 0, 5)
        premier, dernier = (next(q["id"] for q in p.vue["timeline"]["clips"] if q["track"] == base and abs(q["start"] - d) < 1e-3) for d in (debuts[0], debuts[-1]))
        for ident, sens, secondes in ((premier, "in", ouverture), (dernier, "out", fermeture)):
            if secondes and premier != dernier:
                p.regler(ident, motion={sens: {"kind": "fade", "seconds": secondes}})
        if premier == dernier and (ouverture or fermeture):
            p.regler(premier, motion={k: {"kind": "fade", "seconds": q} for k, q in (("in", ouverture), ("out", fermeture)) if q})

        def moment(d: dict) -> float:
            base_t = debuts[d["plan"]] if "plan" in d else 0.0
            return image(min(max(0.0, base_t + nombre(d, "debut", 0, -30, 1e5)), max(0.0, total - 0.1)))

        # 2. Les images posées par-dessus la voix
        for x in sorted(feuille.get("inserts", []), key=moment):
            s, debut = sources[x["source"]], moment(x)
            duree = min(x["a"] - x["de"], total - debut)
            piste = libre(p, [dessus], debut, duree) or p.piste(False)
            ident = p.poser(x["source"], piste, debut, 0 if s["genre"] == "image" else x["de"], duree if s["genre"] == "image" else x["de"] + duree)
            habiller(p, ident, {"volume": 0, **x}, s, largeur, hauteur, sources)

        # 3. La couleur, sur tout ce qui est en dessous
        chaine = ([{"id": lut, "params": {}}] if lut else []) + [{"id": e["id"], "params": e.get("params", {})} for e in look.get("effets", [])]
        for e in chaine:
            if e["id"] != lut and effets.get(e["id"]) not in ("effect", "filter"):
                raise ErreurMontage(f"look : effet inconnu « {e['id']} ».")
        for i, e in enumerate(chaine):  # un calque par effet : chacun garde sa force
            p.geste("addLayerClip", effectId=e["id"], name="Look", start=0, duration=total, trackId=p_look if i == 0 else p.piste(False))
            ident = p.vue["createdId"]
            champs = {"opacity": nombre(look, "force", 0.8, 0, 1)} if e["id"] == lut else {}
            if e["params"]:
                champs["videoEffects"] = [e]
            if champs:
                p.regler(ident, **champs)

        # 4. Les titres
        haut = p_titres if len(chaine) < 2 else p.piste(False)
        for x in sorted(feuille.get("titres", []), key=moment):
            style, y, entree, sortie = STYLES.get(x.get("style", "moderne"), STYLES["moderne"])
            debut = moment(x)
            duree = min(nombre(x, "duree", 2.5, 0.3, 60), total - debut)
            if largeur < hauteur:  # la taille suit la hauteur : dans un cadre étroit, le titre déborderait
                style = {**style, "fontSize": style["fontSize"] * 0.62, "maxWidth": 0.86}
            style = {"color": "#ffffff", **style, "content": str(x.get("texte", ""))[:300], **({"color": x["couleur"]} if x.get("couleur") else {})}
            piste = libre(p, [haut], debut, duree) or p.piste(False)
            p.geste("addTextClip", start=debut, duration=duree, style=style, offsetY=nombre(x, "y", y, -0.5, 0.5), trackId=piste)
            court = duree / 2.2
            p.regler(p.vue["createdId"], motion={"in": {"kind": entree[0], "seconds": min(entree[1], court)}, "out": {"kind": sortie[0], "seconds": min(sortie[1], court)}})

        # 5. La voix off, puis la musique qui s'efface dessous, puis les bruitages
        voix = p.piste(True)
        ordre = sorted(enumerate(feuille.get("voix_off") or []), key=lambda e: moment(e[1]))
        if lus:
            verifier_voix([(i, moment(x), x["a"] - x["de"]) for i, x in ordre], total)
        for _, x in ordre:
            debut = moment(x)
            fin = min(x["a"], x["de"] + total - debut)
            ident = p.poser(x["source"], voix, debut, x["de"], fin)
            p.regler(ident, volume=nombre(x, "volume", 1, 0, 3), fadeIn=0.03, fadeOut=0.08, **({"filters": NETTOYAGE} if x.get("nettoyer", x["source"] not in lus) else {}))
            parole.append((debut, debut + fin - x["de"]))
            morceaux.append((x["source"], x["de"], fin, 1.0, debut))
        for x in musique:
            debut, de = moment(x), nombre(x, "de", 0, 0, sources[x["source"]]["duree"])
            duree = min(sources[x["source"]]["duree"] - de, nombre(x, "duree", total, 0.5, 1e5), total - debut)
            piste = p.piste(True)
            ident = p.poser(x["source"], piste, debut, de, de + duree)
            fort = nombre(x, "volume", 0.5 if parole else 0.9, 0, 2)
            p.regler(ident, volume=fort, fadeIn=nombre(x, "entree", 0.05, 0, 20), fadeOut=min(duree / 2, nombre(x, "sortie", 1.5, 0, 20)))
            for a, b in creux(parole, debut, debut + duree):
                for q, niveau in ((a - 0.35, 1), (a, 0.3), (b, 0.3), (b + 0.6, 1)):
                    p.cle(ident, "volume", (q - debut) / duree, fort * niveau)
        bruits = [dict(b) for b in feuille.get("bruitages", [])]
        if feuille.get("bruitages_auto", True):
            bruits += [
                {"son": "souffle", "plan": i, "volume": 0.35} for i, x in enumerate(plans)
                if i and x.get("transition") and x["transition"]["id"].removeprefix("concat.") in BALAYAGES and not any(b.get("plan") == i for b in bruits)
            ]  # fmt: skip
        pistes_bruit: list[str] = []
        for x in bruits:
            if x.get("son") in studio.SONS:
                fichier, frappe = studio.ecrire_son(x["son"], p.chemin / "audio")
            elif Path(str(x.get("son"))).is_file() and genre(Path(x["son"])) == "son":
                fichier, frappe = Path(x["son"]), 0.0
            else:
                raise ErreurMontage(f"bruitage inconnu « {x.get('son')} ». Au choix : {', '.join(studio.SONS)}, ou un fichier son.")
            duree, quand = sonder(fichier)["duree"], moment(x) - frappe
            coupe = max(0.0, -quand)
            quand = max(0.0, quand)
            if (reste := min(duree - coupe, total - quand)) < 0.05:
                continue
            piste = libre(p, pistes_bruit, quand, duree)
            if piste is None:
                piste = p.piste(True)
                pistes_bruit.append(piste)
            p.regler(p.poser(str(fichier), piste, quand, coupe, coupe + reste), volume=nombre(x, "volume", 0.5, 0, 2))

        # 6. Les sous-titres, mot par mot
        if (st := feuille.get("sous_titres")) not in (None, False):
            st = st if isinstance(st, dict) else {}
            mots = mots_du_montage(feuille, sources, morceaux, lus)
            poser_sous_titres(p, mots, st, largeur, hauteur)

        p.enregistrer()
        dire("montage: exporting")
        brut = p.chemin / "brut.mp4"
        vu = [-1]

        def avance(part: float) -> None:
            if int(part * 10) != vu[0]:
                vu[0] = int(part * 10)
                dire(f"montage: exporting {vu[0] * 10}%")

        # Brouillon : petit et rapide, pour juger le rythme. Final : pleine taille.
        brouillon = bool(feuille.get("brouillon"))
        reglage = {"width": largeur // 3 // 2 * 2, "height": hauteur // 3 // 2 * 2, "crf": 26, "preset": "ultrafast"} if brouillon else {"crf": 18, "preset": "veryfast"}
        p.exporter(brut, avance, **reglage)
    final = lieu / f"{nom}{' (brouillon)' if brouillon else ''}.mp4"
    finir(brut, final)
    dire("montage: checking")
    rapport = controler(final, total, reglage.get("width", largeur), reglage.get("height", hauteur), debuts, p.chemin / "controle.jpg")
    rapport.update(projet=str(p.chemin), plans=[{"debut": round(d, 2), "source": Path(x["source"]).name} for d, x in zip(debuts, plans)])
    (p.chemin / "feuille.json").write_text(json.dumps(feuille, ensure_ascii=False, indent=1), encoding="utf-8")
    if not rapport["problemes"]:
        brut.unlink(missing_ok=True)
    return rapport


NETTOYAGE = [{"id": "concat.denoise", "params": {"strength": 40}}, {"id": "concat.enhance-voice", "params": {"amount": 55}}, {"id": "concat.loudness", "params": {"target": -18}}]


def libre(p, pistes: list[str], debut: float, duree: float) -> str | None:
    pris = [(c["track"], c["start"], c["end"]) for c in p.vue["timeline"]["clips"]]
    return next((q for q in pistes if not any(t == q and a < debut + duree - 1e-3 and b > debut + 1e-3 for t, a, b in pris)), None)


def creux(parole: list[tuple], de: float, a: float) -> list[tuple]:
    """Les passages parlés, réunis quand la pause est trop courte pour que la musique remonte."""
    sortie: list[list[float]] = []
    for d, f in sorted(parole):
        d, f = max(d, de), min(f, a)
        if f - d < 0.2:
            continue
        if sortie and d - sortie[-1][1] < 1.6:
            sortie[-1][1] = max(f, sortie[-1][1])
        else:
            sortie.append([d, f])
    return [tuple(x) for x in sortie]


def habiller(p, ident: str, x: dict, s: dict, largeur: int, hauteur: int, sources: dict) -> None:
    """Cadre, mouvement, stabilisation, couleur propre, transition et son d'un plan."""
    remplir = x.get("cadre", "remplir") == "remplir"
    if "bandes" not in s:
        s["bandes"] = bandes(Path(x["source"]), s) if remplir else None
    if remplir and s["bandes"]:
        p.regler(ident, crop=s["bandes"])
    if remplir and s["bandes"] or (s.get("largeur") or largeur) * hauteur != (s.get("hauteur") or hauteur) * largeur and remplir:
        p.geste("frameClip", clipId=ident, framing="fill")
    elif x.get("cadre") == "flou":
        p.regler(ident, background={"kind": "blur", "amount": 0.6})
    echelle = p.clip(ident).get("scale", 1.0)
    if x.get("zoom"):
        a, b = (float(z) for z in x["zoom"])
        for at, z in ((0, a), (1, b)):
            p.cle(ident, "scale", at, echelle * min(4, max(1, z)), [0.4, 0, 0.6, 1] if at else None)
    if "x" in x or "y" in x:
        p.geste("setClipTransform", clipId=ident, offsetX=nombre(x, "x", 0, -1, 1), offsetY=nombre(x, "y", 0, -1, 1))
    if x.get("stabiliser") and s["genre"] == "video":
        p.geste("setClipStabilize", clipId=ident, stabilize={"smoothness": 0.5, "maxZoom": 1.2})
    champs: dict = {}
    effets = [{"id": e["id"], "params": e.get("params", {})} for e in x.get("effets", [])]
    if x.get("couleur"):
        permis = ("temperature", "tint", "saturation", "exposure", "contrast", "highlights", "shadows", "whites", "blacks", "sharpen", "fade", "vignette")
        effets.insert(0, {"id": "concat.adjust", "params": {k: float(v) for k, v in x["couleur"].items() if k in permis}})
    if effets:
        champs["videoEffects"] = effets
    if x.get("transition"):
        champs["transitionIn"] = {"id": x["transition"]["id"], "duration": nombre(x["transition"], "duree", 0.5, 0.1, 3)}
    if s["son"]:
        champs["volume"] = nombre(x, "volume", 1, 0, 3)
        if x.get("voix"):
            champs.update(filters=NETTOYAGE, fadeIn=0.02, fadeOut=0.04)
    if champs:
        p.regler(ident, **champs)


def mots_du_montage(feuille: dict, sources: dict, morceaux: list[tuple], lus: dict[str, str]) -> list[dict]:
    import voixoff

    parlants = {x["source"] for x in feuille["plans"] if x.get("voix")} | {x["source"] for x in feuille.get("voix_off", [])}
    mots = []
    for f in parlants:
        x = onde(Path(f), 16_000)
        entendus = ecouter_paroles(x, silences(x, 16_000))
        mots += en_place(voixoff.accorder(entendus, lus[f]) if f in lus else entendus, f, [m for m in morceaux if m[0] == f])
    return mots


def poser_sous_titres(p, mots: list[dict], st: dict, largeur: int, hauteur: int) -> None:
    lignes = en_lignes(mots, 3 if largeur < hauteur else 6)
    if not lignes:
        return
    piste = p.piste(False)
    vertical = largeur < hauteur
    style = {
        "fontFamily": "Montserrat", "fontWeight": 800, "fontSize": 0.034 if vertical else 0.055, "color": "#ffffff", "strokeColor": "#000000", "strokeWidth": 0.007,
        "shadow": True, "maxWidth": 0.86, "wordLooks": {"spoken": {"color": str(st.get("couleur", "#ffd23f"))}, "motion": {"kind": "pop", "seconds": 0.12}},
    }  # fmt: skip
    gestes = []
    for ligne, suite in zip(lignes, [*lignes[1:], None]):
        debut, fin = ligne[0]["de"], ligne[-1]["a"] + 0.25
        fin = min(fin, suite[0]["de"]) if suite else fin
        texte, temps = "", []
        for m in ligne:
            texte += (" " if texte else "") + m["mot"]
            temps.append({"start": max(0, m["de"] - debut), "end": m["a"] - debut, "from": len(texte) - len(m["mot"]), "to": len(texte)})
        gestes.append({"op": "addTextClip", "start": debut, "duration": max(0.2, fin - debut), "trackId": piste, "offsetY": nombre(st, "y", 0.2 if vertical else 0.36, -0.5, 0.5), "style": {**style, "content": texte, "words": temps}})  # fmt: skip
    p.geste("batch", commands=gestes)


# --- Le contrôle -------------------------------------------------------------------------------------------------------


def volume(f: Path) -> tuple[float, float]:
    r = ffmpeg("-vn", "-af", "ebur128=peak=true", "-f", "null", "-", entree=f)
    fin = r[r.rfind("Summary:") :]
    i, crete = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", fin), re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", fin)
    return float(i[1]) if i else -99.0, float(crete[1]) if crete else -99.0


def finir(brut: Path, final: Path) -> None:
    """Règle le volume au niveau des plateformes, sans toucher à l'image."""
    if not sonder(brut)["son"] or volume(brut)[0] < -60:
        ffmpeg("-c", "copy", "-movflags", "+faststart", final, entree=brut)
        return
    cible = f"loudnorm=I={VOLUME_FINAL}:TP=-1.5:LRA=11"
    mesure = ffmpeg("-vn", "-af", cible + ":print_format=json", "-f", "null", "-", entree=brut)
    m = json.loads(mesure[mesure.rindex("{") : mesure.rindex("}") + 1])
    suite = f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    ffmpeg("-c:v", "copy", "-af", cible + suite, "-ar", "48000", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", final, entree=brut)


def controler(f: Path, duree: float, largeur: int, hauteur: int, coupes: list[float], image: Path) -> dict:
    """Regarde et mesure le fichier fini. Un problème trouvé ici est dit, jamais caché."""
    s = sonder(f)
    problemes = []
    if abs(s["duree"] - duree) > 0.2:
        problemes.append(f"durée {s['duree']} s au lieu de {duree:.2f} s")
    if (s["largeur"], s["hauteur"]) != (largeur, hauteur):
        problemes.append(f"taille {s['largeur']}x{s['hauteur']} au lieu de {largeur}x{hauteur}")
    niveau, crete = volume(f) if s["son"] else (None, None)
    if niveau is not None and abs(niveau - VOLUME_FINAL) > 2:
        problemes.append(f"volume {niveau} LUFS au lieu de {VOLUME_FINAL}")
    if crete is not None and crete > -0.3:
        problemes.append(f"le son sature ({crete} dB)")
    noirs = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", ffmpeg("-an", "-vf", "scale=320:-2,blackdetect=d=0.4:pix_th=0.06", "-f", "null", "-", entree=f))]
    for a, b in noirs:
        if a > 0.6 and b < duree - 0.6:
            problemes.append(f"image noire de {a:.1f} à {b:.1f} s")
    temps = sorted({round(min(duree - 0.05, max(0, c + d)), 2) for c, suite in zip(coupes, [*coupes[1:], duree]) for d in (0.05, (suite - c) / 2)})
    planche(f, temps[:: max(1, -(-len(temps) // 24))], image, 6)
    return {"video": str(f), "duree": s["duree"], "volume": niveau, "crete": crete, "problemes": problemes, "planche": str(image)}


def dossier_videos() -> Path:
    import ctypes
    from ctypes import wintypes

    tampon = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
    ctypes.windll.shell32.SHGetFolderPathW(None, 14, None, 0, tampon)  # « Vidéos », même déplacé dans OneDrive
    return Path(tampon.value or Path.home() / "Videos") / "SpeakAct"


def main() -> int:
    a = argparse.ArgumentParser(allow_abbrev=False)
    a.add_argument("--paquets", required=True)
    sous = a.add_subparsers(dest="quoi", required=True)
    x = sous.add_parser("analyser")
    x.add_argument("sortie", type=Path)
    x.add_argument("fichiers", type=Path, nargs="+")
    x = sous.add_parser("monter")
    x.add_argument("feuille", type=Path)
    x.add_argument("--dans", type=Path)
    x = sous.add_parser("lut")
    x.add_argument("fichier", type=Path)
    a = a.parse_args()
    sys.path[:0] = [str(Path(__file__).resolve().parent), a.paquets]
    dire = lambda t: print(t, flush=True)  # noqa: E731
    try:
        if a.quoi == "analyser":
            r = analyser([f.resolve() for f in a.fichiers], a.sortie.resolve(), dire)
            print(json.dumps({"analyse": str(a.sortie.resolve() / "analyse.json"), "fichiers": len(r["rushes"])}, ensure_ascii=False))
        elif a.quoi == "monter":
            r = monter(json.loads(a.feuille.read_text(encoding="utf-8")), (a.dans or dossier_videos()).resolve(), dire)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            return 1 if r["problemes"] else 0
        else:
            import concat
            import studio

            print(studio.installer_lut(concat.dossier_effets(), a.fichier.read_text(encoding="utf-8-sig"), a.fichier.stem))
    except (ErreurMontage, RuntimeError, ValueError) as exc:
        print(f"montage: {exc}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
