"""Construit le site « BTS SIO cours » (statique, ouvrable en double-clic).

  uv run python -I cours/outils/build.py
Entree : cours/contenu/<AAAA-MM-JJ>_<slug>/ avec meta.json {"date","matiere","sujet","titre","resume"},
         cours.html (fragments : un <section class="chapitre" id="ch1"><h2>..</h2>..</section> par chapitre),
         evaluation.html (facultatif, onglet separe ; <section ... data-echeance="AAAA-MM-JJ"> : le devoir
         disparait du site une fois la date passee), img/. Pas d'exercices (retires sur ordre).
         cours/contenu/_rubriques/<slug>.json {"ordre","onglet","titre","resume"} + <slug>.html :
         pages transversales (sujets abordes hors programme), completees a chaque cours.
Sortie : cours/site/
"""
import datetime, html, json, pathlib, re, shutil, unicodedata

RACINE = pathlib.Path(__file__).resolve().parents[1]
CONTENU, SITE = RACINE / "contenu", RACINE / "site"
e = html.escape
VOLETS = (("cours.html", "index.html", "Cours"), ("evaluation.html", "evaluation.html", "Évaluation"))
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
/* accueil */
body.home{--sans:"Segoe UI Variable Display","SF Pro Display",-apple-system,Inter,"Segoe UI",system-ui,sans-serif}
.home header.top{background:#06121c;border:0;border-bottom:1px solid rgba(255,255,255,.08);position:relative}
.home .top .marque,.home .top .marque svg{color:#fff}.home .nav a{color:#b7c7d3}.home .nav a:hover{background:rgba(255,255,255,.08);color:#fff}
.home .nav a.actif{background:rgba(94,234,212,.14);color:#5eead4}
.home .cherche input{background:rgba(255,255,255,.07);border-color:rgba(255,255,255,.14);color:#fff}.home .cherche input::placeholder{color:#8ea3b3}
.h-hero{position:relative;overflow:hidden;color:#fff;padding:72px 0 150px;background:
radial-gradient(620px 420px at 12% 8%,rgba(20,184,166,.34),transparent 70%),
radial-gradient(640px 460px at 88% 22%,rgba(59,100,246,.36),transparent 70%),
radial-gradient(520px 300px at 55% 108%,rgba(249,115,22,.22),transparent 70%),#06121c}
.h-hero::before{content:"";position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.055) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.055) 1px,transparent 1px);background-size:44px 44px;-webkit-mask-image:radial-gradient(ellipse at 50% 30%,#000 20%,transparent 75%);mask-image:radial-gradient(ellipse at 50% 30%,#000 20%,transparent 75%)}
.h-hero .wrap{position:relative;display:grid;grid-template-columns:minmax(0,1.08fr) minmax(0,1fr);gap:56px;align-items:center}
.h-hero .wrap>*{min-width:0}
.pastille{display:inline-flex;align-items:center;gap:9px;border:1px solid rgba(255,255,255,.16);background:rgba(255,255,255,.06);border-radius:99px;padding:6px 15px;font-size:.84rem;color:#cfe3ec}
.pastille i{width:8px;height:8px;border-radius:50%;background:#5eead4;box-shadow:0 0 0 4px rgba(94,234,212,.2)}
.h-hero h1{font:800 clamp(2.4rem,5.6vw,4.1rem)/1.04 var(--sans);letter-spacing:-.035em;margin:22px 0 18px}
.h-hero h1 span{display:block;background:linear-gradient(92deg,#5eead4,#7da2ff 55%,#fdba74);-webkit-background-clip:text;background-clip:text;color:transparent;padding-bottom:6px}
.h-hero p.chapo{color:#b9cbd7;font-size:1.15rem;max-width:31em;margin-bottom:30px}
.h-btn{display:inline-flex;align-items:center;gap:8px;padding:14px 26px;border-radius:12px;font-weight:700;text-decoration:none;font-size:.97rem;transition:transform .15s,box-shadow .15s}
.h-btn:hover{transform:translateY(-2px)}.h-btn.plein{background:linear-gradient(120deg,#2dd4bf,#60a5fa);color:#04121c;box-shadow:0 14px 34px -12px rgba(45,212,191,.7)}
.h-btn.creux{border:1px solid rgba(255,255,255,.22);color:#fff;background:rgba(255,255,255,.05)}
.chiffres{display:flex;gap:34px;margin-top:38px;flex-wrap:wrap}.chiffres b{display:block;font:800 1.75rem/1.1 var(--sans);color:#fff}.chiffres span{font-size:.84rem;color:#8ea3b3}
.carte{background:linear-gradient(160deg,rgba(255,255,255,.12),rgba(255,255,255,.045));border:1px solid rgba(255,255,255,.16);border-radius:22px;padding:24px;box-shadow:0 40px 80px -30px rgba(0,0,0,.75);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px)}
.carte .haut{display:flex;justify-content:space-between;gap:10px;font-size:.74rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#5eead4;flex-wrap:wrap}
.carte .haut time{color:#8ea3b3}.carte h2{font:700 1.34rem/1.3 var(--sans);margin:10px 0 14px}
.carte ol{list-style:none;margin:0 0 18px;padding:0}.carte li a{display:flex;gap:12px;align-items:center;padding:7px 8px;border-radius:10px;color:#dbe7ee;text-decoration:none;font-size:.93rem;line-height:1.35}
.carte li a:hover{background:rgba(255,255,255,.09);color:#fff}.carte li i{flex:none;width:25px;height:25px;border-radius:8px;display:grid;place-items:center;font:700 .76rem var(--sans);background:rgba(94,234,212,.15);color:#5eead4}
.carte .bas{display:flex;gap:10px;flex-wrap:wrap}.carte .h-btn{padding:11px 18px;font-size:.9rem}
.h-matieres{position:relative;margin-top:-92px}
.h-matieres .wrap{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px}
.mat{display:flex;flex-direction:column;background:var(--surface);border-radius:20px;overflow:hidden;text-decoration:none;color:var(--ink);box-shadow:0 24px 50px -24px rgba(6,18,28,.38),0 0 0 1px var(--line);transition:transform .18s}
a.mat:hover{transform:translateY(-6px)}
.mat .art{height:132px;display:block;width:100%}
.mat .txt{padding:18px 22px 20px;display:flex;flex-direction:column;gap:4px;flex:1}.mat b{font:700 1.28rem var(--sans)}.mat span{color:var(--mut);font-size:.93rem;line-height:1.5}
.mat em{margin-top:14px;align-self:flex-start;font-style:normal;font-weight:700;font-size:.8rem;border-radius:99px;padding:5px 13px;background:var(--ks);color:var(--k)}
.h-bloc{padding:70px 0 0}.h-titre{font:800 clamp(1.6rem,3vw,2.1rem)/1.15 var(--sans);letter-spacing:-.025em;margin:0 0 4px}.h-sous{color:var(--mut);margin:0 0 24px}
.rendre{display:flex;align-items:center;gap:22px;flex-wrap:wrap;border-radius:20px;padding:26px 30px;color:#fff;text-decoration:none;background:linear-gradient(115deg,#9a3412,#ea580c 55%,#f59e0b);box-shadow:0 24px 50px -26px rgba(234,88,12,.8);transition:transform .18s}
.rendre:hover{transform:translateY(-3px)}.rendre .rond{width:56px;height:56px;border-radius:16px;background:rgba(255,255,255,.18);display:grid;place-items:center;flex:none}
.rendre div{flex:1 1 260px}.rendre b{display:block;font:800 1.3rem/1.3 var(--sans)}.rendre small{font-size:.95rem;opacity:.92}.rendre .go{background:#fff;color:#9a3412;border-radius:11px;padding:11px 20px;font-weight:700}
.bento{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:18px}
.plan{grid-column:span 2;position:relative;overflow:hidden;display:flex;flex-direction:column;gap:6px;padding:24px;border-radius:20px;text-decoration:none;color:var(--ink);background:linear-gradient(150deg,var(--ks),var(--surface) 62%);border:1px solid var(--line);transition:transform .18s,border-color .18s}
.plan:nth-child(-n+2){grid-column:span 3}.plan:hover{transform:translateY(-4px);border-color:var(--k)}
.plan .ico{width:48px;height:48px;border-radius:14px;display:grid;place-items:center;background:var(--k);color:var(--on);margin-bottom:10px}
.plan>svg{position:absolute;right:-22px;top:-18px;width:130px;height:130px;color:var(--k);opacity:.09}
.plan b{font:700 1.2rem/1.3 var(--sans)}.plan span{color:var(--mut);font-size:.93rem;line-height:1.55}.plan em{margin-top:auto;padding-top:12px;font-style:normal;font-weight:700;font-size:.85rem;color:var(--k)}
.home footer{margin-top:72px}
@media(max-width:900px){.h-hero{padding:44px 0 120px}.h-hero .wrap{grid-template-columns:minmax(0,1fr);gap:36px}.h-matieres .wrap{grid-template-columns:minmax(0,1fr)}.mat .art{height:110px}.bento{grid-template-columns:minmax(0,1fr)}.plan,.plan:nth-child(-n+2){grid-column:auto}.h-bloc{padding-top:48px}}
/* page Cours */
.c-hero.h-hero{padding:46px 0 52px}.c-hero.h-hero .wrap{display:block}.c-hero.h-hero h1{font-size:clamp(2rem,4.4vw,3rem);margin:0 0 6px}.c-hero.h-hero p.chapo{margin-bottom:22px}
.vues{display:inline-flex;gap:5px;flex-wrap:wrap;padding:6px;border-radius:15px;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.14)}
.vues button{border:0;border-radius:10px;padding:10px 20px;font:700 .95rem var(--sans);background:none;color:#cfe0ea;cursor:pointer}
.vues button[aria-pressed=true]{background:linear-gradient(120deg,#2dd4bf,#60a5fa);color:#04121c}
.catalogue{display:grid;grid-template-columns:290px minmax(0,1fr);gap:34px;align-items:start;padding-top:34px}.catalogue>*{min-width:0}
.arbre{position:sticky;top:20px;max-height:calc(100vh - 40px);overflow:auto;background:var(--surface);border:1px solid var(--line);border-radius:18px;padding:18px}
.arbre>strong{display:block;font:800 .74rem var(--sans);letter-spacing:.12em;text-transform:uppercase;color:var(--mut);margin-bottom:10px}
.arbre details{border-top:1px solid var(--line);padding:9px 0}.arbre summary{cursor:pointer;font:700 .98rem var(--sans);display:flex;align-items:center;gap:10px;list-style:none}
.arbre summary::-webkit-details-marker{display:none}.arbre summary i{width:10px;height:10px;border-radius:4px;background:var(--k);flex:none}.arbre summary small{margin-left:auto;color:var(--mut);font-weight:600}
.arbre ul{list-style:none;margin:8px 0 0 4px;padding:0 0 0 14px;border-left:2px solid var(--ks)}.arbre li a{display:block;text-decoration:none;color:var(--ink-2);padding:7px 9px;border-radius:9px;font-size:.9rem;line-height:1.4}
.arbre li a:hover{background:var(--ks);color:var(--k)}.arbre li small{display:block;font-weight:700;color:var(--k);font-size:.76rem}.arbre li.rien{color:var(--mut);font-size:.88rem;padding:4px 9px}
.groupe{margin-bottom:38px;scroll-margin-top:20px}.groupe>h2{display:flex;align-items:center;gap:12px;font:800 1.55rem/1.25 var(--sans);letter-spacing:-.02em;margin:0 0 14px}
.groupe>h2 i{width:12px;height:32px;border-radius:6px;background:var(--k);flex:none}
.fiche{background:var(--surface);border:1px solid var(--line);border-radius:18px;padding:24px 26px;margin-bottom:16px;box-shadow:0 18px 40px -28px rgba(6,18,28,.4);scroll-margin-top:20px}
.etiquettes{display:flex;gap:8px;flex-wrap:wrap}.etiquettes span{font:700 .76rem var(--sans);border-radius:99px;padding:4px 12px;background:var(--ks);color:var(--k)}
.fiche h3{font:700 1.32rem/1.3 var(--sans);margin:12px 0 4px}.fiche>p{color:var(--mut);font-size:.93rem;margin:0 0 14px}
.chaps{list-style:none;margin:0 0 18px;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:4px 14px}
.chaps a{display:flex;gap:10px;align-items:center;text-decoration:none;color:var(--ink-2);padding:7px 8px;border-radius:10px;font-size:.91rem;line-height:1.35}.chaps a:hover{background:var(--ks);color:var(--k)}
.chaps i{flex:none;width:24px;height:24px;border-radius:7px;display:grid;place-items:center;font:700 .74rem var(--sans);background:var(--ks);color:var(--k)}
.fiche .h-btn{padding:10px 18px;font-size:.89rem}.fiche .h-btn.creux{border-color:var(--line-2);color:var(--ink);background:none}
[hidden]{display:none!important}
@media(max-width:900px){.catalogue{grid-template-columns:minmax(0,1fr);gap:20px}.arbre{position:static;max-height:none}.fiche{padding:18px 16px}.chaps{grid-template-columns:minmax(0,1fr)}}
/* page Index */
.lettres{display:flex;gap:6px;flex-wrap:wrap;margin-top:22px}.lettres a{width:38px;height:38px;border-radius:11px;display:grid;place-items:center;text-decoration:none;font:800 .95rem var(--sans);color:#fff;background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.15)}
.lettres a:hover{background:linear-gradient(120deg,#2dd4bf,#60a5fa);color:#04121c}
.az{padding-top:30px}.az>input{width:100%;padding:14px 18px;border-radius:14px;border:1.5px solid var(--line-2);background:var(--surface);color:var(--ink);font:inherit;margin-bottom:26px}
.lettre{display:grid;grid-template-columns:64px minmax(0,1fr);gap:18px;margin-bottom:26px;scroll-margin-top:20px}.lettre>h2{margin:0;width:56px;height:56px;border-radius:16px;display:grid;place-items:center;font:800 1.5rem var(--sans);background:var(--ac-soft);color:var(--ac)}
.lettre ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px}.lettre li a{display:block;height:100%;text-decoration:none;color:var(--ink);background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--k);border-radius:12px;padding:12px 16px}
.lettre li a:hover{border-color:var(--k)}.lettre li b{display:block;font:700 1rem/1.35 var(--sans)}.lettre li span{display:block;color:var(--ink-2);font-size:.88rem;line-height:1.5;margin-top:3px}.lettre li small{display:block;color:var(--k);font-weight:700;font-size:.74rem;margin-top:6px}
@media(max-width:700px){.lettre{grid-template-columns:minmax(0,1fr);gap:10px}.lettre ul{grid-template-columns:minmax(0,1fr)}}
/* pages interieures, au style de l'accueil */
.home.lire header.top{position:sticky}
.home h1,.home h2,.home h3{font-family:var(--sans)}
.c-hero .pastille{margin-bottom:2px}.c-hero .fil{margin:0 0 16px;color:#8ea3b3}.c-hero .fil a{color:#cfe0ea}.c-hero.h-hero .pastille+h1{margin-top:14px}.c-hero.h-hero p.chapo:last-child{margin-bottom:0}
.c-hero .actions{align-items:center;gap:14px}
.c-hero .onglets{background:rgba(255,255,255,.07);border-color:rgba(255,255,255,.14);border-radius:15px;padding:6px;gap:5px}.c-hero .onglets a{color:#cfe0ea;border-radius:10px;font-weight:700;font-size:.95rem}
.c-hero .onglets a.actif{background:linear-gradient(120deg,#2dd4bf,#60a5fa);color:#04121c}
.home .lecture{padding-top:34px;gap:34px;grid-template-columns:290px minmax(0,1fr)}
.home .sommaire{background:var(--surface);border:1px solid var(--line);border-radius:18px;padding:18px}
.home .sommaire summary{font:800 .74rem var(--sans);letter-spacing:.12em;text-transform:uppercase;color:var(--mut)}.home .sommaire ol{border:0}
.home .sommaire a{border:0;margin:2px 0;border-radius:10px;padding:8px 11px}.home .sommaire a:hover{background:var(--ac-soft)}.home .sommaire a.vu{background:linear-gradient(120deg,#2dd4bf,#60a5fa);color:#04121c;font-weight:700}
.home .chapitre{border-radius:20px;box-shadow:0 18px 40px -28px rgba(6,18,28,.4)}
.home .chapitre>h2{font-weight:800;font-size:1.5rem;letter-spacing:-.02em}
.home .num{width:44px;height:44px;border-radius:14px;background:linear-gradient(135deg,#0f766e,#2563eb);color:#fff;font-family:var(--sans)}
.home .essentiel{font:600 1.08rem/1.55 var(--sans);background:linear-gradient(120deg,var(--ac-soft),var(--c2-soft));border-radius:14px;padding:16px 20px}
.home .retenir,.home .resultat,.home .plustard,.home .exo{border-radius:14px;border-left:0;background:linear-gradient(135deg,var(--ks),var(--surface) 130%);box-shadow:inset 4px 0 0 var(--k)}
.home .flux{border-radius:16px}.home .bloc{border-radius:14px}.home th{background:var(--ac-soft)}
.home table.cartes tr{border-radius:14px;border-top:4px solid var(--ac);background:var(--surface);box-shadow:0 14px 30px -24px rgba(6,18,28,.45)}
.home table.cartes td:first-child{font-family:var(--sans)}
.liste{padding-top:34px;max-width:960px}
.home.lire .c-hero.h-hero{padding:26px 0 30px}.home.lire .c-hero.h-hero h1{font-size:clamp(1.6rem,3.2vw,2.35rem);max-width:26em}.home.lire .c-hero.h-hero p.chapo{font-size:1rem;max-width:52em;margin-bottom:18px}.home.lire .c-hero .h-btn{padding:11px 18px;font-size:.9rem}.home.lire .c-hero .fil{margin-bottom:12px}
body.home{min-height:100vh;display:flex;flex-direction:column}.home main{flex:1}
@media(max-width:900px){.home.lire header.top{position:static}.home .lecture{grid-template-columns:minmax(0,1fr);gap:18px}}
/* questions des eleves */
.question{border-radius:14px;padding:14px 18px;margin:12px 0;border:1px solid var(--line);background:var(--surface)}.question p{margin:0}
.question .q{font-weight:700;display:flex;gap:12px;margin-bottom:8px}.question .q::before{content:"?";flex:none;width:28px;height:28px;border-radius:9px;display:grid;place-items:center;background:linear-gradient(135deg,#7c3aed,#2563eb);color:#fff;font-weight:800}
.question .q+p{padding-left:40px;color:var(--ink-2)}@media(max-width:600px){.question .q+p{padding-left:0}}
.marque img{border:0;border-radius:9px;display:block}
@media print{header,footer,.sommaire,.onglets,.bandeau .actions{display:none}.lecture{display:block}.chapitre{box-shadow:none;break-inside:auto}}
"""

JS = """
if(location.protocol.startsWith('http')&&location.pathname.endsWith('/index.html'))history.replaceState(null,'',location.pathname.slice(0,-10)+location.search+location.hash);
const J=new Date(),AUJ=J.getFullYear()+'-'+String(J.getMonth()+1).padStart(2,'0')+'-'+String(J.getDate()).padStart(2,'0');
document.querySelectorAll('[data-echeance]').forEach(x=>{if(x.dataset.echeance<AUJ){const p=x.parentElement;x.remove();if(p.matches('.liste,.lecture>div')&&!p.children.length)p.textContent='Rien à rendre pour le moment.'}});
const q=document.getElementById('q'),r=document.getElementById('res');
const n=s=>s.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');
q.addEventListener('input',()=>{const v=n(q.value.trim());r.innerHTML='';if(v.length<2){r.hidden=true;return}
INDEX.filter(c=>!(c.f&&c.f<AUJ)&&n(c.t+' '+c.o+' '+c.x).includes(v)).sort((a,b)=>n(b.t).includes(v)-n(a.t).includes(v)).slice(0,12).forEach(c=>{const a=document.createElement('a');a.href=RACINE+c.u;a.textContent=c.t;const s=document.createElement('small');s.textContent=c.o;a.append(s);r.append(a)});r.hidden=false;if(!r.childElementCount){const p=document.createElement('p');p.textContent='Aucun résultat';r.append(p)}});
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
    return re.findall(r'<section class="chapitre" id="([^"]+)"[^>]*>\s*<h2>(.*?)</h2>(.*?)</section>', corps, re.S)


def pluriel(n, mot):
    return f"{n} {mot}" if n < 2 or mot.endswith("s") else f"{n} {mot}s"


def slug(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9]+", "-", "".join(x for x in s if not unicodedata.combining(x))).strip("-")


ECHEANCE = r'data-echeance="([0-9-]{10})"'


def sans_perimes(corps):
    """Retire les devoirs dont la date limite est passee."""
    auj = datetime.date.today().isoformat()
    return re.sub(r'<section class="chapitre"[^>]*' + ECHEANCE + r'[^>]*>.*?</section>', lambda m: "" if m[1] < auj else m[0], corps, flags=re.S)


def echeance(c):
    """Derniere date limite des devoirs d'un cours, ou "" si l'un d'eux n'en a pas."""
    corps = next((x for f, _, x in c["volets"] if f == "evaluation.html"), "")
    d = re.findall(ECHEANCE, corps)
    return max(d) if d and len(d) == len(sections(corps)) else ""


def attr(d):
    return f' data-echeance="{d}"' if d else ""


def charger():
    cours, rubriques = [], []
    for d in sorted(CONTENU.glob("*")):
        if (d / "meta.json").exists() and (d / "cours.html").exists():
            m = json.loads(lire(d / "meta.json"))
            m["dossier"] = d
            m["volets"] = [(sortie, nom, lire(d / src)) for src, sortie, nom in VOLETS if (d / src).exists()]
            m["volets"] = [(s, n, x) for s, n, x in ((s, n, sans_perimes(x) if s == "evaluation.html" else x) for s, n, x in m["volets"]) if sections(x)]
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


def art(nom):
    """Bandeau illustre d'une matiere."""
    couleurs = {"reseau": ("#0f766e", "#2dd4bf"), "maths": ("#1e40af", "#6d8dfb"), "dev": ("#9a3412", "#fb923c")}
    a, b = couleurs.get(nom, ("#6b21a8", "#c084fc"))
    dessins = {
        "reseau": '<path d="M70 92 150 44 232 82 305 34M150 44V104M232 82 150 104 70 92M232 82l78 24" opacity=".55"/>' + "".join(f'<circle cx="{x}" cy="{y}" r="{t}" fill="#fff" stroke="none"/>' for x, y, t in ((70, 92, 7), (150, 44, 12), (232, 82, 9), (305, 34, 7), (150, 104, 6), (310, 106, 5))),
        "maths": '<path d="M30 104H330M60 122V18" opacity=".4"/><path d="M60 90C90 20 120 20 150 70S210 120 240 70 295 20 325 48" stroke-width="3.5"/><text x="262" y="112" font-size="54" fill="#fff" stroke="none" opacity=".85" font-family="Georgia,serif">Σ</text><text x="104" y="94" font-size="34" fill="#fff" stroke="none" opacity=".7" font-family="Georgia,serif">π</text>',
        "dev": '<rect x="82" y="22" width="196" height="132" rx="12" fill="rgba(255,255,255,.14)" opacity=".9"/><g fill="#fff" stroke="none"><circle cx="100" cy="39" r="4"/><circle cx="114" cy="39" r="4" opacity=".7"/><circle cx="128" cy="39" r="4" opacity=".4"/></g><path d="M102 64h46M162 64h70M118 82h92M118 100h38M168 100h62M102 118h58" stroke-width="6" opacity=".75"/>',
    }
    return f'<svg class="art" viewBox="0 0 360 132" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><linearGradient id="g-{nom}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient></defs><rect width="360" height="132" fill="url(#g-{nom})"/><g fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{dessins.get(nom, "")}</g></svg>'


def accueil_html(cours, rubriques, couleurs):
    nb = lambda volet: sum(len(sections(x)) for c in cours for f, _, x in c["volets"] if f == volet)
    carte, dernier, rendre = "", "cours.html", ""
    if cours:
        c = cours[0]
        base = f'cours/{c["dossier"].name}/'
        dernier = base + "index.html"
        volets = {f: x for f, _, x in c["volets"]}
        lignes = "".join(f'<li><a href="{dernier}#{i}"><i>{k}</i>{re.sub(r"^[0-9]+[.] *", "", t)}</a></li>' for k, (i, t, _) in enumerate(sections(volets["index.html"]), 1))
        carte = f'<div class="carte"><div class="haut"><span>Dernier cours · {e(c["matiere"])}</span><time>{fr(c["date"])}</time></div><h2>{e(c["titre"])}</h2><ol>{lignes}</ol><div class="bas"><a class="h-btn plein" href="{dernier}">Lire le cours</a></div></div>'
    attente = [c for c in cours if any(f == "evaluation.html" for f, _, _ in c["volets"])]
    if attente:
        limites = [echeance(c) for c in attente]
        rendre = f'<section class="h-bloc"{attr(max(limites) if all(limites) else "")}><div class="wrap"><a class="rendre" href="evaluations.html"><span class="rond">{ico("formations")}</span><div><b>À rendre et contrôles</b><small>{e(" · ".join(sorted({c["matiere"] for c in attente})))} : les consignes et les dates.</small></div><span class="go">Voir →</span></a></div></section>'
    mats = ""
    for nom, i, k, desc in MATIERES:
        n = sum(1 for c in cours if c["matiere"] == nom)
        corps = f'{art(i)}<div class="txt"><b>{e(nom)}</b><span>{e(desc)}</span><em>{pluriel(n, "cours") + " disponible →" if n else "Bientôt en ligne"}</em></div>'
        mats += f'<a class="mat {k}" href="cours.html#{slug(nom)}">{corps}</a>' if n else f'<div class="mat {k}">{corps}</div>'
    chiffres = "".join(f"<div><b>{v}</b><span>{t}</span></div>" for v, t in ((nb("index.html"), "chapitres"), (sum(len(sections(r["corps"])) for r in rubriques), "bons plans")))
    return (f'<div class="h-hero"><div class="wrap"><div><span class="pastille"><i></i>BTS Services informatiques aux organisations</span><h1>Nos cours,<span>prêts à réviser.</span></h1><p class="chapo">Chaque cours devient une fiche claire : l\'essentiel en une phrase, des schémas et les points à retenir.</p><div class="actions"><a class="h-btn plein" href="{dernier}">Commencer à lire →</a><a class="h-btn creux" href="cours.html">Tous les cours</a></div><div class="chiffres">{chiffres}</div></div>{carte}</div></div>'
            f'<section class="h-matieres"><div class="wrap">{mats}</div></section>{rendre}'
            f'<section class="h-bloc"><div class="wrap"><h2 class="h-titre">Les bons plans</h2><p class="h-sous">Tout ce qui se dit en cours, en dehors du programme.</p>{mosaique(rubriques, couleurs)}</div></section>')


def catalogue_html(cours):
    """Page Cours : memes cours ranges par matiere, par date ou par sujet, avec sommaire en arbre."""
    noms = [x[0] for x in MATIERES] + sorted({c["matiere"] for c in cours} - {x[0] for x in MATIERES})
    sujet = lambda c: c.get("sujet") or c["titre"].split(":")[0].strip()
    teinte = lambda c: style_matiere(c["matiere"])[1]
    vues = (("matiere", "Par matière", [(slug(n), n, style_matiere(n)[1], [c for c in cours if c["matiere"] == n]) for n in noms]),
            ("date", "Par date", [("date-" + d, fr(d), "teal", [c for c in cours if c["date"] == d]) for d in sorted({c["date"] for c in cours}, reverse=True)]),
            ("sujet", "Par sujet", [("sujet-" + slug(s), s, teinte(next(c for c in cours if sujet(c) == s)), [c for c in cours if sujet(c) == s]) for s in sorted({sujet(c) for c in cours}, key=slug)]))

    def fiche(c, vue):
        base = f'cours/{c["dossier"].name}/'
        volets = {f: x for f, _, x in c["volets"]}
        chaps = "".join(f'<li><a href="{base}index.html#{i}"><i>{k}</i>{re.sub(r"^[0-9]+[.] *", "", t)}</a></li>' for k, (i, t, _) in enumerate(sections(volets["index.html"]), 1))
        boutons = f'<a class="h-btn plein" href="{base}index.html">Lire le cours</a>'
        boutons += f'<a class="h-btn creux" href="{base}evaluation.html"{attr(echeance(c))}>À rendre</a>' if "evaluation.html" in volets else ""
        tags = "".join(f"<span>{e(x)}</span>" for x in (fr(c["date"]), c["matiere"], sujet(c)))
        return f'<article class="fiche {teinte(c)}" id="{vue}--{c["dossier"].name}"><div class="etiquettes">{tags}</div><h3>{e(c["titre"])}</h3><p>{e(c.get("resume", ""))}</p><ol class="chaps">{chaps}</ol><div class="actions">{boutons}</div></article>'

    corps = ""
    for vue, _, groupes in vues:
        arbre, liste = "", ""
        for ancre, nom, k, membres in groupes:
            feuilles = "".join(f'<li><a href="#{vue}--{c["dossier"].name}"><small>{fr(c["date"]) if vue != "date" else e(c["matiere"])}</small>{e(c["titre"])}</a></li>' for c in membres) or '<li class="rien">Bientôt en ligne</li>'
            arbre += f'<details class="{k}"{" open" if membres else ""}><summary><i></i>{e(nom)}<small>{len(membres)}</small></summary><ul>{feuilles}</ul></details>'
            if membres:
                liste += f'<section class="groupe {k}" id="{ancre}"><h2><i></i>{e(nom)}</h2>{"".join(fiche(c, vue) for c in membres)}</section>'
        corps += f'<div class="wrap catalogue" data-vue="{vue}"{"" if vue == "matiere" else " hidden"}><aside class="arbre"><strong>Sommaire</strong>{arbre}</aside><div>{liste or "<p>Rien pour le moment.</p>"}</div></div>'
    boutons = "".join(f'<button type="button" data-choix="{v}" aria-pressed="{"true" if v == "matiere" else "false"}">{t}</button>' for v, t, _ in vues)
    script = """<script>(()=>{const choisir=v=>{document.querySelectorAll('[data-vue]').forEach(x=>x.hidden=x.dataset.vue!==v);document.querySelectorAll('[data-choix]').forEach(x=>x.setAttribute('aria-pressed',x.dataset.choix===v))};
document.querySelectorAll('[data-choix]').forEach(x=>x.onclick=()=>{choisir(x.dataset.choix);history.replaceState(null,'','#vue-'+x.dataset.choix)});
const suivre=()=>{const h=location.hash.slice(1);if(!h)return;if(h.startsWith('vue-'))return choisir(h.slice(4));const c=document.getElementById(h);if(c){choisir(c.closest('[data-vue]').dataset.vue);c.scrollIntoView()}};
addEventListener('hashchange',suivre);suivre()})()</script>"""
    return f'<div class="h-hero c-hero"><div class="wrap"><h1>Tous les cours</h1><p class="chapo">Choisis ton classement : matière, date ou sujet.</p><div class="vues">{boutons}</div></div></div>{corps}{script}'


def propre(h):
    """Liens sans « index.html » : l'accueil reste a l'adresse racine du site."""
    return re.sub(r'href="((?:\.\./)*(?:cours/[^"/#]+/)?)index\.html(#[^"]*)?"', lambda m: f'href="{(m[1] or "./") + (m[2] or "")}"', h)


def index_html(cours, rubriques, couleurs):
    """Page Index : toutes les notions, chapitres et outils de A a Z."""
    entrees = {}

    def ajouter(terme, detail, url, ou, k):
        terme = re.sub(r"^[0-9]+[.] *", "", texte(terme))
        if slug(terme) and slug(terme) != "fiche-de-revision":
            entrees.setdefault(slug(terme), (terme, texte(detail), url, ou, k))

    lignes = lambda x: re.findall(r"<tr>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>", x, re.S)
    for c in cours:
        for f, _, corps in c["volets"]:
            if f != "index.html":
                continue
            for i, t, x in sections(corps):
                url, k = f'cours/{c["dossier"].name}/index.html#{i}', style_matiere(c["matiere"])[1]
                if "révision" in t.lower():
                    for terme, detail in lignes(x):
                        ajouter(terme, detail, url, f'{c["matiere"]} · fiche de révision', k)
                else:
                    ajouter(t, "", url, f'{c["matiere"]} · chapitre du {fr(c["date"])}', k)
    for rub in rubriques:
        for i, t, x in sections(rub["corps"]):
            url, ou, k = f'{rub["slug"]}.html#{i}', "Bons plans · " + rub["titre"], couleurs.get(rub["slug"], "violet")
            ajouter(t, "", url, ou, k)
            if rub["slug"] in ("outils", "formations"):
                for terme, detail in lignes(x):
                    ajouter(terme, detail, url, ou, k)
    groupes = {}
    for cle in sorted(entrees):
        groupes.setdefault(cle[0].upper() if cle[0].isalpha() else "0-9", []).append(entrees[cle])
    lettres = "".join(f'<a href="#lettre-{l}">{l}</a>' for l in groupes)
    corps = "".join(f'<section class="lettre" id="lettre-{l}"><h2>{l}</h2><ul>' + "".join(f'<li class="{k}"><a href="{u}"><b>{e(t)}</b>{f"<span>{e(d)}</span>" if d else ""}<small>{e(ou)}</small></a></li>' for t, d, u, ou, k in g) + "</ul></section>" for l, g in groupes.items())
    script = """<script>(()=>{const f=document.getElementById('filtre'),n=s=>s.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');
f.addEventListener('input',()=>{const v=n(f.value.trim());document.querySelectorAll('.lettre').forEach(s=>{let k=0;s.querySelectorAll('li').forEach(l=>{l.hidden=!n(l.textContent).includes(v);k+=!l.hidden});s.hidden=!k})})})()</script>"""
    return f'<div class="h-hero c-hero"><div class="wrap"><h1>Index</h1><p class="chapo">{len(entrees)} notions, chapitres et outils, de A à Z.</p><div class="lettres">{lettres}</div></div></div><div class="wrap az"><input id="filtre" type="search" placeholder="Filtrer l\'index…" aria-label="Filtrer l\'index">{corps}</div>{script}'


def mosaique(rubriques, couleurs):
    plans = "".join(f'<a class="plan {couleurs.get(r["slug"], "violet")}" href="{r["slug"]}.html">{ico(r["slug"])}<div class="ico">{ico(r["slug"])}</div><b>{e(r["titre"])}</b><span>{e(r["resume"])}</span><em>{pluriel(len(sections(r["corps"])), "fiche")} →</em></a>' for r in rubriques)
    return f'<div class="bento">{plans}</div>'


def volet_html(cours, volet, libelle):
    """Liste A rendre : une carte par cours, avec sa date limite."""
    s = ""
    for c in cours:
        corps = next((x for f, _, x in c["volets"] if f == volet), None)
        if corps is None:
            continue
        url, k = f'cours/{c["dossier"].name}/{volet}', style_matiere(c["matiere"])[1]
        points = "".join(f'<li><a href="{url}#{i}"><i>{n}</i>{re.sub(r"^[0-9]+[.] *", "", t)}</a></li>' for n, (i, t, _) in enumerate(sections(corps), 1))
        limite = echeance(c)
        libre = re.search(r'data-quand="([^"]+)"', corps)
        quand = f"<span>{libre[1]}</span>" if libre else f"<span>Avant le {fr(limite)}</span>" if limite else ""
        s += f'<article class="fiche {k}"{attr(limite)}><div class="etiquettes">{quand}<span>{e(c["matiere"])}</span></div><h3>{e(c["titre"])}</h3><ol class="chaps">{points}</ol><div class="actions"><a class="h-btn plein" href="{url}">{libelle}</a><a class="h-btn creux" href="cours/{c["dossier"].name}/index.html">Revoir le cours</a></div></article>'
    return f'<div class="wrap liste">{s or "<p>Rien pour le moment.</p>"}</div>'


def main():
    cours, rubriques = charger()
    onglets = [("index.html", "Accueil"), ("cours.html", "Cours"), ("evaluations.html", "À rendre"), ("bonus.html", "Bons plans"), ("notions.html", "Index")]
    index = []
    for c in cours:
        for f, nom, corps in c["volets"]:
            for i, t, x in sections(corps):
                index.append({"t": texte(t), "o": f'{c["matiere"]} · {nom}', "u": f'cours/{c["dossier"].name}/{"" if f == "index.html" else f}#{i}', "x": texte(x)[:6000], "f": echeance(c) if f == "evaluation.html" else ""})
    for r in rubriques:
        for i, t, x in sections(r["corps"]):
            index.append({"t": texte(t), "o": "Bons plans · " + r["titre"], "u": f'{r["slug"]}.html#{i}', "x": texte(x)[:6000]})
    donnees = json.dumps(index, ensure_ascii=False).replace("</", "<\\/")

    shutil.rmtree(SITE, ignore_errors=True)
    SITE.mkdir(parents=True)
    (SITE / "style.css").write_text(CSS, encoding="utf-8")
    for a in (RACINE / "outils" / "assets").iterdir():
        shutil.copy(a, SITE / a.name)

    def ecrire(url, titre, corps, onglet, classe="home"):
        racine = "../" * url.count("/")
        nav = "".join(f'<a href="{racine}{u}"{" class=actif" if u == onglet else ""}>{e(n)}</a>' for u, n in onglets)
        (SITE / url).write_text(propre(f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{e(titre)}</title><link rel="icon" href="{racine}favicon.ico" sizes="48x48"><link rel="icon" href="{racine}logo.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="{racine}apple-touch-icon.png"><meta name="theme-color" content="#06121c"><link rel="stylesheet" href="{racine}style.css"></head><body class="{classe}">
<header class="top"><div class="wrap"><a class="marque" href="{racine}index.html"><img src="{racine}logo.svg" alt="" width="34" height="34"><span>BTS SIO cours</span></a><nav class="nav">{nav}</nav><div class="cherche"><input id="q" type="search" placeholder="Rechercher : snapshot, TPM…" aria-label="Rechercher"><div id="res" hidden></div></div></div></header>
<main>{corps}</main>
<footer><div class="wrap">{MENTION}</div></footer>
<script>const RACINE="{racine}";const INDEX={donnees};{JS}</script></body></html>"""), encoding="utf-8")

    def avec(volet):
        return [c for c in cours if any(v[0] == volet for v in c["volets"])]

    def bandeau(titre, chapo, sur, extra="", fil=""):
        return f'<div class="h-hero c-hero"><div class="wrap">{fil}<span class="pastille"><i></i>{e(sur)}</span><h1>{e(titre)}</h1><p class="chapo">{e(chapo)}</p>{extra}</div></div>'

    couleurs = {"outils": "teal", "methodes": "orange", "formations": "bleu", "culture": "violet", "classe": "teal"}
    ecrire("index.html", "BTS SIO cours", accueil_html(cours, rubriques, couleurs), "index.html")
    ecrire("notions.html", "Index · BTS SIO cours", index_html(cours, rubriques, couleurs), "notions.html")
    ecrire("cours.html", "Cours · BTS SIO cours", catalogue_html(cours), "cours.html")
    for url, titre, volet, chapo, libelle in (("evaluations.html", "À rendre", "evaluation.html", "Les évaluations et devoirs en cours.", "Voir la consigne"),):
        ecrire(url, f"{titre} · BTS SIO cours", bandeau(titre, chapo, "BTS SIO") + volet_html(cours, volet, libelle), url)
    ecrire("bonus.html", "Bons plans · BTS SIO cours", bandeau("Les bons plans", "Outils, conseils, formations et anecdotes entendus en cours.", "Au-delà du programme") + f'<div class="wrap h-bloc">{mosaique(rubriques, couleurs)}</div>', "bonus.html")

    def lecture(contenu):
        somm, corps = "", contenu
        for i, t, _ in sections(contenu):
            somm += f'<li><a href="#{i}">{t}</a></li>'
        corps = re.sub(r"<h2>(\d+)\.\s*(.*?)</h2>", r'<h2><span class="num">\1</span><span>\2</span></h2>', corps)
        return f'<div class="wrap lecture"><aside class="sommaire"><details open><summary>Sommaire</summary><ol>{somm}</ol></details></aside><div>{corps}</div></div>'

    for r in rubriques:
        contenu = r["corps"].replace("<table>", '<table class="cartes">') if r["slug"] in ("outils", "formations") else r["corps"]
        fil = '<p class="fil"><a href="index.html">Accueil</a> › <a href="bonus.html">Bons plans</a></p>'
        ecrire(r["slug"] + ".html", f'{r["titre"]} · BTS SIO cours', bandeau(r["titre"], r["resume"], "Bons plans", fil=fil) + lecture(contenu), "bonus.html", "home lire")

    for c in cours:
        dossier = f'cours/{c["dossier"].name}'
        (SITE / dossier).mkdir(parents=True)
        if (c["dossier"] / "img").exists():
            shutil.copytree(c["dossier"] / "img", SITE / dossier / "img")
        for f, nom, contenu in c["volets"]:
            barre = "".join(f'<a href="{g}"{" class=actif" if g == f else ""}{attr(echeance(c)) if g == "evaluation.html" else ""}>{n}</a>' for g, n, _ in c["volets"])
            ancre = next((i for i, t, _ in sections(contenu) if "révision" in t.lower()), None)
            raccourci = f'<a class="h-btn creux" href="#{ancre}">Aller à la fiche de révision</a>' if ancre and nom == "Cours" else ""
            fil = f'<p class="fil"><a href="../../index.html">Accueil</a> › <a href="../../cours.html">Cours</a> › <a href="../../cours.html#{slug(c["matiere"])}">{e(c["matiere"])}</a></p>'
            tete = bandeau(c["titre"], c.get("resume", ""), f'{c["matiere"]} · {fr(c["date"])}', f'<div class="actions"><div class="onglets">{barre}</div>{raccourci}</div>', fil)
            onglet = {"index.html": "cours.html", "evaluation.html": "evaluations.html"}[f]
            ecrire(f"{dossier}/{f}", f'{c["titre"]} · {nom}', tete + lecture(contenu), onglet, "home lire")
    print(f"site : {len(cours)} cours, {len(rubriques)} rubriques -> {SITE / 'index.html'}")


if __name__ == "__main__":
    main()
