"""Profil « Expériences » du chat : compare la version finale à une variante.

On choisit une expérience, puis une variante, puis on pose une question.
Les expériences sont celles des scripts `exp_*.py` : on voit ici ce qu'ils mesurent.
"""

import importlib
import importlib.util
import sys
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path

import chainlit as cl

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))

from commun import DOCUMENTS, RESULTATS, Agent, Reglages  # noqa: E402

from agent_esgi.llm import llm_depuis_env  # noqa: E402
from agent_esgi.texte import elargir, tokeniser  # noqa: E402

NOMS = ["glossaire", "moteurs", "decoupage", "pretraitement", "bm25", "nb_passages", "garde_fou"]
if importlib.util.find_spec("sentence_transformers"):  # requirements-option.txt installé
    NOMS.append("embeddings")

EXPERIENCES = {nom: importlib.import_module(f"exp_{nom}").EXPERIENCE for nom in NOMS}


@lru_cache(maxsize=10)
def creer_agent(reglages: Reglages) -> Agent:
    return Agent.depuis_dossier(DOCUMENTS, llm_depuis_env(), reglages)


# --- Étape 1 : choisir une expérience ---


async def proposer_experiences():
    boutons = [
        cl.Action(name="choisir_experience", label=experience.titre, payload={"nom": nom})
        for nom, experience in EXPERIENCES.items()
    ]
    await cl.Message("**Quelle expérience veux-tu essayer ?**", actions=boutons).send()


# --- Étape 2 : choisir une variante ---


@cl.action_callback("choisir_experience")
async def choisir_experience(action: cl.Action):
    nom = action.payload["nom"]
    experience = EXPERIENCES[nom]
    boutons = [
        cl.Action(name="choisir_variante", label=variante, payload={"nom": nom, "variante": variante})
        for variante in experience.variantes
    ]
    contenu = f"### {experience.titre}\n{experience.question}\n\n"
    contenu += "**Choisis une variante à comparer avec la version finale :**"

    await cl.Message(contenu, actions=boutons).send()

    # Une seule question ne prouve rien : on montre aussi les scores sur nos 70 questions.
    mesures = RESULTATS / f"exp_{nom}.md"
    if mesures.exists():
        texte = mesures.read_text(encoding="utf-8")
        bouton = bouton_lire("Voir les scores sur les 70 questions", texte)
        await cl.Message("Et sur toutes nos questions ?", actions=[bouton]).send()


def bouton_lire(titre: str, texte: str) -> cl.Action:
    return cl.Action(name="lire", label=titre, payload={"titre": titre, "texte": texte})


@cl.action_callback("lire")
async def lire(action: cl.Action):
    """Ouvre un texte dans le panneau de droite."""
    await cl.ElementSidebar.set_title(action.payload["titre"])
    await cl.ElementSidebar.set_elements([cl.Text(content=action.payload["texte"])])


@cl.action_callback("choisir_variante")
async def choisir_variante(action: cl.Action):
    experience = EXPERIENCES[action.payload["nom"]]
    nom_variante = action.payload["variante"]
    variante = experience.variantes[nom_variante]
    cl.user_session.set("variante", variante)
    cl.user_session.set("nom_variante", nom_variante)

    boutons = [
        cl.Action(name="essayer", label=question, payload={"question": question})
        for question in experience.exemples
    ]
    contenu = f"### {experience.titre} : {nom_variante}\n"
    contenu += f"Réglage changé : {reglages_changes(variante)}\n\n"
    contenu += "**Écris une question, ou essaie un exemple :**"
    await cl.Message(contenu, actions=boutons).send()


def reglages_changes(variante: Reglages) -> str:
    avant = asdict(Reglages())
    changements = []
    for nom, valeur in asdict(variante).items():
        if valeur != avant[nom]:
            changements.append(f"`{nom}` : {en_francais(avant[nom])} → {en_francais(valeur)}")
    return ", ".join(changements)


def en_francais(valeur) -> str:
    if isinstance(valeur, bool):
        return "oui" if valeur else "non"
    return str(valeur).replace(".", ",")


# --- Étape 3 : comparer les deux versions sur une question ---


@cl.action_callback("essayer")
async def essayer(action: cl.Action):
    question = action.payload["question"]
    await cl.Message(question, type="user_message").send()
    await comparer(question)


async def comparer(question: str):
    variante = cl.user_session.get("variante")
    if variante is None:
        await proposer_experiences()
        return
    nom_variante = cl.user_session.get("nom_variante")
    await cl.ElementSidebar.set_elements([])  # ferme le panneau de la question précédente

    async with cl.Step(name="Recherche avec les deux versions", type="run"):
        agent_final = await cl.make_async(creer_agent)(Reglages())
        agent_variante = await cl.make_async(creer_agent)(variante)
        avant = await cl.make_async(agent_final.chercher)(question)
        apres = await cl.make_async(agent_variante.chercher)(question)

    contenu = f"| | Version finale | {nom_variante} |\n|---|---|---|\n"
    contenu += ligne("Mots cherchés", mots_cherches(agent_final, question),
                     mots_cherches(agent_variante, question))
    contenu += ligne("Garde-fou", decision(agent_final, question, avant),
                     decision(agent_variante, question, apres))
    contenu += ligne("Mots dans les passages", nombre_de_mots(avant), nombre_de_mots(apres))
    contenu += "\n**Passages trouvés**\n\n" + tableau_des_passages(avant, apres, nom_variante)

    boutons = [
        bouton_lire("Lire les passages de la version finale", texte_complet(avant)),
        bouton_lire("Lire les passages de la variante", texte_complet(apres)),
        cl.Action(name="changer", label="Changer d'expérience", payload={}),
    ]
    if agent_final.llm:
        bouton = cl.Action(
            name="comparer_reponses",
            label="Comparer les réponses du LLM",
            payload={"question": question},
        )
        boutons.insert(0, bouton)
    await cl.Message(contenu, actions=boutons).send()


def ligne(*cases) -> str:
    return "| " + " | ".join(str(case) for case in cases) + " |\n"


def mots_cherches(agent: Agent, question: str) -> str:
    if agent.reglages.glossaire:
        question = elargir(question)
    if agent.reglages.moteur != "bm25":  # les autres moteurs lisent la question entière
        return question
    return ", ".join(tokeniser(question, agent.reglages))


def decision(agent: Agent, question: str, passages: list) -> str:
    couverture = agent.garde_fou.couverture(question, passages)
    seuil = agent.reglages.seuil
    if agent.est_hors_sujet(question, passages):
        return f"❌ refusée ({couverture:.3f} < {seuil:.3f})"
    return f"✅ acceptée ({couverture:.3f} ≥ {seuil:.3f})"


def nombre_de_mots(passages: list) -> int:
    return sum(len(chunk.texte.split()) for chunk in passages)


def tableau_des_passages(avant: list, apres: list, nom_variante: str) -> str:
    references_avant = [chunk.reference for chunk in avant]
    references_apres = [chunk.reference for chunk in apres]
    tableau = f"| Rang | Version finale | {nom_variante} | Changement |\n|---|---|---|---|\n"
    for i in range(max(len(avant), len(apres))):
        reference_avant = references_avant[i] if i < len(avant) else "–"
        reference_apres = references_apres[i] if i < len(apres) else "–"
        changement = ""
        if i < len(apres):
            changement = mouvement(reference_apres, i, references_avant)
        tableau += ligne(i + 1, reference_avant, reference_apres, changement)

    sortis = [r for r in dict.fromkeys(references_avant) if r not in references_apres]
    if sortis:
        tableau += f"\nPassages perdus par la variante : {' ; '.join(sortis)}"
    return tableau


def mouvement(reference: str, place: int, references_avant: list[str]) -> str:
    """Compare la place d'un passage de la variante à celle de la version finale."""
    if reference not in references_avant:
        return "🆕 nouveau"
    ancienne_place = references_avant.index(reference)
    if place < ancienne_place:
        return f"⬆️ était {ancienne_place + 1}e"
    if place > ancienne_place:
        return f"⬇️ était {ancienne_place + 1}e"
    return "="


def texte_complet(passages: list) -> str:
    return "\n\n---\n\n".join(f"**{chunk.reference}**\n\n{chunk.texte}" for chunk in passages)


# --- Étape 4 : comparer les réponses, seulement à la demande (quota du LLM) ---


@cl.action_callback("comparer_reponses")
async def comparer_reponses(action: cl.Action):
    await action.remove()
    question = action.payload["question"]
    nom_variante = cl.user_session.get("nom_variante")
    versions = {"Version finale": Reglages(), nom_variante: cl.user_session.get("variante")}
    contenu = ""
    try:
        async with cl.Step(name="Rédaction des deux réponses", type="run"):
            for nom, reglages in versions.items():
                reponse = await cl.make_async(creer_agent(reglages).repondre)(question)
                contenu += f"**{nom}**\n\n{reponse.texte}\n\n"
    except Exception as erreur:  # réseau, quota ou clé refusée : on garde le chat ouvert
        contenu = f"Le LLM n'a pas répondu ({type(erreur).__name__}). Attends une minute."
    await cl.Message(contenu).send()


@cl.action_callback("changer")
async def changer(action: cl.Action):
    await proposer_experiences()
