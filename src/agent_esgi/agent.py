"""L'agent : reformule, cherche, refuse si besoin, puis rédige avec ses sources."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import documents as doc
from . import recherche as rech
from .llm import LLM, Message

# Choisi sur le jeu dev : voir RAPPORT.md, partie « Savoir dire non ».
SEUIL_COUVERTURE = 0.40
NB_PASSAGES = 5
REFUS = "Je ne trouve pas cette information dans les documents."

# Contexte et règles de réponse, modifiables sans toucher au code.
SOCLE = Path(__file__).resolve().parents[2] / "socle.md"

CONSIGNES_REFORMULATION = """Réécris la dernière question pour qu'elle se comprenne
sans la conversation. Renvoie seulement la question, sans y répondre."""


def _citations(texte: str) -> str:
    """Certains modèles écrivent 【1†L4-L5】 au lieu de [1]."""
    return re.sub(r"【(\d+)[^】]*】", r" [\1]", texte)


@dataclass
class Reponse:
    texte: str
    sources: list[rech.Resultat] = field(default_factory=list)
    refus: bool = False


class Agent:
    def __init__(self, chunks: list[doc.Chunk], llm: LLM | None = None):
        if not chunks:
            raise ValueError("Aucun document lisible : ajoutez des fichiers dans data/docs.")
        moteurs = [rech.MoteurBM25(chunks), rech.MoteurLSA(chunks)]
        self._moteur = rech.MoteurElargi(rech.MoteurHybride(moteurs))
        self._hors_sujet = rech.DetecteurHorsSujet(chunks)
        self._llm = llm

    @classmethod
    def depuis_dossier(cls, dossier: Path, llm: LLM | None = None) -> "Agent":
        pages = doc.retirer_animations(doc.lire_dossier(dossier))
        return cls(doc.decouper_par_page(pages), llm)

    def chercher(self, question: str) -> tuple[list[rech.Resultat], bool]:
        """Retourne les passages et indique si la question semble couverte."""
        resultats = rech.chercher(self._moteur, question, NB_PASSAGES)
        couverte = self._hors_sujet.couverture(question, resultats) >= SEUIL_COUVERTURE
        return resultats, couverte

    def repondre(self, question: str, historique: list[Message] | None = None) -> Reponse:
        question = self._reformuler(question, historique or [])
        resultats, couverte = self.chercher(question)
        if not couverte:
            return Reponse(REFUS, refus=True)
        if self._llm is None:
            return Reponse("Voici les passages les plus proches (aucun LLM configuré).", resultats)
        passages = "\n\n".join(
            f"[{i}] ({r.chunk.reference})\n{r.chunk.texte}" for i, r in enumerate(resultats, 1)
        )
        texte = self._llm.repondre(
            [
                {"role": "system", "content": SOCLE.read_text(encoding="utf-8")},
                {"role": "user", "content": f"Passages :\n{passages}\n\nQuestion : {question}"},
            ]
        )
        refus = not texte or REFUS in texte
        return Reponse(REFUS, refus=True) if refus else Reponse(_citations(texte), resultats)

    def _reformuler(self, question: str, historique: list[Message]) -> str:
        if self._llm is None or not historique:
            return question
        echanges = "\n".join(f"{m['role']} : {m['content']}" for m in historique[-4:])
        contenu = f"Conversation :\n{echanges}\n\nDernière question : {question}"
        messages = [
            {"role": "system", "content": CONSIGNES_REFORMULATION},
            {"role": "user", "content": contenu},
        ]
        return self._llm.repondre(messages) or question
