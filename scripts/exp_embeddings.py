"""Les embeddings E5 font-ils mieux que BM25 ?

Lancer avec : python scripts/exp_embeddings.py
Demande : pip install -r requirements-option.txt
"""

from commun import Reglages
from experience import Experience, lancer

VARIANTES = {
    "E5": Reglages(moteur="e5"),
    "E5 sans glossaire": Reglages(moteur="e5", glossaire=False),
}

EXPERIENCE = Experience(
    nom="embeddings",
    titre="Embeddings",
    question="Les embeddings E5 font-ils mieux que BM25 ?",
    variantes=VARIANTES,
    exemples=[
        "Au bout de combien d'absences je peux être viré ?",
        "Est-ce que je peux partir étudier à l'étranger ?",
    ],
)

if __name__ == "__main__":
    lancer(EXPERIENCE)
