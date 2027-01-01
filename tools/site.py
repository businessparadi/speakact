"""Écrit la page du produit en anglais et en français à partir de tools/site.html : [[English||Français]].

    python -I -X utf8 tools/site.py
"""
import re
from pathlib import Path

R = Path(__file__).resolve().parent.parent
GIT = "https://github.com/businessparadi/speakact"
source = (R / "tools/site.html").read_text(encoding="utf-8").replace("{ZIP}", GIT + "/archive/refs/heads/main.zip").replace("{GIT}", GIT)
for langue, chemin, racine in ((0, "index.html", ""), (1, "fr/index.html", "../")):
    t = re.sub(r"\[\[(.*?)\|\|(.*?)\]\]", lambda m: m[langue + 1], source, flags=re.S).replace("{R}", racine)
    assert "[[" not in t and "||" not in t.split("<script>")[0], "traduction oubliée"
    (R / "site" / chemin).parent.mkdir(parents=True, exist_ok=True)
    (R / "site" / chemin).write_text(t, encoding="utf-8", newline="\n")
print("site/index.html et site/fr/index.html écrits")
