"""Banc de vraies tâches : le vrai lanceur, le vrai modèle, le vrai écran. Il prend la souris et envoie des images de
l'écran au modèle : à lancer seulement avec l'accord de l'utilisateur.

    python banc.py FOIS [numéros…]      la clé est lue dans OPENROUTER_API_KEY

Chaque tâche a un contrôle indépendant du modèle, fait par Windows. Une tâche ne ferme que ce qu'elle a ouvert.
"""

import base64
import ctypes
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import uuid
from ctypes import wintypes
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "legacy"))
import cible  # noqa: E402

MODELE = os.environ.get("SPEAKACT_MODELE", "openrouter:anthropic/claude-haiku-5.5")
LIMITE_S = int(os.environ.get("SPEAKACT_BANC_S", "75"))
u = ctypes.WinDLL("user32")


class Saisie(ctypes.Structure):
    _fields_ = [("taille", wintypes.UINT), ("quand", wintypes.DWORD)]


def repos() -> float:
    s = Saisie(8, 0)
    u.GetLastInputInfo(ctypes.byref(s))
    return (ctypes.windll.kernel32.GetTickCount() - s.quand) / 1000


def ouvertes(programme: str) -> list[str]:
    return [f for f in cible.fenetres(60) if f.lower().startswith(programme)]


def devant() -> str:
    f = cible.fenetres(1)
    return f[0].lower() if f else ""


def texte_de(titre: str) -> str:
    """Le texte de la fenêtre, lu par Windows et non par le modèle."""
    code = (
        "Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes;$A=[Windows.Automation.AutomationElement];"
        "foreach($w in $A::RootElement.FindAll('Children',[Windows.Automation.Condition]::TrueCondition)){"
        f"if($w.Current.Name -match '{titre}'){{foreach($t in 'Document','Edit','Text'){{"
        "$c=New-Object Windows.Automation.PropertyCondition ($A::ControlTypeProperty),([Windows.Automation.ControlType]::$t);"
        "foreach($e in $w.FindAll('Descendants',$c)){$p=$null;"
        "if($e.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern,[ref]$p)){$p.DocumentRange.GetText(4000)}else{$e.Current.Name}}}}}"
    )
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8;" + code], capture_output=True)
    return r.stdout.decode("utf-8", "replace")


def ouvrir(*commande: str) -> None:
    subprocess.Popen(commande)
    time.sleep(3)


DEJA_LA = subprocess.run(["tasklist"], capture_output=True).stdout.decode("cp850", "replace").lower()


def fermer(programme: str) -> None:
    if programme.lower() + ".exe" in DEJA_LA:  # il tournait avant le banc : ce n'est pas à nous de l'arrêter
        return
    subprocess.run(["taskkill", "/F", "/IM", programme + ".exe"], capture_output=True)


neuf = lambda: "bonjour " + uuid.uuid4().hex[:6].translate(str.maketrans("0123456789", "ghijklmnop"))  # noqa: E731
NOTE, CALC = "notepad", "calculatorapp"
calc = lambda: re.search(r"calcul", " ".join(cible.fenetres(60)), re.I)  # noqa: E731
rien = lambda: None  # noqa: E731
# numéro : (consigne, préparation, contrôle, programmes que la tâche a le droit d'avoir ouverts)
TACHES = {
    1: ("Ouvre le bloc-notes", rien, lambda: bool(ouvertes(NOTE)), [NOTE]),
    2: ("Ouvre le bloc-notes et écris MOT", rien, rien, [NOTE]),
    3: ("Ferme le bloc-notes", lambda: ouvrir("notepad.exe"), lambda: not ouvertes(NOTE), [NOTE]),
    4: ("Ouvre la calculatrice", rien, lambda: bool(calc()), [CALC]),
    5: ("Calcule 128 fois 7 avec la calculatrice", rien, lambda: "896" in texte_de("Calculat"), [CALC]),
    6: ("Mets le bloc-notes en plein écran", lambda: ouvrir("notepad.exe"), lambda: bool(u.IsZoomed(u.GetForegroundWindow())) and NOTE in devant(), [NOTE]),
    7: ("Réduis le bloc-notes", lambda: ouvrir("notepad.exe"), lambda: any("minimized" in f for f in ouvertes(NOTE)), [NOTE]),
    8: ("Passe à la calculatrice", lambda: (ouvrir("calc.exe"), ouvrir("notepad.exe")), lambda: "calcul" in devant(), [NOTE, CALC]),
    9: ("Ouvre le bloc-notes et écris trois fruits, un par ligne", rien, lambda: len([x for x in re.split(r"[\r\n]+", texte_de("Bloc-notes|Notepad")) if re.fullmatch(r"\s*[-•]?\s*\w{3,15}s?\s*", x)]) >= 3, [NOTE]),
    10: ("Ouvre les paramètres de Windows à la page Son", rien, lambda: bool(re.search(r"Volume", texte_de("Param|Settings"))) and bool(re.search(r"Entrée|Sortie|Input|Output", texte_de("Param|Settings"))), ["SystemSettings"]),
}  # fmt: skip


def jouer(numero: int, dossier: str) -> dict:
    consigne, preparer, controle, permis = TACHES[numero]
    mot = neuf()  # jamais déjà écrit : le Bloc-notes de Windows 11 rouvre les anciens textes
    if "MOT" in consigne:
        consigne = consigne.replace("MOT", mot)
        controle = lambda: mot in (t := texte_de("Bloc-notes|Notepad").lower()) and "écris " + mot not in t  # noqa: E731
    preparer()
    env = dict(os.environ, USERPROFILE=dossier)
    commande = [sys.executable, "-I", "-B", "-u", "-X", "utf8", str(RACINE / "legacy" / "lanceur.py"), "run", "--live", "--display", "1", "--decider", "local"]
    p = subprocess.Popen([*commande, "--max-turns", "15", "--provider", MODELE, "--runs-dir", dossier], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)  # fmt: skip
    p.stdin.write(base64.b64encode(f"Task: {consigne}".encode()) + b"\n")
    p.stdin.flush()
    debut, tampon, premier, questions, raisons = time.time(), b"", None, 0, []
    import threading

    minuterie = threading.Timer(LIMITE_S, p.kill)
    minuterie.start()
    while c := p.stdout.read(1):
        tampon += c
        if tampon.endswith(b"to continue: "):
            p.stdin.write(b"live\n")
            p.stdin.flush()
        elif tampon.endswith(b"[y/N] "):
            questions += 1
            raisons.append(tampon[-260:].decode("utf-8", "replace").rpartition("[confirm]")[2].strip()[:200])
            # Jamais une autre fenêtre que le Bloc-notes ouvert par le banc : un passage précédent en a fermé une de l'utilisateur.
            p.stdin.write(b"y\n" if b"closes notepad" in tampon[-300:].lower() else b"n\n")
            p.stdin.flush()
        elif premier is None and tampon.endswith(b"  posted:"):
            premier = time.time() - debut
    p.wait()
    minuterie.cancel()
    duree = time.time() - debut
    time.sleep(1.5)
    texte = tampon.decode("utf-8", "replace")
    return {
        "tache": numero, "ok": bool(controle()), "s": round(duree, 1), "premier_geste_s": premier and round(premier, 1),
        "tours": len(re.findall(r"\] turn \d+:", texte)), "sautes": texte.count("SKIPPED"), "pauses": texte.count("moving the mouse"),
        "methode": re.findall(r"method: ready, tokens (\d+) in (\d+) out", texte), "questions": questions, "raisons": raisons, "fin": (re.findall(r"result: (.{0,90})", texte) or ["arrêté"])[-1],
        "gestes": re.findall(r"cmd \d+\.\d+\s+(.+)", texte)[:14], "erreur": (re.findall(r"(?:error|provider error)[^\n]{0,140}", texte) or [""])[-1],
    }  # fmt: skip


def main() -> int:
    fois, choix = int(sys.argv[1]), [int(x) for x in sys.argv[2:]] or list(TACHES)
    if ouvertes(NOTE) or calc() or ouvertes("systemsettings"):
        print("Ferme d'abord le Bloc-notes, la Calculatrice et les Paramètres : le banc les ferme sans enregistrer.")
        return 2
    # Le modèle ne doit voir que le bureau, pas ce que l'utilisateur avait d'ouvert.
    import reflexes

    montrees = [f["h"] for f in reflexes.fenetres() if not u.IsIconic(f["h"])]
    bureau = "(New-Object -ComObject Shell.Application).{}()"
    subprocess.run(["powershell", "-NoProfile", "-Command", bureau.format("MinimizeAll")])
    try:
        return passages(fois, choix)
    finally:
        for h in reversed(montrees):  # chacune comme elle était
            u.ShowWindow(h, 9)


def passages(fois: int, choix: list[int]) -> int:
    for n in range(fois):
        for numero in choix:
            attente = time.time()
            while repos() < 5:
                if time.time() - attente > 300:
                    print("PC utilisé : banc arrêté.")
                    return 3
                time.sleep(0.5)
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
                try:
                    r = jouer(numero, d)
                finally:
                    for programme in TACHES[numero][3]:
                        fermer(programme)
            print(json.dumps({"passage": n + 1, **r}, ensure_ascii=False), flush=True)
            time.sleep(1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
