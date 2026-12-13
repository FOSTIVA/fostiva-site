#!/usr/bin/env python3
"""Dev tool (needs: pip install segno). Writes the QR codes of the download page into src/assets/.
The QR code is generated here, once, and committed: the site itself needs no library and no third party.
Run again if the domain or the download page address changes."""
import tomllib
from pathlib import Path
import segno
ROOT = Path(__file__).resolve().parent.parent
cfg = tomllib.loads((ROOT / "config.toml").read_text(encoding="utf-8"))
base, default = cfg["site"]["base_url"].rstrip("/"), cfg["site"]["default_lang"]
slug = next(p["slug"] for p in cfg["pages"] if p["id"] == "download")
for lg in cfg["site"]["languages"]:
    url = f"{base}/{slug}/" if lg == default else f"{base}/{lg}/{slug}/"
    out = ROOT / "src" / "assets" / f"qr-download-{lg}.svg"
    segno.make(url, error="m").save(out, kind="svg", scale=5, border=2, dark="#0A0A0A", light="#FFFFFF", xmldecl=False, svgns=True, nl=False)
    print(url, "->", out.name)
