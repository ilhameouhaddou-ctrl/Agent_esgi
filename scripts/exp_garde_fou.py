"""À partir de quel seuil refuser une question ?

Lancer avec : python scripts/exp_garde_fou.py
"""

from commun import Reglages
from experience import Experience, lancer

VARIANTES = {
    "sans garde-fou": Reglages(seuil=0),
    "seuil 0,20": Reglages(seuil=0.20),
    "seuil 0,30": Reglages(seuil=0.30),
    "seuil 0,50": Reglages(seuil=0.50),
    "seuil 0,60": Reglages(seuil=0.60),
}

EXPERIENCE = Experience(
    nom="garde_fou",
    titre="Seuil du garde-fou",
    question="À partir de quel seuil refuser une question ?",
    variantes=VARIANTES,
    exemples=[
        "Comment installer Windows 11 ?",
        "Je peux sortir d'un examen au bout de combien de temps ?",
    ],
)

if __name__ == "__main__":
    lancer(EXPERIENCE)
