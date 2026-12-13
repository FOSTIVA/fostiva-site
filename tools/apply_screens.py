#!/usr/bin/env python3
"""Branche les vraies captures d'écran dans le carrousel de la page d'accueil.  Needs: pip install pillow

Usage (APRÈS tools/optimize_screens.py) :
    python apply_screens.py <racine du site>

  <racine du site> = le dossier qui contient build.py, config.toml et src/.

Ce que fait le script :
  1. exige src/assets/screens/screen-1.webp ... screen-5.webp (produits par optimize_screens.py) ;
  2. lit leur largeur et leur hauteur réelles ;
  3. réécrit le bloc [[screenshots]] de config.toml (fichiers, tailles, textes alternatifs EN/FR sans « provisoire ») ;
  4. déplace les cinq images provisoires screen-N.svg vers review/placeholder-screens/ (elles ne seront plus publiées) ;
  5. ajoute « screens-source/ » à .gitignore (tes captures brutes ne doivent jamais être publiées).
Garanties : STOP sans rien écrire si un fichier manque ou si le bloc [[screenshots]] n'est pas trouvé exactement une fois ;
copie de config.toml dans review/ ; fins de ligne conservées.
"""
import re, shutil, sys
from pathlib import Path
from PIL import Image

ALT = [
    ("Fostiva music library on an Android phone", "Bibliothèque musicale de Fostiva sur un téléphone Android"),
    ("Fostiva now-playing screen", "Écran de lecture de Fostiva"),
    ("Choosing a speaker on the home network", "Choix d'une enceinte du réseau domestique"),
    ("The AI DJ suggesting the next tracks", "Le DJ IA qui propose les prochains titres"),
    ("Sharing music with a nearby phone", "Partage de musique avec un téléphone proche"),
]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    site = Path(sys.argv[1])
    shots = site / "src" / "assets" / "screens"
    sizes = []
    for i in range(1, 6):
        p = shots / f"screen-{i}.webp"
        if not p.is_file():
            sys.exit(f"STOP : {p} introuvable : lance d'abord  python tools\\optimize_screens.py. Rien n'a été écrit.")
        with Image.open(p) as im:
            sizes.append(im.size)
    cfg = site / "config.toml"
    with open(cfg, encoding="utf-8", newline="") as fh:
        raw = fh.read()
    eol = "\r\n" if "\r\n" in raw else "\n"
    pat = re.compile(r"^\[\[screenshots\]\].*?(?=\r?\n\r?\n# -{10,})", re.S | re.M)
    if len(pat.findall(raw)) != 1:
        sys.exit("STOP : le bloc [[screenshots]] n'a pas été trouvé exactement une fois. Rien n'a été écrit.")
    entries = []
    for i, ((w, h), (en, fr)) in enumerate(zip(sizes, ALT), 1):
        entries.append(
            f'[[screenshots]]\nfile = "assets/screens/screen-{i}.webp"\nwidth = {w}\nheight = {h}\n'
            f'alt.en = "{en}"\nalt.fr = "{fr}"\n')
    new_block = "\n".join(entries).rstrip("\n").replace("\n", eol)
    out = pat.sub(lambda m: new_block, raw)
    backup = site / "review"
    backup.mkdir(exist_ok=True)
    shutil.copyfile(cfg, backup / "config.avant-screens.toml")
    with open(cfg, "w", encoding="utf-8", newline="") as fh:
        fh.write(out)
    print("OK config.toml :", ", ".join(f"{w}x{h}" for w, h in sizes))
    old = backup / "placeholder-screens"
    old.mkdir(exist_ok=True)
    for svg in sorted(shots.glob("screen-*.svg")):
        shutil.move(str(svg), str(old / svg.name))
        print("Déplacé vers review/placeholder-screens :", svg.name)
    gi = site / ".gitignore"
    text = gi.read_text(encoding="utf-8") if gi.is_file() else ""
    if "screens-source/" not in text:
        with open(gi, "a", encoding="utf-8", newline="") as fh:
            fh.write(("" if text.endswith(("\n", "")) else "\n") + "screens-source/\n")
        print("OK .gitignore : screens-source/ ajouté")
    print("Suite : python build.py")


if __name__ == "__main__":
    main()
