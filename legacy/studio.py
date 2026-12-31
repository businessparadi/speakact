"""Les bruitages et les LUT de SpeakAct, calculés ici : aucun fichier d'autrui, donc aucun droit à payer ou à citer."""

import re
import wave
from pathlib import Path

import numpy as np

F = 48_000


def _bruit(n: int, graine: int) -> np.ndarray:
    return np.random.default_rng(graine).standard_normal(n)


def _bande(x: np.ndarray, centre: np.ndarray, largeur: float) -> np.ndarray:
    """Filtre passe-bande dont le centre bouge, par petites fenêtres qui se recouvrent."""
    n, pas = 2048, 512
    fen, sortie = np.hanning(n), np.zeros(len(x) + n)
    freq = np.fft.rfftfreq(n, 1 / F) + 1
    for i in range(0, len(x) - n, pas):
        c = centre[min(len(centre) - 1, i + n // 2)]
        gain = np.exp(-0.5 * (np.log2(freq / c) / largeur) ** 2)
        sortie[i : i + n] += np.fft.irfft(np.fft.rfft(x[i : i + n] * fen) * gain) * fen
    return sortie[: len(x)]


def _stereo(x: np.ndarray, pan: np.ndarray | None = None) -> np.ndarray:
    p = np.full(len(x), 0.5) if pan is None else pan
    s = np.stack([x * np.cos(p * np.pi / 2), x * np.sin(p * np.pi / 2)], 1)
    fin = np.linspace(1, 0, 480)
    s[-480:] *= fin[:, None]
    return s / (np.abs(s).max() + 1e-9) * 0.89  # -1 dB


def souffle(duree=0.7, graine=1):
    t = np.linspace(0, 1, int(F * duree))
    forme = np.where(t < 0.5, (t / 0.5) ** 2.2, (1 - (t - 0.5) / 0.5) ** 1.6)
    x = _bande(_bruit(len(t), graine), 300 * 2 ** (4.2 * np.sin(np.pi * t)), 0.9)
    return _stereo(x * forme, 0.15 + 0.7 * t), duree * 0.5


def impact(duree=1.6, graine=2):
    t = np.arange(int(F * duree)) / F
    grave = np.sin(2 * np.pi * (38 * t + 9 * (1 - np.exp(-t * 14)))) * np.exp(-t * 3.2)
    choc = _bande(_bruit(len(t), graine), np.full(len(t), 900.0), 1.4) * np.exp(-t * 28)
    queue = _bande(_bruit(len(t), graine + 1), np.full(len(t), 220.0), 1.0) * np.exp(-t * 4) * 0.35
    return _stereo(np.tanh(1.6 * (grave + 0.5 * choc / np.abs(choc).max() + 0.4 * queue / np.abs(queue).max()))), 0.01


def montee(duree=2.5, graine=3):
    t = np.linspace(0, 1, int(F * duree))
    air = _bande(_bruit(len(t), graine), 250 * 2 ** (5 * t**1.5), 0.6)
    note = np.sin(2 * np.pi * np.cumsum(110 * 2 ** (2 * t**2)) / F) * 0.25
    return _stereo((air / np.abs(air).max() + note) * t**2.4), duree


def grave(duree=2.2, graine=4):
    t = np.arange(int(F * duree)) / F
    x = np.sin(2 * np.pi * np.cumsum(30 + 32 * np.exp(-t * 1.8)) / F) * np.exp(-t * 1.5) * np.minimum(1, t * 60)
    return _stereo(np.tanh(1.8 * x)), 0.05


def pop(duree=0.12, graine=5):
    t = np.arange(int(F * duree)) / F
    return _stereo(np.sin(2 * np.pi * np.cumsum(420 + 700 * np.exp(-t * 60)) / F) * np.exp(-t * 42)), 0.005


def declic(duree=0.06, graine=6):
    t = np.arange(int(F * duree)) / F
    return _stereo(_bande(_bruit(max(len(t), 4096), graine), np.full(8192, 3200.0), 0.8)[: len(t)] * np.exp(-t * 130)), 0.002


SONS = {"souffle": souffle, "impact": impact, "montee": montee, "grave": grave, "pop": pop, "declic": declic}


def ecrire_son(nom: str, dossier: Path) -> tuple[Path, float]:
    """Le fichier du bruitage, et le moment (en secondes) où il frappe, à poser sur la coupe."""
    son, frappe = SONS[nom]()
    dossier.mkdir(parents=True, exist_ok=True)
    fichier = dossier / f"speakact-{nom}.wav"
    if not fichier.exists():
        with wave.open(str(fichier), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(F)
            w.writeframes((son * 32767).astype("<i2").tobytes())
    return fichier, frappe


# --- LUT ---------------------------------------------------------------------------------------------------------------
# contraste, noirs relevés, blancs rabattus, saturation, teinte des ombres, teinte des hautes lumières, peau protégée
LOOKS = {
    "blockbuster": ("Blockbuster (ombres bleu-vert, peaux chaudes)", 0.55, 0.012, 0.97, 1.05, (-0.050, 0.012, 0.055), (0.050, 0.012, -0.045), 0.7),
    "pellicule": ("Pellicule chaude", 0.40, 0.035, 0.95, 0.92, (0.004, 0.006, 0.014), (0.032, 0.012, -0.034), 0.4),
    "nuit": ("Nuit froide", 0.45, 0.010, 0.93, 0.82, (-0.030, -0.004, 0.050), (-0.016, 0.004, 0.030), 0.5),
    "desert": ("Désert doré", 0.42, 0.018, 0.97, 1.00, (0.020, 0.004, -0.018), (0.050, 0.022, -0.060), 0.3),
    "propre": ("Propre et net", 0.28, 0.004, 0.99, 1.10, (-0.006, 0.000, 0.008), (0.008, 0.003, -0.006), 0.8),
    "argent": ("Noir et blanc argentique", 0.60, 0.015, 0.97, 0.00, (0.000, 0.000, 0.004), (0.006, 0.003, 0.000), 0.0),
}


def appliquer(nom: str, rgb: np.ndarray) -> np.ndarray:
    _, contraste, bas, haut, saturation, ombres, lumieres, peau = LOOKS[nom]
    poids = np.array([0.2126, 0.7152, 0.0722])
    y = (rgb @ poids)[..., None]
    s = np.where(y < 0.42, 0.42 * (y / 0.42) ** 1.55, 1 - 0.58 * ((1 - y) / 0.58) ** 1.45)  # courbe en S, pivot 42 %
    cible = y + contraste * (s - y)
    x = rgb * (cible / np.maximum(y, 1e-4))
    r, v, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    amplitude = rgb.max(-1) - rgb.min(-1)
    est_peau = np.clip(np.minimum(r - v, v - b * 0.98) / np.maximum(amplitude, 1e-4) * 3.2, 0, 1) * np.clip(amplitude * 6, 0, 1)
    garde = (1 - peau * est_peau)[..., None]
    x = cible + (x - cible) * (saturation * garde + (1 - garde) * min(1.0, max(saturation, 0.9 if saturation else 0)))
    x = x + np.array(ombres) * (1 - cible) ** 2 * np.minimum(1, cible * 9) * garde + np.array(lumieres) * cible**1.4 * (1 - 0.6 * cible) * garde
    x = np.where(x > 0.85, 0.85 + 0.15 * np.tanh((x - 0.85) / 0.15), x)  # les blancs s'arrondissent au lieu de se couper
    return np.clip(bas + x * (haut - bas), 0, 1)


def table(nom: str, n: int = 33) -> str:
    axe = np.linspace(0, 1, n)
    b, v, r = np.meshgrid(axe, axe, axe, indexing="ij")  # le rouge change le plus vite
    lignes = appliquer(nom, np.stack([r, v, b], -1).reshape(-1, 3))
    return f'TITLE "SpeakAct {nom}"\nLUT_3D_SIZE {n}\n' + "\n".join("%.6f %.6f %.6f" % tuple(x) for x in lignes) + "\n"


def installer_lut(effets: Path, cube: str, nom: str) -> str:
    """Range une table .cube comme un look importé dans Concat, et rend son identifiant."""
    if not re.search(r"^\s*LUT_3D_SIZE\s+\d+", cube, re.MULTILINE):
        raise ValueError("Ce fichier n'est pas une LUT 3D au format .cube.")
    ident = "user." + (re.sub(r"[^a-z0-9]+", "-", nom.lower()).strip("-") or "look")
    dossier = effets / ident
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "effect.toml").write_text(
        f'format = 2\n\n[effect]\nid = "{ident}"\nname = {_toml(nom)}\nkind = "filter"\ncategory = "Imported"\n'
        'description = "LUT posée par SpeakAct."\n\n[lut]\nfile = "look.cube"\n\n[wgsl]\nentry = "effect.wgsl"\nspace = "display"\n',
        encoding="utf-8",
    )
    (dossier / "effect.wgsl").write_text(
        "fn effect(uv: vec2<f32>) -> vec4<f32> {\n    let point = sample(uv);\n    return vec4<f32>(look(point.rgb), point.a);\n}\n", encoding="utf-8"
    )
    (dossier / "look.cube").write_text(cube, encoding="utf-8")
    return ident


def _toml(texte: str) -> str:
    import json

    return json.dumps("".join(c for c in texte if c.isprintable()), ensure_ascii=False)


def installer_look(effets: Path, nom: str) -> str:
    return installer_lut(effets, table(nom), f"speakact-{nom}")
