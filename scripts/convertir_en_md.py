"""Convertit des documents PDF ou PowerPoint en Markdown, une section par page.

Exemple : python scripts/convertir_en_md.py ~/Downloads/documents_annuels
"""

import argparse
import re
from pathlib import Path

import pypdfium2
from commun import DOCUMENTS
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from agent_esgi.documents import MARQUEUR_PAGE, nettoyer
from agent_esgi.texte import sans_accents


def lire_pdf(chemin: Path) -> list[str]:
    pdf = pypdfium2.PdfDocument(chemin)
    textes = [page.get_textpage().get_text_range() for page in pdf]
    pdf.close()
    return textes


def lire_pptx(chemin: Path) -> list[str]:
    textes = []
    for slide in Presentation(str(chemin)).slides:
        textes.append("\n".join(lire_forme(forme) for forme in slide.shapes))
    return textes


def lire_forme(forme) -> str:
    """Le texte d'une zone de texte, d'un tableau ou d'un groupe de formes."""
    if forme.shape_type == MSO_SHAPE_TYPE.GROUP:
        return "\n".join(lire_forme(enfant) for enfant in forme.shapes)
    if forme.has_text_frame:
        return forme.text_frame.text
    if getattr(forme, "has_table", False):
        lignes = []
        for ligne in forme.table.rows:
            lignes.append(" | ".join(cellule.text for cellule in ligne.cells))
        return "\n".join(lignes)
    return ""


LECTEURS = {".pdf": lire_pdf, ".pptx": lire_pptx}


def nom_simple(nom: str) -> str:
    """« Règlement intérieur 26-27 (1) » devient « reglement_interieur_26_27 »."""
    nom = re.sub(r"\s*\(\d+\)$", "", nom.strip())
    return re.sub(r"[^a-z0-9]+", "_", sans_accents(nom)).strip("_")


def convertir(fichier: Path, sortie: Path) -> int:
    """Écrit le fichier Markdown et retourne le nombre de mots trouvés."""
    textes = LECTEURS[fichier.suffix.lower()](fichier)
    contenu = f"# {fichier.stem.strip()}\n"
    nb_mots = 0
    for numero, texte in enumerate(textes, start=1):
        texte = nettoyer(texte)
        if texte:
            contenu += f"\n{MARQUEUR_PAGE} {numero}\n\n{texte}\n"
            nb_mots += len(texte.split())
    if nb_mots > 0:
        (sortie / f"{nom_simple(fichier.stem)}.md").write_text(contenu, encoding="utf-8")
    return nb_mots


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sources", nargs="+", type=Path, help="fichiers ou dossiers")
    parser.add_argument("--sortie", type=Path, default=DOCUMENTS)
    options = parser.parse_args()
    options.sortie.mkdir(parents=True, exist_ok=True)

    for source in options.sources:
        fichiers = sorted(source.iterdir()) if source.is_dir() else [source]
        for fichier in fichiers:
            if fichier.suffix.lower() in LECTEURS:
                nb_mots = convertir(fichier, options.sortie)
                print(f"{nb_mots:6} mots  {fichier.name}")
                if nb_mots == 0:
                    print("       aucun texte : document scanné ?")


if __name__ == "__main__":
    main()
