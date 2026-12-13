#!/usr/bin/env python3
"""Applique les retouches du verdict de relecture au site Fostiva (pages EN et FR).
Python 3.11+, aucune dépendance.

Usage :
    python site_fixes.py <racine du site>

  <racine du site> = le dossier qui contient build.py, config.toml et src/.

Retouches :
  - transparency : « rien n'envoie d'information à un tiers » nuancé par la recherche DNS inverse ;
                   étape de vérification Exodus Privacy remplacée par l'outil autonome ;
  - licenses     : modèles TFLite convertis / ONNX d'origine, modèles non couverts par la GPL v3,
                   mention qui n'implique aucune approbation du MTG-UPF ou d'Essentia ;
  - security     : signalement privé de vulnérabilités de GitHub ;
  - download     : nouvelle section « Android Auto » avant « Désinstaller ».
Garanties : chaque phrase à remplacer doit exister exactement une fois, sinon STOP sans rien écrire ;
copie d'origine dans <racine>/review/ (suffixe .avant-retouches) ; fins de ligne conservées ; pas de build lancé.
"""
import shutil, sys
from pathlib import Path

C = "src/content"

AUTO_EN = """<section aria-labelledby="auto">
  <h2 id="auto">Android Auto</h2>
  <div class="prose"><p>Android Auto may hide apps installed outside Google Play unless you turn on "Unknown sources" in Android Auto's developer settings. In our test with Android Auto's desktop head unit, Fostiva appeared with that setting on and off, but we have not yet tested it in a real car.</p></div>
</section>

<section aria-labelledby="remove">"""

AUTO_FR = """<section aria-labelledby="auto">
  <h2 id="auto">Android Auto</h2>
  <div class="prose"><p>Android Auto peut masquer les applications installées hors de Google Play tant que tu n'as pas activé « Sources inconnues » dans les paramètres développeur d'Android Auto. Dans notre test avec le simulateur d'Android Auto, Fostiva apparaissait avec ce réglage activé comme désactivé, mais nous ne l'avons pas encore testée dans une vraie voiture.</p></div>
</section>

<section aria-labelledby="remove">"""

EDITS = [
    # ---------------------------------------------------------------- EN
    (f"{C}/en/transparency.html",
     " Nothing in Fostiva sends information to a third party.</p>",
     ' Apart from the name lookup described in <a href="#capture">Our network test</a>, nothing in Fostiva sends information to a third party.</p>'),
    (f"{C}/en/transparency.html",
     "<li>Look up Fostiva on Exodus Privacy, an independent analysis of the trackers inside apps.</li>",
     "<li>Analyse the APK with Exodus Privacy's open-source standalone tool, an independent analysis of the trackers inside apps.</li>"),
    (f"{C}/en/licenses.html",
     "The files bundled in the app are converted versions of the originals. They are not included in the public source repository.</p>",
     "The TFLite files bundled in the app are converted from the originals; the ONNX file is the original as published. They are not included in the public source repository. These model files are not covered by the GPL v3: they keep their own licence.</p>"),
    (f"{C}/en/licenses.html",
     "converting them to other formats is allowed under the same licence.</p>",
     "converting them to other formats is allowed under the same licence. This credit does not imply that MTG-UPF or Essentia endorses Fostiva.</p>"),
    (f"{C}/en/security.html",
     "<h2>What to include</h2>",
     '<p>You can also use GitHub\'s private vulnerability reporting: open the <a href="{{ links.source_repo }}">repository</a>, then its Security tab.</p>\n<h2>What to include</h2>'),
    (f"{C}/en/download.html", '<section aria-labelledby="remove">', AUTO_EN),
    # ---------------------------------------------------------------- FR
    (f"{C}/fr/transparency.html",
     " Rien dans Fostiva n'envoie d'information à un tiers.</p>",
     ' Hormis la recherche de nom décrite dans <a href="#capture">Notre test réseau</a>, rien dans Fostiva n\'envoie d\'information à un tiers.</p>'),
    (f"{C}/fr/transparency.html",
     "<li>Cherchez Fostiva sur Exodus Privacy, une analyse indépendante des traceurs présents dans les applications.</li>",
     "<li>Analysez l'APK avec l'outil autonome et libre d'Exodus Privacy, une analyse indépendante des traceurs présents dans les applications.</li>"),
    (f"{C}/fr/licenses.html",
     "Les fichiers intégrés à l'application sont des versions converties des originaux. Ils ne sont pas inclus dans le dépôt public du code source.</p>",
     "Les fichiers TFLite intégrés à l'application sont convertis à partir des originaux ; le fichier ONNX est l'original tel que publié. Ils ne sont pas inclus dans le dépôt public du code source. Ces fichiers de modèles ne sont pas couverts par la GPL v3 : ils gardent leur propre licence.</p>"),
    (f"{C}/fr/licenses.html",
     "leur conversion dans d'autres formats est permise sous la même licence.</p>",
     "leur conversion dans d'autres formats est permise sous la même licence. Cette mention n'indique pas que le MTG-UPF ou Essentia approuvent Fostiva.</p>"),
    (f"{C}/fr/security.html",
     "<h2>Ce qu'il faut inclure</h2>",
     '<p>Vous pouvez aussi utiliser le signalement privé de vulnérabilités de GitHub : ouvrez le <a href="{{ links.source_repo }}">dépôt</a>, puis son onglet Security (Sécurité).</p>\n<h2>Ce qu\'il faut inclure</h2>'),
    (f"{C}/fr/download.html", '<section aria-labelledby="remove">', AUTO_FR),
]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    site = Path(sys.argv[1])
    texts, files = {}, sorted({f for f, _, _ in EDITS})
    for f in files:
        p = site / f
        if not p.is_file():
            sys.exit(f"STOP : fichier introuvable : {p}. Rien n'a été écrit.")
        with open(p, encoding="utf-8", newline="") as fh:
            texts[f] = fh.read()
    for f, old, _ in EDITS:
        n = texts[f].count(old)
        if n != 1:
            sys.exit(f"STOP : dans {f}, la phrase suivante apparaît {n} fois (attendu : 1). Rien n'a été écrit.\n  {old[:110]}…")
    for f in files:
        crlf = "\r\n" in texts[f]
        for ff, old, new in EDITS:
            if ff == f:
                texts[f] = texts[f].replace(old, new.replace("\n", "\r\n") if crlf else new)
    backup = site / "review"
    backup.mkdir(exist_ok=True)
    for f in files:
        p = site / f
        shutil.copyfile(p, backup / (f.replace("/", "_") + ".avant-retouches"))
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(texts[f])
        print("OK", f)
    print("Copies d'origine dans", backup)
    print("Suite : python build.py")


if __name__ == "__main__":
    main()
