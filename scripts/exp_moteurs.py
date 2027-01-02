"""TF-IDF suffit-il, ou faut-il BM25 ?

Lancer avec : python scripts/exp_moteurs.py
"""

from commun import Reglages
from experience import Experience, lancer

VARIANTES = {
    "V1 : TF-IDF, blocs de 128 mots, sans glossaire": Reglages(
        moteur="tfidf", decoupage="blocs", taille=128, glossaire=False
    ),
    "TF-IDF": Reglages(moteur="tfidf"),
}

EXPERIENCE = Experience(
    nom="moteurs",
    titre="Moteur de recherche",
    question="TF-IDF suffit-il, ou faut-il BM25 ?",
    variantes=VARIANTES,
    exemples=[
        "Est-ce que je peux partir étudier à l'étranger ?",
        "Qui est le directeur de la filière IA et Big Data ?",
    ],
)

if __name__ == "__main__":
    lancer(EXPERIENCE)
