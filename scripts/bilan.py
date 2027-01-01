"""Teste l'agent complet, sans LLM, et écrit un bilan question par question."""

import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RACINE / "src"), str(RACINE / "scripts")]

from agent_esgi.agent import Agent  # noqa: E402
from evaluer_recherche import est_bon  # noqa: E402

PREMIER, TOP5, RATE, REFUS = (
    "Bonne page en premier",
    "Bonne page entre 2 et 5",
    "Mauvaises pages",
    "Refus à tort",
)


def classer(agent: Agent, cas: dict) -> tuple[str, str]:
    """Retourne le résultat et la première page proposée."""
    resultats, couverte = agent.chercher(cas["question"])
    page = resultats[0].chunk.reference
    if not couverte:
        return REFUS, page
    rangs = [i for i, r in enumerate(resultats, 1) if est_bon(r.chunk, cas)]
    if not rangs:
        return RATE, page
    return (PREMIER if rangs[0] == 1 else TOP5), page


def main() -> None:
    jeu = json.loads((RACINE / "evaluation/questions_bilan.json").read_text(encoding="utf-8"))
    agent = Agent.depuis_dossier(RACINE / "data/docs")
    classes = [(cas, *classer(agent, cas)) for cas in jeu["questions"]]
    hors_sujet = [(q, not agent.chercher(q)[1]) for q in jeu["hors_sujet"]]

    n = len(classes)
    lignes = ["# Bilan du chatbot", "", f"## {n} questions sur les documents", ""]
    lignes += ["| Résultat | Nombre | Part |", "|---|---|---|"]
    for etat in (PREMIER, TOP5, RATE, REFUS):
        total = sum(c[1] == etat for c in classes)
        lignes.append(f"| {etat} | {total} | {total / n:.0%} |")
    refusees = sum(refusee for _, refusee in hors_sujet)
    lignes += ["", f"Questions hors sujet bien refusées : {refusees} sur {len(hors_sujet)}.", ""]
    lignes += ["## Détail", "", "| Question | Résultat | Première page proposée |", "|---|---|---|"]
    lignes += [f"| {cas['question']} | {etat} | {page} |" for cas, etat, page in classes]
    lignes += [f"| {q} | {'Bien refusée' if ok else 'Acceptée à tort'} | – |" for q, ok in hors_sujet]
    texte = "\n".join(lignes) + "\n"
    (RACINE / "evaluation/resultats/bilan.md").write_text(texte, encoding="utf-8")
    print(texte)


if __name__ == "__main__":
    main()
