"""Les réglages de la recherche. Les valeurs par défaut sont la version finale."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reglages:
    # Découpage des documents
    decoupage: str = "page"  # "page" ou "blocs"
    taille: int = 200  # nombre de mots maximum par passage
    chevauchement: int = 40  # mots répétés quand une page est coupée

    # Préparation du texte
    retirer_accents: bool = True
    retirer_mots_vides: bool = True
    raciniser: bool = True
    avec_nom_document: bool = True
    glossaire: bool = True

    # Recherche
    moteur: str = "bm25"  # "bm25", "tfidf" ou "e5"
    k1: float = 1.5
    b: float = 0.75
    nb_passages: int = 5

    # Garde-fou : en dessous de ce seuil, la question est refusée.
    # Choisi sur le jeu dev : au plus 1 bonne question refusée sur 20.
    seuil: float = 0.40
