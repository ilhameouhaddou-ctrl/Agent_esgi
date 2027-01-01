"""Note les réponses complètes avec un LLM juge (demande un .env rempli).

Une pause entre les questions respecte les limites du plan gratuit de Groq :
compter une quinzaine de minutes et environ 65 requêtes.
"""

import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from agent_esgi.agent import Agent  # noqa: E402
from agent_esgi.llm import LLM, llm_depuis_env  # noqa: E402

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


def enregistrer(details: list[dict], hors_sujet: dict[str, bool]) -> dict:
    """Écrit le bilan après chaque question, pour ne rien perdre en cas de coupure."""
    bilan = {
        "justesse": sum(d["juste"] for d in details) / len(details),
        "refus_hors_sujet": sum(hors_sujet.values()) / max(len(hors_sujet), 1),
        "hors_sujet": hors_sujet,
        "details": details,
    }
    sortie = RACINE / "evaluation/resultats/reponses.json"
    sortie.write_text(json.dumps(bilan, ensure_ascii=False, indent=1), encoding="utf-8")
    return bilan


def main() -> None:
    load_dotenv(RACINE / ".env")
    llm = llm_depuis_env()
    if llm is None:
        sys.exit("Remplis LLM_API_KEY et LLM_MODEL dans .env avant de lancer ce script.")
    jeux = json.loads((RACINE / "evaluation/questions_bilan.json").read_text(encoding="utf-8"))
    agent = Agent.depuis_dossier(RACINE / "data/docs", llm)
    details, hors_sujet = [], {}
    for cas in jeux["questions"]:
        reponse = agent.repondre(cas["question"])
        juste = not reponse.refus and juger(
            llm, cas["question"], cas["reponse"], reponse.texte
        )
        pages = [r.chunk.reference for r in reponse.sources]
        details.append({**cas, "obtenue": reponse.texte, "pages": pages, "juste": juste})
        enregistrer(details, hors_sujet)
        print("OK " if juste else "NON", cas["question"], flush=True)
        time.sleep(PAUSE)
    for question in jeux["hors_sujet"]:
        reponse = agent.repondre(question)
        hors_sujet[question] = reponse.refus
        if not reponse.refus:
            print("     réponse :", reponse.texte)
        enregistrer(details, hors_sujet)
        print("OK " if hors_sujet[question] else "NON", "(hors sujet)", question, flush=True)
        time.sleep(PAUSE)
    bilan = enregistrer(details, hors_sujet)
    print(f"Justesse {bilan['justesse']:.0%}, refus hors sujet {bilan['refus_hors_sujet']:.0%}")
    print("Relire les réponses à la main dans evaluation/resultats/reponses.json")


if __name__ == "__main__":
    main()
