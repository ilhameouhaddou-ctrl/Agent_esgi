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
load_dotenv(RACINE / ".env")

import app_experiences  # noqa: E402

from agent_esgi.reglages import Reglages  # noqa: E402

RETOURS = RACINE / "data/retours.jsonl"
EXEMPLES = {
    "Justifier une absence": "J'ai combien de temps pour justifier une absence ?",
    "Score au TOEIC": "Il faut quel score au TOEIC pour avoir le diplôme de mastère ?",
    "Inscription au TOSA": "Comment s'inscrire au TOSA ?",
}

# L'agent ne lit pas les pièces jointes : on retire le trombone.
config.features.spontaneous_file_upload.enabled = False

# Construit une seule fois, au démarrage du serveur, et partagé entre les conversations.
AGENT = app_experiences.creer_agent(Reglages())


@cl.set_chat_profiles
async def profils():
    exemples = [cl.Starter(label=titre, message=texte) for titre, texte in EXEMPLES.items()]
    return [
        cl.ChatProfile(
            name="Assistant",
            markdown_description="Pose une question sur l'école.",
            starters=exemples,
            default=True,
        ),
        cl.ChatProfile(
            name="Expériences",
            markdown_description="Compare la version finale à d'autres réglages.",
        ),
    ]


def mode_experiences() -> bool:
    return cl.user_session.get("chat_profile") == "Expériences"


@cl.on_chat_start
async def demarrer():
    cl.user_session.set("historique", [])
    if mode_experiences():
        await app_experiences.proposer_experiences()


@cl.on_message
async def recevoir(message: cl.Message):
    await cl.ElementSidebar.set_elements([])  # ferme les sources de la question précédente
    if mode_experiences():
        await app_experiences.comparer(message.content)
    else:
        await repondre(message.content)


async def repondre(question: str):
    historique = cl.user_session.get("historique")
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

    await envoyer_reponse(question, reponse)
    historique.append({"role": "user", "content": question})
    historique.append({"role": "assistant", "content": reponse.texte})


async def envoyer_reponse(question: str, reponse):
    contenu = reponse.texte
    sources = []
    if reponse.sources:
        contenu += "\n\n**Sources**\n"
    for numero, chunk in enumerate(reponse.sources, start=1):
        # Chainlit transforme en lien le nom d'un élément écrit dans le message.
        nom = f"{numero} · {chunk.reference}"
        contenu += f"- {nom}\n"
        sources.append(cl.Text(name=nom, content=chunk.texte, display="side"))

    signaler = cl.Action(
        name="signaler",
        label="Signaler un problème",
        payload={"question": question, "reponse": reponse.texte},
    )
    await cl.Message(contenu, elements=sources, actions=[signaler]).send()


@cl.action_callback("signaler")
async def signaler(action: cl.Action):
    ligne = {"date": datetime.now().isoformat(), **action.payload}
    with RETOURS.open("a", encoding="utf-8") as fichier:
        fichier.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    await action.remove()
    await cl.Message("Merci, le problème est enregistré.").send()
