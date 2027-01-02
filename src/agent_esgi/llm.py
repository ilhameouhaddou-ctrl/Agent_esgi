"""Accès au LLM par une API compatible OpenAI (Groq par défaut)."""

import os

from openai import OpenAI


class LLM:
    def __init__(self, cle: str, modele: str, url: str | None = None):
        self.client = OpenAI(api_key=cle, base_url=url, timeout=60, max_retries=5)
        self.modele = modele

    def repondre(self, messages: list[dict]) -> str:
        # Température 0 : la même question doit donner la même réponse.
        reponse = self.client.chat.completions.create(
            model=self.modele, messages=messages, temperature=0
        )
        return (reponse.choices[0].message.content or "").strip()


def llm_depuis_env() -> LLM | None:
    """Retourne None si l'API n'est pas configurée dans .env."""
    cle = os.getenv("LLM_API_KEY")
    modele = os.getenv("LLM_MODEL")
    if not cle or not modele:
        return None
    return LLM(cle, modele, os.getenv("LLM_BASE_URL") or None)
