#!/usr/bin/env python3
"""Jour de publication : remplit la version 1.0.0 dans config.toml.  Python 3.11+, aucune dépendance.

Usage :
    python publish_day.py <racine du site> --apk <fostiva-1.0.0.apk> --date AAAA-MM-JJ [--expect <sha256>]

Ce que fait le script :
  1. calcule le SHA-256 et la taille (en Mo décimaux, comme l'affiche le site : « 156.2 MB ») de l'APK ;
  2. refuse de continuer si ce SHA-256 n'est pas celui attendu (par défaut : celui de l'APK 1.0.0 archivé) ;
  3. remplit, dans le bloc [[releases]] de la version 1.0.0 : date, apk_url (déduite du modèle apk_url_template),
     sha256 et size_mb ;
  4. remplit privacy.policy_date avec la même date ;
  5. passe discussions_enabled à true (le lien du forum devient visible) ;
  6. remplace l'ancien nom « FlopGroup » resté dans un commentaire de config.toml ;
  7. corrige tools/add_release.py pour que les futures versions soient aussi comptées en Mo décimaux.
Garanties : chaque remplacement doit trouver exactement une occurrence, sinon STOP sans rien écrire ;
copie de config.toml dans review/ ; fins de ligne conservées ; pas de build lancé.
"""
import argparse, hashlib, re, shutil, sys
from pathlib import Path

DEFAULT_SHA = "05431aa471f007712edd7aa9fbdac41d7e1de210ab0b81d5fae9ceab0b8c861f"


def sub_once(pattern, repl, text, label, flags=re.M):
    new, n = re.subn(pattern, lambda m: repl, text, flags=flags)
    if n != 1:
        sys.exit(f"STOP : « {label} » trouvé {n} fois (attendu : 1). Rien n'a été écrit.")
    return new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("site"); ap.add_argument("--apk", required=True)
    ap.add_argument("--date", required=True, help="AAAA-MM-JJ")
    ap.add_argument("--expect", default=DEFAULT_SHA)
    a = ap.parse_args()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.date):
        sys.exit("STOP : --date doit ressembler à 2026-12-13")
    site, apk = Path(a.site), Path(a.apk)
    if not apk.is_file():
        sys.exit(f"STOP : APK introuvable : {apk}")
    if apk.name != "fostiva-1.0.0.apk":
        sys.exit(f"STOP : nom de fichier inattendu : {apk.name} (attendu : fostiva-1.0.0.apk)")
    data = apk.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    if sha != a.expect.lower():
        sys.exit(f"STOP : SHA-256 de l'APK = {sha}, différent de l'attendu {a.expect}. Rien n'a été écrit.")
    mb = round(len(data) / 1_000_000, 1)
    cfg = site / "config.toml"
    with open(cfg, encoding="utf-8", newline="") as fh:
        raw = fh.read()
    m = re.search(r'^apk_url_template\s*=\s*"([^"]*)"', raw, re.M)
    if not m or "TODO" in m.group(1):
        sys.exit("STOP : apk_url_template introuvable ou incomplet dans config.toml.")
    url = m.group(1).replace("{version}", "1.0.0").replace("{filename}", apk.name)
    # --- bloc de la version 1.0.0 : du « version = "1.0.0" » à la ligne vide suivante
    start = raw.find('version = "1.0.0"')
    if start < 0 or raw.count('version = "1.0.0"') != 1:
        sys.exit("STOP : le bloc de la version 1.0.0 n'a pas été trouvé exactement une fois.")
    end = re.search(r"\r?\n\r?\n", raw[start:])
    end = start + (end.start() if end else len(raw) - start)
    block = raw[start:end]
    block = sub_once(r'^date = "\[\[TODO[^"]*"', f'date = "{a.date}"', block, "date de la version")
    block = sub_once(r'^apk_url = "\[\[TODO[^"]*"', f'apk_url = "{url}"', block, "apk_url de la version")
    block = sub_once(r'^sha256 = "\[\[TODO[^"]*"', f'sha256 = "{sha}"', block, "sha256 de la version")
    block = sub_once(r"^size_mb = 0[ \t]*(?=\r?$)", f"size_mb = {mb}", block, "size_mb de la version")
    out = raw[:start] + block + raw[end:]
    out = sub_once(r'^policy_date(\s*)=\s*"\[\[TODO[^"]*"', f'policy_date    = "{a.date}"', out, "policy_date")
    out = sub_once(r"^discussions_enabled(\s*)=\s*false", "discussions_enabled  = true", out, "discussions_enabled")
    # --- trace de l'ancien nom dans un commentaire de config.toml (le dépôt du site sera public)
    old_cmt = "https://github.com/FlopGroup/REPO/releases/download/v{version}/{filename}"
    if out.count(old_cmt) == 1:
        out = out.replace(old_cmt, "https://github.com/fostiva/fostiva/releases/download/v{version}/{filename}")
        cmt_fixed = True
    else:
        cmt_fixed = False
    # --- add_release.py : Mo décimaux
    ar = site / "tools" / "add_release.py"
    ar_text = ar.read_text(encoding="utf-8") if ar.is_file() else None
    old = "round(apk.stat().st_size / 1048576, 1)"
    ar_new = ar_text.replace(old, "round(apk.stat().st_size / 1_000_000, 1)") if ar_text and ar_text.count(old) == 1 else None
    backup = site / "review"
    backup.mkdir(exist_ok=True)
    shutil.copyfile(cfg, backup / "config.avant-publication.toml")
    with open(cfg, "w", encoding="utf-8", newline="") as fh:
        fh.write(out)
    print(f"OK config.toml : version 1.0.0, date {a.date}, {mb} MB, SHA-256 {sha[:12]}…")
    print(f"   apk_url = {url}")
    print(f"OK privacy.policy_date = {a.date} ; discussions_enabled = true")
    print("OK commentaire de config.toml : ancien nom retiré" if cmt_fixed else "Commentaire à l'ancien nom : déjà corrigé ou introuvable")
    if ar_new:
        ar.write_text(ar_new, encoding="utf-8", newline="")
        print("OK tools/add_release.py : tailles désormais en Mo décimaux")
    else:
        print("tools/add_release.py : déjà corrigé ou texte inattendu, non modifié")
    print("Suite : python build.py   (attendu : TODO placeholders: 0)")


if __name__ == "__main__":
    main()
