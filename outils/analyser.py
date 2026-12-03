"""Prepare un rush de cours : captures a chaque changement d'ecran + transcription horodatee.

  uv run --python 3.12 --with pillow --with numpy --with faster-whisper --with nvidia-cublas-cu12 --with nvidia-cudnn-cu12 ^
     python -I cours/outils/analyser.py <video> [dossier_sortie] [--sans-audio]
Le rush se depose dans cours/Rush/ ; tout ce que l'analyse cree va dans cours/analyse/<nom du rush>/.
Sortie : captures/cMMMSS.jpg, planches/planche_N.jpg (12 captures numerotees par page), transcription.txt, index.json
"""
import json, os, subprocess, sys, tempfile, shutil
from PIL import Image, ImageDraw
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
PAS = 5            # une image examinee toutes les 5 s
SEUIL = 0.025      # part de pixels qui changent pour compter un nouvel ecran


def duree(v):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v]).decode().strip())


def captures(video, sortie):
    tmp = tempfile.mkdtemp(prefix="tmp_", dir=sortie)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", f"fps=1/{PAS},scale=1600:-2", "-q:v", "3", os.path.join(tmp, "f%05d.jpg")], check=True)
    dos = os.path.join(sortie, "captures")
    os.makedirs(dos, exist_ok=True)
    gardees, dernier = [], None
    fichiers = sorted(os.listdir(tmp))
    for i, f in enumerate(fichiers):
        im = Image.open(os.path.join(tmp, f))
        petit = np.asarray(im.convert("L").resize((320, 180)), dtype=np.int16)
        if dernier is not None and (np.abs(petit - dernier) > 28).mean() < SEUIL:
            continue
        dernier = petit
        t = i * PAS
        nom = f"c{t // 60:03d}{t % 60:02d}.jpg"
        shutil.copy2(os.path.join(tmp, f), os.path.join(dos, nom))
        gardees.append({"t": t, "fichier": "captures/" + nom})
    shutil.rmtree(tmp, ignore_errors=True)
    return gardees, len(fichiers)


def planches(liste, sortie):
    dos = os.path.join(sortie, "planches")
    os.makedirs(dos, exist_ok=True)
    n = 0
    for k in range(0, len(liste), 12):
        sh = Image.new("RGB", (1600, 1220), "white")
        for j, c in enumerate(liste[k:k + 12]):
            im = Image.open(os.path.join(sortie, c["fichier"])); im.thumbnail((530, 300))
            x, y = (j % 3) * 534, (j // 3) * 305
            sh.paste(im, (x, y)); d = ImageDraw.Draw(sh); d.rectangle([x, y, x + 120, y + 18], fill="black")
            d.text((x + 4, y + 3), os.path.basename(c["fichier"]), fill="yellow")
        n += 1
        sh.save(os.path.join(dos, f"planche_{n:02d}.jpg"), quality=82)
    return n


def transcrire(video, sortie):
    # reutilise _outils/transcrire_audio.py (faster-whisper sur la carte graphique)
    avant = os.path.join(RACINE, "transcriptions", os.path.splitext(os.path.basename(video))[0] + ".txt")
    subprocess.run([sys.executable, "-I", os.path.join(RACINE, "_outils", "transcrire_audio.py"), video, "--langue", "fr"], cwd=RACINE, check=True)
    shutil.move(avant, os.path.join(sortie, "transcription.txt"))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    video = os.path.abspath(args[0])
    nom = os.path.splitext(os.path.basename(video))[0]
    sortie = os.path.abspath(args[1] if len(args) > 1 else os.path.join(RACINE, "cours", "analyse", nom))
    os.makedirs(sortie, exist_ok=True)
    d = duree(video)
    liste, examinees = captures(video, sortie)
    n = planches(liste, sortie)
    json.dump({"video": video, "duree": d, "captures": liste}, open(os.path.join(sortie, "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{d / 60:.0f} min ; {examinees} images examinees, {len(liste)} ecrans differents, {n} planches")
    if "--sans-audio" not in sys.argv:
        transcrire(video, sortie)
        print("transcription ecrite")


if __name__ == "__main__":
    main()
