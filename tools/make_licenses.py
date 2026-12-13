#!/usr/bin/env python3
"""Régénère la section « Bibliothèques dans l'application » des pages Licences (EN et FR)
à partir du rapport Licensee (artifacts.json).  Python 3.11+, aucune dépendance.

Usage :
    python make_licenses.py <artifacts.json> <racine du site> [--version 1.0.0]

  <racine du site> = le dossier qui contient build.py, config.toml et src/.

Ce que fait le script :
  - lit le rapport Licensee et compte les composants par licence ;
  - remplace UNIQUEMENT <section aria-labelledby="libs">…</section> dans
    src/content/en/licenses.html et src/content/fr/licenses.html ;
  - garde une copie de chaque fichier d'origine dans <racine>/review/ (suffixe .avant-licences.html) ;
  - s'arrête sans rien écrire si une licence est inconnue (aucune licence n'est devinée).
Ensuite : python build.py, puis relire la page dans le navigateur.
"""
import argparse, html, json, re, shutil, sys
from collections import Counter
from pathlib import Path

# Licences lisibles par langue (identifiant SPDX -> libellé)
LABELS = {
    "en": {"Apache-2.0": "Apache 2.0", "MIT": "MIT", "BSD-3-Clause": "BSD 3-Clause",
           "LGPL-2.1-or-later": "LGPL 2.1 or later"},
    "fr": {"Apache-2.0": "Apache 2.0", "MIT": "MIT", "BSD-3-Clause": "BSD 3-Clause",
           "LGPL-2.1-or-later": "LGPL 2.1 ou ultérieure"},
}

# Composants dont le fichier POM ne donne pas d'identifiant SPDX. Chaque entrée a été vérifiée à la main
# dans la fiche officielle du composant (jamais devinée).
#   jaudiotagger 3.0.1 : l'en-tête du POM indique la LGPL « version 2.1 ou, à votre choix, toute version ultérieure ».
MANUAL_LICENSES = {
    ("net.jthink", "jaudiotagger"): "LGPL-2.1-or-later",
}

TEXT = {
    "en": {
        "h2": "Libraries inside the app",
        "p1": "Fostiva {version} contains {total} third-party components fetched by Gradle, plus one library added by hand. "
              "This list was generated from the build of the published file with the Licensee tool.",
        "p2": "By licence: {breakdown}. All of these are compatible with the GPL v3 licence that covers Fostiva's own code.",
        "and": " and ",
        "n_under": "{n} under {lic}",
        "h3_hand": "Added by hand",
        "hand": [
            "<strong>TarsosDSP 2.4</strong> (audio signal processing, used by the Smart Shuffle analysis): GPL v3. "
            "It is bundled as a local file because it is not published on the usual Android repositories.",
            "The AI DJ models: see the section above (Creative Commons BY-NC-SA 4.0).",
        ],
        "summary": "All {total} components, with version and licence",
        "th": ("Component", "Version", "Licence"),
    },
    "fr": {
        "h2": "Bibliothèques dans l'application",
        "p1": "Fostiva {version} contient {total} composants tiers récupérés par Gradle, plus une bibliothèque ajoutée à la main. "
              "Cette liste a été générée à partir de la construction du fichier publié, avec l'outil Licensee.",
        "p2": "Par licence : {breakdown}. Toutes sont compatibles avec la licence GPL v3 qui couvre le code propre de Fostiva.",
        "and": " et ",
        "n_under": "{n} sous {lic}",
        "h3_hand": "Ajoutées à la main",
        "hand": [
            "<strong>TarsosDSP 2.4</strong> (traitement du signal audio, utilisé par l'analyse du mélange intelligent) : GPL v3. "
            "Elle est incluse sous forme de fichier local, car elle n'est pas publiée sur les dépôts Android habituels.",
            "Les modèles d'IA du DJ : voir la section ci-dessus (Creative Commons BY-NC-SA 4.0).",
        ],
        "summary": "Les {total} composants, avec version et licence",
        "th": ("Composant", "Version", "Licence"),
    },
}


def licence_of(a):
    key = (a["groupId"], a["artifactId"])
    if key in MANUAL_LICENSES:
        return MANUAL_LICENSES[key]
    ids = [x["identifier"] for x in a.get("spdxLicenses", [])]
    if ids and not a.get("unknownLicenses"):
        return " + ".join(ids)
    sys.exit(f"STOP : licence inconnue pour {a['groupId']}:{a['artifactId']}:{a['version']} "
             f"({[x.get('name') for x in a.get('unknownLicenses', [])]}). Rien n'a été écrit.")


def build_section(lang, comps, version):
    t, lab = TEXT[lang], LABELS[lang]
    total = len(comps)
    counts = Counter(c["lic"] for c in comps)
    parts = []
    for lic, n in counts.most_common():
        if lic not in lab:
            sys.exit(f"STOP : licence « {lic} » sans libellé dans LABELS. Rien n'a été écrit.")
        parts.append(t["n_under"].format(n=n, lic=lab[lic]))
    breakdown = ", ".join(parts[:-1]) + t["and"] + parts[-1] if len(parts) > 1 else parts[0]
    rows = []
    for c in comps:
        name = html.escape(c["name"])
        url = c.get("url", "")
        if url.startswith("https://") and "code.google.com" not in url:  # liens https uniquement, pas de lien mort
            name = f'<a href="{html.escape(url, quote=True)}">{name}</a>'
        coord = html.escape(f'{c["groupId"]}:{c["artifactId"]}')
        lic = html.escape(lab.get(c["lic"], c["lic"]))
        rows.append(f"        <tr><td>{name}<br><small>{coord}</small></td>"
                    f"<td>{html.escape(c['version'])}</td><td>{lic}</td></tr>")
    hand = "\n".join(f"      <li>{x}</li>" for x in t["hand"])
    th = "".join(f"<th>{html.escape(x)}</th>" for x in t["th"])
    out = f"""<section aria-labelledby="libs">
  <h2 id="libs">{t['h2']}</h2>
  <div class="prose">
    <p>{t['p1'].format(version=html.escape(version), total=total)}</p>
    <p>{t['p2'].format(breakdown=breakdown)}</p>
    <h3>{t['h3_hand']}</h3>
    <ul>
{hand}
    </ul>
    <details>
      <summary>{t['summary'].format(total=total)}</summary>
      <div class="table-scroll">
      <table>
        <thead><tr>{th}</tr></thead>
        <tbody>
""" + "\n".join(rows) + """
        </tbody>
      </table>
      </div>
    </details>
  </div>
</section>"""
    # Le moteur du site remplace {{ ... }} et [[TODO ...]] : rien de tel ne doit sortir d'ici.
    if "{{" in out or "[[" in out:
        sys.exit("STOP : le contenu généré contient « {{ » ou « [[ » ; rien n'a été écrit.")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("artifacts"); ap.add_argument("site"); ap.add_argument("--version", default="1.0.0")
    a = ap.parse_args()
    site = Path(a.site)
    data = json.loads(Path(a.artifacts).read_text(encoding="utf-8"))
    comps = []
    for x in data:
        comps.append({
            "groupId": x["groupId"], "artifactId": x["artifactId"], "version": x["version"],
            "name": x.get("name") or x["artifactId"], "url": (x.get("scm") or {}).get("url", ""),
            "lic": licence_of(x),
        })
    comps.sort(key=lambda c: (c["groupId"], c["artifactId"]))
    pat = re.compile(r'<section aria-labelledby="libs">.*?</section>', re.S)
    plan = []
    for lang in ("en", "fr"):
        p = site / "src" / "content" / lang / "licenses.html"
        if not p.is_file():
            sys.exit(f"STOP : fichier introuvable : {p}")
        with open(p, encoding="utf-8", newline="") as fh:
            raw = fh.read()
        if len(pat.findall(raw)) != 1:
            sys.exit(f"STOP : {p} ne contient pas exactement une section « libs ». Rien n'a été écrit.")
        eol = "\r\n" if "\r\n" in raw else "\n"
        new = build_section(lang, comps, a.version).replace("\n", eol)
        plan.append((lang, p, raw, pat.sub(lambda m: new, raw)))
    backup = site / "review"
    backup.mkdir(exist_ok=True)
    for lang, p, raw, new in plan:
        shutil.copyfile(p, backup / f"licenses-{lang}.avant-licences.html")
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(new)
        print(f"OK {p}  ({len(comps)} composants)")
    print("Copies d'origine dans", backup)
    print("Suite : python build.py")


if __name__ == "__main__":
    main()
