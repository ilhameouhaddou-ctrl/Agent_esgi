"""Note les réponses complètes avec un LLM juge (demande un .env rempli)."""

import json
import sys
from pathlib import Path

from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from agent_esgi.agent import Agent  # noqa: E402
from agent_esgi.llm import LLM, llm_depuis_env  # noqa: E402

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


def main() -> None:
    load_dotenv(RACINE / ".env")
    llm = llm_depuis_env()
    if llm is None:
        sys.exit("Remplis LLM_API_KEY et LLM_MODEL dans .env avant de lancer ce script.")
    jeux = json.loads((RACINE / "evaluation/questions.json").read_text(encoding="utf-8"))
    agent = Agent.depuis_dossier(RACINE / "data/docs", llm)
    details = []
    for cas in jeux["test"]:
        texte = agent.repondre(cas["question"]).texte
        juste = juger(llm, cas["question"], cas["reponse"], texte)
        details.append({**cas, "obtenue": texte, "juste": juste})
    refus = [agent.repondre(q).refus for q in jeux["hors_sujet_test"]]
    bilan = {
        "justesse": sum(d["juste"] for d in details) / len(details),
        "refus_hors_sujet": sum(refus) / len(refus),
        "details": details,
    }
    sortie = RACINE / "evaluation/resultats/reponses.json"
    sortie.write_text(json.dumps(bilan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Justesse {bilan['justesse']:.0%}, refus hors sujet {bilan['refus_hors_sujet']:.0%}")
    print(f"Relire les réponses à la main dans {sortie.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
