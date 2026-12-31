"""Pilote l'éditeur vidéo Concat par sa porte officielle pour les programmes (`concat --mcp`), sans souris ni écran.

Concat est un programme à part (AGPL-3.0) : SpeakAct lui envoie des commandes, et ne contient rien de son code.
Il travaille sans fenêtre, dans des projets à lui. Un projet ouvert dans la fenêtre de Concat est refusé par Concat.
"""

import json
import os
import queue
import subprocess
import threading
from pathlib import Path

SANS_FENETRE = 0x08000000


class ErreurConcat(RuntimeError):
    pass


def programme() -> Path | None:
    for base, suite in (("LOCALAPPDATA", "Programs/Concat"), ("ProgramFiles", "Concat")):
        if (p := Path(os.environ.get(base, "")) / suite / "concat.exe").is_file():
            return p
    return None


def dossier_effets() -> Path:
    return Path(os.environ["APPDATA"]) / "app.concat.editor" / "effects"


class Concat:
    """Une session. À utiliser avec `with` : Concat s'arrête à la fin, même après une erreur."""

    def __init__(self, exe: Path | None = None):
        exe = exe or programme()
        if exe is None:
            raise ErreurConcat("Concat n'est pas installé.")
        self.p = subprocess.Popen(
            [str(exe), "--mcp", "headless"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=SANS_FENETRE
        )
        self.lignes: queue.Queue = queue.Queue()
        self.n = 0
        threading.Thread(target=self._lire, daemon=True).start()
        self._demander("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "speakact", "version": "1"}}, 60)
        self._envoyer({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.fermer()

    def _lire(self) -> None:
        for ligne in self.p.stdout:
            self.lignes.put(ligne)
        self.lignes.put(None)

    def _envoyer(self, message: dict) -> None:
        try:
            self.p.stdin.write((json.dumps(message) + "\n").encode())
            self.p.stdin.flush()
        except OSError as exc:
            raise ErreurConcat("Concat s'est arrêté.") from exc

    def _demander(self, methode: str, params: dict, delai: float) -> dict:
        self.n += 1
        self._envoyer({"jsonrpc": "2.0", "id": self.n, "method": methode, "params": params})
        while True:
            try:
                ligne = self.lignes.get(timeout=delai)
            except queue.Empty as exc:
                raise ErreurConcat(f"Concat ne répond plus ({methode}).") from exc
            if ligne is None:
                raise ErreurConcat("Concat s'est arrêté.")
            reponse = json.loads(ligne)
            if reponse.get("id") == self.n:
                if "error" in reponse:
                    raise ErreurConcat(str(reponse["error"].get("message", reponse["error"])))
                return reponse["result"]

    def outil(self, nom: str, delai: float = 120, **arguments) -> dict:
        r = self._demander("tools/call", {"name": nom, "arguments": arguments}, delai)
        texte = next((x["text"] for x in r.get("content", []) if x.get("type") == "text"), "")
        if r.get("isError"):
            raise ErreurConcat(f"{nom} : {texte[:400]}")
        return json.loads(texte) if texte[:1] in "{[" else {"texte": texte}

    def fermer(self) -> None:
        if self.p.poll() is None:
            try:
                self.p.stdin.close()
                self.p.wait(8)
            except (OSError, subprocess.TimeoutExpired):
                self.p.kill()


class Projet:
    """Un projet Concat ouvert, avec les gestes dont le montage a besoin. Rien n'est écrit avant `enregistrer`."""

    def __init__(self, c: Concat, lieu: Path, nom: str, largeur: int, hauteur: int, ips: int):
        self.c, self.chemin = c, lieu / nom
        video = {"width": largeur, "height": hauteur, "rateNum": ips, "rateDen": 1}
        self.vue = c.outil("project_create", location=str(lieu), name=nom, video=video)
        self.medias: dict[str, str] = {}

    def geste(self, op: str, **champs) -> dict:
        self.vue = self.c.outil("edit_apply", path=str(self.chemin), command={"op": op, **champs})
        return self.vue

    @property
    def pistes(self) -> list[str]:
        """De haut en bas."""
        return [t["id"] for t in self.vue["timeline"]["tracks"]]

    def clip(self, ident: str) -> dict:
        return next(c for c in self.vue["timeline"]["clips"] if c["id"] == ident)

    def piste(self, en_bas: bool) -> str:
        return self.geste("addTrack", bottom=en_bas)["createdId"]

    def media(self, fichier: str) -> str:
        if fichier not in self.medias:
            self.vue = self.c.outil("media_import", path=str(self.chemin), file=fichier)
            self.medias[fichier] = self.vue["createdId"]
        return self.medias[fichier]

    def poser(self, fichier: str, piste: str, debut: float, de: float, a: float) -> str:
        """Pose le morceau [de, a] d'un fichier à `debut`. La piste doit être libre après `debut`."""
        self.geste("addClip", mediaId=self.media(fichier), trackId=piste, start=debut)
        ident = self.vue["createdId"]
        fin = self.clip(ident)["duration"]
        if de > 0:
            self.geste("trimClip", clipId=ident, edge="start", delta=de)
        if a < fin:
            self.geste("trimClip", clipId=ident, edge="end", delta=a - fin)
        self.geste("moveClips", moves=[{"clipId": ident, "start": debut}])
        return ident

    def regler(self, ident: str, **champs) -> None:
        self.geste("updateClip", clipId=ident, patch=champs)

    def cle(self, ident: str, propriete: str, at: float, valeur: float, douceur: list | None = None) -> None:
        self.geste("setClipKey", clipId=ident, property=propriete, at=min(1, max(0, at)), value=valeur, **({"ease": douceur} if douceur else {}))

    def enregistrer(self) -> None:
        self.c.outil("project_save", path=str(self.chemin))

    def image(self, temps: float, sortie: Path, largeur: int, hauteur: int) -> None:
        self.c.outil("preview_frame", path=str(self.chemin), time=temps, output=str(sortie), width=largeur, height=hauteur)

    def exporter(self, sortie: Path, dire=lambda _part: None, **options) -> None:
        job = self.c.outil("export_start", path=str(self.chemin), output=str(sortie), **options)["job"]
        while True:
            e = self.c.outil("export_wait", path=str(self.chemin), job=job, timeoutSeconds=5, delai=90)
            if e["state"] == "done":
                return
            if e["state"] != "running":
                raise ErreurConcat(f"L'export s'est arrêté : {e.get('error') or e['state']}")
            dire(e.get("fraction", 0))
