"""Lecture des documents, nettoyage et découpage en passages (chunks)."""

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pypdfium2

EXTENSIONS = {".pdf", ".txt", ".md"}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
TELEPHONE = re.compile(r"(?<!\d)(?:\+33\s?|0)[1-9](?:[\s.-]?\d{2}){4}(?!\d)")


@dataclass(frozen=True)
class Page:
    source: str
    numero: int
    texte: str


@dataclass(frozen=True)
class Chunk:
    source: str
    page: int
    texte: str

    @property
    def reference(self) -> str:
        return f"{self.source}, p. {self.page}"


def nettoyer(texte: str) -> str:
    """Répare les coupures de mots du PDF et masque emails et téléphones."""
    texte = re.sub(r"[\ufffe\uffff\u00ad]\s*", "", texte)
    texte = texte.replace("␣", " ")
    texte = re.sub(r"(?:\. ){5,}", "", texte)
    texte = re.sub(r"\n?\s*\d+ / \d+\s*$", "", texte)
    texte = EMAIL.sub("[email masqué]", texte)
    texte = TELEPHONE.sub("[téléphone masqué]", texte)
    lignes = (re.sub(r"\s+", " ", ligne).strip() for ligne in texte.splitlines())
    return "\n".join(ligne for ligne in lignes if ligne)


def lire_document(chemin: Path) -> list[Page]:
    if chemin.suffix.lower() == ".pdf":
        pdf = pypdfium2.PdfDocument(chemin)
        try:
            textes = [page.get_textpage().get_text_range() for page in pdf]
        finally:
            pdf.close()
    else:
        textes = [chemin.read_text(encoding="utf-8")]
    pages = (Page(chemin.stem, i, nettoyer(t)) for i, t in enumerate(textes, start=1))
    return [page for page in pages if page.texte]


def lire_dossier(dossier: Path) -> list[Page]:
    fichiers = sorted(f for f in dossier.iterdir() if f.suffix.lower() in EXTENSIONS)
    return [page for fichier in fichiers for page in lire_document(fichier)]


def _est_contenue(page: Page, suivante: Page, seuil: float) -> bool:
    mots = Counter(page.texte.lower().split())
    communs = mots & Counter(suivante.texte.lower().split())
    return sum(communs.values()) >= seuil * sum(mots.values())


def retirer_animations(pages: list[Page], seuil: float = 0.95) -> list[Page]:
    """Garde l'état final de chaque slide animée.

    Un PDF Beamer contient une page par étape d'animation. Une page est retirée
    si presque tous ses mots se retrouvent dans la page suivante.
    """
    gardees = []
    for i, page in enumerate(pages):
        suivante = pages[i + 1] if i + 1 < len(pages) else None
        meme_document = suivante is not None and suivante.source == page.source
        if not (meme_document and _est_contenue(page, suivante, seuil)):
            gardees.append(page)
    return gardees


def decouper_taille_fixe(pages: list[Page], taille: int = 128) -> list[Chunk]:
    """Découpage naïf de la V1 : `taille` mots, sans tenir compte des slides."""
    chunks = []
    for source in dict.fromkeys(page.source for page in pages):
        mots = [(m, p.numero) for p in pages if p.source == source for m in p.texte.split()]
        for debut in range(0, len(mots), taille):
            morceau = mots[debut : debut + taille]
            chunks.append(Chunk(source, morceau[0][1], " ".join(m for m, _ in morceau)))
    return chunks


def decouper_par_page(
    pages: list[Page], taille_max: int = 200, chevauchement: int = 40
) -> list[Chunk]:
    """Un chunk par page ; les pages longues sont coupées avec chevauchement."""
    chunks = []
    for page in pages:
        mots = page.texte.split(" ")
        pas = taille_max - chevauchement
        for debut in range(0, max(len(mots) - chevauchement, 1), pas):
            texte = " ".join(mots[debut : debut + taille_max])
            chunks.append(Chunk(page.source, page.numero, texte))
    return chunks
