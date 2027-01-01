"""Moteurs de recherche : mots-clés (BM25), vecteurs, et fusion des deux."""

import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol

import numpy as np
import snowballstemmer
from rank_bm25 import BM25Okapi
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from .documents import Chunk

_STEMMER = snowballstemmer.stemmer("french")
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
    decompose = unicodedata.normalize("NFKD", texte.lower())
    return "".join(c for c in decompose if not unicodedata.combining(c))


@lru_cache(maxsize=50_000)
def _racine(mot: str) -> str:
    return _STEMMER.stemWord(mot)


def tokeniser(texte: str) -> list[str]:
    mots = re.findall(r"[a-z0-9]+", sans_accents(texte))
    return [_racine(mot) for mot in mots if mot not in MOTS_VIDES]


def elargir(question: str) -> str:
    """Ajoute à la question les mots équivalents du glossaire."""
    normalisee = sans_accents(question)
    ajouts = [
        equivalents
        for mot, equivalents in GLOSSAIRE.items()
        if re.search(rf"\b{re.escape(mot)}s?\b", normalisee)
    ]
    return " ".join([question, *ajouts])


@dataclass(frozen=True)
class Resultat:
    chunk: Chunk
    score: float


class Moteur(Protocol):
    chunks: list[Chunk]

    def scores(self, question: str) -> np.ndarray: ...


class MoteurTfidf:
    """V1 : TF-IDF brut et similarité cosinus."""

    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self._vectoriseur = TfidfVectorizer()
        self._matrice = self._vectoriseur.fit_transform(c.texte for c in chunks)

    def scores(self, question: str) -> np.ndarray:
        return (self._matrice @ self._vectoriseur.transform([question]).T).toarray().ravel()


class MoteurBM25:
    """Mots-clés avec racinisation ; le nom du document compte aussi."""

    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self._bm25 = BM25Okapi([tokeniser(f"{c.source} {c.texte}") for c in chunks])

    def scores(self, question: str) -> np.ndarray:
        return self._bm25.get_scores(tokeniser(question))


class MoteurLSA:
    """Vecteurs denses légers : n-grammes de caractères réduits par SVD."""

    def __init__(self, chunks: list[Chunk], dimensions: int = 150):
        self.chunks = chunks
        self._vectoriseur = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(3, 5), preprocessor=sans_accents, sublinear_tf=True
        )
        matrice = self._vectoriseur.fit_transform(f"{c.source} {c.texte}" for c in chunks)
        self._svd = TruncatedSVD(min(dimensions, min(matrice.shape) - 1), random_state=0)
        self._vecteurs = normalize(self._svd.fit_transform(matrice))

    def scores(self, question: str) -> np.ndarray:
        vecteur = self._svd.transform(self._vectoriseur.transform([question]))
        return self._vecteurs @ normalize(vecteur).ravel()


class MoteurEmbeddings:
    """Embeddings neuronaux multilingues (demande requirements-option.txt)."""

    def __init__(self, chunks: list[Chunk], modele: str = "intfloat/multilingual-e5-small"):
        from sentence_transformers import SentenceTransformer

        self.chunks = chunks
        self._modele = SentenceTransformer(modele)
        passages = [f"passage: {c.source} {c.texte}" for c in chunks]
        self._vecteurs = self._modele.encode(passages, normalize_embeddings=True)

    def scores(self, question: str) -> np.ndarray:
        return self._vecteurs @ self._modele.encode(f"query: {question}", normalize_embeddings=True)


class MoteurHybride:
    """Fusionne plusieurs classements par Reciprocal Rank Fusion."""

    def __init__(self, moteurs: list[Moteur], constante: int = 60):
        self.chunks = moteurs[0].chunks
        self._moteurs = moteurs
        self._constante = constante

    def scores(self, question: str) -> np.ndarray:
        total = np.zeros(len(self.chunks))
        for moteur in self._moteurs:
            ordre = np.argsort(-moteur.scores(question), kind="stable")
            total[ordre] += 1 / (self._constante + np.arange(1, len(ordre) + 1))
        return total


class MoteurElargi:
    """Élargit la question avec le glossaire avant d'appeler un autre moteur."""

    def __init__(self, moteur: Moteur):
        self.chunks = moteur.chunks
        self._moteur = moteur

    def scores(self, question: str) -> np.ndarray:
        return self._moteur.scores(elargir(question))


def chercher(moteur: Moteur, question: str, k: int = 5) -> list[Resultat]:
    scores = moteur.scores(question)
    ordre = np.argsort(-scores, kind="stable")[:k]
    return [Resultat(moteur.chunks[i], float(scores[i])) for i in ordre]


class DetecteurHorsSujet:
    """Mesure la part de la question (pondérée par l'IDF) couverte par les passages."""

    def __init__(self, chunks: list[Chunk]):
        ensembles = [set(tokeniser(f"{c.source} {c.texte}")) for c in chunks]
        frequences: dict[str, int] = {}
        for ensemble in ensembles:
            for mot in ensemble:
                frequences[mot] = frequences.get(mot, 0) + 1
        self._n = len(chunks)
        self._frequences = frequences

    def _idf(self, mot: str) -> float:
        return float(np.log(1 + self._n / (1 + self._frequences.get(mot, 0))))

    def couverture(self, question: str, resultats: list[Resultat]) -> float:
        # Chaque mot de la question est accepté s'il est présent, lui ou un équivalent.
        racines = {
            tokeniser(mot)[0]: set(tokeniser(elargir(mot)))
            for mot in re.findall(r"[a-z0-9]+", sans_accents(question))
            if tokeniser(mot)
        }
        if not racines or not resultats:
            return 0.0
        total = sum(self._idf(racine) for racine in racines)

        def part(resultat: Resultat) -> float:
            presents = set(tokeniser(f"{resultat.chunk.source} {resultat.chunk.texte}"))
            return sum(self._idf(r) for r, mots in racines.items() if mots & presents) / total

        return max(part(r) for r in resultats)
