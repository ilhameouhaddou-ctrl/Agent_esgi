"""Chaque étape de préparation des mots est-elle utile ?

Lancer avec : python scripts/exp_pretraitement.py
"""

from commun import Reglages
from experience import Experience, lancer

VARIANTES = {
    "sans racinisation": Reglages(raciniser=False),
    "mots vides gardés": Reglages(retirer_mots_vides=False),
    "accents gardés": Reglages(retirer_accents=False),
    "sans le nom du document": Reglages(avec_nom_document=False),
}

EXPERIENCE = Experience(
    nom="pretraitement",
    titre="Préparation du texte",
    question="Chaque étape de préparation des mots est-elle utile ?",
    variantes=VARIANTES,
    exemples=[],
)

if __name__ == "__main__":
    lancer(EXPERIENCE)
