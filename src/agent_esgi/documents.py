"""Lecture des documents, nettoyage et découpage en passages (chunks)."""

import re
from dataclasses import dataclass
from pathlib import Path

from .reglages import Reglages

MARQUEUR_PAGE = "## Page"

EMAIL = re.compile(r"([\w.+-]+)@[\w-]+(?:\.[\w-]+)+")
EMAILS_DE_SERVICE = ("admission", "accueil", "contact", "handicap", "info", "support", "bourse")
# 06 12 34 56 78 ou +33 6 12 34 56 78
MOBILE = re.compile(r"(?<!\d)(?:\+33\s?|0)[67](?:[\s.-]?\d{2}){4}(?!\d)")
# « mot de passe : Abc2026 » ou « code porte 12345 » (il faut au moins un chiffre)
SECRET = re.compile(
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


def nettoyer(texte: str) -> str:
    """Répare le texte extrait des PDF et masque ce qui est personnel ou secret."""
    texte = re.sub(r"[\ufffe\uffff\u00ad]\s*", "", texte)  # mot coupé en fin de ligne
    texte = texte.replace("␣", " ")
    texte = re.sub(r"(?:\. ){5,}", "", texte)  # pointillés d'un sommaire
    texte = re.sub(r"\n?\s*\d+ / \d+\s*$", "", texte)  # numéro de slide « 3 / 40 »
    texte = masquer(texte)

    lignes = []
    for ligne in texte.splitlines():
        ligne = re.sub(r"\s+", " ", ligne).strip()
        if ligne:
            lignes.append(ligne)
    return "\n".join(lignes)


def masquer(texte: str) -> str:
    texte = EMAIL.sub(_masquer_email, texte)
    texte = MOBILE.sub("[téléphone masqué]", texte)
    texte = SECRET.sub(r"\1[secret masqué]", texte)
    return LIEN_DE_DEPOT.sub(r"\1[secret masqué]", texte)


def _masquer_email(email: re.Match) -> str:
    """Garde les adresses de service (admissions@…), masque celles des personnes."""
    nom = email[1].lower()
    for service in EMAILS_DE_SERVICE:
        if service in nom:
            return email[0]
    return "[email masqué]"


def lire_document(chemin: Path) -> list[Page]:
    """Lit un fichier Markdown, où chaque page commence par « ## Page N »."""
    contenu = chemin.read_text(encoding="utf-8")
    # Le résultat alterne : [début, "1", texte de la page 1, "2", texte de la page 2, ...]
    morceaux = re.split(rf"^{MARQUEUR_PAGE} (\d+)$", contenu, flags=re.MULTILINE)
    if len(morceaux) == 1:  # aucun titre « ## Page N » : tout le fichier est la page 1
        morceaux = ["", "1", contenu]

    pages = []
    for i in range(1, len(morceaux), 2):
        texte = nettoyer(morceaux[i + 1])
        if texte:
            pages.append(Page(chemin.stem, int(morceaux[i]), texte))
    return pages


def lire_dossier(dossier: Path) -> list[Page]:
    pages = []
    for fichier in sorted(dossier.glob("*.md")):
        pages.extend(lire_document(fichier))
    return pages


def decouper(pages: list[Page], reglages: Reglages = Reglages()) -> list[Chunk]:
    if reglages.decoupage == "blocs":
        return decouper_en_blocs(pages, reglages.taille)
    return decouper_par_page(pages, reglages.taille, reglages.chevauchement)


def decouper_par_page(pages: list[Page], taille: int, chevauchement: int) -> list[Chunk]:
    """Un passage par page ; une page trop longue est coupée, avec chevauchement."""
    chunks = []
    for page in pages:
        mots = page.texte.split(" ")
        # Les derniers mots sont déjà dans le passage précédent : on s'arrête avant.
        fin = max(len(mots) - chevauchement, 1)
        for debut in range(0, fin, taille - chevauchement):
            texte = " ".join(mots[debut : debut + taille])
            chunks.append(Chunk(page.source, page.numero, texte))
    return chunks


def decouper_en_blocs(pages: list[Page], taille: int) -> list[Chunk]:
    """Découpage de la V1 : des blocs de `taille` mots, sans tenir compte des pages."""
    mots_par_document = {}
    for page in pages:
        mots = mots_par_document.setdefault(page.source, [])
        for mot in page.texte.split():
            mots.append((mot, page.numero))

    chunks = []
    for source, mots in mots_par_document.items():
        for debut in range(0, len(mots), taille):
            bloc = mots[debut : debut + taille]
            premiere_page = bloc[0][1]
            texte = " ".join(mot for mot, _ in bloc)
            chunks.append(Chunk(source, premiere_page, texte))
    return chunks
