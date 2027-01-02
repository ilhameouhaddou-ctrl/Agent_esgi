"""Liste les erreurs du garde-fou : bonnes questions refusées, hors sujet acceptés."""

import json

from commun import charger_jeux, creer_agent, ecrire_json, est_refusee


def main() -> None:
    agent = creer_agent()
    resultats = {}
    for nom, jeu in charger_jeux().items():
        questions = [cas["question"] for cas in jeu["questions"]]
        resultats[nom] = {
            "refusees_a_tort": [q for q in questions if est_refusee(agent, q)],
            "acceptees_a_tort": [q for q in jeu["hors_sujet"] if not est_refusee(agent, q)],
            "nb_questions": len(questions),
            "nb_hors_sujet": len(jeu["hors_sujet"]),
        }
    ecrire_json("refus.json", resultats)
    print(json.dumps(resultats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
