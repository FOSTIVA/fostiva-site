#!/usr/bin/env python3
"""Dev tool (needs: pip install pillow).  Turns real phone screenshots into small WebP files.

  1. Put your PNG/JPG screenshots in  screens-source/   (any size, portrait)
  2. python tools/optimize_screens.py
  3. Files appear in src/assets/screens/ as screen-1.webp, screen-2.webp ... (540 px wide, ~40-90 KB each)
  4. In config.toml, update [[screenshots]]: file = "assets/screens/screen-1.webp", width, height (printed below), alt texts.
Tip: remove personal data (your music, notifications, clock/battery) from screenshots before using them."""
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "screens-source", ROOT / "src" / "assets" / "screens"
SRC.mkdir(exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
files = sorted(p for p in SRC.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))
if not files: print("No image found in", SRC)
for i, p in enumerate(files, 1):
    im = Image.open(p).convert("RGB")
    h = round(im.height * 540 / im.width)
    im = im.resize((540, h), Image.LANCZOS)
    dest = OUT / f"screen-{i}.webp"
    im.save(dest, "WEBP", quality=82, method=6)
    print(f"{p.name} -> {dest.name}  width=540 height={h}  {dest.stat().st_size // 1024} KB")
