"""Préparation du texte avant la recherche : mots, racines et glossaire."""

import re
import unicodedata
from functools import lru_cache

import snowballstemmer

from .reglages import Reglages

STEMMER = snowballstemmer.stemmer("french")
MOTS_VIDES = frozenset(
    """ai combien dois doit es etes ont suis veux veut
    a au aux avec c ce ces cet cette comment d dans de des donc du elle en entre est et
    etre eu faire fait faut il ils j je l la le les leur lors m ma mais me mes mon n ne nous on
    ou par pas peut plus pour pourquoi qu quand que quel quelle quelles quels qui quoi s sa se
    sert ses si son sont sur t te tu un une utilise utiliser vous y
    an and are be by can do does for how in is it of or the this to what when which with""".split()
)

# Les étudiants et les documents de l'école n'emploient pas les mêmes mots.
GLOSSAIRE = {
    "etudiant": "apprenant",
    "eleve": "apprenant",
    "prof": "intervenant",
    "professeur": "intervenant",
    "matiere": "unite valeur UV",
    "examen": "partiel epreuve",
    "partiel": "examen epreuve",
    "tricher": "fraude",
    "triche": "fraude",
    "rater": "absence",
    "rate": "absence",
    "malade": "maladie medical absence",
    "vire": "exclusion exclu",
    "renvoye": "exclusion exclu",
    "redoubler": "redoublement",
    "justifier": "justificatif",
    "chatgpt": "IA generative",
    "nlp": "traitement automatique langues naturelles",
    "handicape": "handicap amenagement",
    "classe": "salle",
    "manger": "repas nourriture dejeuner",
    "stage": "entreprise",
    "boulot": "entreprise",
    "rompre": "rupture",
    "fumer": "tabac",
    "cybersecurite": "security",
    "journee": "day",
    "bourse": "aide financement",
    "argent": "aide financement bourse",
    "vacances": "conges",
}


def sans_accents(texte: str) -> str:
    """« Élève » devient « eleve »."""
    decompose = unicodedata.normalize("NFKD", texte.lower())
    return "".join(lettre for lettre in decompose if not unicodedata.combining(lettre))


@lru_cache(maxsize=None)  # chaque mot revient souvent : on ne calcule sa racine qu'une fois
def racine(mot: str) -> str:
    return STEMMER.stemWord(mot)


def tokeniser(texte: str, reglages: Reglages = Reglages()) -> list[str]:
    """Transforme un texte en liste de racines : « les absences » devient [« absenc »]."""
    texte = sans_accents(texte) if reglages.retirer_accents else texte.lower()
    mots = re.findall(r"[^\W_]+", texte)
    if reglages.retirer_mots_vides:
        mots = [mot for mot in mots if mot not in MOTS_VIDES]
    if reglages.raciniser:
        mots = [racine(mot) for mot in mots]
    return mots


def elargir(question: str) -> str:
    """Ajoute à la question les mots de l'école : « prof » ajoute « intervenant »."""
    mots = re.findall(r"[a-z0-9]+", sans_accents(question))
    ajouts = []
    for mot, equivalents in GLOSSAIRE.items():
        if mot in mots or mot + "s" in mots:
            ajouts.append(equivalents)
    return " ".join([question] + ajouts)
