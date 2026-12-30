"""Les captures d'écran de CPC DISK (docs/screenshot*.png), pour les README et le site.

    xvfb-run -s "-screen 0 1700x1050x24" python scripts/captures.py [dossier]

Toujours sur un écran virtuel (Xvfb), jamais sur un vrai bureau : une capture prise sur
l'écran de tous les jours peut montrer une autre fenêtre posée par-dessus.

Il faut Pillow, et les deux polices de cpc_dsk/fonts/ installées pour l'utilisateur :
sans elles, l'application prend une police de secours, et l'image ne montre pas ce qu'on
voit sous Windows.  Le script s'arrête si elles manquent.

Les disquettes viennent de test_disks/, sauf celle d'exemple, écrite ici.  Les sons de l'onglet
Samples sont calculés ici aussi.
"""
import math
import os
import random
import shutil
import sys
import tempfile
import tkinter as tk

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw, ImageGrab  # noqa: E402

from cpc_dsk.core.adf import ADFDisk  # noqa: E402
from cpc_dsk.core.amsdos import AmsdosFilesystem  # noqa: E402
from cpc_dsk.core.cpcfs import FT_BASIC, FT_BINARY  # noqa: E402
from cpc_dsk.gui import DskEditorApp  # noqa: E402
from cpc_dsk.seq16 import wav2smp  # noqa: E402

LARGEUR, HAUTEUR = 1620, 960                                 # tous les boutons tiennent, dans les trois langues
DISQUETTES = ("seq16.dsk", "demo_edition.dsk", "robot.dsk", "cpm22.dsk")
NOMS = {"en": "-en", "fr": "", "es": "-es"}                  # screenshot.png est en français
EXEMPLE = {"en": "example.dsk", "fr": "exemple.dsk", "es": "ejemplo.dsk"}
FE = 22050


# --- des sons de batterie calculés ---------------------------------------------------------
def sons(dossier):
    hasard = random.Random(1985)

    def bruit():
        return hasard.uniform(-1, 1)

    def onde(duree, f):
        return [f(i / FE) for i in range(int(duree * FE))]

    def glisse(t, haut, bas, vitesse):                       # phase d'un son dont la hauteur tombe
        return 2 * math.pi * (bas * t + (haut - bas) / vitesse * (1 - math.exp(-vitesse * t)))

    def carre(t, f):
        return 1.0 if (t * f) % 1 < 0.5 else -1.0
    tout = {
        "KICK": onde(0.42, lambda t: 0.95 * math.exp(-7 * t) * math.sin(glisse(t, 190, 48, 26))),
        "SNARE": onde(0.24, lambda t: 0.55 * math.exp(-17 * t) * bruit() + 0.4 * math.exp(-24 * t) * math.sin(glisse(t, 320, 180, 30))),
        "HATCLS": onde(0.06, lambda t: 0.7 * math.exp(-60 * t) * bruit()),
        "HATOPN": onde(0.30, lambda t: 0.6 * math.exp(-11 * t) * bruit()),
        "CLAP": onde(0.26, lambda t: 0.75 * (math.exp(-14 * t) if t > 0.03 else 1 - (t * 100 % 1)) * bruit()),
        "TOM": onde(0.36, lambda t: 0.85 * math.exp(-8 * t) * math.sin(glisse(t, 210, 95, 14))),
        "BASS": onde(0.45, lambda t: 0.6 * math.exp(-4 * t) * (((t * 65) % 1) * 2 - 1)),
        "LASER": onde(0.34, lambda t: 0.6 * math.exp(-7 * t) * (1 if math.sin(glisse(t, 1900, 120, 13)) > 0 else -1)),
        "BELL": onde(0.40, lambda t: 0.35 * math.exp(-9 * t) * (carre(t, 540) + carre(t, 800))),
    }
    chemins = []
    for nom, s in tout.items():
        chemins.append(os.path.join(dossier, nom + ".wav"))
        wav2smp.write_wav(chemins[-1], s, FE)
    return chemins


# --- une disquette d'exemple ------------------------------------------------------------------
LISTING = """10 MODE 1:BORDER 1:INK 0,1:INK 1,24
20 PEN 1:PRINT "HELLO FROM THE CPC 6128 !"
30 PRINT:PRINT "1. PLAY"
40 PRINT "2. HIGH SCORES"
50 PRINT "3. LOAD ANOTHER DISK"
60 A$=INKEY$:IF A$="" THEN 60
70 IF A$="1" THEN RUN"GAME"
80 IF A$="2" THEN GOSUB 200
90 GOTO 60
200 OPENIN "SCORES.TXT"
210 WHILE NOT EOF:LINE INPUT #9,L$:PRINT L$:WEND
220 CLOSEIN:RETURN
"""


def disquette_d_exemple(chemin):
    """Des fichiers de chaque sorte, écrits par CPC DISK lui-même (contenus inventés, sauf MENU.BAS)."""
    hasard = random.Random(6128)
    disque = ADFDisk.new_blank()
    fs = AmsdosFilesystem(disque)
    fs.write_file("MENU.BAS", (LISTING.replace("\n", "\r\n") + "\x1a").encode("ascii"), mode="raw")
    for nom, genre, longueur, adresse in (("GAME.BAS", FT_BASIC, 5312, 0x0170), ("TITLE.SCR", FT_BINARY, 16384, 0xC000), ("SPRITES.BIN", FT_BINARY, 6144, 0x4000),
                                          ("MUSIC.BIN", FT_BINARY, 3490, 0x8000), ("FONT.BIN", FT_BINARY, 2048, 0x9000), ("LEVEL1.BIN", FT_BINARY, 1920, 0x6000),
                                          ("LEVEL2.BIN", FT_BINARY, 1920, 0x6000), ("LEVEL3.BIN", FT_BINARY, 1920, 0x6000), ("SCORES.TXT", None, 512, 0), ("README.TXT", None, 1152, 0)):
        fs.write_file(nom, bytes(hasard.randrange(256) for _ in range(longueur)), file_type=FT_BINARY if genre is None else genre,
                      load_addr=adresse, exec_addr=adresse, mode="amsdos" if genre is not None else "raw")
    disque.save(chemin)


# --- la fenêtre ------------------------------------------------------------------------------
def capture(app, nom, sortie):
    """L'image de la fenêtre ; enregistrée si elle a un nom."""
    racine = app.root
    for _ in range(4):
        racine.update_idletasks()
        racine.update()
    app._blink(True)                                         # le curseur allumé
    racine.update()
    x, y = racine.winfo_rootx(), racine.winfo_rooty()
    im = ImageGrab.grab((x, y, x + racine.winfo_width(), y + racine.winfo_height()), xdisplay=os.environ["DISPLAY"]).convert("RGB")
    return enregistre(im, nom, sortie) if nom else im


def enregistre(im, nom, sortie):
    im.quantize(256, dither=Image.Dither.NONE).save(os.path.join(sortie, nom + ".png"), optimize=True)
    print("OK :", nom + ".png", im.size)
    return im


def deux_moniteurs(couleur, vert):
    """Une seule fenêtre, moitié en couleur, moitié en vert (F3)."""
    l, h = couleur.size
    masque = Image.new("L", (l, h), 0)
    ImageDraw.Draw(masque).polygon([(l * 0.60, 0), (l, 0), (l, h), (l * 0.40, h)], fill=255)
    im = couleur.copy()
    im.paste(vert, (0, 0), masque)
    ImageDraw.Draw(im).line([(l * 0.60, 0), (l * 0.40, h)], fill=(0, 0, 0), width=8)
    return im


def main():
    sortie = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs"))
    if not os.environ.get("DISPLAY"):
        raise SystemExit("captures : il faut un écran virtuel (xvfb-run), voir l'en-tête de ce fichier")
    travail = tempfile.mkdtemp(prefix="captures-de-cpc-disk-")   # nom long : la fenêtre n'en montre que la fin
    ici = os.getcwd()
    try:
        for d in DISQUETTES:
            shutil.copy(os.path.join(ROOT, "test_disks", d), travail)
        hxc = os.path.join(travail, "CPC-DISK", "HXC")                   # seulement pour montrer le bloc HxC prêt
        os.makedirs(hxc)
        for f in ("AUTOBOOT.HFE", "HXCSDFE.CFG"):
            open(os.path.join(hxc, f), "wb").close()
        os.environ["CPC_DISK_HXC"] = hxc
        for nom in EXEMPLE.values():
            disquette_d_exemple(os.path.join(travail, nom))
        os.chdir(travail)                                    # la fenêtre montre « A: seq16.dsk », sans dossier
        wavs = sons(travail)
        racine = tk.Tk()
        app = DskEditorApp(racine)
        if not app.pixel_fonts:
            raise SystemExit("captures : installer d'abord les polices de cpc_dsk/fonts/")
        racine.geometry("%dx%d+0+0" % (LARGEUR, HAUTEUR))
        app.gotek_add_paths(list(DISQUETTES))

        def premier_fichier(disque):
            app._open_path(disque)
            app.left_view.set("files")
            racine.update()
            app.tree.selection_set("0")
            app.tree.focus("0")
        for l, fin in NOMS.items():
            app.lang_var.set(l)                              # comme un clic sur EN, FR ou ES
            premier_fichier(EXEMPLE[l])
            capture(app, "screenshot" + fin, sortie)
            # les deux moniteurs et la carte des secteurs, avec une disquette bien remplie
            premier_fichier("seq16.dsk")
            couleur = capture(app, None, sortie)
            app.toggle_monitor()
            premier_fichier("seq16.dsk")
            vert = capture(app, None, sortie)
            app.toggle_monitor()
            enregistre(deux_moniteurs(couleur, vert), "screenshot-monitors" + fin, sortie)
            premier_fichier("seq16.dsk")
            app.left_view.set("map")
            racine.update()
            carte = app.map_panel
            x, y = carte.winfo_rootx() - racine.winfo_rootx(), carte.winfo_rooty() - racine.winfo_rooty()
            im = capture(app, None, sortie).crop((x, y, x + carte.winfo_width(), y + 256))   # la carte et sa légende, sans le vide dessous
            im.paste(im.crop((0, 0, im.width, 4)), (0, im.height - 4))                       # le bord du bas
            enregistre(im, "screenshot-map" + fin, sortie)
            app._show_tab(1)
            capture(app, "screenshot-gotek" + fin, sortie)
            app._show_tab(2)
            racine.update()
            if not len(app._smp.model):
                app._smp.add_wavs(wavs)
            app._smp.refresh(keep=0)
            capture(app, "screenshot-samples" + fin, sortie)
        racine.destroy()
    finally:
        os.chdir(ici)
        shutil.rmtree(travail)


if __name__ == "__main__":
    main()
