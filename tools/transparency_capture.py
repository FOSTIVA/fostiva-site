#!/usr/bin/env python3
"""Met à jour la page Transparence (EN et FR) du site Fostiva avec le résultat des captures réseau
du 12 décembre 2026 et la permission RECEIVE_BOOT_COMPLETED.  Python 3.11+, aucune dépendance.

Usage :
    python transparency_capture.py <racine du site>

  <racine du site> = le dossier qui contient build.py, config.toml et src/.

Ce que fait le script, sur src/content/en/transparency.html et src/content/fr/transparency.html UNIQUEMENT :
  1. remplace l'encadré « vérification indépendante » (qui contenait un [[TODO]]) par le résultat daté ;
  2. ajoute la permission RECEIVE_BOOT_COMPLETED à la liste des permissions ;
  3. ajoute la section « Notre test réseau » (id="capture") avant « Vérifier par vous-même » ;
  4. complète l'étape « observer le trafic » de la liste de vérification.
Garanties : phase 1 = chaque phrase à remplacer doit exister exactement une fois, sinon STOP sans rien écrire ;
phase 2 = copie d'origine dans <racine>/review/ puis écriture ; fins de ligne conservées. Pas de build lancé.
"""
import re, shutil, sys
from pathlib import Path

EN = "src/content/en/transparency.html"
FR = "src/content/fr/transparency.html"

SECTION_EN = """<section aria-labelledby="capture">
  <h2 id="capture">Our network test</h2>
  <div class="prose">
    <p>On 12 December 2026 we recorded the network traffic of Fostiva 1.0.0, the same file offered for download, on an Android 16 phone with the free tool PCAPdroid. There were two sessions of about five minutes each. In the first we started the app, scanned the library, played music, ran the DJ analysis, looked for speakers, opened the settings, help and credits pages, and let the phone rest with the screen off. In the second we looked for speakers again, shared a song with another phone through a temporary Wi-Fi network, and let the phone rest again.</p>
    <h3>What we saw</h3>
    <ul>
      <li>Every address seen was a private address of a local network. None was an address on the Internet.</li>
      <li>When it looks for speakers, Fostiva tries to reach each address of your local network on port 1400, the port used by Sonos speakers: about 250 very short connection attempts in a fraction of a second. No Sonos speaker was available during the test.</li>
      <li>Android itself, not Fostiva, asked its network's DNS server whether it supports encrypted DNS (a request for the reserved name <code>_dns.resolver.arpa</code>). It appeared at the very start of each recording; in the second one, about two minutes before we used Fostiva.</li>
      <li>While sharing with another phone, a reverse name lookup for the other phone's local address was sent to the DNS server. It comes from the small web-server library that Fostiva uses (NanoHTTPD 2.3.1), which asks for the name of each device that connects. It reveals only a local address, but it is a request that leaves the phone, we did not intend it, and we plan to remove it in an upcoming version.</li>
    </ul>
    <h3>What this test cannot show</h3>
    <ul>
      <li>The tool sees only what the phone sends through its own virtual connection. It does not see multicast announcements, Wi-Fi Direct, NFC, Bluetooth, or connections that come in to the phone. The content of a phone-to-phone transfer is therefore not covered.</li>
      <li>The sessions were short and used a single phone. We did not test with a speaker, nor with every Android version.</li>
      <li>We keep the capture files. They contain addresses from the tester's home network, so we publish this summary instead of the raw files.</li>
    </ul>
    <p>You can repeat the test yourself: see the next section.</p>
  </div>
</section>

<section aria-labelledby="check">"""

SECTION_FR = """<section aria-labelledby="capture">
  <h2 id="capture">Notre test réseau</h2>
  <div class="prose">
    <p>Le 12 décembre 2026, nous avons enregistré le trafic réseau de Fostiva 1.0.0, le fichier même proposé au téléchargement, sur un téléphone Android 16 avec l'outil gratuit PCAPdroid. Il y a eu deux séances d'environ cinq minutes chacune. Dans la première, nous avons démarré l'application, analysé la bibliothèque, lu de la musique, lancé l'analyse du DJ, cherché des enceintes, ouvert les pages des réglages, de l'aide et des crédits, puis laissé le téléphone au repos, écran éteint. Dans la seconde, nous avons de nouveau cherché des enceintes, partagé un morceau avec un autre téléphone par un réseau Wi-Fi temporaire, puis laissé le téléphone au repos.</p>
    <h3>Ce que nous avons vu</h3>
    <ul>
      <li>Toutes les adresses observées étaient des adresses privées d'un réseau local. Aucune n'était une adresse sur Internet.</li>
      <li>Quand elle cherche des enceintes, Fostiva essaie de joindre chaque adresse de votre réseau local sur le port 1400, celui des enceintes Sonos : environ 250 tentatives de connexion très courtes en une fraction de seconde. Aucune enceinte Sonos n'était disponible pendant le test.</li>
      <li>Android lui-même, et non Fostiva, a demandé au serveur DNS de son réseau s'il prend en charge le DNS chiffré (une requête pour le nom réservé <code>_dns.resolver.arpa</code>). Elle est apparue tout au début de chaque enregistrement ; dans le second, environ deux minutes avant que nous utilisions Fostiva.</li>
      <li>Pendant le partage avec un autre téléphone, une recherche inverse du nom de l'adresse locale de l'autre téléphone a été envoyée au serveur DNS. Elle vient de la petite bibliothèque de serveur web utilisée par Fostiva (NanoHTTPD 2.3.1), qui demande le nom de chaque appareil qui se connecte. Elle ne révèle qu'une adresse locale, mais c'est une requête qui quitte le téléphone, nous ne l'avions pas voulue, et nous prévoyons de la supprimer dans une prochaine version.</li>
    </ul>
    <h3>Ce que ce test ne montre pas</h3>
    <ul>
      <li>L'outil ne voit que ce que le téléphone envoie par sa propre connexion virtuelle. Il ne voit ni les annonces multicast, ni le Wi-Fi Direct, ni le NFC, ni le Bluetooth, ni les connexions qui arrivent vers le téléphone. Le contenu d'un transfert entre deux téléphones n'est donc pas couvert.</li>
      <li>Les séances étaient courtes et n'ont utilisé qu'un seul téléphone. Nous n'avons pas testé avec une enceinte, ni avec toutes les versions d'Android.</li>
      <li>Nous conservons les fichiers de capture. Ils contiennent des adresses du réseau domestique du testeur : nous publions donc ce résumé plutôt que les fichiers bruts.</li>
    </ul>
    <p>Vous pouvez refaire le test vous-même : voir la section suivante.</p>
  </div>
</section>

<section aria-labelledby="check">"""

EDITS = [
    # ---------------------------------------------------------------- EN
    (EN,
     '<div class="note warn"><p><strong>Independent verification:</strong> a network traffic capture of the release build is planned before publication. Result: [[TODO: result of the traffic capture of the release APK - Nicolas]]</p></div>',
     '<div class="note"><p><strong>Independent verification (12 December 2026):</strong> we recorded the network traffic of Fostiva 1.0.0 on a phone, in two sessions of about five minutes. Every address seen was on a local network; none was on the Internet. The details, including what this test cannot see, are in <a href="#capture">Our network test</a>.</p></div>'),
    (EN,
     "<span>To keep the music going with the screen off and to finish a sharing in progress. Needed by any music player.</span></li>",
     "<span>To keep the music going with the screen off and to finish a sharing in progress. Needed by any music player.</span></li>\n"
     "    <li><strong>Scheduled background tasks</strong><div class=\"codes\"><code>RECEIVE_BOOT_COMPLETED</code></div><span>Added by Android's WorkManager library, which Fostiva uses to schedule background work such as the DJ analysis. It lets that work resume after the phone restarts.</span></li>"),
    (EN, '<section aria-labelledby="check">', SECTION_EN),
    (EN,
     "<li>Watch the traffic with a tool such as PCAPdroid: only addresses of your own local network should appear.</li>",
     "<li>Watch the traffic with a tool such as PCAPdroid: only addresses of your own local network should appear. Android's own name-lookup requests may show up too (see Our network test above).</li>"),
    # ---------------------------------------------------------------- FR
    (FR,
     '<div class="note warn"><p><strong>Vérification indépendante :</strong> une capture du trafic réseau de la version de production est prévue avant publication. Résultat : [[TODO: résultat de la capture de trafic de l\'APK de production - Nicolas]]</p></div>',
     '<div class="note"><p><strong>Vérification indépendante (12 décembre 2026) :</strong> nous avons enregistré le trafic réseau de Fostiva 1.0.0 sur un téléphone, en deux séances d\'environ cinq minutes. Toutes les adresses observées étaient sur un réseau local ; aucune n\'était sur Internet. Les détails, y compris ce que ce test ne peut pas voir, sont dans <a href="#capture">Notre test réseau</a>.</p></div>'),
    (FR,
     "<span>Pour continuer la musique écran éteint et terminer un partage en cours. Nécessaire à tout lecteur de musique.</span></li>",
     "<span>Pour continuer la musique écran éteint et terminer un partage en cours. Nécessaire à tout lecteur de musique.</span></li>\n"
     "    <li><strong>Tâches de fond planifiées</strong><div class=\"codes\"><code>RECEIVE_BOOT_COMPLETED</code></div><span>Ajoutée par la bibliothèque WorkManager d'Android, que Fostiva utilise pour planifier des tâches de fond comme l'analyse du DJ. Elle permet à ces tâches de reprendre après un redémarrage du téléphone.</span></li>"),
    (FR, '<section aria-labelledby="check">', SECTION_FR),
    (FR,
     "<li>Observez le trafic avec un outil comme PCAPdroid : seules des adresses de votre propre réseau local doivent apparaître.</li>",
     "<li>Observez le trafic avec un outil comme PCAPdroid : seules des adresses de votre propre réseau local doivent apparaître. Des requêtes de résolution de noms d'Android lui-même peuvent aussi s'afficher (voir Notre test réseau ci-dessus).</li>"),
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
        shutil.copyfile(p, backup / (f.replace("/", "_") + ".avant-capture"))
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(texts[f])
        print("OK", f)
    for f in files:
        if "[[TODO" in texts[f]:
            print("Attention : il reste un [[TODO]] dans", f)
    print("Copies d'origine dans", backup)
    print("Suite : python build.py")


if __name__ == "__main__":
    main()
