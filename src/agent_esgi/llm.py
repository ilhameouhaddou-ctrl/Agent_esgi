"""Accès au LLM par une API compatible OpenAI."""

from __future__ import annotations

import os
from typing import Protocol

Message = dict[str, str]


class LLM(Protocol):
    def repondre(self, messages: list[Message]) -> str: ...


class LLMApi:
    def __init__(self, cle: str, modele: str, url: str | None = None):
        from openai import OpenAI

        self._client = OpenAI(api_key=cle, base_url=url or None, timeout=60, max_retries=5)
        self._modele = modele

    def repondre(self, messages: list[Message]) -> str:
        # Température 0 : la même question doit donner la même réponse.
        reponse = self._client.chat.completions.create(
            model=self._modele, messages=messages, temperature=0
        )
        return (reponse.choices[0].message.content or "").strip()


def llm_depuis_env() -> LLMApi | None:
    """Retourne None si l'API n'est pas configurée dans .env."""
    cle, modele = os.getenv("LLM_API_KEY"), os.getenv("LLM_MODEL")
    return LLMApi(cle, modele, os.getenv("LLM_BASE_URL")) if cle and modele else None
