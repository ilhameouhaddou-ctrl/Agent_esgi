"""Faut-il couper par page ou en blocs fixes, et à quelle taille ?

Lancer avec : python scripts/exp_decoupage.py
"""

from commun import Reglages
from experience import Experience, lancer

VARIANTES = {
    "blocs de 128 mots": Reglages(decoupage="blocs", taille=128),
    "blocs de 200 mots": Reglages(decoupage="blocs", taille=200),
    "page, 100 mots max": Reglages(taille=100, chevauchement=20),
    "page, 300 mots max": Reglages(taille=300, chevauchement=60),
    "page, 500 mots max": Reglages(taille=500, chevauchement=100),
    "sans chevauchement": Reglages(chevauchement=0),
}

EXPERIENCE = Experience(
    nom="decoupage",
    titre="Découpage des documents",
    question="Faut-il couper par page ou en blocs fixes, et à quelle taille ?",
    variantes=VARIANTES,
    exemples=[
        "Comment est calculée la moyenne d'une matière ?",
        "Je peux sortir d'un examen au bout de combien de temps ?",
    ],
)

if __name__ == "__main__":
    lancer(EXPERIENCE)
