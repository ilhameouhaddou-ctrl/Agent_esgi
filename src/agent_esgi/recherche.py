"""Les moteurs de recherche. Chacun donne un score à chaque passage pour une question."""

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer

from .documents import Chunk
from .reglages import Reglages
from .texte import tokeniser


def texte_indexe(chunk: Chunk, reglages: Reglages) -> str:
    """Le nom du document aide la recherche : il dit souvent de quoi parle la page."""
    if reglages.avec_nom_document:
        return f"{chunk.source} {chunk.texte}"
    return chunk.texte


class MoteurBM25:
    """Version finale : recherche par mots-clés."""

    def __init__(self, chunks: list[Chunk], reglages: Reglages = Reglages()):
        self.reglages = reglages
        mots = [tokeniser(texte_indexe(chunk, reglages), reglages) for chunk in chunks]
        self.bm25 = BM25Okapi(mots, k1=reglages.k1, b=reglages.b)

    def scores(self, question: str) -> np.ndarray:
        return self.bm25.get_scores(tokeniser(question, self.reglages))


class MoteurTfidf:
    """V1 : TF-IDF et similarité cosinus, sans préparation du texte."""

    def __init__(self, chunks: list[Chunk]):
        self.vectoriseur = TfidfVectorizer()
        self.vecteurs = self.vectoriseur.fit_transform([chunk.texte for chunk in chunks])

    def scores(self, question: str) -> np.ndarray:
        vecteur = self.vectoriseur.transform([question])
        return (self.vecteurs @ vecteur.T).toarray().ravel()


class MoteurE5:
    """Essai : embeddings multilingues (demande requirements-option.txt)."""

    def __init__(self, chunks: list[Chunk], reglages: Reglages = Reglages()):
        from sentence_transformers import SentenceTransformer

        self.modele = SentenceTransformer("intfloat/multilingual-e5-small")
        # E5 a été entraîné avec ces préfixes « passage: » et « query: ».
        textes = ["passage: " + texte_indexe(chunk, reglages) for chunk in chunks]
        self.vecteurs = self.modele.encode(textes, normalize_embeddings=True)

    def scores(self, question: str) -> np.ndarray:
        vecteur = self.modele.encode("query: " + question, normalize_embeddings=True)
        return self.vecteurs @ vecteur


def creer_moteur(chunks: list[Chunk], reglages: Reglages):
    if reglages.moteur == "tfidf":
        return MoteurTfidf(chunks)
    if reglages.moteur == "e5":
        return MoteurE5(chunks, reglages)
    return MoteurBM25(chunks, reglages)
