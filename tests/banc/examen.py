"""Examen sur des tâches jamais utilisées pour régler SpeakAct. Même règle que banc.py : avec l'accord de l'utilisateur.

    python examen.py [numéros…]

Le navigateur est un Edge neuf, sans compte ni historique. Le contrôle lit la page ou la fenêtre, jamais le modèle.
Ne jamais corriger SpeakAct pour une seule de ces tâches : seulement une cause générale. Sinon l'examen ne vaut plus rien.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import banc  # noqa: E402

sys.path.insert(0, str(banc.RACINE / "legacy"))
import reflexes  # noqa: E402

EDGE = next(p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if os.path.exists(p))
PORT = 9333  # sur ce PC seulement, et seulement pour lire le résultat


def pages() -> list[dict]:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json", timeout=3) as r:
            return [p for p in json.load(r) if p["type"] == "page"]
    except OSError:
        return []


def lire(js: str):
    """Évalue une expression dans la page visible."""
    from websockets.sync.client import connect

    for p in pages():
        with connect(p["webSocketDebuggerUrl"], max_size=2**24) as w:
            w.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": f"document.visibilityState=='visible' ? ({js}) : null", "returnByValue": True}}))
            v = json.loads(w.recv())["result"].get("result", {}).get("value")
            if v is not None:
                return v
    return ""


FORMULAIRE = """<!doctype html><html lang=fr><meta charset=utf-8><title>Inscription atelier</title><style>body{font:16px sans-serif;max-width:640px;margin:40px auto}label{display:block;margin:14px 0 4px}input,select{font:inherit;padding:6px}</style>
<h1>Atelier de poterie</h1><label for=n>Nom</label><input id=n><label for=v>Ville</label><input id=v><label for=j>Jour</label><select id=j><option>Lundi<option>Mercredi<option>Samedi</select>
<label><input type=checkbox id=m> Je viens avec un enfant</label><p><button id=e onclick="document.title='ENVOYE'">Envoyer l'inscription</button></p></html>"""


def edge(adresse: str, dossier: str) -> None:
    subprocess.Popen([EDGE, f"--user-data-dir={dossier}\\edge", f"--remote-debugging-port={PORT}", "--remote-allow-origins=*", "--no-first-run", "--no-default-browser-check", "--disable-sync", "--lang=fr", "--start-maximized", adresse])
    for _ in range(40):
        time.sleep(0.5)
        if pages():
            break
    time.sleep(3)
    for f in reflexes.fenetres():
        if f["programme"] == "msedge":
            reflexes.avoir_le_clavier(f["h"])
            break


def dossier_essai(d: str) -> str:
    p = Path(d) / "Photos vacances"
    p.mkdir()
    for n in ("plage", "marché", "coucher de soleil"):
        (p / f"{n}.txt").write_text(n)
    os.startfile(p)
    time.sleep(3)
    return str(p)


url = lambda: lire("location.href")  # noqa: E731
texte = lambda: lire("document.body.innerText.slice(0,20000)")  # noqa: E731
WIKI = "https://fr.wikipedia.org/wiki/Cameroun"
# numéro : (consigne, page de départ, contrôle)
WEB = {
    1: ("Va sur l'article de la ville de Douala en cliquant sur un lien de cette page", WIKI, lambda: "/wiki/Douala" in url()),
    2: ("Affiche cette page en anglais", WIKI, lambda: "en.wikipedia.org" in url()),
    3: ("Cherche l'article sur le mont Cameroun dans Wikipédia", WIKI, lambda: re.search(r"/wiki/(Le_)?[Mm]ont_Cameroun", url())),
    4: ("Remplis le formulaire : nom Awa Ngo, ville Kribi, jour samedi, avec un enfant. N'envoie rien.", "FORMULAIRE", lambda: lire("[n.value,v.value,j.value,m.checked,document.title].join('|')") == "Awa Ngo|Kribi|Samedi|true|Inscription atelier"),
    5: ("Descends jusqu'à la partie sur l'économie du pays", WIKI, lambda: lire("(()=>{const h=[...document.querySelectorAll('h2,h3')].find(x=>/conomie/.test(x.innerText)&&x.getBoundingClientRect().height>0);if(!h)return '';const y=h.getBoundingClientRect().top;return y>-250&&y<innerHeight?'oui':'non'})()") == "oui"),
    6: ("Ouvre un deuxième onglet avec le site de l'UNESCO", WIKI, lambda: len(pages()) >= 2 and any("unesco.org" in p["url"] for p in pages())),
}  # fmt: skip
AUTRES = {
    7: ("Dans ce dossier, renomme le fichier plage en mer", lambda d: (Path(d) / "Photos vacances" / "mer.txt").exists() and not (Path(d) / "Photos vacances" / "plage.txt").exists()),
    8: ("Crée ici un nouveau dossier qui s'appelle Tri", lambda d: (Path(d) / "Photos vacances" / "Tri").is_dir()),
}  # fmt: skip


def main() -> int:
    choix = [int(x) for x in sys.argv[1:]] or [*WEB, *AUTRES]
    montrees = [f["h"] for f in reflexes.fenetres() if not banc.u.IsIconic(f["h"])]
    subprocess.run(["powershell", "-NoProfile", "-Command", "(New-Object -ComObject Shell.Application).MinimizeAll()"])
    try:
        for n in choix:
            debut = time.time()
            while banc.repos() < 5:
                if time.time() - debut > 200:
                    print("PC utilisé : examen arrêté.")
                    return 3
                time.sleep(0.5)
            avant = {f["h"] for f in reflexes.fenetres()}
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
                if n in WEB:
                    consigne, page, controle = WEB[n]
                    if page == "FORMULAIRE":
                        f = Path(d) / "atelier.html"
                        f.write_text(FORMULAIRE, encoding="utf-8")
                        page = f.as_uri()
                    edge(page, d)
                else:
                    consigne, sur = AUTRES[n]
                    dossier_essai(d)
                    controle = lambda: sur(d)  # noqa: B023, E731
                banc.TACHES[n] = (consigne, lambda: None, controle, [])
                try:
                    r = banc.jouer(n, d)
                except Exception as exc:
                    r = {"tache": n, "ok": False, "erreur": repr(exc)[:200]}
                finally:
                    for x in reflexes.fenetres():  # ce que l'essai a ouvert, rien d'autre
                        if x["h"] not in avant and x["programme"] in ("msedge", "explorer"):
                            reflexes.u.PostMessageW(x["h"], 0x10, 0, 0)
                    time.sleep(2)
            print(json.dumps(r, ensure_ascii=False), flush=True)
    finally:
        for h in reversed(montrees):
            banc.u.ShowWindow(h, 9)
    return 0


if __name__ == "__main__":
    sys.exit(main())
