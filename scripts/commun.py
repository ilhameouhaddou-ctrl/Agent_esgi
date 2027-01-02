"""Ce que partagent les scripts : chemins, questions, mesures et résultats."""

import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from agent_esgi.agent import Agent  # noqa: E402
from agent_esgi.documents import Chunk  # noqa: E402
from agent_esgi.reglages import Reglages  # noqa: E402
from agent_esgi.texte import sans_accents  # noqa: E402

DOCUMENTS = RACINE / "data/docs"
RESULTATS = RACINE / "evaluation/resultats"


def creer_agent(reglages: Reglages = Reglages()) -> Agent:
    """L'agent sans LLM : il suffit pour mesurer la recherche et le garde-fou."""
    return Agent.depuis_dossier(DOCUMENTS, reglages=reglages)


def lire_json(chemin: Path):
    return json.loads(chemin.read_text(encoding="utf-8"))


def ecrire_json(nom: str, contenu) -> None:
    texte = json.dumps(contenu, ensure_ascii=False, indent=1)
    (RESULTATS / nom).write_text(texte, encoding="utf-8")


def charger_jeux() -> dict:
    """Les trois jeux : `dev` pour choisir, `test` et `bilan` pour confirmer."""
    jeux = lire_json(RACINE / "evaluation/questions.json")
    bilan = lire_json(RACINE / "evaluation/questions_bilan.json")
    return {
        "dev": {"questions": jeux["dev"], "hors_sujet": jeux["hors_sujet_dev"]},
        "test": {"questions": jeux["test"], "hors_sujet": jeux["hors_sujet_test"]},
        "bilan": {"questions": bilan["questions"], "hors_sujet": bilan["hors_sujet"]},
    }


def simplifier(texte: str) -> str:
    texte = sans_accents(texte).replace("’", "'")
    return re.sub(r"\s+", " ", texte)


def est_bon(chunk: Chunk, cas: dict) -> bool:
    """Un passage est bon s'il vient du bon document et contient l'extrait attendu."""
    for preuve in cas["preuves"]:
        bon_document = chunk.source == preuve["source"]
        if bon_document and simplifier(preuve["extrait"]) in simplifier(chunk.texte):
            return True
    return False


def rang(agent: Agent, cas: dict) -> int | None:
    """La place du premier bon passage parmi les 10 premiers, ou None."""
    for place, chunk in enumerate(agent.chercher(cas["question"], 10), start=1):
        if est_bon(chunk, cas):
            return place
    return None


def est_refusee(agent: Agent, question: str) -> bool:
    return agent.est_hors_sujet(question, agent.chercher(question))


def mesurer(agent: Agent, jeu: dict) -> dict:
    questions = [cas["question"] for cas in jeu["questions"]]
    rangs = [rang(agent, cas) for cas in jeu["questions"]]
    nb_passages = agent.reglages.nb_passages

    mots_envoyes = 0
    for question in questions:
        mots_envoyes += sum(len(chunk.texte.split()) for chunk in agent.chercher(question))

    return {
        # MRR : moyenne de 1/rang. 1 = la bonne page est toujours première.
        "mrr": sum(1 / r for r in rangs if r) / len(rangs),
        # Part des questions où le LLM reçoit une bonne page (hit@5 par défaut).
        "hit": sum(1 for r in rangs if r and r <= nb_passages) / len(rangs),
        "mots_envoyes": round(mots_envoyes / len(questions)),
        "refus_a_tort": sum(est_refusee(agent, q) for q in questions),
        "hors_sujet_refuses": sum(est_refusee(agent, q) for q in jeu["hors_sujet"]),
        "rangs": rangs,
    }
