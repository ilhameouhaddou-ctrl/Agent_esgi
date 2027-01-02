"""Faut-il changer `k1` (répétitions) et `b` (longueur des passages) ?

Lancer avec : python scripts/exp_bm25.py
"""

from commun import Reglages
from experience import Experience, lancer

VARIANTES = {
    "k1 = 0,9": Reglages(k1=0.9),
    "k1 = 2": Reglages(k1=2.0),
    "b = 0,3": Reglages(b=0.3),
    "b = 0,9": Reglages(b=0.9),
}

EXPERIENCE = Experience(
    nom="bm25",
    titre="Réglages de BM25",
    question="Faut-il changer `k1` (répétitions) et `b` (longueur des passages) ?",
    variantes=VARIANTES,
    exemples=[
        "Quelle est la date limite de rendu du FYC ?",
        "Peut-on porter une casquette en cours ?",
    ],
)

if __name__ == "__main__":
    lancer(EXPERIENCE)
