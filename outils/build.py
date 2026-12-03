"""Construit le site « BTS SIO cours » (statique, ouvrable en double-clic).

  uv run python -I cours/outils/build.py
Entree : cours/contenu/<AAAA-MM-JJ>_<slug>/ avec meta.json {"date","matiere","titre","resume"},
         cours.html (fragments : un <section class="chapitre" id="ch1"><h2>..</h2>..</section> par chapitre),
         exercices.html et evaluation.html (facultatifs, meme format : onglets separes), img/.
         cours/contenu/_rubriques/<slug>.json {"ordre","onglet","titre","resume"} + <slug>.html :
         pages transversales (sujets abordes hors programme), completees a chaque cours.
Sortie : cours/site/
"""
import html, json, pathlib, re, shutil

RACINE = pathlib.Path(__file__).resolve().parents[1]
CONTENU, SITE = RACINE / "contenu", RACINE / "site"
e = html.escape
VOLETS = (("cours.html", "index.html", "Cours"), ("exercices.html", "exercices.html", "Exercices"), ("evaluation.html", "evaluation.html", "Évaluation"))
MENTION = "Fiches rédigées avec l'aide d'une IA à partir des cours et supports des enseignants, qui restent auteurs de leur enseignement. Aucun enregistrement n'est publié. Destiné à la classe."

CSS = """
:root{--fond:#f5f6fa;--carte:#fff;--texte:#1b2033;--doux:#5c6480;--trait:#dfe3ef;--bleu:#2457d6;--vert:#14804a;--orange:#b35c00;--violet:#6b3fd4}
@media(prefers-color-scheme:dark){:root{--fond:#0f1220;--carte:#181c2e;--texte:#e8eaf4;--doux:#9aa2bf;--trait:#2a3048;--bleu:#7ea2ff;--vert:#4fd08e;--orange:#ffb35c;--violet:#b79bff}}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--fond);color:var(--texte);font:16px/1.6 system-ui,Segoe UI,Arial,sans-serif}
a{color:var(--bleu);text-decoration:none}a:hover{text-decoration:underline}
header{background:var(--carte);border-bottom:1px solid var(--trait);position:sticky;top:0;z-index:5}
.haut{display:flex;gap:16px;align-items:center;flex-wrap:wrap;padding:12px 24px;max-width:1280px;margin:0 auto}
.haut strong{font-size:19px}input{margin-left:auto;padding:9px 14px;border:1px solid var(--trait);border-radius:10px;background:var(--fond);color:var(--texte);flex:0 1 340px;min-width:0}
.barre{display:flex;gap:4px;flex-wrap:wrap;padding:0 18px;max-width:1280px;margin:0 auto}
.barre a{padding:9px 13px;white-space:nowrap;border-bottom:3px solid transparent;color:var(--doux);font-weight:600}
.barre a.actif{color:var(--bleu);border-color:var(--bleu)}
.page{display:grid;grid-template-columns:280px minmax(0,1fr);gap:28px;max-width:1280px;margin:0 auto;padding:24px}
.page.large{grid-template-columns:minmax(0,1fr);max-width:1080px}.page>*{min-width:0}
@media(max-width:860px){.page{grid-template-columns:minmax(0,1fr);padding:12px}.page>nav{order:2}main{order:1}article,.carte{padding:16px}header{position:static}.barre{padding:0 6px}.barre a{padding:6px 9px}}
nav.arbre{font-size:14px}.arbre details{margin:3px 0 3px 4px}.arbre summary{cursor:pointer;font-weight:600;padding:2px 0}.arbre details details{margin-left:14px}
.arbre ul{margin:2px 0 6px;padding-left:20px}.arbre a.actif{font-weight:700;text-decoration:underline}
article,.carte{background:var(--carte);border:1px solid var(--trait);border-radius:14px;padding:24px 28px;margin-bottom:18px}
h1{margin-top:0;line-height:1.25}h2{border-bottom:2px solid var(--trait);padding-bottom:6px;margin-top:36px;scroll-margin-top:120px}h3{margin-top:24px}.carte h3{margin:2px 0}
h1,h2,h3,a,code{overflow-wrap:anywhere}
.meta{color:var(--doux);font-size:14px}.fil{margin:0 0 10px}
.tuiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px;margin-bottom:26px}
.tuile{display:block;background:var(--carte);border:1px solid var(--trait);border-radius:14px;padding:18px 20px;color:var(--texte)}
.tuile:hover{border-color:var(--bleu);text-decoration:none}.tuile b{display:block;font-size:19px;color:var(--bleu)}.tuile span{display:block;color:var(--doux);font-size:14px}.tuile small{display:block;margin-top:8px;font-weight:600}
.boutons,.onglets{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0 0}.onglets{margin:0 0 14px}
.boutons a,.onglets a{padding:7px 16px;border:1px solid var(--trait);border-radius:999px;background:var(--carte);font-weight:600}
.onglets a.actif{background:var(--bleu);border-color:var(--bleu);color:var(--carte)}
.sommaire{background:var(--fond);border-radius:10px;padding:12px 18px;list-style:none}
img{max-width:100%;border:1px solid var(--trait);border-radius:10px}figure{margin:18px 0;max-width:760px}figcaption{color:var(--doux);font-size:14px}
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
@media print{header,nav,.onglets{display:none}.page{display:block}}
"""

JS = """
const q=document.getElementById('q'),r=document.getElementById('res');
const n=s=>s.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');
q.addEventListener('input',()=>{const v=n(q.value.trim());r.innerHTML='';if(v.length<2){r.hidden=true;return}
INDEX.filter(c=>n(c.t+' '+c.o+' '+c.x).includes(v)).slice(0,15).forEach(c=>{const a=document.createElement('a');a.href=RACINE+c.u;a.textContent=c.o+' › '+c.t;const p=document.createElement('p');p.append(a);r.append(p)});r.hidden=false;if(!r.childElementCount)r.textContent='Aucun résultat';window.scrollTo(0,0)});
"""

fr = lambda d: "/".join(reversed(d.split("-")))
lire = lambda f: f.read_text(encoding="utf-8-sig")
texte = lambda h: html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))).strip()


def sections(corps):
    """[(ancre, titre, contenu)] des sections d'un fragment."""
    return re.findall(r'<section class="chapitre" id="([^"]+)">\s*<h2>(.*?)</h2>(.*?)</section>', corps, re.S)


def pluriel(n, mot):
    return f"{n} {mot}" if n < 2 or mot.endswith("s") else f"{n} {mot}s"


def charger():
    cours, rubriques = [], []
    for d in sorted(CONTENU.glob("*")):
        if (d / "meta.json").exists() and (d / "cours.html").exists():
            m = json.loads(lire(d / "meta.json"))
            m["dossier"] = d
            m["volets"] = [(sortie, nom, lire(d / src)) for src, sortie, nom in VOLETS if (d / src).exists()]
            cours.append(m)
    for f in (CONTENU / "_rubriques").glob("*.json"):
        m = json.loads(lire(f))
        m["slug"], m["corps"] = f.stem, lire(f.with_suffix(".html"))
        rubriques.append(m)
    cours.sort(key=lambda c: c["date"], reverse=True)
    rubriques.sort(key=lambda r: r["ordre"])
    return cours, rubriques


def lien(url, nom, courant):
    return f'<a href="@R@{url}"{" class=actif" if url == courant else ""}>{e(nom)}</a>'


def arborescence(cours, rubriques, courant):
    s = "<details open><summary>Cours</summary>"
    for mat in sorted({c["matiere"] for c in cours}):
        s += f"<details open><summary>{e(mat)}</summary>"
        for c in (c for c in cours if c["matiere"] == mat):
            base = f'cours/{c["dossier"].name}/'
            s += f'<details{" open" if courant.startswith(base) else ""}><summary>{fr(c["date"])} · {e(c["titre"])}</summary><ul>'
            s += "".join(f"<li>{lien(base + f, n, courant)}</li>" for f, n, _ in c["volets"]) + "</ul></details>"
        s += "</details>"
    s += "</details><details open><summary>Au-delà du cours</summary>"
    for r in rubriques:
        url = r["slug"] + ".html"
        s += f'<details{" open" if courant == url else ""}><summary>{e(r["titre"])}</summary><ul><li>{lien(url, "Toute la page", courant)}</li>'
        s += "".join(f'<li><a href="@R@{url}#{i}">{t}</a></li>' for i, t, _ in sections(r["corps"])) + "</ul></details>"
    return s + "</details>"


def main():
    cours, rubriques = charger()
    onglets = [("index.html", "Accueil"), ("cours.html", "Cours"), ("exercices.html", "Exercices"), ("evaluations.html", "Évaluations")]
    onglets += [(r["slug"] + ".html", r["onglet"]) for r in rubriques]
    index = []
    for c in cours:
        for f, nom, corps in c["volets"]:
            for i, t, x in sections(corps):
                index.append({"t": texte(t), "o": f'{c["titre"]} ({nom})', "u": f'cours/{c["dossier"].name}/{f}#{i}', "x": texte(x)[:6000]})
    for r in rubriques:
        for i, t, x in sections(r["corps"]):
            index.append({"t": texte(t), "o": r["titre"], "u": f'{r["slug"]}.html#{i}', "x": texte(x)[:6000]})
    donnees = json.dumps(index, ensure_ascii=False).replace("</", "<\\/")

    shutil.rmtree(SITE, ignore_errors=True)
    SITE.mkdir(parents=True)
    (SITE / "style.css").write_text(CSS, encoding="utf-8")

    def ecrire(url, titre, corps, onglet, arbre=True):
        racine = "../" * url.count("/")
        barre = "".join(f'<a href="{racine}{u}"{" class=actif" if u == onglet else ""}>{e(n)}</a>' for u, n in onglets)
        cote = f'<nav class="arbre">{arborescence(cours, rubriques, url).replace("@R@", racine)}</nav>' if arbre else ""
        (SITE / url).write_text(f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{e(titre)}</title><link rel="stylesheet" href="{racine}style.css"></head><body>
<header><div class="haut"><strong><a href="{racine}index.html">BTS SIO cours</a></strong><input id="q" type="search" placeholder="Rechercher : snapshot, TPM, Docker…" aria-label="Rechercher"></div><div class="barre">{barre}</div></header>
<div class="page{'' if arbre else ' large'}">{cote}<main><div id="res" class="carte" hidden></div>{corps}<p class="meta">{MENTION}</p></main></div>
<script>const RACINE="{racine}";const INDEX={donnees};{JS}</script></body></html>""", encoding="utf-8")

    def carte(c, volets=None):
        base = f'cours/{c["dossier"].name}/'
        choisis = [(f, n) for f, n, _ in c["volets"] if volets is None or f in volets]
        boutons = "".join(f'<a href="{base}{f}">{n}</a>' for f, n in choisis)
        return f'<div class="carte"><div class="meta">{fr(c["date"])} · {e(c["matiere"])}</div><h3><a href="{base}{choisis[0][0]}">{e(c["titre"])}</a></h3><p>{e(c.get("resume", ""))}</p><div class="boutons">{boutons}</div></div>'

    def tuile(url, titre, desc, compte):
        return f'<a class="tuile" href="{url}"><b>{e(titre)}</b><span>{e(desc)}</span><small>{compte}</small></a>'

    def avec(volet):
        return [c for c in cours if any(v[0] == volet for v in c["volets"])]

    tuiles = tuile("cours.html", "Cours", "Les fiches complètes à réviser, par matière et par date.", pluriel(len(cours), "cours"))
    tuiles += tuile("exercices.html", "Exercices", "S'entraîner, avec les corrigés masqués.", pluriel(len(avec("exercices.html")), "série"))
    tuiles += tuile("evaluations.html", "Évaluations", "Ce qui est à rendre et pour quand.", pluriel(len(avec("evaluation.html")), "évaluation"))
    tuiles += "".join(tuile(r["slug"] + ".html", r["titre"], r["resume"], pluriel(len(sections(r["corps"])), "rubrique")) for r in rubriques)
    accueil = '<h1>BTS SIO cours</h1><p>Choisissez une case, ou tapez un mot dans la recherche.</p>' + f'<div class="tuiles">{tuiles}</div>'
    if cours:
        accueil += "<h2>Derniers cours</h2>" + "".join(carte(c) for c in cours[:4])
    ecrire("index.html", "BTS SIO cours", accueil, "index.html", arbre=False)

    liste = "<h1>Cours</h1>"
    for mat in sorted({c["matiere"] for c in cours}):
        liste += f"<h2>{e(mat)}</h2>" + "".join(carte(c) for c in cours if c["matiere"] == mat)
    ecrire("cours.html", "Cours · BTS SIO cours", liste, "cours.html")
    for url, titre, volet in (("exercices.html", "Exercices", "exercices.html"), ("evaluations.html", "Évaluations", "evaluation.html")):
        l = "".join(carte(c, [volet]) for c in avec(volet))
        ecrire(url, f"{titre} · BTS SIO cours", f"<h1>{titre}</h1>" + (l or '<div class="carte">Rien pour le moment.</div>'), url)

    for r in rubriques:
        somm = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t, _ in sections(r["corps"]))
        corps = f'<article><h1>{e(r["titre"])}</h1><p>{e(r["resume"])}</p><ul class="sommaire">{somm}</ul>{r["corps"]}</article>'
        ecrire(r["slug"] + ".html", f'{r["titre"]} · BTS SIO cours', corps, r["slug"] + ".html")

    for c in cours:
        dossier = f'cours/{c["dossier"].name}'
        (SITE / dossier).mkdir(parents=True)
        if (c["dossier"] / "img").exists():
            shutil.copytree(c["dossier"] / "img", SITE / dossier / "img")
        for f, nom, contenu in c["volets"]:
            barre = "".join(f'<a href="{g}"{" class=actif" if g == f else ""}>{n}</a>' for g, n, _ in c["volets"]) if len(c["volets"]) > 1 else ""
            somm = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t, _ in sections(contenu))
            resume = f'<p>{e(c.get("resume", ""))}</p>' if nom == "Cours" else ""
            fil = f'<p class="meta fil"><a href="../../index.html">Accueil</a> › <a href="../../cours.html">Cours</a> › {e(c["matiere"])} › {fr(c["date"])}</p>'
            corps = f'{fil}<div class="onglets">{barre}</div><article><div class="meta">{fr(c["date"])} · {e(c["matiere"])}</div><h1>{e(c["titre"])}</h1>{resume}<ul class="sommaire">{somm}</ul>{contenu}</article>'
            onglet = {"index.html": "cours.html", "exercices.html": "exercices.html", "evaluation.html": "evaluations.html"}[f]
            ecrire(f"{dossier}/{f}", f'{c["titre"]} · {nom}', corps, onglet)
    print(f"site : {len(cours)} cours, {len(rubriques)} rubriques -> {SITE / 'index.html'}")


if __name__ == "__main__":
    main()
