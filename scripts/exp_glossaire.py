"""Le glossaire des mots d'étudiants est-il utile ?

Lancer avec : python scripts/exp_glossaire.py
"""

import re

from commun import Reglages, charger_jeux  # en premier : il rend agent_esgi importable
from experience import Experience, lancer

from agent_esgi.texte import GLOSSAIRE, sans_accents

VARIANTES = {
    "sans glossaire": Reglages(glossaire=False),
}

EXPERIENCE = Experience(
    nom="glossaire",
    titre="Glossaire",
    question="Le glossaire des mots d'étudiants est-il utile ?",
    variantes=VARIANTES,
    exemples=[
        "Au bout de combien d'absences je peux être viré ?",
        "Quelles conditions pour avoir la bourse au mérite ?",
    ],
)


def mots_jamais_utilises() -> list[str]:
    """Les mots du glossaire absents de toutes nos questions d'évaluation."""
    mots = set()
    for jeu in charger_jeux().values():
        for cas in jeu["questions"]:
            mots.update(re.findall(r"\w+", sans_accents(cas["question"])))
    return [mot for mot in GLOSSAIRE if mot not in mots and mot + "s" not in mots]


if __name__ == "__main__":
    mots = ", ".join(mots_jamais_utilises())
    lancer(EXPERIENCE, f"\nMots du glossaire jamais utilisés par nos questions : {mots}.\n")
