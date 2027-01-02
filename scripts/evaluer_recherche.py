"""Mesure la recherche de la version finale avec le MRR et le hit@5 (sans LLM).

Pour comparer avec d'autres réglages, voir les scripts `exp_*.py`.
"""

from commun import charger_jeux, creer_agent, ecrire_json, mesurer


def main() -> None:
    agent = creer_agent()
    resultats = {}
    for nom, jeu in charger_jeux().items():
        mesures = mesurer(agent, jeu)
        resultats[nom] = {
            "mrr": mesures["mrr"],
            "hit5": mesures["hit"],
            "rangs": mesures["rangs"],
        }
        print(f"{nom:6} MRR {mesures['mrr']:.3f}   hit@5 {mesures['hit']:.2f}")
    ecrire_json("recherche.json", resultats)


if __name__ == "__main__":
    main()
