"""Le garde-fou : repère les questions hors sujet sans appeler le LLM."""

import math
import re
from collections import Counter

from .documents import Chunk
from .recherche import texte_indexe
from .reglages import Reglages
from .texte import elargir, tokeniser


class GardeFou:
    """Calcule la part des mots de la question présents dans les passages trouvés.

    Un mot rare compte plus qu'un mot courant : on pondère avec l'IDF.
    """

    def __init__(self, chunks: list[Chunk], reglages: Reglages = Reglages()):
        self.reglages = reglages
        self.nb_chunks = len(chunks)
        self.nb_chunks_avec_mot = Counter()
        for chunk in chunks:
            self.nb_chunks_avec_mot.update(self._mots_du_passage(chunk))

    def couverture(self, question: str, chunks: list[Chunk]) -> float:
        """Entre 0 (aucun mot trouvé) et 1 (tous les mots sont dans un même passage)."""
        mots_acceptes = self._mots_acceptes(question)
        total = sum(self._idf(mot) for mot in mots_acceptes)
        if total == 0:
            return 0.0

        meilleure = 0.0
        for chunk in chunks:
            mots_du_passage = self._mots_du_passage(chunk)
            trouve = 0.0
            for mot, equivalents in mots_acceptes.items():
                if equivalents & mots_du_passage:
                    trouve += self._idf(mot)
            meilleure = max(meilleure, trouve / total)
        return meilleure

    def _mots_du_passage(self, chunk: Chunk) -> set[str]:
        return set(tokeniser(texte_indexe(chunk, self.reglages), self.reglages))

    def _mots_acceptes(self, question: str) -> dict[str, set[str]]:
        """Pour chaque mot de la question, lui-même et ses équivalents du glossaire."""
        mots_acceptes = {}
        for mot in re.findall(r"\w+", question):
            racines = tokeniser(mot, self.reglages)
            if self.reglages.glossaire:
                mot = elargir(mot)
            for racine in racines:
                mots_acceptes[racine] = set(tokeniser(mot, self.reglages))
        return mots_acceptes

    def _idf(self, mot: str) -> float:
        return math.log(1 + self.nb_chunks / (1 + self.nb_chunks_avec_mot[mot]))
