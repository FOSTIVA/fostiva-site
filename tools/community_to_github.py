#!/usr/bin/env python3
"""Remplace Discord par GitHub Discussions dans le site Fostiva (config.toml + pages EN/FR).
Python 3.11+, aucune dépendance.

Usage :
    python community_to_github.py <racine du site>

  <racine du site> = le dossier qui contient build.py, config.toml et src/.

Garanties :
  - phase 1 : vérifie que CHAQUE phrase à remplacer existe exactement une fois ; sinon STOP, rien n'est écrit ;
  - phase 2 : copie chaque fichier modifié dans <racine>/review/ (suffixe .avant-discussions) puis le réécrit ;
  - garde les fins de ligne d'origine ; ne touche à aucun autre fichier ;
  - ne lance PAS le build : fais ensuite  python build.py
Le lien du forum reste désactivé (discussions_enabled = false) jusqu'au jour où le dépôt devient public.
"""
import re, shutil, sys
from pathlib import Path

C = "src/content"
# (fichier, ancien texte exact, nouveau texte). Chaque ancien texte doit apparaître UNE seule fois dans le fichier.
EDITS = [
    # ---------------------------------------------------------------- EN
    (f"{C}/en/privacy.html",
     "<p>If you join our community on Discord or GitHub, your account and what you post there are handled by that service under its own privacy policy, and we see what you post publicly. Do not share personal data in a public space. Joining is optional: you can always reach us by email.</p>",
     "<p>If you join our community on GitHub Discussions, your GitHub account and what you post there are handled by GitHub under its own privacy policy, and we see what you post publicly. Posts are public, can stay visible for a long time and can be indexed by search engines; you can edit or delete your own. Do not share personal data in a public space. Joining is optional: you can always reach us by email.</p>"),
    (f"{C}/en/privacy.html",
     "<p>GitHub (United States) hosts the website, and Discord, if you use it, is also based in the United States. Their transfers rely on the safeguards described in their own policies. The app itself transfers nothing.</p>",
     "<p>GitHub (United States) hosts the website and the community forum (GitHub Discussions). Its transfers rely on the safeguards described in its own policies. The app itself transfers nothing.</p>"),
    (f"{C}/en/privacy.html",
     "younger people should ask a parent to write on their behalf. Discord has its own minimum age.</p>",
     "younger people should ask a parent to write on their behalf. GitHub has its own minimum age.</p>"),
    (f"{C}/en/transparency.html",
     "<li><strong>Discord</strong>, if you choose to join our community there. It is a separate service with its own account and privacy policy. This site only links to it.</li>",
     "<li><strong>GitHub Discussions</strong>, if you choose to join our community there. It is a separate service run by GitHub, with its own account and privacy policy. This site only links to it.</li>"),
    (f"{C}/en/contribute.html",
     '<p class="muted">Community services such as Discord are separate platforms with their own accounts and privacy policies. Email works without any of that.</p>',
     '<p class="muted">The community forum on GitHub Discussions is a separate platform with its own account and privacy policy. Email works without any of that.</p>'),
    (f"{C}/en/get-involved.html",
     '<p class="muted">Community services such as Discord are separate platforms with their own accounts and privacy policies. Email works without any of that.</p>',
     '<p class="muted">The community forum on GitHub Discussions is a separate platform with its own account and privacy policy. Email works without any of that.</p>'),
    (f"{C}/en/terms.html",
     "<p>Links to other sites, for example Discord, GitHub or the third-party site opened by one button of the player, lead to services we do not control. Their own terms apply.</p>",
     "<p>Links to other sites, for example GitHub (including its Discussions forum) or the third-party site opened by one button of the player, lead to services we do not control. Their own terms apply.</p>"),
    # ---------------------------------------------------------------- FR
    (f"{C}/fr/privacy.html",
     "<p>Si vous rejoignez notre communauté sur Discord ou GitHub, votre compte et ce que vous y publiez sont traités par ce service selon sa propre politique de confidentialité, et nous voyons ce que vous publiez publiquement. Ne partagez pas de données personnelles dans un espace public. Rejoindre est facultatif : vous pouvez toujours nous joindre par email.</p>",
     "<p>Si vous rejoignez notre communauté sur GitHub Discussions, votre compte GitHub et ce que vous y publiez sont traités par GitHub selon sa propre politique de confidentialité, et nous voyons ce que vous publiez publiquement. Les messages sont publics, peuvent rester visibles longtemps et être référencés par les moteurs de recherche ; vous pouvez modifier ou supprimer les vôtres. Ne partagez pas de données personnelles dans un espace public. Rejoindre est facultatif : vous pouvez toujours nous joindre par email.</p>"),
    (f"{C}/fr/privacy.html",
     "<p>GitHub (États-Unis) héberge le site web, et Discord, si vous l'utilisez, est également établi aux États-Unis. Leurs transferts reposent sur les garanties décrites dans leurs propres politiques. L'application elle-même ne transfère rien.</p>",
     "<p>GitHub (États-Unis) héberge le site web et le forum de la communauté (GitHub Discussions). Ses transferts reposent sur les garanties décrites dans ses propres politiques. L'application elle-même ne transfère rien.</p>"),
    (f"{C}/fr/privacy.html",
     "les plus jeunes peuvent demander à un parent d'écrire pour elles. Discord a son propre âge minimal.</p>",
     "les plus jeunes peuvent demander à un parent d'écrire pour elles. GitHub a son propre âge minimal.</p>"),
    (f"{C}/fr/transparency.html",
     "<li><strong>Discord</strong>, si vous choisissez de rejoindre notre communauté là-bas. C'est un service distinct avec son propre compte et sa propre politique de confidentialité. Ce site ne fait que le lier.</li>",
     "<li><strong>GitHub Discussions</strong>, si vous choisissez de rejoindre notre communauté là-bas. C'est un service distinct géré par GitHub, avec son propre compte et sa propre politique de confidentialité. Ce site ne fait que le lier.</li>"),
    (f"{C}/fr/contribute.html",
     '<p class="muted">Les services communautaires comme Discord sont des plateformes distinctes avec leurs propres comptes et politiques de confidentialité. L\'email fonctionne sans rien de tout cela.</p>',
     '<p class="muted">Le forum de la communauté sur GitHub Discussions est une plateforme distincte, avec son propre compte et sa propre politique de confidentialité. L\'email fonctionne sans rien de tout cela.</p>'),
    (f"{C}/fr/get-involved.html",
     '<p class="muted">Les services communautaires comme Discord sont des plateformes distinctes avec leurs propres comptes et politiques de confidentialité. L\'email fonctionne sans rien de tout cela.</p>',
     '<p class="muted">Le forum de la communauté sur GitHub Discussions est une plateforme distincte, avec son propre compte et sa propre politique de confidentialité. L\'email fonctionne sans rien de tout cela.</p>'),
    (f"{C}/fr/terms.html",
     "<p>Les liens vers d'autres sites, par exemple Discord, GitHub ou le site tiers ouvert par un bouton du lecteur, mènent à des services que nous ne contrôlons pas. Leurs propres conditions s'appliquent.</p>",
     "<p>Les liens vers d'autres sites, par exemple GitHub (y compris son forum Discussions) ou le site tiers ouvert par un bouton du lecteur, mènent à des services que nous ne contrôlons pas. Leurs propres conditions s'appliquent.</p>"),
    # ---------------------------------------------------------------- config.toml
    ("config.toml",
     "#    Discord is a third-party service: it requires an account and has its own privacy policy.",
     "#    GitHub Discussions is a third-party service: it requires a GitHub account and has its own privacy policy."),
    ("config.toml",
     "#    Note: carnet-exploitation.md (24/11/2026) planned GitHub Discussions instead of a forum: your call.",
     "#    Decision 12/12/2026: GitHub Discussions is the community forum. Switch discussions_enabled to true ONLY on the day fostiva/fostiva becomes public (step 12)."),
    ("config.toml",
     '#    6. [community]     Discord / GitHub Discussions switches',
     '#    6. [community]     GitHub Discussions switch'),
    ("config.toml",
     'discussions_url      = "[[TODO: GitHub Discussions URL - Nicolas]]"',
     'discussions_url      = "https://github.com/fostiva/fostiva/discussions"'),
]
# Lignes de config.toml à supprimer entièrement (clés Discord, devenues inutiles).
DELETE_LINES = [
    ("config.toml", "discord_enabled      = true"),
    ("config.toml", 'discord_url          = "[[TODO: Discord invitation link - Nicolas]]"'),
]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    site = Path(sys.argv[1])
    texts, eols = {}, {}
    files = sorted({f for f, *_ in EDITS} | {f for f, _ in DELETE_LINES})
    for f in files:
        p = site / f
        if not p.is_file():
            sys.exit(f"STOP : fichier introuvable : {p}. Rien n'a été écrit.")
        with open(p, encoding="utf-8", newline="") as fh:
            raw = fh.read()
        texts[f] = raw
        eols[f] = "\r\n" if "\r\n" in raw else "\n"
    # phase 1 : tout vérifier
    for f, old, _ in EDITS:
        n = texts[f].count(old)
        if n != 1:
            sys.exit(f"STOP : dans {f}, la phrase suivante apparaît {n} fois (attendu : 1). Rien n'a été écrit.\n  {old[:110]}…")
    for f, line in DELETE_LINES:
        n = len(re.findall(r"(?m)^" + re.escape(line) + r"\r?$", texts[f]))
        if n != 1:
            sys.exit(f"STOP : dans {f}, la ligne « {line} » apparaît {n} fois (attendu : 1). Rien n'a été écrit.")
    # phase 2 : appliquer
    for f, old, new in EDITS:
        texts[f] = texts[f].replace(old, new)
    for f, line in DELETE_LINES:
        texts[f] = re.sub(r"(?m)^" + re.escape(line) + r"\r?\n", "", texts[f])
    backup = site / "review"
    backup.mkdir(exist_ok=True)
    for f in files:
        p = site / f
        shutil.copyfile(p, backup / (f.replace("/", "_") + ".avant-discussions"))
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(texts[f])
        print("OK", f)
    # contrôle final : plus aucune mention de Discord dans les sources
    reste = []
    for p in list((site / "src").rglob("*.html")) + [site / "config.toml"]:
        with open(p, encoding="utf-8", newline="") as fh:
            if re.search(r"discord", fh.read(), re.I):
                reste.append(str(p.relative_to(site)))
    print("Mentions de Discord restantes :", reste if reste else "aucune")
    print("Copies d'origine dans", backup)
    print("Suite : python build.py")


if __name__ == "__main__":
    main()
