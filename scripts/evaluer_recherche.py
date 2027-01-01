"""Compare les versions du moteur de recherche avec le MRR et le hit@k.

Les réglages se choisissent sur `dev` ; `test` sert seulement à la mesure finale.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))

from agent_esgi import documents as doc  # noqa: E402
from agent_esgi import recherche as rech  # noqa: E402

K = 10


def simplifier(texte: str) -> str:
    return re.sub(r"\s+", " ", rech.sans_accents(texte).replace("’", "'"))


def est_bon(chunk: doc.Chunk, cas: dict) -> bool:
    """Un passage est bon s'il contient l'un des extraits qui donnent la réponse."""
    texte = simplifier(chunk.texte)
    return any(
        chunk.source == p["source"] and simplifier(p["extrait"]) in texte for p in cas["preuves"]
    )


def rang(moteur: rech.Moteur, cas: dict) -> int | None:
    resultats = rech.chercher(moteur, cas["question"], K)
    return next((i for i, r in enumerate(resultats, 1) if est_bon(r.chunk, cas)), None)


def mesurer(moteur: rech.Moteur, cas: list[dict]) -> dict:
    rangs = [rang(moteur, c) for c in cas]
    return {
        "mrr": sum(1 / r for r in rangs if r) / len(rangs),
        "hit1": sum(r == 1 for r in rangs) / len(rangs),
        "hit5": sum(r is not None and r <= 5 for r in rangs) / len(rangs),
        "rangs": rangs,
    }


def construire_variantes(avec_embeddings: bool) -> dict[str, rech.Moteur]:
    pages = doc.lire_dossier(RACINE / "data/docs")
    fixes = doc.decouper_taille_fixe(pages)
    slides = doc.decouper_par_page(doc.retirer_animations(pages))
    repetees = doc.decouper_par_page(pages)
    bm25, lsa = rech.MoteurBM25(slides), rech.MoteurLSA(slides)
    print(f"{len(pages)} pages, {len(fixes)} chunks fixes, {len(slides)} chunks sans animations")
    variantes = {
        "1. TF-IDF, chunks fixes (V1)": rech.MoteurTfidf(fixes),
        "2. TF-IDF, slides sans animations": rech.MoteurTfidf(slides),
        "3. BM25": bm25,
        "4. LSA": lsa,
        "5. Hybride BM25 + LSA": rech.MoteurHybride([bm25, lsa]),
        "6. BM25 + glossaire": rech.MoteurElargi(bm25),
        "7. Comme 8, animations gardées": rech.MoteurElargi(
            rech.MoteurHybride([rech.MoteurBM25(repetees), rech.MoteurLSA(repetees)])
        ),
        "8. Hybride + glossaire (V2)": rech.MoteurElargi(rech.MoteurHybride([bm25, lsa])),
    }
    if avec_embeddings:
        e5 = rech.MoteurEmbeddings(slides)
        variantes["9. Embeddings E5"] = e5
        variantes["10. Hybride BM25 glossaire + E5"] = rech.MoteurHybride(
            [rech.MoteurElargi(bm25), e5]
        )
    return variantes


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--embeddings", action="store_true")
    parser.add_argument("--mlflow", action="store_true")
    options = parser.parse_args()
    jeux = json.loads((RACINE / "evaluation/questions.json").read_text(encoding="utf-8"))
    bilan = {}
    for nom, moteur in construire_variantes(options.embeddings).items():
        bilan[nom] = {jeu: mesurer(moteur, jeux[jeu]) for jeu in ("dev", "test")}
        d, t = bilan[nom]["dev"], bilan[nom]["test"]
        print(
            f"{nom:36} dev MRR {d['mrr']:.3f} hit@1 {d['hit1']:.2f} hit@5 {d['hit5']:.2f}"
            f" | test MRR {t['mrr']:.3f} hit@1 {t['hit1']:.2f} hit@5 {t['hit5']:.2f}"
        )
        if options.mlflow:
            import mlflow

            with mlflow.start_run(run_name=nom):
                mlflow.log_metrics(
                    {f"{j}_{m}": bilan[nom][j][m] for j in bilan[nom] for m in ("mrr", "hit1", "hit5")}
                )
    sortie = RACINE / "evaluation/resultats/recherche.json"
    sortie.write_text(json.dumps(bilan, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
