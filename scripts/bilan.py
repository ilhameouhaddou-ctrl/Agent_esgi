"""Teste l'agent sans LLM et écrit un bilan question par question."""

from commun import RESULTATS, charger_jeux, creer_agent, est_refusee, rang

PREMIER = "Bonne page en premier"
TOP_5 = "Bonne page entre 2 et 5"
RATE = "Mauvaises pages"
REFUS = "Refus à tort"


def classer(agent, cas: dict) -> str:
    if est_refusee(agent, cas["question"]):
        return REFUS
    place = rang(agent, cas)
    if place is None or place > 5:
        return RATE
    return PREMIER if place == 1 else TOP_5


def main() -> None:
    agent = creer_agent()
    jeu = charger_jeux()["bilan"]
    nb_questions = len(jeu["questions"])

    etats = []
    details = []
    for cas in jeu["questions"]:
        etat = classer(agent, cas)
        premiere_page = agent.chercher(cas["question"])[0].reference
        etats.append(etat)
        details.append(f"| {cas['question']} | {etat} | {premiere_page} |")

    nb_refusees = 0
    for question in jeu["hors_sujet"]:
        refusee = est_refusee(agent, question)
        nb_refusees += refusee
        details.append(f"| {question} | {'Bien refusée' if refusee else 'Acceptée à tort'} | – |")

    lignes = [
        "# Bilan du chatbot",
        "",
        f"## {nb_questions} questions sur les documents",
        "",
        "| Résultat | Nombre | Part |",
        "|---|---|---|",
    ]
    for etat in (PREMIER, TOP_5, RATE, REFUS):
        nombre = etats.count(etat)
        lignes.append(f"| {etat} | {nombre} | {nombre / nb_questions:.0%} |")
    lignes += [
        "",
        f"Questions hors sujet bien refusées : {nb_refusees} sur {len(jeu['hors_sujet'])}.",
        "",
        "## Détail",
        "",
        "| Question | Résultat | Première page proposée |",
        "|---|---|---|",
    ]
    texte = "\n".join(lignes + details) + "\n"
    (RESULTATS / "bilan.md").write_text(texte, encoding="utf-8")
    print(texte)


if __name__ == "__main__":
    main()
