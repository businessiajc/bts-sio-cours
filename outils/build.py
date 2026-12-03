"""Construit le site « BTS SIO cours » (statique, ouvrable en double-clic).

  uv run python -I cours/outils/build.py
Entree : cours/contenu/<AAAA-MM-JJ>_<slug>/ avec meta.json {"date","matiere","titre","resume"},
         cours.html (fragments : un <section class="chapitre" id="ch1"><h2>..</h2>..</section> par chapitre),
         exercices.html et evaluation.html (facultatifs, meme format : onglets separes), img/.
         cours/contenu/_rubriques/<slug>.json {"ordre","onglet","titre","resume"} + <slug>.html :
         pages transversales (sujets abordes hors programme), completees a chaque cours.
Sortie : cours/site/
"""
import html, json, pathlib, re, shutil, unicodedata

RACINE = pathlib.Path(__file__).resolve().parents[1]
CONTENU, SITE = RACINE / "contenu", RACINE / "site"
e = html.escape
VOLETS = (("cours.html", "index.html", "Cours"), ("exercices.html", "exercices.html", "Exercices"), ("evaluation.html", "evaluation.html", "Évaluation"))
MENTION = "Fiches rédigées avec l'aide d'une IA à partir des cours et supports des enseignants, qui restent auteurs de leur enseignement. Aucun enregistrement n'est publié."

# charte « éditoriale sobre » (celle des autres sites) : titres a empattements, une couleur par matiere
CSS = """
:root{--bg:#f8f8f5;--surface:#fff;--surface-2:#f1f2ee;--ink:#14202b;--ink-2:#3b4852;--mut:#66727c;--line:#dde1e3;--line-2:#c9cfd3;
--ac:#0b5d56;--ac-soft:#e3f0ee;--c2:#2552c7;--c2-soft:#e6ecfb;--c3:#b4580b;--c3-soft:#fbeadb;--c4:#7a2f8f;--c4-soft:#f3e7f7;--hero:#dcefe9;--on:#fff;
--shadow:0 1px 2px rgba(20,32,43,.06),0 8px 24px -12px rgba(20,32,43,.14);--serif:"Iowan Old Style","Palatino Linotype",Charter,"Book Antiqua",Georgia,serif}
@media(prefers-color-scheme:dark){:root{--bg:#0e1418;--surface:#141c22;--surface-2:#1a242b;--ink:#e8edf0;--ink-2:#c3ccd2;--mut:#93a0a9;--line:#26333c;--line-2:#34444f;
--ac:#5cc1b4;--ac-soft:#16302d;--c2:#8aa8ff;--c2-soft:#1a2440;--c3:#f0a35c;--c3-soft:#33230f;--c4:#d39be6;--c4-soft:#2b1a33;--hero:#10302f;--on:#08201d;--shadow:none}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.7 Inter,"Segoe UI",system-ui,Arial,sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--ac);text-underline-offset:3px;overflow-wrap:anywhere}:focus-visible{outline:2px solid var(--ac);outline-offset:2px}
.wrap{max-width:1120px;margin:0 auto;padding:0 20px}
.teal{--k:var(--ac);--ks:var(--ac-soft)}.bleu{--k:var(--c2);--ks:var(--c2-soft)}.orange{--k:var(--c3);--ks:var(--c3-soft)}.violet{--k:var(--c4);--ks:var(--c4-soft)}
header.top{background:var(--surface);border-bottom:1px solid var(--line);border-top:4px solid var(--ac);position:sticky;top:0;z-index:9}
.top .wrap{display:flex;align-items:center;gap:18px;flex-wrap:wrap;padding-top:9px;padding-bottom:9px}
.marque{display:flex;align-items:center;gap:10px;font-weight:700;color:var(--ink);text-decoration:none;white-space:nowrap}
.marque svg{color:var(--ac)}
.nav{display:flex;gap:2px;flex-wrap:wrap}.nav a{color:var(--ink-2);text-decoration:none;padding:6px 12px;border-radius:8px;font-weight:500;font-size:.95rem}
.nav a:hover{background:var(--surface-2)}.nav a.actif{background:var(--ac-soft);color:var(--ac);font-weight:700}
.cherche{margin-left:auto;position:relative;flex:0 1 260px}.cherche input{width:100%;padding:9px 13px;border:1.5px solid var(--line-2);border-radius:10px;background:var(--bg);color:var(--ink);font:inherit;font-size:.92rem}
#res{position:absolute;right:0;top:46px;width:min(420px,92vw);max-height:60vh;overflow:auto;background:var(--surface);border:1px solid var(--line-2);border-radius:12px;box-shadow:0 18px 40px rgba(0,0,0,.2);padding:6px}
#res a{display:block;padding:9px 12px;border-radius:8px;text-decoration:none;color:var(--ink)}#res a:hover{background:var(--ac-soft)}#res small{display:block;color:var(--mut)}#res p{margin:8px 12px}
.hero{background:var(--hero);padding:58px 0 50px;position:relative}
.hero::after,.bandeau::after{content:"";position:absolute;left:0;right:0;bottom:0;height:4px;background:linear-gradient(90deg,var(--ac) 0 34%,var(--c2) 34% 67%,var(--c3) 67%)}
.sur{display:inline-flex;align-items:center;gap:9px;font-size:.76rem;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:var(--ac)}.sur::before{content:"";width:22px;height:2px;background:currentColor}
h1{font:700 clamp(1.9rem,4.4vw,2.9rem)/1.14 var(--serif);letter-spacing:-.02em;margin:12px 0;max-width:19em}
.chapo{font-size:1.12rem;color:var(--ink-2);max-width:40em;margin:0 0 24px}
.actions{display:flex;gap:10px;flex-wrap:wrap}
.btn{display:inline-block;padding:12px 22px;border-radius:9px;background:var(--ac);color:var(--on);text-decoration:none;font-weight:700;font-size:.95rem}
.btn.clair{background:var(--surface);color:var(--ac);border:1px solid var(--line-2)}
section.s{padding:44px 0 6px}
.s>.wrap>h2{font:700 1.65rem/1.2 var(--serif);margin:0 0 4px}.s>.wrap>h2::before{content:"";display:block;width:44px;height:4px;border-radius:2px;background:var(--ac);margin-bottom:12px}
.s .intro{color:var(--mut);margin:0 0 20px}
.grille{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:16px;margin:16px 0}
.grille.trois{grid-template-columns:repeat(3,1fr)}@media(max-width:760px){.grille.trois{grid-template-columns:1fr}}
.grille.cinq{grid-template-columns:repeat(auto-fill,minmax(196px,1fr))}
.tuile{display:flex;flex-direction:column;gap:6px;background:var(--surface);border:1px solid var(--line);border-top:4px solid var(--k,var(--ac));border-radius:12px;padding:20px;text-decoration:none;color:var(--ink);box-shadow:var(--shadow);transition:transform .15s}
a.tuile:hover{transform:translateY(-3px);border-color:var(--k,var(--ac))}
.tuile .ico{width:44px;height:44px;border-radius:11px;background:var(--ks,var(--ac-soft));color:var(--k,var(--ac));display:grid;place-items:center;margin-bottom:6px}
.tuile b{font:700 1.18rem/1.3 var(--serif)}.tuile span{color:var(--mut);font-size:.93rem;line-height:1.55}.tuile em{margin-top:auto;padding-top:8px;font-style:normal;font-weight:700;font-size:.84rem;color:var(--k,var(--ac))}
.tuile.vide{border-style:dashed;border-top-style:solid;box-shadow:none;opacity:.8}
.vedette{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:0;background:var(--surface);border:1px solid var(--line);border-radius:14px;overflow:hidden;box-shadow:var(--shadow);margin:16px 0}
.vedette>div{padding:26px 28px}.vedette h3{font:700 1.4rem/1.3 var(--serif);margin:6px 0 8px}.vedette img{width:100%;height:100%;object-fit:cover;object-position:left top;border:0;border-radius:0;min-height:200px;max-height:300px;background:#fff}
.vedette.simple{grid-template-columns:1fr}
@media(max-width:800px){.vedette{grid-template-columns:1fr}.vedette img{max-height:200px}}
.etapes{counter-reset:e}.etapes .tuile::before{counter-increment:e;content:counter(e);width:34px;height:34px;border-radius:50%;background:var(--ac);color:var(--on);display:grid;place-items:center;font-weight:700}
.bandeau{background:var(--ks,var(--ac-soft));padding:30px 0 28px;position:relative}.bandeau h1{font-size:clamp(1.6rem,3.4vw,2.3rem);margin:8px 0}.bandeau .chapo{margin-bottom:16px;font-size:1.02rem}
.fil{font-size:.86rem;color:var(--mut)}.fil a{color:var(--ink-2)}
.onglets{display:inline-flex;gap:4px;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:5px;flex-wrap:wrap}
.onglets a{padding:8px 18px;border-radius:8px;text-decoration:none;color:var(--ink-2);font-weight:600}.onglets a.actif{background:var(--ac);color:var(--on)}
.lecture{display:grid;grid-template-columns:270px minmax(0,1fr);gap:34px;padding-top:28px;padding-bottom:20px;align-items:start}.lecture>*{min-width:0}
.sommaire{position:sticky;top:84px;max-height:calc(100vh - 100px);overflow:auto;font-size:.91rem}
.sommaire summary{font-weight:700;cursor:pointer;margin-bottom:8px}.sommaire ol{list-style:none;margin:0;padding:0;border-left:2px solid var(--line)}
.sommaire a{display:block;padding:6px 12px;margin-left:-2px;border-left:2px solid transparent;color:var(--ink-2);text-decoration:none;line-height:1.4}
.sommaire a:hover,.sommaire a.vu{border-color:var(--ac);color:var(--ac);background:var(--ac-soft)}
@media(max-width:900px){.lecture{grid-template-columns:minmax(0,1fr);gap:14px}.sommaire{position:static;max-height:none;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:12px 14px}header.top{position:static}.cherche{flex:1 1 100%;margin:0}}
.chapitre{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:28px 32px;margin-bottom:22px;box-shadow:var(--shadow);scroll-margin-top:84px}
@media(max-width:600px){.chapitre{padding:20px 16px}}
.chapitre>h2{display:flex;gap:14px;align-items:center;font:700 1.45rem/1.3 var(--serif);margin:0 0 14px}
.num{flex:none;width:40px;height:40px;border-radius:11px;background:var(--ac);color:var(--on);display:grid;place-items:center;font:700 1.05rem Inter,"Segoe UI",sans-serif}
.essentiel{font:500 1.13rem/1.55 var(--serif);background:var(--ac-soft);border-radius:10px;padding:14px 18px;margin:0 0 20px}
.essentiel::before{content:"En une phrase";display:block;font:700 .72rem Inter,"Segoe UI",sans-serif;letter-spacing:.09em;text-transform:uppercase;color:var(--ac);margin-bottom:4px}
.chapitre h3{font-size:1.06rem;margin:28px 0 8px;padding-bottom:5px;border-bottom:1px solid var(--line)}
.meta{color:var(--mut);font-size:.88rem}h1,h2,h3,code{overflow-wrap:anywhere}
img{max-width:100%;border:1px solid var(--line);border-radius:10px}figure{margin:18px auto;max-width:620px;text-align:center}figcaption{color:var(--mut);font-size:.87rem;margin-top:6px}
pre{background:#10171d;color:#e8edf0;padding:14px 16px;border-radius:10px;overflow:auto;font-size:.9rem}code{font-family:Consolas,monospace;background:var(--surface-2);border-radius:5px;padding:1px 5px;font-size:.92em}pre code{background:none;padding:0}
table{border-collapse:separate;border-spacing:0;width:100%;display:block;overflow-x:auto;margin:14px 0}td,th{border-bottom:1px solid var(--line);padding:10px 14px;text-align:left;vertical-align:top}th{background:var(--surface-2);font-size:.86rem}
tbody{display:table;width:100%}tr td:first-child{font-weight:600}
table.cartes tbody{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}table.cartes tr{display:block;border:1px solid var(--line);border-radius:12px;padding:14px 16px;background:var(--bg)}
table.cartes tr:has(th){display:none}table.cartes td{display:block;border:0;padding:0}table.cartes td:first-child{font:700 1.05rem var(--serif);margin-bottom:4px}table.cartes td+td{font-size:.92rem;color:var(--ink-2);line-height:1.55}
.retenir,.resultat,.plustard,.exo{border-radius:10px;padding:14px 18px;margin:18px 0;background:var(--ks);border-left:5px solid var(--k)}
.retenir{--k:var(--c3);--ks:var(--c3-soft)}.resultat{--k:var(--ac);--ks:var(--ac-soft)}.plustard{--k:var(--c4);--ks:var(--c4-soft)}.exo{--k:var(--c2);--ks:var(--surface-2)}
.retenir::before,.resultat::before,.plustard::before,.exo::before{display:block;font-weight:700;font-size:.72rem;letter-spacing:.09em;color:var(--k);margin-bottom:2px}
.retenir::before{content:"À RETENIR"}.resultat::before{content:"RÉSULTAT"}.plustard::before{content:"À QUOI ÇA SERVIRA"}.exo::before{content:"EXERCICE"}
.flux{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:8px;margin:20px 0;padding:18px 12px;background:var(--bg);border:1px dashed var(--line-2);border-radius:12px}.flux.vertical{flex-direction:column}
.bloc{border:2px solid var(--ac);border-radius:10px;padding:10px 16px;text-align:center;background:var(--surface);font-weight:700;max-width:100%}.bloc small{display:block;font-weight:400;color:var(--mut)}
.fleche{color:var(--mut);font-size:.8rem;text-align:center;min-width:50px}.fleche::after{content:"→";display:block;font-size:26px;line-height:1;color:var(--ac)}.flux.vertical .fleche::after{content:"↓"}
details.corrige{margin-top:8px}details.corrige summary{cursor:pointer;color:var(--c2);font-weight:700}
footer{margin-top:48px;border-top:1px solid var(--line);background:var(--surface);padding:26px 0;color:var(--mut);font-size:.88rem}
.large{max-width:900px}
@media print{header,footer,.sommaire,.onglets,.bandeau .actions{display:none}.lecture{display:block}.chapitre{box-shadow:none;break-inside:auto}}
"""

JS = """
const q=document.getElementById('q'),r=document.getElementById('res');
const n=s=>s.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');
q.addEventListener('input',()=>{const v=n(q.value.trim());r.innerHTML='';if(v.length<2){r.hidden=true;return}
INDEX.filter(c=>n(c.t+' '+c.o+' '+c.x).includes(v)).sort((a,b)=>n(b.t).includes(v)-n(a.t).includes(v)).slice(0,12).forEach(c=>{const a=document.createElement('a');a.href=RACINE+c.u;a.textContent=c.t;const s=document.createElement('small');s.textContent=c.o;a.append(s);r.append(a)});r.hidden=false;if(!r.childElementCount){const p=document.createElement('p');p.textContent='Aucun résultat';r.append(p)}});
document.addEventListener('click',e=>{if(!e.target.closest('.cherche'))r.hidden=true});document.addEventListener('keydown',e=>{if(e.key==='Escape')r.hidden=true});
const som=document.querySelector('.sommaire');if(som){if(innerWidth<=900)som.querySelector('details').open=false;
const o=new IntersectionObserver(l=>l.forEach(x=>{if(x.isIntersecting){som.querySelectorAll('a').forEach(a=>a.classList.toggle('vu',a.hash==='#'+x.target.id))}}),{rootMargin:'-90px 0px -65% 0px'});
document.querySelectorAll('.chapitre').forEach(s=>o.observe(s))}
"""

fr = lambda d: "/".join(reversed(d.split("-")))
lire = lambda f: f.read_text(encoding="utf-8-sig")
texte = lambda h: html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))).strip()


def sections(corps):
    """[(ancre, titre, contenu)] des sections d'un fragment."""
    return re.findall(r'<section class="chapitre" id="([^"]+)">\s*<h2>(.*?)</h2>(.*?)</section>', corps, re.S)


def pluriel(n, mot):
    return f"{n} {mot}" if n < 2 or mot.endswith("s") else f"{n} {mot}s"


def slug(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]+", "-", "".join(x for x in s if not unicodedata.combining(x))).strip("-")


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


def ico(nom):
    p = {"reseau": '<rect x="9" y="3" width="6" height="5" rx="1"/><rect x="3" y="16" width="6" height="5" rx="1"/><rect x="15" y="16" width="6" height="5" rx="1"/><path d="M12 8v4M6 16v-4h12v4"/>',
         "maths": '<path d="M17 5H7l6 7-6 7h10"/>', "dev": '<path d="m8 7-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/>',
         "outils": '<path d="M14 6a4 4 0 0 0-5 5l-6 6 4 4 6-6a4 4 0 0 0 5-5l-3 3-4-4 3-3z"/>', "methodes": '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.8.8 1 1.5 1 2.5h6c0-1 .2-1.7 1-2.5A6 6 0 0 0 12 3z"/>',
         "formations": '<path d="m2 9 10-5 10 5-10 5-10-5zM6 11v5c3 3 9 3 12 0v-5M22 9v6"/>', "culture": '<path d="M12 6c-2-2-5-2-9-1v14c4-1 7-1 9 1 2-2 5-2 9-1V5c-4-1-7-1-9 1zM12 6v14"/>',
         "classe": '<circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M3 20c0-4 3-6 6-6s6 2 6 6M15 15c3-.5 6 1 6 4"/>', "logo": '<path d="M4 5h16v11H4zM2 20h20M9 9h6M9 12h4"/>'}
    return f'<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{p.get(nom, p["logo"])}</svg>'


MATIERES = [("Système et réseaux", "reseau", "teal", "Virtualisation, systèmes, réseaux, sécurité."), ("Mathématiques", "maths", "bleu", "Les notions de maths du BTS."), ("Développement", "dev", "orange", "Programmation et bases de données.")]


def style_matiere(m):
    return next(((i, k) for n, i, k, _ in MATIERES if n == m), ("logo", "violet"))


def main():
    cours, rubriques = charger()
    onglets = [("index.html", "Accueil"), ("cours.html", "Cours"), ("exercices.html", "Exercices"), ("evaluations.html", "À rendre"), ("bonus.html", "Bons plans")]
    index = []
    for c in cours:
        for f, nom, corps in c["volets"]:
            for i, t, x in sections(corps):
                index.append({"t": texte(t), "o": f'{c["matiere"]} · {nom}', "u": f'cours/{c["dossier"].name}/{f}#{i}', "x": texte(x)[:6000]})
    for r in rubriques:
        for i, t, x in sections(r["corps"]):
            index.append({"t": texte(t), "o": "Bons plans · " + r["titre"], "u": f'{r["slug"]}.html#{i}', "x": texte(x)[:6000]})
    donnees = json.dumps(index, ensure_ascii=False).replace("</", "<\\/")

    shutil.rmtree(SITE, ignore_errors=True)
    SITE.mkdir(parents=True)
    (SITE / "style.css").write_text(CSS, encoding="utf-8")

    def ecrire(url, titre, corps, onglet):
        racine = "../" * url.count("/")
        nav = "".join(f'<a href="{racine}{u}"{" class=actif" if u == onglet else ""}>{e(n)}</a>' for u, n in onglets)
        (SITE / url).write_text(f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{e(titre)}</title><link rel="stylesheet" href="{racine}style.css"></head><body>
<header class="top"><div class="wrap"><a class="marque" href="{racine}index.html">{ico("logo")}<span>BTS SIO cours</span></a><nav class="nav">{nav}</nav><div class="cherche"><input id="q" type="search" placeholder="Rechercher : snapshot, TPM…" aria-label="Rechercher"><div id="res" hidden></div></div></div></header>
<main>{corps}</main>
<footer><div class="wrap">{MENTION}</div></footer>
<script>const RACINE="{racine}";const INDEX={donnees};{JS}</script></body></html>""", encoding="utf-8")

    def avec(volet):
        return [c for c in cours if any(v[0] == volet for v in c["volets"])]

    def bandeau(titre, chapo, sur, couleur="teal", extra="", fil=""):
        return f'<div class="bandeau {couleur}"><div class="wrap">{fil}<span class="sur">{e(sur)}</span><h1>{e(titre)}</h1><p class="chapo">{e(chapo)}</p>{extra}</div></div>'

    def section(titre, intro, corps):
        return f'<section class="s"><div class="wrap"><h2>{e(titre)}</h2><p class="intro">{e(intro)}</p>{corps}</div></section>'

    def vedette(c, volets=None, image=True):
        base = f'cours/{c["dossier"].name}/'
        choisis = [(f, n) for f, n, _ in c["volets"] if volets is None or f in volets]
        libelle = {"Cours": "Lire le cours", "Exercices": "Faire les exercices", "Évaluation": "Voir la consigne"}
        boutons = "".join(f'<a class="btn{"" if k == 0 else " clair"}" href="{base}{f}">{libelle[n]}</a>' for k, (f, n) in enumerate(choisis))
        photo = c["dossier"] / "img" / c.get("image", "snapshots.jpg")
        img = f'<img src="{base}img/{photo.name}" alt="">' if image and photo.exists() else ""
        return f'<div class="vedette{"" if img else " simple"}"><div><span class="sur">{e(c["matiere"])} · {fr(c["date"])}</span><h3>{e(c["titre"])}</h3><p class="meta">{e(c.get("resume", ""))}</p><div class="actions">{boutons}</div></div>{img}</div>'

    def matieres():
        s = ""
        noms = [m[0] for m in MATIERES] + sorted({c["matiere"] for c in cours} - {m[0] for m in MATIERES})
        for nom in noms:
            i, k = style_matiere(nom)
            desc = next((d for n, _, _, d in MATIERES if n == nom), "")
            n = sum(1 for c in cours if c["matiere"] == nom)
            corps = f'<div class="ico">{ico(i)}</div><b>{e(nom)}</b><span>{e(desc)}</span><em>{pluriel(n, "cours") + " →" if n else "Bientôt"}</em>'
            s += f'<a class="tuile {k}" href="cours.html#{slug(nom)}">{corps}</a>' if n else f'<div class="tuile vide {k}">{corps}</div>'
        return f'<div class="grille trois">{s}</div>'

    couleurs = {"outils": "teal", "methodes": "orange", "formations": "bleu", "culture": "violet", "classe": "teal"}
    bons = "".join(f'<a class="tuile {couleurs.get(r["slug"], "violet")}" href="{r["slug"]}.html"><div class="ico">{ico(r["slug"])}</div><b>{e(r["titre"])}</b><span>{e(r["resume"])}</span><em>Ouvrir →</em></a>' for r in rubriques)
    bons = f'<div class="grille cinq">{bons}</div>'

    dernier = f'cours/{cours[0]["dossier"].name}/index.html' if cours else "cours.html"
    accueil = f'<div class="hero"><div class="wrap"><span class="sur">BTS Services informatiques aux organisations</span><h1>Nos cours, mis au propre pour réviser.</h1><p class="chapo">Chaque cours devient une fiche claire : l\'essentiel en une phrase, des schémas, les points à retenir, des exercices corrigés à part.</p><div class="actions"><a class="btn" href="{dernier}">Lire le dernier cours</a><a class="btn clair" href="cours.html">Tous les cours</a></div></div></div>'
    if cours:
        accueil += section("Dernier cours", "Le plus récent, prêt à réviser.", vedette(cours[0]))
    accueil += section("Les matières", "Les cours sont rangés par matière, puis par date.", matieres())
    etapes = [("Lire le cours", "Chapitre par chapitre, avec le sommaire à gauche."), ("S'entraîner", "Onglet Exercices : répondre, puis ouvrir le corrigé."), ("Réviser", "La fiche de révision, à la fin du cours, résume tout en un tableau.")]
    accueil += section("Comment s'en servir", "Trois étapes.", '<div class="grille trois etapes">' + "".join(f'<div class="tuile"><b>{a}</b><span>{b}</span></div>' for a, b in etapes) + "</div>")
    accueil += section("Les bons plans", "Tout ce qui se dit en cours en dehors du programme.", bons)
    ecrire("index.html", "BTS SIO cours", accueil, "index.html")

    liste = bandeau("Tous les cours", "Rangés par matière, du plus récent au plus ancien.", "Cours")
    for nom in sorted({c["matiere"] for c in cours}):
        liste += f'<div id="{slug(nom)}">' + section(nom, pluriel(sum(1 for c in cours if c["matiere"] == nom), "cours"), "".join(vedette(c) for c in cours if c["matiere"] == nom)) + "</div>"
    ecrire("cours.html", "Cours · BTS SIO cours", liste, "cours.html")
    for url, titre, volet, chapo in (("exercices.html", "Exercices", "exercices.html", "Répondez avant d'ouvrir le corrigé."), ("evaluations.html", "À rendre", "evaluation.html", "Les évaluations et devoirs en cours.")):
        l = "".join(vedette(c, [volet], image=False) for c in avec(volet)) or "<p>Rien pour le moment.</p>"
        ecrire(url, f"{titre} · BTS SIO cours", bandeau(titre, chapo, "BTS SIO", "bleu") + f'<section class="s"><div class="wrap">{l}</div></section>', url)

    ecrire("bonus.html", "Bons plans · BTS SIO cours", bandeau("Les bons plans", "Outils, conseils, formations et anecdotes entendus en cours.", "Au-delà du programme", "violet") + f'<section class="s"><div class="wrap">{bons}</div></section>', "bonus.html")

    def lecture(contenu):
        somm, corps = "", contenu
        for i, t, _ in sections(contenu):
            somm += f'<li><a href="#{i}">{t}</a></li>'
        corps = re.sub(r"<h2>(\d+)\.\s*(.*?)</h2>", r'<h2><span class="num">\1</span><span>\2</span></h2>', corps)
        return f'<div class="wrap lecture"><aside class="sommaire"><details open><summary>Sommaire</summary><ol>{somm}</ol></details></aside><div>{corps}</div></div>'

    for r in rubriques:
        contenu = r["corps"].replace("<table>", '<table class="cartes">') if r["slug"] in ("outils", "formations") else r["corps"]
        fil = '<p class="fil"><a href="index.html">Accueil</a> › <a href="bonus.html">Bons plans</a></p>'
        ecrire(r["slug"] + ".html", f'{r["titre"]} · BTS SIO cours', bandeau(r["titre"], r["resume"], "Bons plans", couleurs.get(r["slug"], "violet"), fil=fil) + lecture(contenu), "bonus.html")

    for c in cours:
        dossier = f'cours/{c["dossier"].name}'
        (SITE / dossier).mkdir(parents=True)
        if (c["dossier"] / "img").exists():
            shutil.copytree(c["dossier"] / "img", SITE / dossier / "img")
        for f, nom, contenu in c["volets"]:
            barre = "".join(f'<a href="{g}"{" class=actif" if g == f else ""}>{n}</a>' for g, n, _ in c["volets"])
            ancre = next((i for i, t, _ in sections(contenu) if "révision" in t.lower()), None)
            raccourci = f'<a class="btn clair" href="#{ancre}">Aller à la fiche de révision</a>' if ancre and nom == "Cours" else ""
            fil = f'<p class="fil"><a href="../../index.html">Accueil</a> › <a href="../../cours.html">Cours</a> › <a href="../../cours.html#{slug(c["matiere"])}">{e(c["matiere"])}</a></p>'
            tete = bandeau(c["titre"], c.get("resume", ""), f'{c["matiere"]} · {fr(c["date"])}', style_matiere(c["matiere"])[1], f'<div class="actions"><div class="onglets">{barre}</div>{raccourci}</div>', fil)
            onglet = {"index.html": "cours.html", "exercices.html": "exercices.html", "evaluation.html": "evaluations.html"}[f]
            ecrire(f"{dossier}/{f}", f'{c["titre"]} · {nom}', tete + lecture(contenu), onglet)
    print(f"site : {len(cours)} cours, {len(rubriques)} rubriques -> {SITE / 'index.html'}")


if __name__ == "__main__":
    main()
