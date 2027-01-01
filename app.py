"""Interface de chat. Lancer avec : streamlit run app.py"""

import json
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from openai import RateLimitError

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE / "src"))

from agent_esgi.agent import Agent  # noqa: E402
from agent_esgi.llm import llm_depuis_env  # noqa: E402

DOSSIER_DOCS = RACINE / "data/docs"
RETOURS = RACINE / "data/retours.jsonl"


@st.cache_resource(show_spinner="Lecture des documents…")
def charger_agent() -> Agent:
    load_dotenv(RACINE / ".env")
    return Agent.depuis_dossier(DOSSIER_DOCS, llm_depuis_env())


def signaler(question: str, reponse: str) -> None:
    ligne = {"date": datetime.now().isoformat(), "question": question, "reponse": reponse}
    with RETOURS.open("a", encoding="utf-8") as fichier:
        fichier.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    st.toast("Merci, le problème est enregistré.")


def afficher(message: dict, numero: int) -> None:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "user":
            return
        for i, (reference, texte) in enumerate(message["sources"], 1):
            with st.expander(f"[{i}] {reference}"):
                st.text(texte)
        st.button(
            "Signaler un problème",
            key=f"signaler-{numero}",
            on_click=signaler,
            args=(message["question"], message["content"]),
        )


st.set_page_config(page_title="Agent ESGI", page_icon="🎓")
st.title("Agent ESGI")
st.caption("Pose une question : je réponds à partir des documents, avec les sources.")

try:
    agent = charger_agent()
except ValueError as erreur:
    st.warning(str(erreur))
    st.stop()

messages = st.session_state.setdefault("messages", [])
if question := st.chat_input("Ta question"):
    historique = [{"role": m["role"], "content": m["content"]} for m in messages]
    try:
        reponse = agent.repondre(question, historique)
    except RateLimitError:
        st.error("Limite de l'API atteinte. Attends une minute, puis réessaie.")
    except Exception as erreur:  # réseau, quota ou clé refusée : on garde le chat ouvert
        st.error(f"L'API du LLM n'a pas répondu ({type(erreur).__name__}). Réessaie.")
    else:
        sources = [(r.chunk.reference, r.chunk.texte) for r in reponse.sources]
        messages.append({"role": "user", "content": question})
        messages.append(
            {
                "role": "assistant",
                "content": reponse.texte,
                "sources": sources,
                "question": question,
            }
        )
for numero, message in enumerate(messages):
    afficher(message, numero)
