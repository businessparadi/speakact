"""L'anglais : chaque phrase française du code a sa traduction. Une ligne JSON par essai. « --voir » : les phrases qui manquent."""

import ast,glob,json,os,re,sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
os.chdir(RACINE)
sys.path.insert(0, str(RACINE / "legacy"))
os.environ["SPEAKACT_LANGUE"] = "en"
import langue  # noqa: E402

mots=re.compile(r"[àâçéèêëîïôûùœ«»]|\b(le|la|les|un|une|des|du|de|est|et|pas|je|tu|il|ton|ta|tes|pour|dans|sur|avec|ce|que|qui|ne|au|en|mon|ma|oui|non|fermer|ouvrir|choisir|changer|essayer|relier|activer|installer|aucun|mode|aide|voix|touche|bourse|suivant|annuler|valider|arreter|gratuit|local)\b",re.I)
def csharp(t):
    i=0;n=len(t);ligne=1;res=[]
    def chaine(i):
        v=t[i]=='@'; i+=2 if v else 1; s=''
        while i<n:
            c=t[i]
            if v and c=='"':
                if t[i+1:i+2]=='"': s+='"';i+=2;continue
                return s,i+1
            if not v and c=='\\':
                e=t[i+1]
                if e=='u': s+=chr(int(t[i+2:i+6],16)); i+=6; continue
                s+={'n':'\n','t':'\t','r':'\r'}.get(e,e); i+=2; continue
            if not v and c=='"': return s,i+1
            s+=c;i+=1
        return s,i
    def expr(i): # depuis une chaîne : suit les +, remplace le reste par {}
        s,i=chaine(i);tpl=s
        while True:
            m=re.match(r'\s*\+\s*',t[i:i+200])
            if not m or t[i+len(m[0]):i+len(m[0])+1] in '=+': return tpl,i
            i+=m.end()
            if t[i]=='"' or t[i:i+2]=='@"': s,i=chaine(i); tpl+=s; continue
            d=0;j=i
            while j<n:
                c=t[j]
                if c=='"' or t[j:j+2]=='@"':
                    sub,k=expr(j); res.append((t.count('\n',0,j)+1,sub)) ; j=k; continue
                if c=="'" : j+= 4 if t[j+1]=='\\' else 3; continue
                if c in '([{': d+=1
                elif c in ')]}':
                    if d==0: break
                    d-=1
                elif d==0 and (c in ',;:?' or (c=='+' and t[j+1]!='+') or t[j:j+2] in('==','!=','&&','||')): break
                j+=1
            tpl+='{}'; i=j
            if t[i]!='+': return tpl,i
    while i<n:
        if t[i:i+2]=='//' : i=t.find('\n',i); continue
        if t[i:i+2]=='/*': i=t.find('*/',i)+2; continue
        if t[i]=="'" and re.match(r"'(\\.|[^\\])'",t[i:i+4]): i+=re.match(r"'(\\.|[^\\])'",t[i:i+4]).end(); continue
        if t[i]=='"' or t[i:i+2]=='@"':
            l=t.count('\n',0,i)+1; s,i=expr(i); res.append((l,s)); continue
        i+=1
    return res
out=[]
t=open('legacy/skycraft.ps1',encoding='utf-8-sig').read().replace('\r','')
deb=min(x for x in (t.find("@'"),t.find("@\"")) if x>=0); nl=t.count('\n',0,deb)
for l,s in csharp(t[deb+2:]): out.append(('skycraft.ps1',l+nl,s))
def jo(n):
    if isinstance(n,ast.Constant) and isinstance(n.value,str): return n.value
    if isinstance(n,ast.JoinedStr): return ''.join(v.value if isinstance(v,ast.Constant) else '{}' for v in n.values)
    if isinstance(n,ast.BinOp) and isinstance(n.op,ast.Add):
        a,b=jo(n.left),jo(n.right)
        if a is not None or b is not None: return (a if a is not None else '{}')+(b if b is not None else '{}')
    return None
for f in sorted(glob.glob('legacy/*.py')):
    a=ast.parse(open(f,encoding='utf-8').read())
    docs={id(n.body[0].value) for n in ast.walk(a) if isinstance(n,(ast.Module,ast.FunctionDef,ast.ClassDef)) and n.body and isinstance(n.body[0],ast.Expr)}
    def v(n):
        if id(n) in docs: return
        s=jo(n)
        if s is not None:
            out.append((os.path.basename(f),n.lineno,s))
            for c in ast.walk(n):
                if isinstance(c,ast.FormattedValue): v(c.value)
            return
        for c in ast.iter_child_nodes(n): v(c)
    v(a)
vus={};
for f,l,s in out:
    if len(s.strip())>2 and mots.search(s) and not re.search(r'^[\w./\\-]+\.(py|ps1|json|dat|txt|exe|ttf)$|\(\?|\\b|\\s|^https?:|^\w+[-_]\w+$|^-',s): vus.setdefault(s,f'{f}:{l}')

internes = set(json.loads((RACINE / "tests" / "langue-internes.json").read_text(encoding="utf-8"))) if "--tout" not in sys.argv else set()
manque = [s for s in vus if s not in internes and langue.T(s.replace("{}", "42")) == s.replace("{}", "42")]
if "--voir" in sys.argv or "--tout" in sys.argv:
    print(json.dumps({s: vus[s] for s in manque}, ensure_ascii=False, indent=1))
    sys.exit()


def essai(nom, ok, vu=""):
    print(json.dumps({"nom": nom, "ok": bool(ok), "vu": "" if ok else str(vu)[:600]}, ensure_ascii=False))


T = langue.T
phrases = json.loads((RACINE / "legacy" / "langue.en.json").read_text(encoding="utf-8"))
essai("chaque phrase affichée a sa traduction", not manque, manque[:8])
essai("les trous sont les mêmes dans les deux langues", all(a.count("{}") == b.count("{}") for a, b in phrases.items()), [a for a, b in phrases.items() if a.count("{}") != b.count("{}")][:3])
essai("une phrase entière", T("Je m'en occupe.") == "I'm on it.", T("Je m'en occupe."))
essai("plusieurs phrases bout à bout", T("C'est fait. Je reste avec toi.") == "It's done. I'm staying with you.", T("C'est fait. Je reste avec toi."))
essai("ce que l'utilisateur a écrit ne change pas", T("Rapport de ventes Mars 2027.docx") == "Rapport de ventes Mars 2027.docx" and T("Achète du pain pour demain") == "Achète du pain pour demain")
essai("un nom dans une phrase reste tel quel", "Mon projet été" in T("Fini sur Mon projet été : clique sur Arrêter pour reprendre la main"), T("Fini sur Mon projet été : clique sur Arrêter pour reprendre la main"))
langue.code.cache_clear()
os.environ["SPEAKACT_LANGUE"] = "fr"
essai("en français, rien ne change", T("Je m'en occupe.") == "Je m'en occupe.")
