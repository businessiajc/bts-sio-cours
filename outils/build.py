"""Construit le site « BTS SIO cours » (statique, ouvrable en double-clic).

  uv run python -I cours/outils/build.py
Entree : cours/contenu/<AAAA-MM-JJ>_<slug>/ avec meta.json {"date","matiere","titre","resume"},
         exercices.html et evaluation.html (facultatifs, meme format : onglets separes),
         cours.html (fragments : un <section class="chapitre" id="ch1"><h2>..</h2>..</section> par chapitre)
         et img/ (captures retenues). Sortie : cours/site/
"""
import html, json, pathlib, re, shutil

RACINE = pathlib.Path(__file__).resolve().parents[1]
CONTENU, SITE = RACINE / "contenu", RACINE / "site"
e = html.escape

CSS = """
:root{--fond:#f6f7fb;--carte:#fff;--texte:#1b2033;--doux:#5c6480;--trait:#dfe3ef;--bleu:#2457d6;--vert:#14804a;--orange:#b35c00;--violet:#6b3fd4}
@media(prefers-color-scheme:dark){:root{--fond:#0f1220;--carte:#181c2e;--texte:#e8eaf4;--doux:#9aa2bf;--trait:#2a3048;--bleu:#7ea2ff;--vert:#4fd08e;--orange:#ffb35c;--violet:#b79bff}}
*{box-sizing:border-box}body{margin:0;background:var(--fond);color:var(--texte);font:16px/1.6 system-ui,Segoe UI,Arial,sans-serif}
a{color:var(--bleu);text-decoration:none}a:hover{text-decoration:underline}
header{padding:14px 24px;border-bottom:1px solid var(--trait);background:var(--carte);display:flex;gap:16px;align-items:center;flex-wrap:wrap}
header strong{font-size:18px}input{margin-left:auto;padding:8px 12px;border:1px solid var(--trait);border-radius:8px;background:var(--fond);color:var(--texte);min-width:220px}
.page{display:grid;grid-template-columns:280px minmax(0,1fr);gap:28px;max-width:1280px;margin:0 auto;padding:24px}
@media(max-width:860px){.page{grid-template-columns:minmax(0,1fr);padding:12px}.page>nav{order:2}article,.carte{padding:16px}main{order:1}}
.page>*{min-width:0}figure{max-width:760px;margin-left:0}h1,h2,h3,a,code{overflow-wrap:anywhere}
nav{font-size:14px}nav details{margin:4px 0 4px 6px}nav summary{cursor:pointer;font-weight:600}nav ul{margin:4px 0;padding-left:18px}
.sommaire{list-style:none;padding-left:0}
.onglets{display:flex;gap:6px;margin-bottom:14px}.onglets a{padding:8px 18px;border:1px solid var(--trait);border-radius:999px;background:var(--carte);font-weight:600}.onglets a.actif{background:var(--bleu);border-color:var(--bleu);color:var(--carte)}
article,.carte{background:var(--carte);border:1px solid var(--trait);border-radius:14px;padding:24px 28px;margin-bottom:18px}
h1{margin-top:0;line-height:1.25}h2{border-bottom:2px solid var(--trait);padding-bottom:6px;margin-top:36px}h3{margin-top:24px}
.meta{color:var(--doux);font-size:14px}img{max-width:100%;border:1px solid var(--trait);border-radius:10px}figure{margin:18px 0}figcaption{color:var(--doux);font-size:14px}
pre{background:#10142a;color:#e8eaf4;padding:14px 16px;border-radius:10px;overflow:auto}code{font-family:Consolas,monospace}
table{border-collapse:collapse;width:100%;display:block;overflow-x:auto}td,th{border:1px solid var(--trait);padding:8px 12px;text-align:left;vertical-align:top}
.retenir,.resultat,.plustard,.exo,.projet{border-left:5px solid;border-radius:8px;padding:12px 16px;margin:18px 0;background:var(--fond)}
.retenir{border-color:var(--orange)}.resultat{border-color:var(--vert)}.plustard{border-color:var(--violet)}.exo{border-color:var(--bleu)}.projet{border-color:var(--vert)}
.retenir::before,.resultat::before,.plustard::before,.exo::before,.projet::before{display:block;font-weight:700;font-size:13px;letter-spacing:.5px}
.retenir::before{content:"À RETENIR";color:var(--orange)}.resultat::before{content:"RÉSULTAT";color:var(--vert)}.plustard::before{content:"À QUOI ÇA SERVIRA";color:var(--violet)}.exo::before{content:"EXERCICE";color:var(--bleu)}.projet::before{content:"PROJET";color:var(--vert)}
/* schemas : <div class="flux"><div class="bloc">A</div><div class="fleche">texte</div><div class="bloc">B</div></div> ; ajouter "vertical" pour empiler */
.flux{display:flex;align-items:center;flex-wrap:wrap;gap:6px;margin:18px 0}.flux.vertical{flex-direction:column}
.bloc{border:2px solid var(--bleu);border-radius:10px;padding:10px 16px;text-align:center;background:var(--carte);font-weight:600;max-width:100%}.bloc small{display:block;font-weight:400;color:var(--doux)}
.fleche{color:var(--doux);font-size:13px;text-align:center;min-width:56px}.fleche::after{content:"→";display:block;font-size:26px;line-height:1;color:var(--bleu)}.flux.vertical .fleche::after{content:"↓"}
details.corrige{margin-top:8px}details.corrige summary{cursor:pointer;color:var(--bleu)}
@media print{header,nav{display:none}.page{display:block}}
"""

JS = """
const q=document.getElementById('q');
if(q)q.addEventListener('input',()=>{const v=q.value.toLowerCase();const r=document.getElementById('res');r.innerHTML='';if(v.length<2){r.hidden=true;return}
INDEX.filter(c=>(c.t+' '+c.m+' '+c.x).toLowerCase().includes(v)).slice(0,12).forEach(c=>{const a=document.createElement('a');a.href=RACINE+c.u;a.textContent=c.d+' · '+c.m+' · '+c.t;const p=document.createElement('p');p.append(a);r.append(p)});r.hidden=false;if(!r.childElementCount)r.textContent='Aucun résultat'});
"""


def page(titre, corps, racine, arbre, index):
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{e(titre)}</title><link rel="stylesheet" href="{racine}style.css"></head><body>
<header><strong><a href="{racine}index.html">BTS SIO cours</a></strong><input id="q" placeholder="Rechercher dans les cours" aria-label="Rechercher"></header>
<div class="page"><nav>{arbre.replace('@R@', racine)}</nav><main><div id="res" class="carte" hidden></div>{corps}<p class="meta">Fiches rédigées avec l'aide d'une IA à partir des cours et supports des enseignants, qui restent auteurs de leur enseignement. Aucun enregistrement n'est publié. Destiné à la classe.</p></main></div>
<script>const RACINE="{racine}";const INDEX={index};{JS}</script></body></html>"""


def main():
    cours = []
    for d in sorted(CONTENU.glob("*")) if CONTENU.exists() else []:
        if (d / "meta.json").exists() and (d / "cours.html").exists():
            m = json.loads((d / "meta.json").read_text(encoding="utf-8-sig"))
            m["dossier"], m["corps"] = d, (d / "cours.html").read_text(encoding="utf-8-sig")
            m["chapitres"] = re.findall(r'<section class="chapitre" id="([^"]+)">\s*<h2>(.*?)</h2>', m["corps"], re.S)
            cours.append(m)
    cours.sort(key=lambda c: c["date"], reverse=True)
    fr = lambda d: "/".join(reversed(d.split("-")))

    def branche(cle, titre):
        groupes = {}
        for c in cours:
            groupes.setdefault(c[cle], []).append(c)
        s = f"<h3>{titre}</h3>"
        for g, l in (sorted(groupes.items()) if cle == "matiere" else groupes.items()):
            lib = fr(g) if cle == "date" else g
            s += f"<details open><summary>{e(lib)}</summary><ul>" + "".join(f'<li><a href="@R@cours/{c["dossier"].name}/index.html">{e(c["titre"])}</a></li>' for c in l) + "</ul></details>"
        return s
    arbre = branche("matiere", "Par sujet") + branche("date", "Par date") if cours else "<p>Aucun cours pour l'instant.</p>"
    index = json.dumps([{"t": c["titre"], "m": c["matiere"], "d": fr(c["date"]), "u": f'cours/{c["dossier"].name}/index.html', "x": re.sub(r"<[^>]+>", " ", c["corps"])[:20000]} for c in cours], ensure_ascii=False).replace("</", "<\\/")
    shutil.rmtree(SITE, ignore_errors=True)
    SITE.mkdir(parents=True)
    (SITE / "style.css").write_text(CSS, encoding="utf-8")
    cartes = "".join(f'<div class="carte"><div class="meta">{fr(c["date"])} · {e(c["matiere"])}</div><h3><a href="cours/{c["dossier"].name}/index.html">{e(c["titre"])}</a></h3><p>{e(c.get("resume", ""))}</p></div>' for c in cours) or '<div class="carte">Le premier cours arrive.</div>'
    (SITE / "index.html").write_text(page("BTS SIO cours", "<h1>BTS SIO cours</h1>" + cartes, "", arbre, index), encoding="utf-8")
    for c in cours:
        dest = SITE / "cours" / c["dossier"].name
        dest.mkdir(parents=True)
        if (c["dossier"] / "img").exists():
            shutil.copytree(c["dossier"] / "img", dest / "img")
        pages = [("index.html", "Cours", c["corps"])]
        for f, o in (("exercices.html", "Exercices"), ("evaluation.html", "Évaluation")):
            if (c["dossier"] / f).exists():
                pages.append((f, o, (c["dossier"] / f).read_text(encoding="utf-8-sig")))
        for fichier, onglet, contenu in pages:
            barre = "".join(f'<a href="{f}"{" class=actif" if f == fichier else ""}>{o}</a>' for f, o, _ in pages) if len(pages) > 1 else ""
            sommaire = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in re.findall(r'<section class="chapitre" id="([^"]+)">\s*<h2>(.*?)</h2>', contenu, re.S))
            resume = f'<p>{e(c.get("resume", ""))}</p>' if onglet == "Cours" else ""
            corps = f'<div class="onglets">{barre}</div><article><div class="meta">{fr(c["date"])} · {e(c["matiere"])}</div><h1>{e(c["titre"])}</h1>{resume}<ul class="sommaire">{sommaire}</ul>{contenu}</article>'
            (dest / fichier).write_text(page(f'{c["titre"]} · {onglet}', corps, "../../", arbre, index), encoding="utf-8")
    print(f"site : {len(cours)} cours -> {SITE / 'index.html'}")


if __name__ == "__main__":
    main()
