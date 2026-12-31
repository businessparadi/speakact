"""La voix off de synthèse : un texte devient un fichier son, sur ce PC (Supertonic 3, 10 voix, français et anglais).

    voixoff.py --paquets DOSSIER --installer [--copie DOSSIER]
    voixoff.py --paquets DOSSIER --dire "Bonjour" SORTIE.wav [--voix F1] [--langue fr]
    voixoff.py --paquets DOSSIER --ma-voix ENREGISTREMENT --modele MODELE.safetensors    ta propre voix (français)

Rien n'est envoyé. Le modèle n'est pas livré avec SpeakAct : il est téléchargé chez son éditeur, à une version figée,
et chaque fichier est comparé à l'empreinte écrite ici. Sa licence (OpenRAIL-M) demande de dire au public que la voix
est générée par ordinateur, et interdit d'imiter quelqu'un sans son accord.

« moi » est la voix de l'utilisateur, faite sur ce PC à partir de son enregistrement (Pocket TTS, Kyutai, CC-BY-4.0). Elle
devient la voix par défaut en français. Son modèle de reprise de voix demande d'accepter les conditions de Kyutai : c'est
l'utilisateur qui le télécharge. L'enregistrement et la voix restent dans son profil Windows et ne sont jamais livrés.
Le calcul suit l'exemple officiel (github.com/supertone-inc/supertonic, MIT, voir THIRD_PARTY_NOTICES.md).
"""

import argparse
import contextlib
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.request
import wave
import zipfile
from pathlib import Path

NOM = "supertonic:3"
VOIX = ("F1", "F2", "F3", "F4", "F5", "M1", "M2", "M3", "M4", "M5")
LANGUES = ("fr", "en")
PAS = 10  # plus de pas : plus propre, plus lent
FICHIERS = {
    "duration_predictor.onnx": ("onnx/duration_predictor.onnx", 3700147, "c3eb91414d5ff8a7a239b7fe9e34e7e2bf8a8140d8375ffb14718b1c639325db"),
    "text_encoder.onnx": ("onnx/text_encoder.onnx", 36416150, "c7befd5ea8c3119769e8a6c1486c4edc6a3bc8365c67621c881bbb774b9902ff"),
    "vector_estimator.onnx": ("onnx/vector_estimator.onnx", 256534781, "883ac868ea0275ef0e991524dc64f16b3c0376efd7c320af6b53f5b780d7c61c"),
    "vocoder.onnx": ("onnx/vocoder.onnx", 101424195, "085de76dd8e8d5836d6ca66826601f615939218f90e519f70ee8a36ed2a4c4ba"),
    "tts.json": ("onnx/tts.json", 8253, "42078d3aef1cd43ab43021f3c54f47d2d75ceb4e75f627f118890128b06a0d09"),
    "unicode_indexer.json": ("onnx/unicode_indexer.json", 277676, "9bf7346e43883a81f8645c81224f786d43c5b57f3641f6e7671a7d6c493cb24f"),
    "F1.json": ("voice_styles/F1.json", 292046, "bbdec6ee00231c2c742ad05483df5334cab3b52fda3ba38e6a07059c4563dbc2"),
    "F2.json": ("voice_styles/F2.json", 292423, "7c722c6a72707b1a77f035d67f0d1351ba187738e06f7683e8c72b1df3477fc6"),
    "F3.json": ("voice_styles/F3.json", 290794, "12f6ef2573baa2defa1128069cb59f203e3ab67c92af77b42df8a0e3a2f7c6ab"),
    "F4.json": ("voice_styles/F4.json", 291808, "c2fa764c1225a76dfc3e2c73e8aa4f70d9ee48793860eb34c295fff01c2e032b"),
    "F5.json": ("voice_styles/F5.json", 291479, "45966e73316415626cf41a7d1c6f3b4c70dbc1ba2bee5c1978ef0ce33244fc8d"),
    "M1.json": ("voice_styles/M1.json", 291748, "e35604687f5d23694b8e91593a93eec0e4eca6c0b02bb8ed69139ab2ea6b0a5b"),
    "M2.json": ("voice_styles/M2.json", 292055, "b76cbf62bac707c710cf0ae5aba5e31eea1a6339a9734bfae33ab98499534a50"),
    "M3.json": ("voice_styles/M3.json", 290198, "ea1ac35ccb91b0d7ecad533a2fbd0eec10c91513d8951e3b25fbba99954e159b"),
    "M4.json": ("voice_styles/M4.json", 291522, "ca8eefad4fcd989c9379032ff3e50738adc547eeb5e221b82593a6d7b3bac303"),
    "M5.json": ("voice_styles/M5.json", 291469, "dd22b92740314321f8ae11c5e87f8dd60d060f15dd3a632b5adf77f471f77af2"),
}
MOI = "moi"
POCKET = Path(os.environ.get("LOCALAPPDATA", ".")) / "SkyCraft" / "voix" / "pocket"
_HF = "https://huggingface.co/kyutai/pocket-tts-without-voice-cloning/resolve"
POCKET_FICHIERS = {
    "pocket.zip": ("https://github.com/kyutai-labs/pocket-tts/releases/download/v4.0.1/pocket-tts-3.3.0-x86_64-pc-windows-msvc.zip", 7914990, "98753041f2e65744b989776f87bccb93f1f574a08afe1890c5427ec94cd6309c"),
    "french.yaml": ("https://raw.githubusercontent.com/kyutai-labs/pocket-tts/v4.0.1/pocket_tts/config/french.yaml", 1634, "d7c7ed10ebeb43151dd129bdbf4a90fb64d151e38acc11a4254fe785ad9aaf7d"),
    "tokenizer.json": (f"{_HF}/8843db76457a91db32077edf8dfcd1c0e3e755fd/languages/french/tokenizer.json", 246403, "6211acffe9cb95172f71f0051f18e26ea305b2b32ea00b331ee976551c70887f"),
    "model.safetensors": (f"{_HF}/1e08e6a23401048648a9fdcfde2f89348215c2a7/languages/french/model.safetensors", 219029196, "56366cfed6c25bfcd3bf4c61e66e06efaf52e78a5d06e1dcade1c588495bc699"),
}
# Le modèle avec reprise de voix (kyutai/pocket-tts@3e82814a, languages/french) : téléchargé par l'utilisateur, jamais par nous.
REPRISE = "08404fdbce73127ef0c2189dc173cc07d8f721389ecc2e2482053479a6ce114c"
SANS_FENETRE = 0x08000000
_deja_lus: dict[str, bytes] = {}
A_LIRE = {
    "fr": {"@": " arobase ", "&": " et ", "%": " pour cent", "€": " euros", "$": " dollars", "+": " plus ", "=": " égale "},
    "en": {"@": " at ", "&": " and ", "%": " percent", "€": " euros", "$": " dollars", "+": " plus ", "=": " equals "},
}


class ErreurVoix(RuntimeError):
    pass


def magasin():
    """Le magasin de modèles de Freefall : il télécharge et vérifie les empreintes. Notre modèle y est ajouté en mémoire."""
    from freefall.audio import local_speech

    local_speech.MODELS[NOM] = local_speech.LocalModel("supertonic-3", "Supertone/supertonic-3", "3cadd1ee6394adea1bd021217a0e650ede09a323", FICHIERS, "", "")
    return local_speech


def installee() -> bool:
    return magasin().installed(NOM)


def preparer(texte: str, langue: str) -> str:
    """Le texte tel que le modèle l'attend : accents séparés, signes écrits en toutes lettres, sans emoji."""
    if langue == "fr":
        texte = re.sub(r"(?i)\bspeakact\b", "Spik Acte", texte)  # sinon lu à la française, et incompréhensible
    for signe, mot in A_LIRE[langue].items():
        texte = texte.replace(signe, mot)
    texte = re.sub(r"[‐-―]", "-", re.sub(r"[‘’´`]", "'", texte))
    texte = re.sub(r"[_\[\]|/#→←<>\\*~^{}«»“”\"]", " ", texte)
    texte = unicodedata.normalize("NFKD", texte)
    texte = "".join(c for c in texte if ord(c) < 0x2600)
    texte = re.sub(r"\s+", " ", re.sub(r"\s+([,.;:!?])", r"\1", texte)).strip()
    return texte if not texte or texte[-1] in ".!?;:," else texte + "."


def phrases(texte: str, taille: int = 280) -> list[str]:
    """Le modèle lit au plus 300 signes à la fois : on coupe aux fins de phrase, sinon aux virgules, sinon entre deux mots."""
    morceaux: list[str] = []
    for bout in re.split(r"(?<=[.!?…])\s+|\n+", texte.strip()):
        while len(bout) > taille:
            coupe = max(bout.rfind(", ", 0, taille) + 1, 0) or bout.rfind(" ", 0, taille)
            coupe = coupe if coupe > 0 else taille
            morceaux.append(bout[:coupe])
            bout = bout[coupe:].strip()
        if morceaux and len(morceaux[-1]) + len(bout) < taille // 2:
            morceaux[-1] += " " + bout
        else:
            morceaux.append(bout)
    return [m for m in morceaux if re.search(r"\w", m)]


def ma_voix() -> bool:
    return all((POCKET / n).is_file() for n in ("ma-voix.safetensors", "french.yaml", "tokenizer.json", "model.safetensors", "pocket-tts.exe"))


def defaut(langue: str = "fr") -> str:
    """La voix de l'utilisateur s'il l'a ajoutée. Elle ne lit que le français."""
    return MOI if langue == "fr" and ma_voix() else "F1"


def empreinte(f: Path) -> str:
    with f.open("rb") as h:
        return hashlib.file_digest(h, "sha256").hexdigest()


def telecharger(nom: str, dire=print) -> None:
    """Reprend où la connexion a coupé. Le fichier ne prend son nom qu'une fois l'empreinte vérifiée."""
    adresse, taille, attendu = POCKET_FICHIERS[nom]
    cible, partie = POCKET / nom, POCKET / f"{nom}.partie"
    if cible.is_file() and empreinte(cible) == attendu:
        return
    dire(f"  {nom} ({taille / 1e6:.0f} Mo)")
    for essai in range(30):
        deja = partie.stat().st_size if partie.exists() else 0
        if deja >= taille:
            break
        with contextlib.suppress(OSError):
            with urllib.request.urlopen(urllib.request.Request(adresse, headers={"Range": f"bytes={deja}-"}), timeout=30) as r, partie.open("ab" if r.status == 206 else "wb") as f:
                while bloc := r.read(1 << 18):
                    f.write(bloc)
        time.sleep(min(5, essai))
    if not partie.exists() or empreinte(partie) != attendu:
        partie.unlink(missing_ok=True)
        raise ErreurVoix(f"{nom} n'est pas arrivé entier ou n'est pas le fichier attendu. Vérifie ta connexion, puis relance.")
    partie.replace(cible)


def pocket(*args, modele: Path) -> None:
    """Lance Pocket TTS avec des fichiers locaux seulement : la configuration ne garde aucune adresse à télécharger."""
    texte = (POCKET / "french.yaml").read_text(encoding="utf-8")
    texte = re.sub(r"(?m)^(weights_path\w*): .*$", lambda m: f"{m[1]}: '{modele.as_posix()}'", texte)
    texte = re.sub(r"(?m)^(\s+tokenizer_path): .*$", lambda m: f"{m[1]}: '{(POCKET / 'tokenizer.json').as_posix()}'", texte)
    if "://" in texte:
        raise ErreurVoix("la configuration de la voix contient une adresse inattendue.")
    with tempfile.TemporaryDirectory() as t:
        config = Path(t) / "voix.yaml"
        config.write_text(texte, encoding="utf-8")
        r = subprocess.run([str(POCKET / "pocket-tts.exe"), args[0], "--config", str(config), *map(str, args[1:])], capture_output=True, timeout=900, creationflags=SANS_FENETRE)
    if r.returncode:
        raise ErreurVoix("Pocket TTS : " + (r.stderr.decode("utf-8", "replace").strip().splitlines() or ["erreur"])[-1][:300])


def ajouter_ma_voix(enregistrement: Path, modele: Path, de: float | None = None, a: float | None = None, dire=print) -> None:
    """Fabrique la voix « moi ». Le passage est choisi tout seul (30 s, le moins de silence possible) s'il n'est pas donné."""
    import montage

    POCKET.mkdir(parents=True, exist_ok=True)
    for nom in POCKET_FICHIERS:
        telecharger(nom, dire)
    if not (POCKET / "pocket-tts.exe").is_file():
        with zipfile.ZipFile(POCKET / "pocket.zip") as z:
            nom = next(n for n in z.namelist() if n.endswith("/pocket-tts.exe"))
            (POCKET / "pocket-tts.exe").write_bytes(z.read(nom))
    recu = empreinte(modele) if modele.is_file() else ""
    if recu == POCKET_FICHIERS["model.safetensors"][2]:
        # Le programme l'accepterait sans rien dire, et rendrait une voix qui n'est pas celle de l'utilisateur.
        raise ErreurVoix("ce modèle est celui sans reprise de voix. Il faut celui de la page kyutai/pocket-tts, après avoir accepté les conditions.")
    if recu != REPRISE:
        raise ErreurVoix("le modèle de reprise de voix n'est pas le bon fichier, ou n'est pas arrivé entier.")
    if de is None or a is None:
        x = montage.onde(enregistrement, 16_000)
        vides, total = montage.silences(x, 16_000), len(x) / 16_000
        perdu = lambda t: sum(max(0.0, min(f, t + 30) - max(d, t)) for d, f in vides)  # noqa: E731
        de = min([0.0, *(f for _, f in vides if f + 30 <= total)], key=perdu)
        a = min(total, de + 30)
    if a - de < 8:
        raise ErreurVoix("l'enregistrement est trop court : parle au moins 10 secondes.")
    with tempfile.TemporaryDirectory() as t:
        extrait = Path(t) / "extrait.wav"
        montage.ffmpeg("-t", f"{a - de:.2f}", "-vn", "-af", "highpass=f=70,loudnorm=I=-20:TP=-2", "-ac", 1, "-ar", 24000, extrait, entree=enregistrement, depuis=de)
        neuve = Path(t) / "voix.safetensors"
        pocket("export-voice", extrait, neuve, modele=modele)
        (POCKET / "ma-voix.safetensors").write_bytes(neuve.read_bytes())


def lire_avec_ma_voix(texte: str, sortie: Path, vitesse: float) -> float:
    if not ma_voix():
        raise ErreurVoix("ta voix n'est pas encore ajoutée.")
    cle = f"{vitesse}|{texte}"
    if cle not in _deja_lus:  # le brouillon et le film final gardent exactement la même lecture
        with tempfile.TemporaryDirectory() as t:
            brut = fini = Path(t) / "brut.wav"
            lu = unicodedata.normalize("NFC", " ".join(preparer(p, "fr") for p in phrases(texte)))
            pocket("generate", "--quiet", "--voice", POCKET / "ma-voix.safetensors", f"--text={lu}", "--output-path", brut, modele=POCKET / "model.safetensors")
            if vitesse != 1:
                import montage

                fini = Path(t) / "fini.wav"
                montage.ffmpeg("-af", f"atempo={vitesse:.3f}", fini, entree=brut)
            _deja_lus[cle] = fini.read_bytes()
    sortie.write_bytes(_deja_lus[cle])
    with wave.open(str(sortie)) as w:
        return w.getnframes() / w.getframerate()


def ecrire(texte: str, sortie: Path, voix: str, langue: str, vitesse: float, lecteur=None):
    """Lit le texte avec la bonne voix. Rend le lecteur chargé, à réutiliser pour le texte suivant."""
    if voix == MOI:
        if langue != "fr":
            raise ErreurVoix("la voix « moi » ne lit que le français. Choisis F1 à F5 ou M1 à M5 pour l'anglais.")
        if not phrases(texte):
            raise ErreurVoix("le texte de la voix off est vide.")
        lire_avec_ma_voix(texte, sortie, vitesse)
        return lecteur
    lecteur = lecteur or Lecteur()
    lecteur.ecrire(texte, sortie, voix, langue, vitesse)
    return lecteur


class Lecteur:
    def __init__(self):
        import numpy as np
        import onnxruntime as ort

        m = magasin()
        if not m.installed(NOM):
            raise ErreurVoix("la voix off de synthèse n'est pas installée (install-voix.ps1 -VoixOff).")
        self.np, self.dossier = np, m.model_dir(NOM)
        options = ort.SessionOptions()
        options.intra_op_num_threads, options.log_severity_level = 4, 3
        self.reseaux = {n: ort.InferenceSession(str(self.dossier / f"{n}.onnx"), options, providers=["CPUExecutionProvider"]) for n in ("duration_predictor", "text_encoder", "vector_estimator", "vocoder")}
        c = json.loads((self.dossier / "tts.json").read_text(encoding="utf-8"))
        self.rythme, self.bloc = c["ae"]["sample_rate"], c["ae"]["base_chunk_size"] * c["ttl"]["chunk_compress_factor"]
        self.canaux = c["ttl"]["latent_dim"] * c["ttl"]["chunk_compress_factor"]
        self.signes = json.loads((self.dossier / "unicode_indexer.json").read_text(encoding="utf-8"))

    def lire(self, texte: str, voix: str, langue: str, vitesse: float):
        np = self.np
        style = json.loads((self.dossier / f"{voix}.json").read_text(encoding="utf-8"))
        ttl, dp = (np.array(style[k]["data"], np.float32).reshape(style[k]["dims"]) for k in ("style_ttl", "style_dp"))
        codes = [self.signes[ord(c)] for c in f"<{langue}>{preparer(texte, langue)}</{langue}>" if ord(c) < len(self.signes)]
        ids = np.array([[c for c in codes if c >= 0]], np.int64)
        masque = np.ones((1, 1, ids.shape[1]), np.float32)
        lancer = lambda n, **e: self.reseaux[n].run(None, e)[0]  # noqa: E731
        duree = float(lancer("duration_predictor", text_ids=ids, style_dp=dp, text_mask=masque)[0]) / vitesse
        sens = lancer("text_encoder", text_ids=ids, style_ttl=ttl, text_mask=masque)
        longueur = -(-int(duree * self.rythme) // self.bloc)
        # Hasard fixé : le brouillon et le film final ont exactement la même voix.
        x = np.random.default_rng(7).standard_normal((1, self.canaux, longueur)).astype(np.float32)
        for pas in range(PAS):
            x = lancer(
                "vector_estimator", noisy_latent=x, text_emb=sens, style_ttl=ttl, text_mask=masque, latent_mask=np.ones((1, 1, longueur), np.float32),
                current_step=np.array([pas], np.float32), total_step=np.array([PAS], np.float32),
            )  # fmt: skip
        return lancer("vocoder", latent=x)[0][: int(duree * self.rythme)]

    def ecrire(self, texte: str, sortie: Path, voix: str = "F1", langue: str = "fr", vitesse: float = 1.0, pause: float = 0.3) -> float:
        """Écrit un WAV et rend sa durée."""
        if voix not in VOIX:
            raise ErreurVoix(f"voix inconnue « {voix} ». Au choix : {', '.join(VOIX)}.")
        if langue not in LANGUES:
            raise ErreurVoix(f"langue inconnue « {langue} ». Au choix : {', '.join(LANGUES)}.")
        np, morceaux = self.np, []
        for m in phrases(texte):
            morceaux += [self.lire(m, voix, langue, vitesse), np.zeros(int(pause * self.rythme), np.float32)]
        if not morceaux:
            raise ErreurVoix("le texte de la voix off est vide.")
        son = np.concatenate(morceaux[:-1])
        son = son * min(1.0, 0.95 / max(1e-6, float(np.abs(son).max())))
        with wave.open(str(sortie), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(self.rythme)
            w.writeframes((son * 32767).astype("<i2").tobytes())
        return len(son) / self.rythme


def accorder(mots: list[dict], texte: str) -> list[dict]:
    """Les moments viennent de l'écoute, l'orthographe vient du texte écrit : un nom propre mal entendu reste bien écrit."""
    ecrits = [m for m in texte.split() if re.search(r"\w", m)]
    cle = lambda m: re.sub(r"\W+", "", m.lower())  # noqa: E731
    sortie = []
    for quoi, a, b, c, d in difflib.SequenceMatcher(None, [cle(m["mot"]) for m in mots], [cle(m) for m in ecrits], autojunk=False).get_opcodes():
        if quoi == "delete" or c == d:
            continue
        if b - a == d - c:
            sortie += [{**m, "mot": e} for m, e in zip(mots[a:b], ecrits[c:d])]
            continue
        # Pas le même nombre de mots (« 2026 » entendu en quatre mots) : le temps est partagé entre les mots écrits.
        debut = mots[a]["de"] if a < b else (mots[a - 1]["a"] if a else 0.0)
        fin = mots[b - 1]["a"] if a < b else (mots[a]["de"] if a < len(mots) else debut + 0.3 * (d - c))
        part = max(0.05, fin - debut) / (d - c)
        sortie += [{"mot": e, "de": debut + i * part, "a": debut + (i + 1) * part} for i, e in enumerate(ecrits[c:d])]
    return sortie


def main() -> int:
    a = argparse.ArgumentParser(allow_abbrev=False)
    a.add_argument("--paquets", required=True)
    a.add_argument("--installer", action="store_true")
    a.add_argument("--copie", type=Path)
    a.add_argument("--dire", nargs=2, metavar=("TEXTE", "SORTIE"))
    a.add_argument("--ma-voix", type=Path)
    a.add_argument("--modele", type=Path)
    a.add_argument("--de", type=float)
    a.add_argument("--a", type=float)
    a.add_argument("--voix")
    a.add_argument("--langue", default="fr")
    a.add_argument("--vitesse", type=float, default=1.0)
    a = a.parse_args()
    sys.path[:0] = [str(Path(__file__).resolve().parent), a.paquets]
    m, vu = magasin(), [-1]

    def avance(part: float) -> None:
        if int(part * 20) != vu[0]:
            vu[0] = int(part * 20)
            print(f"  {vu[0] * 5} %", flush=True)

    try:
        if a.installer:
            m.install(NOM, avance, copies=[a.copie] if a.copie else None)
        if a.ma_voix:
            if not a.modele:
                raise ErreurVoix("--modele manque : le fichier de reprise de voix téléchargé chez Kyutai.")
            ajouter_ma_voix(a.ma_voix, a.modele, a.de, a.a)
            print("  Ta voix est prête : c'est maintenant la voix par défaut en français.")
        if a.dire:
            ecrire(a.dire[0], Path(a.dire[1]), a.voix or defaut(a.langue), a.langue, a.vitesse)
    except (ErreurVoix, m.LocalSpeechError) as exc:
        print(f"  {exc}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
