"""Mesure si l'agent accepte les bonnes questions et refuse le hors sujet (sans LLM)."""

import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from agent_esgi.agent import Agent  # noqa: E402


def main() -> None:
    jeux = json.loads((RACINE / "evaluation/questions.json").read_text(encoding="utf-8"))
    agent = Agent.depuis_dossier(RACINE / "data/docs")
    bilan = {}
    for jeu in ("dev", "test"):
        utiles = [c["question"] for c in jeux[jeu]]
        hors_sujet = jeux[f"hors_sujet_{jeu}"]
        bilan[jeu] = {
            "refusees_a_tort": [q for q in utiles if not agent.chercher(q)[1]],
            "acceptees_a_tort": [q for q in hors_sujet if agent.chercher(q)[1]],
            "nb_utiles": len(utiles),
            "nb_hors_sujet": len(hors_sujet),
        }
    sortie = RACINE / "evaluation/resultats/refus.json"
    sortie.write_text(json.dumps(bilan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(bilan, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
