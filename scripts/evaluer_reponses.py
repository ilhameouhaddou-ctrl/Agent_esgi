"""Note les réponses complètes avec un LLM juge (demande un .env rempli).

Une pause entre les questions respecte les limites du plan gratuit de Groq :
compter une quinzaine de minutes et environ 65 requêtes.
"""

import sys
import time

from commun import DOCUMENTS, RACINE, Agent, charger_jeux, ecrire_json
from dotenv import load_dotenv

from agent_esgi.llm import LLM, llm_depuis_env

PAUSE = 22  # secondes

CONSIGNES_JUGE = """Compare la réponse proposée à la réponse attendue.
Écris OUI si elle contient la même information sans la contredire, sinon NON.
Écris un seul mot."""


def juger(llm: LLM, question: str, attendue: str, proposee: str) -> bool:
    contenu = f"Question : {question}\nAttendue : {attendue}\nProposée : {proposee}"
    messages = [
        {"role": "system", "content": CONSIGNES_JUGE},
        {"role": "user", "content": contenu},
    ]
    return llm.repondre(messages).upper().startswith("OUI")


def evaluer_question(agent: Agent, cas: dict) -> dict:
    reponse = agent.repondre(cas["question"])
    juste = False
    if not reponse.refus:
        juste = juger(agent.llm, cas["question"], cas["reponse"], reponse.texte)
    pages = [chunk.reference for chunk in reponse.sources]
    return {**cas, "obtenue": reponse.texte, "pages": pages, "juste": juste}


def enregistrer(details: list[dict], hors_sujet: dict[str, bool]) -> None:
    """Appelée après chaque question, pour ne rien perdre en cas de coupure."""
    nb_justes = sum(detail["juste"] for detail in details)
    nb_refus = sum(hors_sujet.values())
    resultats = {
        "justesse": nb_justes / len(details),
        "refus_hors_sujet": nb_refus / max(len(hors_sujet), 1),
        "hors_sujet": hors_sujet,
        "details": details,
    }
    ecrire_json("reponses.json", resultats)


def main() -> None:
    load_dotenv(RACINE / ".env")
    llm = llm_depuis_env()
    if llm is None:
        sys.exit("Remplis LLM_API_KEY et LLM_MODEL dans .env avant de lancer ce script.")
    agent = Agent.depuis_dossier(DOCUMENTS, llm)
    jeu = charger_jeux()["bilan"]

    details = []
    hors_sujet = {}
    for cas in jeu["questions"]:
        detail = evaluer_question(agent, cas)
        details.append(detail)
        enregistrer(details, hors_sujet)
        print("OK " if detail["juste"] else "NON", cas["question"], flush=True)
        time.sleep(PAUSE)

    for question in jeu["hors_sujet"]:
        hors_sujet[question] = agent.repondre(question).refus
        enregistrer(details, hors_sujet)
        print("OK " if hors_sujet[question] else "NON", "(hors sujet)", question, flush=True)
        time.sleep(PAUSE)

    print("Relire les réponses à la main dans evaluation/resultats/reponses.json")


if __name__ == "__main__":
    main()
