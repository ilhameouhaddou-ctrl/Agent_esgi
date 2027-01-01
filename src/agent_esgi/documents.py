"""Lecture des documents, nettoyage et découpage en passages (chunks)."""

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pypdfium2
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

EXTENSIONS = {".pdf", ".pptx", ".txt", ".md"}
MARQUEUR_PAGE = "## Page"
EMAIL = re.compile(r"([\w.+-]+)@[\w-]+(?:\.[\w-]+)+")
EMAILS_DE_SERVICE = ("admission", "accueil", "contact", "handicap", "info", "support", "bourse")
MOBILE = re.compile(r"(?<!\d)(?:\+33\s?|0)[67](?:[\s.-]?\d{2}){4}(?!\d)")
SECRETS = re.compile(
    r"((?:mot de passe|code porte|code d'accès)(?:\s+suivant)?\s*:?\s*)"
    r"(?=\S*\d)(\S{4,}?)(?=[\s),;]|$)",
    re.IGNORECASE,
)
LIEN_DE_DEPOT = re.compile(r"(document-submission/)\S+")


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


def _masquer_email(trouve: re.Match) -> str:
    """Garde les adresses de service (admissions@…), masque celles des personnes."""
    if any(mot in trouve[1].lower() for mot in EMAILS_DE_SERVICE):
        return trouve[0]
    return "[email masqué]"


def nettoyer(texte: str) -> str:
    """Répare les coupures de mots du PDF et masque ce qui est personnel ou secret."""
    texte = re.sub(r"[\ufffe\uffff\u00ad]\s*", "", texte)
    texte = texte.replace("␣", " ")
    texte = re.sub(r"(?:\. ){5,}", "", texte)
    texte = re.sub(r"\n?\s*\d+ / \d+\s*$", "", texte)
    texte = EMAIL.sub(_masquer_email, texte)
    texte = MOBILE.sub("[téléphone masqué]", texte)
    texte = SECRETS.sub(r"\1[secret masqué]", texte)
    texte = LIEN_DE_DEPOT.sub(r"\1[secret masqué]", texte)
    lignes = (re.sub(r"\s+", " ", ligne).strip() for ligne in texte.splitlines())
    return "\n".join(ligne for ligne in lignes if ligne)


def _lire_pdf(chemin: Path) -> list[str]:
    pdf = pypdfium2.PdfDocument(chemin)
    try:
        return [page.get_textpage().get_text_range() for page in pdf]
    finally:
        pdf.close()


def _textes_de_forme(forme) -> list[str]:
    if forme.shape_type == MSO_SHAPE_TYPE.GROUP:
        return [texte for enfant in forme.shapes for texte in _textes_de_forme(enfant)]
    if forme.has_text_frame:
        return [forme.text_frame.text]
    if getattr(forme, "has_table", False):
        return [" | ".join(c.text for c in ligne.cells) for ligne in forme.table.rows]
    return []


def _lire_pptx(chemin: Path) -> list[str]:
    return [
        "\n".join(t for forme in slide.shapes for t in _textes_de_forme(forme))
        for slide in Presentation(str(chemin)).slides
    ]


def _lire_texte(chemin: Path) -> list[tuple[int, str]]:
    """Retrouve les numéros de page écrits par `convertir_en_md.py`."""
    contenu = chemin.read_text(encoding="utf-8")
    morceaux = re.split(rf"^{MARQUEUR_PAGE} (\d+)$", contenu, flags=re.MULTILINE)
    if len(morceaux) == 1:
        return [(1, contenu)]
    return [(int(n), texte) for n, texte in zip(morceaux[1::2], morceaux[2::2])]


def lire_document(chemin: Path) -> list[Page]:
    suffixe = chemin.suffix.lower()
    if suffixe == ".pdf":
        textes = list(enumerate(_lire_pdf(chemin), start=1))
    elif suffixe == ".pptx":
        textes = list(enumerate(_lire_pptx(chemin), start=1))
    else:
        textes = _lire_texte(chemin)
    pages = (Page(chemin.stem, numero, nettoyer(texte)) for numero, texte in textes)
    return [page for page in pages if page.texte]


def lire_dossier(dossier: Path) -> list[Page]:
    dossier.mkdir(parents=True, exist_ok=True)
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
