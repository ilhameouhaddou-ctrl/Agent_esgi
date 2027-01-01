"""Convertit des documents PDF ou PowerPoint en Markdown, une section par page.

Exemple : python scripts/convertir_en_md.py ~/Downloads/documents_annuels
"""

import argparse
import re
import sys
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from agent_esgi.documents import MARQUEUR_PAGE, lire_document  # noqa: E402

EXTENSIONS = {".pdf", ".pptx"}


def nom_simple(nom: str) -> str:
    """Règlement intérieur 26-27 → reglement_interieur_26_27"""
    ascii_ = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode()
    sans_copie = re.sub(r"\s*\(\d+\)$", "", ascii_.strip())
    return re.sub(r"[^a-z0-9]+", "_", sans_copie.lower()).strip("_")


def convertir(fichier: Path, sortie: Path) -> int:
    """Écrit le fichier Markdown et retourne le nombre de mots trouvés."""
    pages = lire_document(fichier)
    if not pages:
        return 0
    sections = [f"{MARQUEUR_PAGE} {p.numero}\n\n{p.texte}" for p in pages]
    texte = f"# {fichier.stem.strip()}\n\n" + "\n\n".join(sections) + "\n"
    (sortie / f"{nom_simple(fichier.stem)}.md").write_text(texte, encoding="utf-8")
    return sum(len(p.texte.split()) for p in pages)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sources", nargs="+", type=Path, help="fichiers ou dossiers")
    parser.add_argument("--sortie", type=Path, default=RACINE / "data/docs")
    options = parser.parse_args()
    options.sortie.mkdir(parents=True, exist_ok=True)
    for source in options.sources:
        fichiers = sorted(source.iterdir()) if source.is_dir() else [source]
        for fichier in fichiers:
            if fichier.suffix.lower() in EXTENSIONS:
                mots = convertir(fichier, options.sortie)
                print(f"{mots:6} mots  {fichier.name}" if mots else f"SANS TEXTE  {fichier.name}")


if __name__ == "__main__":
    main()
