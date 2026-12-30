"""Le site web (docs/) : pages à jour, liens internes, trois langues, captures propres."""
import os
import re
import struct
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import gen_site as G  # noqa: E402

PAGES = G.pages()


def lire(chemin):
    with open(os.path.join(DOCS, chemin), encoding="utf-8", newline="") as fh:
        return fh.read()


@pytest.mark.parametrize("chemin", sorted(PAGES))
def test_page_a_jour(chemin):
    assert lire(chemin) == PAGES[chemin], "relancer python scripts/gen_site.py"


def test_adresse_du_site():
    assert G.BASE == "https://%s/" % lire("CNAME").strip()
    assert os.path.exists(os.path.join(DOCS, ".nojekyll"))
    for readme, langue in (("README.md", ""), ("README.fr.md", "fr/")):
        with open(os.path.join(ROOT, readme), encoding="utf-8") as fh:
            assert "(%s%s)" % (G.BASE, langue) in fh.read(), readme


@pytest.mark.parametrize("chemin", sorted(G.PAGES.values()))
def test_liens_internes(chemin):
    texte = PAGES[chemin]
    ids = re.findall(r' id="([^"]+)"', texte)
    assert len(ids) == len(set(ids))
    for lien in re.findall(r' (?:href|src)="([^"]+)"', texte):
        if lien.startswith("#"):
            assert lien[1:] in ids, lien
        elif not re.match(r"https?:", lien):
            cible = os.path.normpath(os.path.join(DOCS, os.path.dirname(chemin), lien.split("#")[0]))
            assert cible.startswith(DOCS) and os.path.isfile(cible), lien


def test_telechargements():
    """Le numéro de version des liens est celui du programme."""
    for chemin in G.PAGES.values():
        for nom in (G.WINDOWS, G.LINUX):
            assert "/releases/download/v%s/%s" % (G.VERSION, nom) in PAGES[chemin]


def test_trois_langues():
    """Aucune phrase oubliée dans une autre langue."""
    mots = {"fr": r"\b(disquettes?|clique|choisis|avec|télécharger)\b", "en": r"\b(the|click|with|download|stick)\b", "es": r"\b(disquetes?|haz|elige|con|descargar)\b"}
    for langue, chemin in G.PAGES.items():
        texte = PAGES[chemin]
        assert '<html lang="%s">' % langue in texte
        corps = re.sub(r"<pre>.*?</pre>|<kbd.*?</kbd>|<code>.*?</code>|<[^>]+>", " ", texte[texte.index("<main"):], flags=re.S).lower()
        for autre, motif in mots.items():
            trouve = re.findall(motif, corps)
            assert bool(trouve) == (autre == langue), (langue, autre, sorted(set(trouve)))


def test_captures():
    """Les images de l'application viennent de scripts/captures.py : même taille partout."""
    for fin in G.FIN.values():
        for nom, taille in (("", (1620, 960)), ("-gotek", (1620, 960)), ("-samples", (1620, 960)), ("-monitors", (1620, 960)), ("-map", (717, 256))):
            with open(os.path.join(DOCS, "screenshot%s%s.png" % (nom, fin)), "rb") as fh:
                assert struct.unpack(">II", fh.read(24)[16:24]) == taille, nom + fin
