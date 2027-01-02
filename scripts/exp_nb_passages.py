"""Combien de passages faut-il envoyer au LLM ?

Lancer avec : python scripts/exp_nb_passages.py
"""

from commun import Reglages
from experience import Experience, lancer

VARIANTES = {
    "1 passage": Reglages(nb_passages=1),
    "3 passages": Reglages(nb_passages=3),
    "8 passages": Reglages(nb_passages=8),
    "10 passages": Reglages(nb_passages=10),
}

EXPERIENCE = Experience(
    nom="nb_passages",
    titre="Nombre de passages",
    question="Combien de passages faut-il envoyer au LLM ?",
    variantes=VARIANTES,
    exemples=[
        "Je peux sortir d'un examen au bout de combien de temps ?",
        "Quels documents pour le dossier de bourse ?",
    ],
)

if __name__ == "__main__":
    lancer(EXPERIENCE)
