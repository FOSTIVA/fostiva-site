#!/usr/bin/env python3
"""
Dev-only tool (not needed to build the site).
Converts the Android vector drawables of the app (copied in tools/android-source/)
into the SVG files used by the site (src/assets/*.svg), and rasterises the icons.

    python tools/android_to_svg.py            # SVG only (stdlib)
    python tools/android_to_svg.py --png      # also PNG icons (needs: pip install cairosvg)

Run it again only if the logo changes in the Android project.
"""
import re, sys, xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "android-source"
OUT = ROOT / "src" / "assets"
A = "{http://schemas.android.com/apk/res/android}"

def paths_of(node, tf=""):
    """Yield (pathData, transform) for every <path>, applying nested <group> transforms."""
    for child in node:
        tag = child.tag.split('}')[-1]
        if tag == "group":
            sx = child.get(A + "scaleX", "1"); sy = child.get(A + "scaleY", "1")
            tx = child.get(A + "translateX", "0"); ty = child.get(A + "translateY", "0")
            t = f"translate({tx} {ty}) scale({sx} {sy})"
            yield from paths_of(child, (tf + " " + t).strip())
        elif tag == "path":
            yield child.get(A + "pathData"), tf

def bbox(d):
    nums = [float(n) for n in re.findall(r"-?\d+\.?\d*", d)]
    xs, ys = nums[0::2], nums[1::2]
    return min(xs), min(ys), max(xs), max(ys)

def svg_body(paths, cls=""):
    out = []
    for d, tf in paths:
        attr = f' transform="{tf}"' if tf else ""
        out.append(f'<path d="{d}"{attr}/>')
    return "".join(out)

def load(name):
    return list(paths_of(ET.parse(SRC / name).getroot()))

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    full = load("ic_fostiva_logo.xml")          # 888.11 x 415.31, big letters + small F O S T I V A
    word = load("ic_fostiva_wordmark.xml")      # F O S T I V A only (732 x 62)
    # The "Fo" mark = the 3 first paths of the launcher foreground's first group (same coordinates as the full logo)
    fg = ET.parse(SRC / "ic_launcher_foreground.xml").getroot()
    groups = [g for g in fg if g.tag.split('}')[-1] == "group"]
    mark = [(p.get(A + "pathData"), "") for p in groups[0] if p.tag.split('}')[-1] == "path"]
    x0, y0, x1, y1 = zip(*[bbox(d) for d, _ in mark])
    mx0, my0, mx1, my1 = min(x0), min(y0), max(x1), max(y1)
    mw, mh = mx1 - mx0, my1 - my0

    def write(name, vb, body, fill):
        (OUT / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" fill="{fill}">{body}</svg>\n', encoding="utf-8")

    # currentColor versions are inlined by build.py (colour follows CSS); standalone ones have explicit colours
    write("logo-full.svg", "0 0 888.11 415.31", svg_body(full), "#FF1420")
    write("logo-mark.svg", f"{mx0:.2f} {my0:.2f} {mw:.2f} {mh:.2f}", svg_body(mark), "#FF1420")
    write("wordmark.svg", "0 0 732 62", svg_body(word), "#FF1420")

    # Favicon / app-style icon: crimson square, white "Fo" mark centred (same look as the Android launcher icon)
    s = 0.62 * 100 / max(mw, mh)
    ox = (100 - mw * s) / 2 - mx0 * s; oy = (100 - mh * s) / 2 - my0 * s
    icon = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="22" fill="#FF1420"/>'
            f'<g fill="#FFFFFF" transform="translate({ox:.2f} {oy:.2f}) scale({s:.5f})">{svg_body(mark)}</g></svg>\n')
    (OUT / "favicon.svg").write_text(icon, encoding="utf-8")

    # Social card 1200x630: dark background, crimson full logo
    k = 560 / 888.11
    card = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630"><rect width="1200" height="630" fill="#0A0A0A"/>'
            f'<g fill="#FF1420" transform="translate({(1200-888.11*k)/2:.1f} {(630-415.31*k)/2:.1f}) scale({k:.5f})">{svg_body(full)}</g></svg>\n')
    (OUT / "og-image.svg").write_text(card, encoding="utf-8")
    print("SVG written to", OUT)
    print(f"mark bbox: {mx0:.1f},{my0:.1f} -> {mx1:.1f},{my1:.1f}")

    if "--png" in sys.argv:
        import cairosvg
        cairosvg.svg2png(url=str(OUT / "favicon.svg"), write_to=str(OUT / "apple-touch-icon.png"), output_width=180, output_height=180)
        cairosvg.svg2png(url=str(OUT / "favicon.svg"), write_to=str(OUT / "icon-192.png"), output_width=192, output_height=192)
        cairosvg.svg2png(url=str(OUT / "favicon.svg"), write_to=str(OUT / "icon-512.png"), output_width=512, output_height=512)
        cairosvg.svg2png(url=str(OUT / "og-image.svg"), write_to=str(OUT / "og-image.png"), output_width=1200, output_height=630)
        print("PNG icons written")

if __name__ == "__main__":
    main()
