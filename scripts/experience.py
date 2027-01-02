"""Le déroulement commun des expériences `exp_*.py` : mesurer, afficher, enregistrer."""

import sys
from dataclasses import dataclass

from commun import RESULTATS, Reglages, charger_jeux, creer_agent, mesurer


@dataclass
class Experience:
    nom: str
    titre: str
    question: str
    variantes: dict[str, Reglages]
    exemples: list[str]  # questions à essayer dans Chainlit


def lancer(experience: Experience, complement: str = "") -> None:
    """Compare la version finale à chaque variante. Ajouter --mlflow pour garder une trace."""
    jeux = charger_jeux()
    versions = {"**version finale**": Reglages(), **experience.variantes}
    lignes = [
        f"# {experience.titre}",
        "",
        experience.question,
        "",
        "On choisit sur `dev` ; `test` et `bilan` servent à confirmer.",
        "",
        "| Version | Jeu | MRR | Bonne page envoyée | Mots envoyés"
        " | Refus à tort | Hors sujet refusés |",
        "|---|---|---|---|---|---|---|",
    ]
    for nom, reglages in versions.items():
        agent = creer_agent(reglages)
        for nom_jeu, jeu in jeux.items():
            m = mesurer(agent, jeu)
            lignes.append(
                f"| {nom} | {nom_jeu} | {m['mrr']:.3f} | {m['hit']:.2f} | {m['mots_envoyes']}"
                f" | {m['refus_a_tort']}/{len(jeu['questions'])}"
                f" | {m['hors_sujet_refuses']}/{len(jeu['hors_sujet'])} |"
            )
            if "--mlflow" in sys.argv:
                noter_dans_mlflow(experience.nom, f"{nom} ({nom_jeu})", m)

    texte = "\n".join(lignes) + "\n" + complement
    (RESULTATS / f"exp_{experience.nom}.md").write_text(texte, encoding="utf-8")
    print(texte)


def noter_dans_mlflow(experience: str, essai: str, mesures: dict) -> None:
    import mlflow

    mlflow.set_experiment(experience)
    with mlflow.start_run(run_name=essai):
        mlflow.log_metrics({nom: v for nom, v in mesures.items() if nom != "rangs"})
