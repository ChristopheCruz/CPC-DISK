"""gen_site.py : le site web (docs/), en anglais, français et espagnol.

    python scripts/gen_site.py                      les pages (rien à installer)
    python scripts/gen_site.py --images             aussi l'image de partage et les icônes (Pillow)
    python scripts/gen_site.py --voisins <dossier>  aussi les images des projets voisins (dossier où CPC-Wave est cloné)

Une page par langue, écrite ici dans les trois langues au même endroit, par
tr(français, anglais, espagnol).  Les noms des boutons viennent de cpc_dsk/i18n.py, le
numéro de version de cpc_dsk/__init__.py, les captures de scripts/captures.py.

**Pour une nouvelle version** : changer __version__, relancer ce script, et publier la
release avant les pages (les liens de téléchargement portent le numéro de version).
tests/test_site.py vérifie que les pages sont à jour.

GitHub Pages sert le dossier docs/ : le site est en ligne quelques minutes après.
"""
import html
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, "docs")
sys.path.insert(0, ROOT)
from cpc_dsk import __version__ as VERSION  # noqa: E402
from cpc_dsk.i18n import TR  # noqa: E402

BASE = "https://cpc-disk.slr-ai.com/"                       # l'adresse du site (et docs/CNAME)
GH = "https://github.com/ChristopheCruz/CPC-DISK"
FICHIER = GH + "/blob/HEAD/"                                 # voir un fichier du dépôt
RELEASES = GH + "/releases"
WINDOWS = "cpc-dsk-gui-%s-windows-x64.exe" % VERSION
LINUX = "cpc-dsk-gui-%s-linux-x64" % VERSION
HXC = "https://hxc2001.com/docs/gotek_hxc_firmware/pages/download.html"

PAGES = {"en": "index.html", "fr": "fr/index.html", "es": "es/index.html"}
README = {"en": "README.md", "fr": "README.fr.md", "es": "README.md"}
LOCALES = {"en": "en_US", "fr": "fr_FR", "es": "es_ES"}
NOMS = {"en": "English", "fr": "Français", "es": "Español"}
FIN = {"en": "-en", "fr": "", "es": "-es"}                   # docs/screenshot.png est en français
L = "fr"                                                     # langue en cours


# --- les textes -------------------------------------------------------------------------------
def tr(fr, en, es):
    """Le texte dans la langue en cours, avec ses espaces insécables."""
    return typo({"fr": fr, "en": en, "es": es}[L])


def typo(s):
    out, code = [], 0
    for bout in re.split(r"(<[^>]+>)", s):
        if bout.startswith("<"):
            if re.match(r"<(code|pre|kbd)\b", bout):
                code += 1
            elif re.match(r"</(code|pre|kbd)>", bout):
                code -= 1
        elif not code:
            bout = re.sub(r"(?<=\w)'(?=\w)", "’", bout)
            if L == "fr":
                bout = re.sub(r" ([:;?!»])", "\u00a0\\1", bout).replace("« ", "«\u00a0")
            bout = re.sub(r"(\d) (Mo|MB|bits|Ko|KB)(?![\w])", "\\1\u00a0\\2", bout)
        out.append(bout)
    return "".join(out)


def bouton(cle):
    """Le nom d'un bouton, tel que l'application l'affiche."""
    return "<strong>%s</strong>" % typo(TR[L][cle])


def E(s):
    """Pour un attribut."""
    return html.escape(html.unescape(re.sub(r"<[^>]+>", "", s)), quote=True)


def taille(image):
    """(largeur, hauteur) d'un PNG de docs/."""
    with open(os.path.join(DOCS, image), "rb") as fh:
        return struct.unpack(">II", fh.read(24)[16:24])


def telecharger(fichier):
    return "%s/download/v%s/%s" % (RELEASES, VERSION, fichier)


# --- les morceaux de page ------------------------------------------------------------------------
def lien(url, texte):
    return '<a href="%s">%s</a>' % (url, texte)


def table(tetes, lignes):
    th = "".join('<th scope="col">%s</th>' % t for t in tetes)
    corps = "".join("<tr>" + "".join('<td data-label="%s" class="wrapok">%s</td>' % (E(t), c)
                                     for t, c in zip(tetes, li)) + "</tr>\n" for li in lignes)
    return ('<div class="table-wrap"><table>\n<thead><tr>%s</tr></thead>\n<tbody>\n%s</tbody></table></div>\n' % (th, corps))


def section(sid, titre, corps):
    return ('<section id="%s" aria-labelledby="%s-h">\n<div class="wrap">\n<h2 id="%s-h">%s</h2>\n%s</div>\n</section>\n\n'
            % (sid, sid, sid, titre, corps))


def etapes(*lignes):
    return '<ol class="steps">\n' + "".join("<li>%s</li>\n" % li for li in lignes) + "</ol>\n"


def liste(*lignes):
    return "<ul>\n" + "".join("<li>%s</li>\n" % li for li in lignes) + "</ul>\n"


def note(texte):
    return '<div class="callout"><p>%s</p></div>\n' % texte


def ecran(p, nom, alt, titre="", texte="", tot=False, net=False):
    """Une capture de docs/, dans son cadre.  Un clic l'ouvre en grand, sauf si elle est nette à sa taille."""
    image = "screenshot%s%s.png" % (nom and "-" + nom, FIN[L])
    img = ('<img src="%s%s" width="%d" height="%d" alt="%s"%s decoding="async">'
           % ((p, image) + taille(image) + (E(alt), ' fetchpriority="high"' if tot else ' loading="lazy"')))
    if not net:
        img = '<a href="%s%s" title="%s">%s</a>' % (p, image, E(tr("Agrandir", "Enlarge", "Ampliar")), img)
    legende = "<figcaption><strong>%s</strong>%s</figcaption>" % (titre, texte) if titre else ""
    return '<figure class="crt-fig"><div class="crt%s">%s</div>%s</figure>\n' % (" net" if net else "", img, legende)


def rangee(figure, titre, texte, points, inverse=False):
    """Une fonction : la capture d'un côté, ce qu'elle montre de l'autre."""
    return ('<div class="rangee%s">\n%s<div>\n<h3>%s</h3>\n<p>%s</p>\n%s</div>\n</div>\n'
            % (" inverse" if inverse else "", figure, titre, texte, liste(*points)))


def projets():
    """[(nom, image, adresse, dépôt, rôle en trois mots, une phrase, texte de l'image)]"""
    ailleurs = {"en": "", "fr": "fr/", "es": "es/"}[L]
    return [
        ("SEQ-16", "seq16-" + L, "https://seq16.slr-ai.com/" + ailleurs, "https://github.com/ChristopheCruz/CPC-SEQ-16",
         tr("le séquenceur chiptune", "the chiptune sequencer", "el secuenciador chiptune"),
         tr("Un séquenceur chiptune à quatre voix, pour composer sur le CPC. Ses disquettes et ses banques de sons s'ouvrent dans CPC DISK.",
            "A 4-voice chiptune sequencer, to compose on the CPC. Its disks and sound banks open in CPC DISK.",
            "Un secuenciador chiptune de cuatro voces, para componer en el CPC. Sus disquetes y sus bancos de sonidos se abren en CPC DISK."),
         tr("L'écran de SEQ-16 : un motif de seize pas, sur quatre voix", "The SEQ-16 screen: a sixteen-step pattern, on four voices",
            "La pantalla de SEQ-16: un patrón de dieciséis pasos, en cuatro voces")),
        ("CPC-Wave", "cpc-wave-" + L, "https://cpc-wave.slr-ai.com/" + ailleurs, "https://github.com/ChristopheCruz/CPC-Wave",
         tr("le synthé à tables d'ondes", "the wavetable synth", "el sintetizador de tablas de ondas"),
         tr("Un synthé à tables d'ondes calculé en direct par le CPC : 112 sons, un éditeur à l'écran et des accords de trois notes.",
            "A wavetable synth computed live by the CPC: 112 sounds, an on-screen editor and three-note chords.",
            "Un sintetizador de tablas de ondas calculado en directo por el CPC: 112 sonidos, un editor en pantalla y acordes de tres notas."),
         tr("L'écran de CPC-Wave : la liste des sons, les ondes et un piano", "The CPC-Wave screen: the list of sounds, the waves and a piano",
            "La pantalla de CPC-Wave: la lista de sonidos, las ondas y un piano")),
        ("CPC-MIDI", "cpc-midi", "https://cpc-midi.slr-ai.com/" + ailleurs, "https://github.com/ChristopheCruz/CPC-MIDI",
         tr("l'interface MIDI", "the MIDI interface", "la interfaz MIDI"),
         tr("Un petit montage pour jouer de la puce sonore du CPC au clavier MIDI, avec les schémas, un tutoriel et 24 sons chiptune.",
            "A small build to play the CPC's sound chip from a MIDI keyboard, with diagrams, a tutorial and 24 chiptune sounds.",
            "Un pequeño montaje para tocar el chip de sonido del CPC con un teclado MIDI, con esquemas, un tutorial y 24 sonidos chiptune."),
         tr("L'image de CPC-MIDI : un soleil en forme de prise MIDI, au-dessus d'un clavier de piano", "The CPC-MIDI picture: a sun shaped like a MIDI socket, above a piano keyboard",
            "La imagen de CPC-MIDI: un sol con forma de conector MIDI, sobre un teclado de piano")),
    ]


def cartes_projets(p):
    """Une carte par projet : toute la carte mène au site, avec un lien vers le code dessous."""
    c = ""
    for nom, image, url, depot, _, phrase, alt in projets():
        f = "assets/img/voisins/%s.png" % image
        c += ('<li class="card"><img src="%s%s" width="%d" height="%d" alt="%s" loading="lazy" decoding="async">\n<h3><a href="%s">%s</a></h3>\n<p>%s</p>\n'
              '<p class="liens"><span class="aller" aria-hidden="true">%s</span> %s</p></li>\n'
              % ((p, f) + taille(f) + (E(alt), url, nom, phrase, tr("Voir le site", "Visit the site", "Ver la web"), lien(depot, tr("Le code", "The code", "El código")))))
    return '<ul class="grid projets">\n' + c + "</ul>\n"


# --- la page ------------------------------------------------------------------------------------------
def contenu(p):
    c = """<section class="hero" aria-labelledby="top-title">
<div class="wrap hero-grid">
<div>
<p class="tag">%s</p>
<h1 id="top-title">CPC DISK</h1>
<p class="lead">%s</p>
<p>%s</p>
<div class="actions">
<a class="btn" href="%s">Windows<small>%s</small></a>
<a class="btn ghost" href="%s">Linux<small>%s</small></a>
</div>
<p class="ready" role="img" aria-label="%s">Ready<br>CAT<br><span class="cursor"></span></p>
</div>
%s</div>
</section>

""" % (tr("POUR WINDOWS ET LINUX", "FOR WINDOWS AND LINUX", "PARA WINDOWS Y LINUX"),
       tr("Les disquettes de ton Amstrad CPC, ouvertes sur ton PC.", "Your Amstrad CPC disks, open on your PC.", "Los disquetes de tu Amstrad CPC, abiertos en tu PC."),
       tr("Un éditeur d'images <code>.dsk</code> qui ressemble à un écran de CPC. Il montre les fichiers d'une disquette, en ajoute, en extrait, et prépare la clé USB d'un Gotek. Gratuit et open source.",
          "A <code>.dsk</code> image editor that looks like a CPC screen. It shows the files of a disk, adds and extracts them, and prepares the USB stick of a Gotek. Free and open source.",
          "Un editor de imágenes <code>.dsk</code> que parece una pantalla de CPC. Muestra los archivos de un disquete, los añade, los extrae y prepara la memoria USB de un Gotek. Gratis y de código abierto."),
       telecharger(WINDOWS), tr("rien à installer", "nothing to install", "sin instalar nada"),
       telecharger(LINUX), tr("un seul fichier", "a single file", "un solo archivo"),
       E(tr("Sur le CPC, CAT affiche les fichiers de la disquette", "On the CPC, CAT lists the files of the disk", "En el CPC, CAT muestra los archivos del disquete")),
       ecran(p, "monitors", tr("La fenêtre de CPC DISK, moitié en couleur, moitié en vert : les fichiers d'une disquette à gauche, le contenu de l'un d'eux à droite",
                               "The CPC DISK window, half in color, half in green: the files of a disk on the left, the content of one of them on the right",
                               "La ventana de CPC DISK, mitad en color, mitad en verde: los archivos de un disquete a la izquierda, el contenido de uno de ellos a la derecha"),
             tr("Moniteur couleur ou vert", "Color or green monitor", "Monitor en color o verde"),
             tr("La touche F3 passe de l'un à l'autre.", "The F3 key switches between the two.", "La tecla F3 cambia de uno a otro."), tot=True))

    # ce qu'il sait faire : les trois onglets de l'application
    c += section("features", tr("Ce qu'il sait faire", "What it can do", "Lo que sabe hacer"),
        rangee(ecran(p, "", tr("L'onglet Disquette : onze fichiers, et le contenu du premier, un programme BASIC, en hexadécimal et en texte",
                               "The Disk tab: eleven files, and the content of the first one, a BASIC program, in hexadecimal and as text",
                               "La pestaña Disquete: once archivos, y el contenido del primero, un programa BASIC, en hexadecimal y como texto")),
               tr("Les fichiers d'une disquette", "The files of a disk", "Los archivos de un disquete"),
               tr("La liste est celle que lit le CPC : nom, type, longueur et adresse.", "The list is the one the CPC reads: name, type, length and address.",
                  "La lista es la que lee el CPC: nombre, tipo, longitud y dirección."),
               (tr("Ajoute un fichier du PC, avec ou sans en-tête AMSDOS. Extrais ou supprime ceux de la disquette.", "Add a file from the PC, with or without an AMSDOS header. Extract or delete the ones on the disk.",
                   "Añade un archivo del PC, con o sin cabecera AMSDOS. Extrae o elimina los del disquete."),
                tr("Lis le contenu d'un fichier ou d'un secteur, en hexadécimal et en texte.", "Read the content of a file or a sector, in hexadecimal and as text.",
                   "Lee el contenido de un archivo o de un sector, en hexadecimal y como texto."),
                tr("Crée une disquette vierge, ou un disque CP/M 2.2 amorçable.", "Create a blank disk, or a bootable CP/M 2.2 disk.",
                   "Crea un disquete vacío, o un disco de arranque CP/M 2.2."))) +
        rangee(ecran(p, "gotek", tr("L'onglet Gotek : la liste des disquettes, leur nom sur la clé USB et les boutons pour la préparer",
                                    "The Gotek tab: the list of disks, their names on the USB stick and the buttons that prepare it",
                                    "La pestaña Gotek: la lista de disquetes, su nombre en la memoria USB y los botones para prepararla")),
               tr("La clé USB d'un Gotek", "The USB stick of a Gotek", "La memoria USB de un Gotek"),
               tr("Un Gotek remplace le lecteur de disquettes du CPC : il lit des images sur une clé USB.", "A Gotek replaces the CPC's disk drive: it reads disk images from a USB stick.",
                  "Un Gotek sustituye a la disquetera del CPC: lee imágenes de disquete desde una memoria USB."),
               (tr("Mets tes disquettes dans l'ordre. Elles sont copiées avec un nom numéroté, que tu peux changer.", "Put your disks in order. They are copied with numbered names, which you can change.",
                   "Ordena tus disquetes. Se copian con nombres numerados, que puedes cambiar."),
                tr("Pour le firmware HxC, le sélecteur de fichiers et les images <code>.dsk</code> sont copiés ensemble.", "For the HxC firmware, the file selector and the <code>.dsk</code> images are copied together.",
                   "Para el firmware HxC, el selector de archivos y las imágenes <code>.dsk</code> se copian juntos."),
                tr("Tu peux aussi créer une image complète de la clé, à écrire avec Rufus ou balenaEtcher.", "You can also make a full image of the stick, to write with Rufus or balenaEtcher.",
                   "También puedes crear una imagen completa de la memoria USB, para escribirla con Rufus o balenaEtcher.")), inverse=True) +
        rangee(ecran(p, "samples", tr("L'onglet Samples : neuf sons de batterie, leurs réglages, l'onde d'origine et le rendu du CPC",
                                      "The Samples tab: nine drum sounds, their settings, the original wave and the CPC rendering",
                                      "La pestaña Samples: nueve sonidos de batería, sus ajustes, la onda original y el resultado del CPC")),
               tr("Des sons pour SEQ-16", "Sounds for SEQ-16", "Sonidos para SEQ-16"),
               tr("%s est un séquenceur pour CPC. Il joue des sons enregistrés, rangés dans des banques <code>.SMP</code>.", "%s is a sequencer for the CPC. It plays recorded sounds, stored in <code>.SMP</code> banks.",
                  "%s es un secuenciador para el CPC. Toca sonidos grabados, guardados en bancos <code>.SMP</code>.") % lien(projets()[0][2], "SEQ-16"),
               (tr("Jusqu'à 16 fichiers WAV deviennent une banque.", "Up to 16 WAV files become one bank.", "Hasta 16 archivos WAV se convierten en un banco."),
                tr("Écoute le son d'origine, puis celui que jouera le CPC. Les deux ondes sont dessinées.", "Listen to the original sound, then to what the CPC will play. Both waves are drawn.",
                   "Escucha el sonido original y luego el que tocará el CPC. Se dibujan las dos ondas."),
                tr("Une jauge montre la place prise dans la mémoire du CPC.", "A gauge shows the space used in the CPC's memory.", "Un indicador muestra el espacio ocupado en la memoria del CPC."),
                tr("Un bouton ajoute la banque à ta disquette.", "One button adds the bank to your disk.", "Un botón añade el banco a tu disquete."))) +
        rangee(ecran(p, "map", tr("La carte des 360 secteurs d'une disquette, en trois couleurs", "The map of the 360 sectors of a disk, in three colors", "El mapa de los 360 sectores de un disquete, en tres colores"), net=True),
               tr("Et aussi", "And also", "Y además"),
               tr("La carte des secteurs montre la place libre, la place occupée et les secteurs du fichier choisi. Clique sur l'un d'eux pour voir son contenu.",
                  "The sector map shows the free space, the used space and the sectors of the selected file. Click one to see its content.",
                  "El mapa de sectores muestra el espacio libre, el ocupado y los sectores del archivo elegido. Haz clic en uno para ver su contenido."),
               (tr("Interface en français, en anglais et en espagnol.", "Interface in English, French and Spanish.", "Interfaz en español, en inglés y en francés."),
                tr("Sous Windows, glisse tes fichiers sur la fenêtre.", "On Windows, drop your files onto the window.", "En Windows, arrastra tus archivos a la ventana."),
                tr("%s, pour les scripts.", "%s, for scripts.", "%s, para los scripts.") % lien("#dev", tr("Une version en ligne de commande", "A command-line version", "Una versión de línea de comandos"))),
               inverse=True))

    # commencer
    c += section("start", tr("Commencer", "Get started", "Empezar"),
        '<div class="split">\n<div>\n<h3>%s</h3>\n' % tr("Changer les fichiers d'une disquette", "Change the files of a disk", "Cambiar los archivos de un disquete") +
        etapes(
            tr("Clique sur %s et choisis une image <code>.dsk</code>, ou sur %s pour une disquette vierge.", "Click %s and pick a <code>.dsk</code> image, or %s for a blank disk.",
               "Haz clic en %s y elige una imagen <code>.dsk</code>, o en %s para un disquete vacío.") % (bouton("btn_open"), bouton("btn_new")),
            tr("Choisis un fichier dans la liste : son contenu s'affiche à droite.", "Pick a file in the list: its content appears on the right.", "Elige un archivo de la lista: su contenido aparece a la derecha."),
            tr("Clique sur %s, %s ou %s.", "Click %s, %s or %s.", "Haz clic en %s, %s o %s.") % (bouton("btn_add"), bouton("btn_extract"), bouton("btn_delete"))) +
        note(tr("<strong>La disquette est enregistrée après chaque changement.</strong> Travaille sur une copie si tu veux garder l'original.",
                "<strong>The disk is saved after every change.</strong> Work on a copy if you want to keep the original.",
                "<strong>El disquete se guarda después de cada cambio.</strong> Trabaja con una copia si quieres conservar el original.")) +
        '</div>\n<div>\n<h3 id="gotek">%s</h3>\n' % tr("Préparer la clé d'un Gotek", "Prepare the stick of a Gotek", "Preparar la memoria USB de un Gotek") +
        etapes(
            tr("Dans l'onglet <strong>Gotek USB</strong> (<kbd class=\"fn\">F2</kbd>), clique sur %s et choisis tes disquettes.", "In the <strong>Gotek USB</strong> tab (<kbd class=\"fn\">F2</kbd>), click %s and pick your disks.",
               "En la pestaña <strong>Gotek USB</strong> (<kbd class=\"fn\">F2</kbd>), haz clic en %s y elige tus disquetes.") % bouton("btn_add"),
            tr("Clique sur %s et choisis la clé USB, puis sur %s.", "Click %s and pick the USB stick, then %s.", "Haz clic en %s y elige la memoria USB, y luego en %s.") % (bouton("btn_choose"), bouton("btn_gen")),
            tr("<strong>Ton Gotek a le firmware HxC ?</strong> Utilise plutôt %s, avec les fichiers de HxC2001. Ils ne sont pas fournis : prends %s, et mets <code>AUTOBOOT.HFE</code> et <code>HXCSDFE.CFG</code> dans un dossier <code>HXC</code>, à côté du programme.",
               "<strong>Does your Gotek have the HxC firmware?</strong> Use %s instead, with the HxC2001 files. They are not included: get %s, and put <code>AUTOBOOT.HFE</code> and <code>HXCSDFE.CFG</code> in a folder named <code>HXC</code>, next to the program.",
               "<strong>¿Tu Gotek tiene el firmware HxC?</strong> Usa mejor %s, con los archivos de HxC2001. No se incluyen: descarga %s y pon <code>AUTOBOOT.HFE</code> y <code>HXCSDFE.CFG</code> en una carpeta <code>HXC</code>, junto al programa.")
            % (bouton("btn_hxc_prepare"), lien(HXC, tr("l'archive officielle", "the official archive", "el archivo oficial")))) +
        note(tr("<strong>Avec le firmware HxC, donne un nouveau nom à chaque disquette modifiée.</strong> Sinon, le chargement peut échouer : %s.",
                "<strong>With the HxC firmware, give every modified disk a new name.</strong> Otherwise loading may fail: %s.",
                "<strong>Con el firmware HxC, da un nombre nuevo a cada disquete modificado.</strong> Si no, la carga puede fallar: %s.")
             % lien({"en": "https://cpc-wave.slr-ai.com/guide.html#gotek", "fr": "https://cpc-wave.slr-ai.com/fr/guide.html#gotek", "es": "https://cpc-wave.slr-ai.com/es/guia.html#gotek"}[L],
                    tr("voici pourquoi", "here is why", "este es el motivo"))) +
        "</div>\n</div>\n")

    # télécharger
    c += section("download", tr("Télécharger", "Download", "Descargar"),
        table((tr("Fichier", "File", "Archivo"), tr("Pour", "For", "Para")),
              [("<strong>%s</strong>" % lien(telecharger(WINDOWS), WINDOWS),
                tr("Windows 10 ou 11. Un seul fichier de 12 Mo, sans rien à installer.", "Windows 10 or 11. A single 12 MB file, with nothing to install.", "Windows 10 u 11. Un solo archivo de 12 MB, sin instalar nada.")),
               ("<strong>%s</strong>" % lien(telecharger(LINUX), LINUX),
                tr("Linux 64 bits. Rends le fichier exécutable (<code>chmod +x</code>), puis lance-le. Pour les lettres en pixels, installe aussi %s.",
                   "64-bit Linux. Make the file executable (<code>chmod +x</code>), then run it. For the pixel letters, also install %s.",
                   "Linux de 64 bits. Haz el archivo ejecutable (<code>chmod +x</code>) y ábrelo. Para las letras en píxeles, instala también %s.")
                % lien(GH + "/tree/HEAD/cpc_dsk/fonts", tr("ces deux polices", "these two fonts", "estas dos fuentes"))),
               (lien("#dev", tr("Le code source", "The source code", "El código fuente")),
                tr("Tout ordinateur avec Python 3.9 ou plus récent. Aucune autre dépendance.", "Any computer with Python 3.9 or newer. No other dependency.", "Cualquier ordenador con Python 3.9 o más reciente. Sin otras dependencias."))]) +
        note(tr("<strong>Windows peut afficher un avertissement au premier lancement</strong>, car le programme n'est pas signé. Clique sur « Informations complémentaires », puis sur « Exécuter quand même ».",
                "<strong>Windows may show a warning the first time</strong>, because the program is not signed. Click “More info”, then “Run anyway”.",
                "<strong>Windows puede mostrar un aviso la primera vez</strong>, porque el programa no está firmado. Haz clic en «Más información» y luego en «Ejecutar de todas formas».")) +
        "<p>%s</p>\n" % tr("%s, avec leurs nouveautés et des disquettes d'exemple, sont sur GitHub.", "%s, with what's new and some example disks, are on GitHub.", "%s, con sus novedades y unos disquetes de ejemplo, están en GitHub.")
        % lien(RELEASES, tr("Toutes les versions", "All the versions", "Todas las versiones")))

    # raccourcis, Python et ligne de commande
    jeu = {"en": "game", "fr": "jeu", "es": "juego"}[L]

    def touches(*t):
        return " ".join('<kbd%s>%s</kbd>' % (' class="fn"' if re.match(r"F\d$", x) else "", x) for x in t)
    c += section("keys", tr("Raccourcis et ligne de commande", "Shortcuts and command line", "Atajos y línea de comandos"),
        '<div class="split">\n<div>\n' +
        table((tr("Touche", "Key", "Tecla"), tr("Action", "Action", "Acción")), [
            (touches("F1", "F2"), tr("onglet Disquette, onglet Gotek", "Disk tab, Gotek tab", "pestaña Disquete, pestaña Gotek")),
            (touches("F3"), tr("moniteur couleur ou vert", "color or green monitor", "monitor en color o verde")),
            (touches("F4"), tr("liste des fichiers ou carte des secteurs", "file list or sector map", "lista de archivos o mapa de sectores")),
            (touches("Ctrl", "O"), tr("ouvrir une disquette", "open a disk", "abrir un disquete")),
            (touches("Ctrl", "N"), tr("nouvelle disquette", "new disk", "disquete nuevo")),
            (touches("Ctrl", "S"), tr("sauver", "save", "guardar")),
            (touches(tr("Suppr", "Del", "Supr")), tr("supprimer le fichier choisi", "delete the selected file", "eliminar el archivo elegido")),
            (touches("Ctrl", tr("molette", "wheel", "rueda")), tr("agrandir ou réduire l'interface", "make the interface larger or smaller", "ampliar o reducir la interfaz"))]) +
        '</div>\n<div id="dev">\n<h3>%s</h3>\n' % tr("Avec Python", "With Python", "Con Python") +
        "<pre>git clone %s.git\ncd CPC-DISK\npython -m cpc_dsk.gui</pre>\n" % GH +
        "<h3>%s</h3>\n" % tr("En ligne de commande", "On the command line", "En la línea de comandos") +
        ("<pre>python -m cpc_dsk.cli list {0}.dsk\npython -m cpc_dsk.cli read {0}.dsk PROG.BIN --out prog.bin\n"
         "python -m cpc_dsk.cli write {0}.dsk PROG.BIN prog.bin</pre>\n").format(jeu) +
        "<p>%s</p>\n" % tr("Le détail est dans %s.", "The details are in %s.", "Los detalles están en %s.")
        % lien(FICHIER + README[L], tr("le README", "the README", "el README (en inglés)")) +
        "</div>\n</div>\n")

    # les autres projets, les crédits
    c += section("projects", tr("Autres projets pour le CPC", "More projects for the CPC", "Otros proyectos para el CPC"), cartes_projets(p))
    c += section("credits", tr("Remerciements", "Thanks", "Agradecimientos"),
        '<div class="thanks">\n<div><h3>%s</h3>\n%s</div>\n<div><h3>%s</h3>\n%s</div>\n</div>\n' % (
            tr("Le programme", "The program", "El programa"), liste(
                lien("https://www.python.org/", "Python") + " · " + lien("https://pyinstaller.org/", "PyInstaller"),
                lien("https://github.com/true-grue/ayumi", "Ayumi") + tr(", pour le son de la puce du CPC", ", for the sound of the CPC's chip", ", para el sonido del chip del CPC"),
                lien("https://github.com/dosfstools/dosfstools", "dosfstools") + tr(", pour vérifier les images de clés USB", ", to check the USB stick images", ", para comprobar las imágenes de memorias USB"),
                tr("Polices %s et %s, licence OFL", "%s and %s fonts, OFL license", "Fuentes %s y %s, licencia OFL")
                % (lien(p + "assets/fonts/OFL-PressStart2P.txt", "Press Start 2P"), lien(p + "assets/fonts/OFL-VT323.txt", "VT323"))),
            tr("Documentation et essais", "Documentation and tests", "Documentación y pruebas"), liste(
                lien("https://www.cpcwiki.eu/", "CPCWiki") + tr(", pour les formats de disquettes", ", for the disk formats", ", para los formatos de disquete"),
                lien("https://hxc2001.com/", "HxC2001") + " · " + lien("https://github.com/keirf/FlashFloppy", "FlashFloppy") + tr(", les firmwares du Gotek", ", the Gotek firmwares", ", los firmwares del Gotek"),
                lien("http://www.winape.net/", "WinAPE") + tr(", l'émulateur des essais", ", the emulator used for the tests", ", el emulador de las pruebas"),
                lien("https://archive.org/", "Internet Archive") + tr(", pour de vraies disquettes de CPC", ", for real CPC disks", ", para disquetes reales de CPC"))))
    return c


def adresse(chemin):
    return BASE + re.sub(r"index\.html$", "", chemin)


def page(lang):
    global L
    L = lang
    p = "../" if "/" in PAGES[lang] else ""
    titre = tr("CPC DISK · éditeur de disquettes Amstrad CPC pour PC", "CPC DISK · Amstrad CPC disk editor for PC", "CPC DISK · editor de disquetes Amstrad CPC para PC")
    desc = tr("Ouvre et modifie les images .dsk d'un Amstrad CPC sur ton PC, crée des disquettes CP/M et prépare la clé USB d'un Gotek. Gratuit et open source, pour Windows et Linux.",
              "Open and edit Amstrad CPC .dsk images on your PC, create CP/M disks and prepare the USB stick of a Gotek. Free and open source, for Windows and Linux.",
              "Abre y modifica las imágenes .dsk de un Amstrad CPC en tu PC, crea disquetes CP/M y prepara la memoria USB de un Gotek. Gratis y de código abierto, para Windows y Linux.")
    menu = [("#features", tr("Fonctions", "Features", "Funciones")), ("#start", tr("Commencer", "Get started", "Empezar")), ("#download", tr("Télécharger", "Download", "Descargar")),
            ("#keys", tr("Raccourcis", "Shortcuts", "Atajos")), ("#projects", tr("Autres projets", "More projects", "Otros proyectos")), (GH, "GitHub")]
    alternates = "".join('<link rel="alternate" hreflang="%s" href="%s">\n' % (x, adresse(PAGES[x])) for x in PAGES)
    langues = "".join('<li><span aria-current="true" title="%s">%s</span></li>' % (NOMS[x], x.upper()) if x == lang else
                      '<li><a href="%s" hreflang="%s" lang="%s" title="%s" aria-label="%s">%s</a></li>'
                      % (p + PAGES[x], x, x, NOMS[x], NOMS[x], x.upper()) for x in PAGES)
    og = tr("CPC DISK : une disquette 3 pouces et la fenêtre du programme", "CPC DISK: a 3-inch disk and the program window", "CPC DISK: un disquete de 3 pulgadas y la ventana del programa")
    tete = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titre}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#000080">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="CPC DISK">
<meta property="og:title" content="{titre}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{base}assets/img/og-cpc-disk.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{og}">
<meta property="og:locale" content="{locale}">
<meta name="twitter:card" content="summary_large_image">
{alternates}<link rel="alternate" hreflang="x-default" href="{defaut}">
<link rel="icon" type="image/png" sizes="32x32" href="{p}assets/img/favicon.png">
<link rel="apple-touch-icon" href="{p}assets/img/apple-touch-icon.png">
<link rel="preload" href="{p}assets/fonts/PressStart2P-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{p}assets/style.css">
<script>document.documentElement.className+=" js";</script>
<script src="{p}assets/site.js" defer></script>
</head>
<body>
<a class="skip" href="#main">{skip}</a>
<header class="site-header">
<div class="wrap">
<a class="logo" href="{accueil}" aria-label="{logo}">CPC <span>DISK</span></a>
<button class="menu-btn" type="button" aria-expanded="false" aria-controls="nav">{menu_btn}</button>
<nav aria-label="{principale}" class="nav-wrap">
<ul class="nav" id="nav">{menu}</ul>
</nav>
<ul class="langs" aria-label="{langue}">{langues}</ul>
</div>
</header>
<main id="main" tabindex="-1">

""".format(lang=lang, titre=E(titre), desc=E(desc), url=adresse(PAGES[lang]), base=BASE, og=E(og), locale=LOCALES[lang],
           alternates=alternates, defaut=adresse(PAGES["en"]), p=p, skip=tr("Aller au contenu", "Skip to content", "Ir al contenido"),
           accueil=p + PAGES[lang], logo=E(tr("CPC DISK, page d'accueil", "CPC DISK, home page", "CPC DISK, página de inicio")),
           menu_btn=tr("Menu", "Menu", "Menú"), principale=E(tr("Principale", "Main", "Principal")),
           menu="".join('<li><a href="%s">%s</a></li>' % x for x in menu), langue=E(tr("Langue", "Language", "Idioma")), langues=langues)
    pied = """</main>
<footer class="site-footer">
<div class="wrap">
<p>%s</p>
<p>%s</p>
<p>%s</p>
</div>
</footer>
</body>
</html>
""" % (tr('Fait avec <span class="heart" role="img" aria-label="amour">♥</span> pour le CPC · %s', 'Made with <span class="heart" role="img" aria-label="love">♥</span> for the CPC · %s',
          'Hecho con <span class="heart" role="img" aria-label="amor">♥</span> para el CPC · %s') % lien(GH, tr("CPC DISK sur GitHub", "CPC DISK on GitHub", "CPC DISK en GitHub")),
       "<strong>%s</strong> " % tr("Les autres projets CPC :", "More CPC projects:", "Otros proyectos CPC:") + " · ".join("%s, %s" % (lien(url, nom), role) for nom, _, url, _, role, _, _ in projets()),
       tr("CPC DISK est publié sous %s. Le firmware HxC appartient à HxC2001 et n'est pas fourni. Amstrad et CPC sont des marques de leurs propriétaires respectifs, sans lien avec ce projet.",
          "CPC DISK is released under the %s. The HxC firmware belongs to HxC2001 and is not included. Amstrad and CPC are trademarks of their respective owners, who are not connected with this project.",
          "CPC DISK se publica bajo %s. El firmware HxC pertenece a HxC2001 y no se incluye. Amstrad y CPC son marcas de sus respectivos propietarios, sin relación con este proyecto.")
       % lien(FICHIER + "LICENSE", tr("licence MIT", "MIT license", "licencia MIT")))
    return tete + contenu(p) + pied


def page404():
    """GitHub la sert pour toute adresse inconnue : liens absolus."""
    global L
    L = "en"
    autres = "<p>More CPC projects: %s.</p>\n" % " · ".join(lien(url, nom) for nom, _, url, *_ in projets())
    lignes = "".join('<p lang="%s">%s <a href="%s" hreflang="%s">%s</a>.</p>\n' % (x, a, adresse(PAGES[x]), x, b) for x, a, b in (
        ("en", "This page doesn’t exist.", "Back to the home page"), ("fr", "Cette page n’existe pas.", "Retour à l’accueil"),
        ("es", "Esta página no existe.", "Volver a la página de inicio")))
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CPC DISK · page not found</title>
<meta name="robots" content="noindex">
<style>
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#000080;color:#ececff;font:1.1rem/1.6 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;padding:16px;box-sizing:border-box}
main{max-width:34rem}
h1{font:700 2rem/1.2 ui-monospace,Consolas,monospace;color:#ffff00;margin:0 0 1rem}
p{margin:.4rem 0}
code{color:#ffff00;font-family:ui-monospace,Consolas,monospace}
a{color:#00ffff}
a:focus-visible{outline:3px solid #ffff00;outline-offset:3px}
hr{border:0;border-top:2px solid #3a3ad0;margin:1.4rem 0 1rem}
</style>
</head>
<body>
<main>
<h1>CPC DISK · 404</h1>
<p><code>PAGE.BAS not found</code></p>
""" + lignes + "<hr>\n" + autres + "</main>\n</body>\n</html>\n"


def pages():
    """{chemin dans docs/ : contenu}."""
    out = {PAGES[lang]: page(lang) for lang in PAGES}
    out["404.html"] = page404()
    return out


# --- les images -----------------------------------------------------------------------------------------------------
def disquette(cote):
    """La disquette 3 pouces de l'application (cpc_dsk/gui.py), avec un fond transparent."""
    from PIL import Image, ImageDraw
    from cpc_dsk.gui import FLOPPY, THEMES
    t = THEMES["couleur"]
    im = Image.new("RGBA", (24 * cote, 28 * cote))
    d = ImageDraw.Draw(im)
    for x, y, l, h, couleur in FLOPPY:
        d.rectangle([x * cote, y * cote, (x + l) * cote - 1, (y + h) * cote - 1], fill=t[couleur])
    return im


def images():
    """L'image de partage et les icônes."""
    from PIL import Image, ImageDraw, ImageFont
    dossier = os.path.join(DOCS, "assets", "img")
    polices = os.path.join(ROOT, "cpc_dsk", "fonts")
    titre = ImageFont.truetype(os.path.join(polices, "PressStart2P-Regular.ttf"), 64)
    texte = ImageFont.truetype(os.path.join(polices, "VT323-Regular.ttf"), 48)
    og = Image.new("RGB", (1200, 630), (0, 0, 128))
    d = ImageDraw.Draw(og)
    d.rectangle([0, 0, 1199, 629], outline=(0, 0, 255), width=18)
    disque = disquette(7)
    og.paste(disque, (64, 56), disque)
    d.text((276, 76), "CPC DISK", font=titre, fill=(0, 0, 40))
    d.text((270, 70), "CPC DISK", font=titre, fill=(255, 255, 0))
    d.text((270, 160), ".DSK · AMSDOS · CP/M · GOTEK", font=texte, fill=(0, 255, 255))
    for i, c in enumerate(((255, 0, 0), (0, 255, 0), (0, 153, 255))):
        d.rectangle([830, 74 + 18 * i, 1136, 85 + 18 * i], fill=c)
    ecran = Image.open(os.path.join(DOCS, "screenshot-monitors-en.png")).convert("RGB")
    ecran = ecran.crop((22, 270, 1598, 270 + 520)).resize((1072, 354), Image.LANCZOS)      # la liste et le contenu
    d.rectangle([60, 272, 1139, 611], fill=(0, 0, 0))
    og.paste(ecran.crop((0, 0, 1072, 340)), (64, 276))
    d.rectangle([0, 612, 1199, 629], fill=(0, 0, 255))
    og.quantize(128, dither=Image.Dither.NONE).save(os.path.join(dossier, "og-cpc-disk.png"), optimize=True)
    for nom, cote, pas in (("favicon.png", 32, 1), ("apple-touch-icon.png", 180, 5)):
        ic = Image.new("RGB", (cote, cote), (0, 0, 128))
        x = disquette(pas)
        ic.paste(x, ((cote - x.width) // 2, (cote - x.height) // 2), x)
        ic.save(os.path.join(dossier, nom), optimize=True)
    print("OK : docs/assets/img/ (image de partage, icônes)")


def voisins(dossier):
    """Les images des projets voisins, à la taille des cartes, prises dans le dépôt de CPC-Wave (cloné dans ce dossier)."""
    from PIL import Image
    wave = os.path.join(dossier, "CPC-Wave", "docs")
    sortie = os.path.join(DOCS, "assets", "img", "voisins")
    for nom in ["cpc-midi"] + ["seq16-" + x for x in PAGES]:                 # déjà à la bonne taille
        with open(os.path.join(wave, "assets", "img", "voisins", nom + ".png"), "rb") as a, open(os.path.join(sortie, nom + ".png"), "wb") as b:
            b.write(a.read())
    for x in PAGES:
        im = Image.open(os.path.join(wave, "img", "jeu-%s.png" % x)).convert("RGB")
        haut = round(im.width * 432 / 672)
        im = im.crop((0, 0, im.width, haut)).resize((672, 432), Image.LANCZOS)
        im.quantize(24, dither=Image.Dither.NONE).save(os.path.join(sortie, "cpc-wave-%s.png" % x), optimize=True)
    print("OK : docs/assets/img/voisins/")


if __name__ == "__main__":
    if "--voisins" in sys.argv:
        voisins(sys.argv[sys.argv.index("--voisins") + 1])
    if "--images" in sys.argv:
        images()
    for chemin, texte_page in pages().items():
        os.makedirs(os.path.dirname(os.path.join(DOCS, chemin)), exist_ok=True)
        with open(os.path.join(DOCS, chemin), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(texte_page)
        print("OK : docs/" + chemin)
