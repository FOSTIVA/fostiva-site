#!/usr/bin/env python3
"""Add a new release to config.toml in ONE command.  Python 3.11+, no dependency.

  python tools/add_release.py path/to/fostiva-1.0.1.apk --version 1.0.1 --date 2027-01-15 \
      --notes-en "Fixed X|Added Y" --notes-fr "Correction de X|Ajout de Y" [--min-android 8.0]

It computes the SHA-256 and inserts a [[releases]] block at the top of the list (newest first).
Then run:  python build.py   and publish (git add/commit/push).  The Download, Verify and Versions pages,
the home page and the Atom feed all update by themselves.
Remember: upload the APK to GitHub Releases (tag v<version>) with the SAME file name."""
import argparse, hashlib, re, sys
from pathlib import Path
CONFIG = Path(__file__).resolve().parent.parent / "config.toml"
MARK = "# ===== RELEASES: newest first. tools/add_release.py inserts new blocks right below this line ====="
ap = argparse.ArgumentParser()
ap.add_argument("apk"); ap.add_argument("--version", required=True); ap.add_argument("--date", required=True, help="YYYY-MM-DD")
ap.add_argument("--notes-en", required=True); ap.add_argument("--notes-fr", required=True)
ap.add_argument("--min-android", default="8.0")
a = ap.parse_args()
if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.date): sys.exit("--date must look like 2027-01-15")
apk = Path(a.apk)
if not apk.is_file(): sys.exit(f"APK not found: {apk}")
h = hashlib.sha256(apk.read_bytes()).hexdigest()
text = CONFIG.read_text(encoding="utf-8")
if f'version = "{a.version}"' in text: sys.exit(f"Version {a.version} already in config.toml")
if MARK not in text: sys.exit("Marker line not found in config.toml")
q = lambda s: "[" + ", ".join('"' + x.strip().replace('"', '\\"') + '"' for x in s.split("|") if x.strip()) + "]"
tpl = re.search(r'^apk_url_template\s*=\s*"([^"]*)"', text, re.M).group(1)
url = tpl.replace("{version}", a.version).replace("{filename}", apk.name) if "TODO" not in tpl else "[[TODO: direct URL of the APK]]"
block = f'''
[[releases]]
version = "{a.version}"
date = "{a.date}"
apk_filename = "{apk.name}"
apk_url = "{url}"
sha256 = "{h}"
size_mb = {round(apk.stat().st_size / 1_000_000, 1)}
min_android = "{a.min_android}"
notes.en = {q(a.notes_en)}
notes.fr = {q(a.notes_fr)}
'''
CONFIG.write_text(text.replace(MARK, MARK + "\n" + block, 1), encoding="utf-8")
print(f"Added {a.version}  sha256={h}\nNext: python build.py")
