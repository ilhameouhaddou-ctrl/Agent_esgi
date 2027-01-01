"""Interface de chat Chainlit. Lancer avec : chainlit run app_chainlit.py"""

import json
import sys
from datetime import datetime
from pathlib import Path

import chainlit as cl
from chainlit.config import config
from dotenv import load_dotenv
from openai import RateLimitError

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE / "src"))

from agent_esgi.agent import Agent  # noqa: E402
from agent_esgi.llm import llm_depuis_env  # noqa: E402

RETOURS = RACINE / "data/retours.jsonl"
EXEMPLES = {
    "Justifier une absence": "J'ai combien de temps pour justifier une absence ?",
    "Score au TOEIC": "Il faut quel score au TOEIC pour avoir le diplôme de mastère ?",
    "Inscription au TOSA": "Comment s'inscrire au TOSA ?",
}

# L'agent ne lit pas les pièces jointes : on retire le trombone.
config.features.spontaneous_file_upload.enabled = False

# Construit une seule fois, au démarrage du serveur, et partagé entre les conversations.
load_dotenv(RACINE / ".env")
AGENT = Agent.depuis_dossier(RACINE / "data/docs", llm_depuis_env())


@cl.set_starters
async def exemples():
    return [cl.Starter(label=titre, message=question) for titre, question in EXEMPLES.items()]


@cl.on_chat_start
async def demarrer():
    cl.user_session.set("historique", [])


@cl.on_message
async def repondre(message: cl.Message):
    question = message.content
    historique = cl.user_session.get("historique")
    await cl.ElementSidebar.set_elements([])  # ferme les sources de la question précédente
    try:
        # L'agent est synchrone : un fil séparé évite de bloquer les autres étudiants.
        async with cl.Step(name="Recherche dans les documents", type="run"):
            reponse = await cl.make_async(AGENT.repondre)(question, historique)
    except RateLimitError:
        await cl.Message("Limite de l'API atteinte. Attends une minute, puis réessaie.").send()
        return
    except Exception as erreur:  # réseau ou clé refusée : on garde le chat ouvert
        await cl.Message(f"Le LLM n'a pas répondu ({type(erreur).__name__}). Réessaie.").send()
        return

    # Chainlit transforme en lien le nom d'un élément écrit dans le message.
    sources = [
        cl.Text(name=f"{i} · {r.chunk.reference}", content=r.chunk.texte, display="side")
        for i, r in enumerate(reponse.sources, 1)
    ]
    contenu = reponse.texte
    if sources:
        contenu += "\n\n**Sources**\n" + "\n".join(f"- {s.name}" for s in sources)
    signaler = cl.Action(
        name="signaler",
        label="Signaler un problème",
        payload={"question": question, "reponse": reponse.texte},
    )
    await cl.Message(contenu, elements=sources, actions=[signaler]).send()
    historique += [
        {"role": "user", "content": question},
        {"role": "assistant", "content": reponse.texte},
    ]


@cl.action_callback("signaler")
async def signaler(action: cl.Action):
    ligne = {"date": datetime.now().isoformat(), **action.payload}
    with RETOURS.open("a", encoding="utf-8") as fichier:
        fichier.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    await action.remove()
    await cl.Message("Merci, le problème est enregistré.").send()
