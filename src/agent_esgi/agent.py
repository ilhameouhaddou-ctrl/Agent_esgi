"""L'agent : reformule, cherche, refuse si besoin, puis rédige avec ses sources."""

import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .documents import Chunk, decouper, lire_dossier
from .garde_fou import GardeFou
from .llm import LLM
from .recherche import creer_moteur
from .reglages import Reglages
from .texte import elargir

REFUS = "Je ne trouve pas cette information dans les documents."

# Contexte et règles de réponse, modifiables sans toucher au code.
SOCLE = Path(__file__).resolve().parents[2] / "socle.md"

CONSIGNES_REFORMULATION = """Réécris la dernière question pour qu'elle se comprenne
sans la conversation. Renvoie seulement la question, sans y répondre."""


@dataclass
class Reponse:
    texte: str
    sources: list[Chunk] = field(default_factory=list)
    refus: bool = False


class Agent:
    def __init__(
        self, chunks: list[Chunk], llm: LLM | None = None, reglages: Reglages = Reglages()
    ):
        if not chunks:
            raise ValueError("Aucun document lisible : ajoutez des fichiers dans data/docs.")
        self.chunks = chunks
        self.llm = llm
        self.reglages = reglages
        self.moteur = creer_moteur(chunks, reglages)
        self.garde_fou = GardeFou(chunks, reglages)

    @classmethod
    def depuis_dossier(
        cls, dossier: Path, llm: LLM | None = None, reglages: Reglages = Reglages()
    ) -> "Agent":
        pages = lire_dossier(dossier)
        return cls(decouper(pages, reglages), llm, reglages)

    def repondre(self, question: str, historique: list[dict] | None = None) -> Reponse:
        if self.llm and historique:
            question = self.reformuler(question, historique)

        passages = self.chercher(question)
        if self.est_hors_sujet(question, passages):
            return Reponse(REFUS, refus=True)
        if self.llm is None:
            return Reponse("Voici les passages les plus proches (aucun LLM configuré).", passages)

        texte = self.rediger(question, passages)
        if not texte or REFUS in texte:
            return Reponse(REFUS, refus=True)
        return Reponse(texte, passages)

    def reformuler(self, question: str, historique: list[dict]) -> str:
        """« Et elle ferme quand ? » devient « Quand ferme la bibliothèque ? »."""
        conversation = ""
        for message in historique[-4:]:
            conversation += f"{message['role']} : {message['content']}\n"
        contenu = f"Conversation :\n{conversation}\nDernière question : {question}"
        return self.demander_au_llm(CONSIGNES_REFORMULATION, contenu) or question

    def chercher(self, question: str, nombre: int | None = None) -> list[Chunk]:
        """Retourne les meilleurs passages, du plus proche au moins proche."""
        if self.reglages.glossaire:
            question = elargir(question)
        scores = self.moteur.scores(question)
        ordre = np.argsort(-scores, kind="stable")
        return [self.chunks[i] for i in ordre[: nombre or self.reglages.nb_passages]]

    def est_hors_sujet(self, question: str, passages: list[Chunk]) -> bool:
        return self.garde_fou.couverture(question, passages) < self.reglages.seuil

    def rediger(self, question: str, passages: list[Chunk]) -> str:
        contenu = "Passages :\n"
        for numero, chunk in enumerate(passages, start=1):
            contenu += f"[{numero}] ({chunk.reference})\n{chunk.texte}\n\n"
        contenu += f"Question : {question}"
        texte = self.demander_au_llm(SOCLE.read_text(encoding="utf-8"), contenu)
        # Certains modèles écrivent 【1†L4-L5】 au lieu de [1].
        return re.sub(r"【(\d+)[^】]*】", r" [\1]", texte)

    def demander_au_llm(self, consignes: str, contenu: str) -> str:
        messages = [
            {"role": "system", "content": consignes},
            {"role": "user", "content": contenu},
        ]
        return self.llm.repondre(messages)
