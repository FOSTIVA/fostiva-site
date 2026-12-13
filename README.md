# Fostiva website

Static, bilingual (EN at `/`, FR at `/fr/`), no cookies, no third-party request, phone-first.
Needs **Python 3.11+** (nothing to install). Check with `python --version`.

## Everyday tasks

| I want to... | Do this |
|---|---|
| Change a colour, size, email, link, label, page title, menu | Edit **`config.toml`** (the only file with variables, with a table of contents on top) |
| Change the text of a page | `src/content/en/<page>.html` and `src/content/fr/<page>.html` |
| Rebuild | `python build.py` |
| Preview exactly like production | `python build.py --serve`, then open http://localhost:8000 |
| Preview by double-click | `python build.py --local`, then open `preview/index.html` |
| Publish | commit and push; GitHub Pages serves the **`docs/`** folder |

`docs/` is generated: never edit it by hand. `review/`, `preview/` and `screens-source/` are never committed (see `.gitignore`).
After every build read `review/build-report.md`: it lists external requests (must be 0), open `[[TODO]]`s, warnings and errors.

## Publishing a new app version (3 commands)

1. Upload the APK to GitHub Releases (tag `v1.0.1`, same file name).
2. `python tools/add_release.py path/to/fostiva-1.0.1.apk --version 1.0.1 --date 2027-01-15 --notes-en "Fixed X|Added Y" --notes-fr "Correction de X|Ajout de Y"`
   (computes the SHA-256 and adds the block at the top of the `[[releases]]` list in `config.toml`)
3. `python build.py`, then commit and push.

Download, Verify, Versions, the home page, JSON-LD and the Atom feed (`/feed.xml`, `/fr/feed.xml`) all update by themselves.
Also remember: bump `AppVersion.kt` in the Android project, and renew `security_txt.expires` in `config.toml` once a year.

## Replacing the placeholder screenshots

1. Put real screenshots (PNG/JPG, portrait) in `screens-source/`. Remove personal data, and use covers/music you have the right to show.
2. `pip install pillow` then `python tools/optimize_screens.py` (makes 540 px WebP files, about 40-90 KB each).
3. In `config.toml`, in the `[[screenshots]]` blocks: set `file = "assets/screens/screen-1.webp"`, the printed `width`/`height`, and real alt texts (EN and FR).

## What moves, and how to tune it

- **Margin ribbons** follow the scrolling (`--p`, set by `src/assets/enhance.js`); sizes and colours: `[palettes.*]` and `[fluid]` in `config.toml`, CSS in the "LIFE" block of `style.css`.
- **Feature map** (features page): nine areas around the logo, pure CSS. **Reveal on scroll**, **checkable install steps**, **floating download button** (`cta = false` on a page removes it), **QR code** on the download page (`python tools/make_qr.py`, needs `pip install segno`; the QR is generated once and committed).
- Everything is off with "reduce motion", and the site works without JavaScript.

## Checking search-engine readiness

`python build.py` already checks canonical, hreflang reciprocity, sitemap = indexable pages, JSON-LD validity, og:image files, thin content (see `review/build-report.md`, section "SEO checks").
Then, in Chrome: DevTools, Lighthouse, mobile, all four categories, on the **local** site (`python build.py --serve`).
Note: Lighthouse reports "robots.txt is not valid" on this site only because our strict CSP blocks the fetch Lighthouse makes from inside the page; with the CSP removed (`--local` build) the SEO score is 100. Search engines are not affected.
After publication: Google Search Console and Bing Webmaster Tools (verify with a DNS TXT record), submit `https://fostiva.com/sitemap.xml`, use "URL inspection" on the home page, test the JSON-LD at validator.schema.org and Google's Rich Results Test.

## Paths

Every link inside a page is relative to that page's folder, so the built folder works from `docs/`, from another folder, or from a sub-path.
Absolute URLs appear only in metadata that is never fetched (canonical, hreflang, Open Graph, JSON-LD, sitemap, feed) and always use `site.base_url`.
The 404 page is the only one with root-absolute paths (GitHub serves it from any depth).

## Logo changed in the Android project?

Copy the three XML files into `tools/android-source/` and run `python tools/android_to_svg.py --png` (needs `pip install cairosvg pillow`).

## Layout of the repository

```
config.toml            all variables
build.py               the generator (standard library only)
src/templates/base.html
src/content/en|fr/     one HTML text file per page
src/assets/            style.css, enhance.js (optional), logo SVG/PNG, screenshots
tools/                 add_release.py, optimize_screens.py, android_to_svg.py, make_placeholder_screens.py
docs/                  GENERATED site, served by GitHub Pages
```
