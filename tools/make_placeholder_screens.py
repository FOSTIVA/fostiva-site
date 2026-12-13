#!/usr/bin/env python3
"""Dev tool. Writes 5 placeholder phone screenshots (SVG) into src/assets/screens/.
Replace them with real screenshots (see tools/optimize_screens.py) and update [[screenshots]] in config.toml."""
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent / "src" / "assets" / "screens"
OUT.mkdir(parents=True, exist_ok=True)
names = ["Library", "Now playing", "Speakers", "DJ", "Share"]
cols = [("#7C3AED", "#2563EB"), ("#FF1420", "#F59E0B"), ("#0EA5E9", "#06B6D4"), ("#EC4899", "#8B5CF6"), ("#10B981", "#0D9488")]
for i, (n, (a, b)) in enumerate(zip(names, cols), 1):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 1170" width="540" height="1170">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient></defs>
<rect width="540" height="1170" fill="#0A0A0A"/><rect x="40" y="120" width="460" height="460" rx="40" fill="url(#g)" opacity=".9"/>
<rect x="40" y="640" width="320" height="26" rx="13" fill="#F4F2ED"/><rect x="40" y="690" width="210" height="18" rx="9" fill="#AAAAAA"/>
<rect x="40" y="800" width="460" height="8" rx="4" fill="#2E2E2E"/><rect x="40" y="800" width="190" height="8" rx="4" fill="#FF1420"/>
<circle cx="270" cy="930" r="52" fill="#FF1420"/><path d="M252 905v50l42-25z" fill="#0A0A0A"/>
<text x="270" y="1080" font-family="sans-serif" font-size="30" text-anchor="middle" fill="#AAAAAA">Placeholder {i} - {n}</text></svg>
'''
    (OUT / f"screen-{i}.svg").write_text(svg, encoding="utf-8")
print("placeholders written to", OUT)
