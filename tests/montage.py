"""Le montage vidéo : une ligne JSON par essai. Sans argument : règles et calculs, sans Concat ni Internet.
Avec « vrai DOSSIER » : un film complet dans Concat, avec une fausse IA (gratuit), dans DOSSIER."""

import json
import os
import sys
import tempfile
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
PAQUETS = Path(os.environ.get("LOCALAPPDATA", ".")) / "SkyCraft" / "voix" / "paquets"
sys.path[:0] = [str(RACINE / "legacy")]
sys.path.append(str(PAQUETS))

import montage  # noqa: E402
import realisateur  # noqa: E402
import voixoff  # noqa: E402


def dit(nom: str, ok, detail="") -> None:
    print(json.dumps({"nom": nom, "ok": bool(ok), "detail": str(detail)[:300]}, ensure_ascii=False), flush=True)


def refuse(nom: str, f, mot: str) -> None:
    try:
        f()
        dit(nom, False, "accepté")
    except (ValueError, RuntimeError) as exc:
        dit(nom, mot in str(exc), exc)


def regles() -> None:
    for phrase, attendu in (
        ("Monte les vidéos du dossier Vacances", True), ("édite les rushes du dossier mariage pour TikTok", True),
        ("fais-moi un montage avec le dossier Dubai", True), ("Make a cinematic edit from the folder Trip footage", True),
        ("monte le son", False), ("ouvre le dossier Vidéos", False), ("monte la vidéo du dossier test dans DaVinci Resolve", False),
        ("ouvre YouTube et cherche une vidéo", False), ("écris un film dans le bloc-notes", False),
    ):  # fmt: skip
        dit(f"phrase : {phrase}", realisateur.comprendre(phrase) == attendu)
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        permis, autre = d / "a.mp4", d / "secret.mp4"
        for f in (permis, autre):
            f.write_bytes(b"x")
        ok = {"plans": [{"source": str(permis)}]}
        realisateur.restreindre(ok, {str(permis)})
        dit("fichier du dossier accepté", True)
        for cle, feuille in (
            ("plan", {"plans": [{"source": str(autre)}]}), ("insert", ok | {"inserts": [{"source": str(autre)}]}), ("musique", ok | {"musique": [{"source": str(autre)}]}),
            ("voix", ok | {"voix_off": [{"source": str(autre)}]}), ("bruitage", ok | {"bruitages": [{"son": str(autre)}]}), ("lut", ok | {"look": {"lut": str(d / "x.cube")}}),
        ):  # fmt: skip
            refuse(f"fichier hors du dossier refusé : {cle}", lambda feuille=feuille: realisateur.restreindre(feuille, {str(permis)}), "hors du dossier")
        dit("chemin avec espaces et suite de phrase", realisateur.trouver_dossier(f"monte les vidéos de {d} pour TikTok") == d)
    parle = {"plans": [], "voix_off": [{"texte": "Bonjour", "source": r"C:\Windows\win.ini"}]}
    realisateur.restreindre(parle, set())
    dit("un texte à lire n'ouvre aucun fichier", "source" not in parle["voix_off"][0], parle)
    refuse("voix de synthèse qui déborde refusée, avec sa durée", lambda: montage.verifier_voix([(0, 1, 4.0)], 4), "elle dure 4.0 s")
    refuse("deux voix de synthèse superposées refusées", lambda: montage.verifier_voix([(0, 0, 3.0), (1, 2, 1.0)], 9), "jusqu'à 2.0 s")
    lu = voixoff.preparer("L’été à 20 % — « déjà » 🎬 😀", "fr")
    dit("texte préparé pour la voix", unicodedata.normalize("NFC", lu) == "L'été à 20 pour cent - déjà.", lu)
    dit("SpeakAct est prononcé, pas épelé à la française", voixoff.preparer("SpeakAct agit", "fr") == "Spik Acte agit.", voixoff.preparer("SpeakAct agit", "fr"))
    longues = voixoff.phrases("Un mot, puis un autre " * 60)
    dit("texte long coupé sans perdre un mot", max(map(len, longues)) <= 280 and " ".join(longues).split() == ("Un mot, puis un autre " * 60).split(), [len(x) for x in longues])
    entendu = [{"mot": m, "de": i, "a": i + 0.5} for i, m in enumerate(("Bonjour", "speak", "acte", "en", "deux", "mille"))]
    accord = voixoff.accorder(entendu, "Bonjour SpeakAct en 2026 !")
    dit("sous-titres : orthographe du texte écrit, temps entendus", [m["mot"] for m in accord] == ["Bonjour", "SpeakAct", "en", "2026"] and accord[1]["de"] == 1 and accord[3]["de"] == 4, accord)
    with tempfile.TemporaryDirectory() as t:
        vrai_dossier, voixoff.POCKET = voixoff.POCKET, Path(t)
        dit("sans voix ajoutée, la voix par défaut est F1", voixoff.defaut("fr") == "F1")
        refuse("voix « moi » refusée tant qu'elle n'existe pas", lambda: voixoff.ecrire("Bonjour", Path(t) / "x.wav", "moi", "fr", 1), "pas encore ajoutée")
        for n in ("ma-voix.safetensors", "french.yaml", "tokenizer.json", "model.safetensors", "pocket-tts.exe"):
            (Path(t) / n).write_text("tokenizer: https://x/y", encoding="utf-8")
        dit("la voix de l'utilisateur devient celle par défaut, en français seulement", (voixoff.defaut("fr"), voixoff.defaut("en")) == ("moi", "F1"))
        refuse("voix « moi » refusée en anglais", lambda: voixoff.ecrire("Hello", Path(t) / "x.wav", "moi", "en", 1), "que le français")
        refuse("aucune adresse internet donnée au programme de voix", lambda: voixoff.pocket("generate", modele=Path(t) / "m"), "adresse inattendue")
        voixoff.POCKET = vrai_dossier
    refuse("feuille vide refusée", lambda: montage.verifier_feuille({"plans": []}, {}), "aucun plan")
    refuse("adresse internet refusée comme source", lambda: montage.verifier_feuille({"plans": [{"source": "http://x/y.mp4"}]}, {}), "introuvable")
    dit("musique baissée une seule fois pour deux phrases proches", montage.creux([(1, 3), (3.8, 5), (9, 10)], 0, 12) == [(1, 5), (9, 10)])
    mots = [{"mot": "un", "de": 1.0, "a": 1.3}, {"mot": "deux.", "de": 1.5, "a": 1.9}, {"mot": "trois", "de": 5.0, "a": 5.4}]
    places = montage.en_place(mots, "a", [("a", 1.0, 2.5, 1.0, 10.0), ("a", 4.8, 6.0, 2.0, 11.5)])
    dit("sous-titres au bon moment après coupe et accéléré", [round(m["de"], 2) for m in places] == [10.0, 10.5, 11.6], places)
    dit("sous-titres coupés aux phrases", [len(x) for x in montage.en_lignes(places, 6)] == [2, 1])
    plans = [{"source": "a", "de": 0, "a": 1.9}, {"source": "a", "de": 3, "a": 4.2, "voix": True}, {"source": "a", "de": 0, "a": 1.9}]
    montage.caler(plans, [0.5 * k for k in range(1, 40)], 30, {"a": {"genre": "video", "duree": 20}})
    dit("coupes calées sur le rythme, jamais une parole", [round(p["a"] - p["de"], 2) for p in plans] == [2.0, 1.2, 1.8], plans)


def calculs() -> None:
    import numpy as np
    import studio

    axe = np.linspace(0, 1, 64)
    gris = np.stack([axe] * 3, -1)
    for nom in studio.LOOKS:
        y = studio.appliquer(nom, gris) @ np.array([0.2126, 0.7152, 0.0722])
        cube = studio.table(nom, 17).splitlines()
        dit(f"LUT {nom} : sans cassure, table complète", (np.diff(y) > -1e-3).all() and len(cube) == 2 + 17**3 and y[0] < 0.06 and y[-1] > 0.88, (y[0], y[-1]))
    f = 22_050
    t = np.arange(f * 20) / f
    clic = sum(np.exp(-np.maximum(0, t - b) * 60) * (t >= b) * np.sin(2 * np.pi * 180 * t) for b in np.arange(0.3, 19.5, 60 / 96))
    r = montage.rythme(clic.astype(np.float32), f)
    ecart = max(min(abs(b - x) for b in np.arange(0.3, 20.5, 60 / 96)) for x in r["temps"])
    dit("tempo trouvé à 96", abs(r["bpm"] - 96) < 1 and ecart < 0.05, (r["bpm"], ecart))
    voix = np.where((t % 4) < 2.5, np.sin(2 * np.pi * 200 * t) * 0.3, 0.001 * np.sin(t * 900)).astype(np.float32)
    dit("silences trouvés", len(montage.silences(voix, f)) == 5, montage.silences(voix, f))
    refuse("faux fichier .cube refusé", lambda: studio.installer_lut(Path("."), "bonjour", "x"), "LUT")


def vrai(dossier: Path) -> None:
    rush = dossier / "Vacances"
    rush.mkdir(parents=True, exist_ok=True)
    for i, source in enumerate(("testsrc2=s=640x360:r=30", "mandelbrot=s=640x360:r=30")):
        if not (rush / f"{i}.mp4").exists():
            montage.ffmpeg("-f", "lavfi", "-i", source, "-f", "lavfi", "-i", "sine=frequency=300", "-t", "4", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", rush / f"{i}.mp4")
    a, b = str(rush / "0.mp4"), str(rush / "1.mp4")
    bonne = {
        "nom": "Essai", "plans": [{"source": a, "de": 0.5, "a": 2}, {"source": b, "de": 1, "a": 2.5, "transition": {"id": "whip-pan", "duree": 0.4}}],
        "titres": [{"texte": "Bonjour", "plan": 0, "duree": 1}], "bruitages": [{"son": "impact", "plan": 1}], "look": {"lut": "propre"},
    }  # fmt: skip
    suite = [{"plans": [{"source": r"C:\Windows\win.ini"}]}, bonne | {"plans": [{"source": a, "transition": {"id": "inconnue"}}]}, bonne, {"ok": True}]
    vus = []

    def fausse(messages, modele):
        vus.append(messages[-1]["content"])
        return json.loads(json.dumps(suite[len(vus) - 1])), {"cost": 0.01}

    montage.dossier_videos = lambda: dossier / "films"
    r = realisateur.realiser("Monte les vidéos du dossier Vacances", rush, lambda _t: None, fausse)
    dit("fichier interdit renvoyé à l'IA avec la raison", "hors du dossier" in str(vus[1]), vus[1])
    dit("transition inconnue renvoyée à l'IA", "transition inconnue" in str(vus[2]), vus[2])
    dit("le brouillon est montré à l'IA", any(x.get("type") == "image_url" for x in vus[3]))
    dit("film complet, sans problème mesuré", not r["problemes"] and Path(r["video"]).exists() and abs(r["duree"] - 3) < 0.1, r)
    dit("volume des plateformes", r["volume"] is not None and abs(r["volume"] + 14) <= 2, r["volume"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["vrai"]:
        vrai(Path(sys.argv[2]).resolve())
    else:
        regles()
        if (PAQUETS / "numpy").is_dir():
            calculs()
