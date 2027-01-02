"""Expériences qui justifient les choix de la V2 : un seul facteur change à la fois.

Les réglages se comparent sur `dev`. `test` et le jeu du bilan ne servent qu'à
confirmer : ne rien régler dessus. Lancer avec : python scripts/experiences.py
Ajouter --embeddings (requirements-option.txt) pour comparer avec E5.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

RACINE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RACINE / "src"), str(RACINE / "scripts")]

from agent_esgi import documents as doc  # noqa: E402
from agent_esgi import recherche as rech  # noqa: E402
from agent_esgi.agent import NB_PASSAGES, SEUIL_COUVERTURE  # noqa: E402
from evaluer_recherche import mesurer  # noqa: E402

RESULTATS = RACINE / "evaluation/resultats"
TABLEAUX: list[tuple[str, list[str], list[list]]] = []


def tableau(titre: str, colonnes: list[str], lignes: list[list]) -> None:
    TABLEAUX.append((titre, colonnes, lignes))
    print(f"\n## {titre}")
    for ligne in [colonnes, *lignes]:
        print("  ".join(str(v).ljust(12) for v in ligne))


def n(valeur: float) -> str:
    return f"{valeur:.3f}"


def v2(chunks, bm25=None, lsa=None, constante=60):
    """Le moteur de l'application, avec des pièces remplaçables."""
    moteurs = [bm25 or rech.MoteurBM25(chunks), lsa or rech.MoteurLSA(chunks)]
    return rech.MoteurElargi(rech.MoteurHybride(moteurs, constante))


def scores_dev(moteur, dev) -> list[str]:
    m = mesurer(moteur, dev)
    return [n(m["mrr"]), f"{m['hit1']:.2f}", f"{m['hit5']:.2f}"]


def mots_envoyes(moteur, cas) -> int:
    """Taille moyenne du contexte donné au LLM (le coût d'un réglage)."""
    total = [
        sum(len(r.chunk.texte.split()) for r in rech.chercher(moteur, c["question"], NB_PASSAGES))
        for c in cas
    ]
    return round(float(np.mean(total)))


# ------------------------------------------------------------------ variantes


def sans_racinisation(texte):
    mots = re.findall(r"[a-z0-9]+", rech.sans_accents(texte))
    return [m for m in mots if m not in rech.MOTS_VIDES]


def sans_mots_vides(texte):
    return [rech._racine(m) for m in re.findall(r"[a-z0-9]+", rech.sans_accents(texte))]


def sans_retrait_des_accents(texte):
    mots = re.findall(r"[^\W_]+", texte.lower())
    return [rech._racine(m) for m in mots if m not in rech.MOTS_VIDES]


@contextmanager
def tokeniseur(fonction):
    origine, rech.tokeniser = rech.tokeniser, fonction
    try:
        yield
    finally:
        rech.tokeniser = origine


def sans_nom_de_document(classe, chunks):
    moteur = classe([replace(c, source="") for c in chunks])
    moteur.chunks = chunks
    return moteur


def bm25_regle(chunks, k1, b):
    moteur = rech.MoteurBM25(chunks)
    corpus = [rech.tokeniser(f"{c.source} {c.texte}") for c in chunks]
    moteur._bm25 = BM25Okapi(corpus, k1=k1, b=b)
    return moteur


class Vecteurs:
    """MoteurLSA paramétrable. `dimensions=None` : TF-IDF sans réduction."""

    def __init__(self, chunks, dimensions=150, analyseur="char_wb", ngrammes=(3, 5), sous_lineaire=True):
        self.chunks = chunks
        self._tfidf = TfidfVectorizer(
            analyzer=analyseur, ngram_range=ngrammes,
            preprocessor=rech.sans_accents, sublinear_tf=sous_lineaire,
        )
        matrice = self._tfidf.fit_transform(f"{c.source} {c.texte}" for c in chunks)
        self._svd = None
        self._vecteurs = matrice
        if dimensions:
            self._svd = TruncatedSVD(dimensions, random_state=0)
            self._vecteurs = normalize(self._svd.fit_transform(matrice))

    def scores(self, question):
        vecteur = self._tfidf.transform([question])
        if self._svd is None:
            return (self._vecteurs @ vecteur.T).toarray().ravel()
        return self._vecteurs @ normalize(self._svd.transform(vecteur)).ravel()


class SommeDesScores:
    """Alternative à la fusion par rangs : somme des scores ramenés entre 0 et 1."""

    def __init__(self, moteurs):
        self.chunks = moteurs[0].chunks
        self._moteurs = moteurs

    def scores(self, question):
        total = np.zeros(len(self.chunks))
        for moteur in self._moteurs:
            s = moteur.scores(question)
            total += (s - s.min()) / (s.max() - s.min() + 1e-9)
        return total


def a_cheval(pages, taille) -> str:
    """Part des blocs de `taille` mots qui couvrent plusieurs pages."""
    blocs = []
    for source in dict.fromkeys(p.source for p in pages):
        numeros = [p.numero for p in pages if p.source == source for _ in p.texte.split()]
        blocs += [len(set(numeros[i : i + taille])) > 1 for i in range(0, len(numeros), taille)]
    return f"{np.mean(blocs):.0%}"


# ------------------------------------------------------------------ garde-fou


def auc(utiles, hors_sujet) -> float:
    """Probabilité qu'une bonne question ait un score plus haut qu'un hors sujet."""
    paires = [(u > h) + 0.5 * (u == h) for u in utiles for h in hors_sujet]
    return float(np.mean(paires))


def signaux_du_garde_fou(chunks, e5) -> dict:
    moteur, bm25, lsa = v2(chunks), rech.MoteurBM25(chunks), rech.MoteurLSA(chunks)
    detecteur = rech.DetecteurHorsSujet(chunks)
    signaux = {
        "couverture des mots (retenu)": lambda q: detecteur.couverture(
            q, rech.chercher(moteur, q, NB_PASSAGES)
        ),
        "meilleur score BM25": lambda q: float(bm25.scores(rech.elargir(q)).max()),
        "meilleur cosinus LSA": lambda q: float(lsa.scores(rech.elargir(q)).max()),
    }
    if e5:
        signaux["meilleur cosinus E5"] = lambda q: float(e5.scores(q).max())
    return signaux


def experiences_garde_fou(chunks, jeux, bilan, e5) -> None:
    utiles = {j: [c["question"] for c in jeux[j]] for j in ("dev", "test")}
    hors = {j: jeux[f"hors_sujet_{j}"] for j in ("dev", "test")}
    utiles["bilan"] = [c["question"] for c in bilan["questions"]]
    hors["bilan"] = bilan["hors_sujet"]
    lignes = []
    for nom, signal in signaux_du_garde_fou(chunks, e5).items():
        u = {j: [signal(q) for q in utiles[j]] for j in utiles}
        h = {j: [signal(q) for q in hors[j]] for j in hors}
        seuil = sorted(u["dev"])[1]  # au plus 1 bonne question refusée sur dev
        lignes.append(
            [nom, *(n(auc(u[j], h[j])) for j in utiles)]
            + [f"{sum(s < seuil for s in h[j])}/{len(h[j])}" for j in utiles]
            + [f"{sum(s < seuil for s in u[j])}/{len(u[j])}" for j in ("test", "bilan")]
        )
    tableau(
        "Garde-fou : quel signal sépare le mieux ? (seuil le plus strict avec 1 refus à tort sur dev)",
        ["signal", "AUC dev", "AUC test", "AUC bilan", "HS refusés dev", "HS refusés test",
         "HS refusés bilan", "refus à tort test", "refus à tort bilan"],
        lignes,
    )
    signal = signaux_du_garde_fou(chunks, None)["couverture des mots (retenu)"]
    u = [signal(q) for q in utiles["dev"]]
    h = [signal(q) for q in hors["dev"]]
    tableau(
        f"Garde-fou : choix du seuil sur dev (application : {SEUIL_COUVERTURE})",
        ["seuil", "bonnes refusées", "hors sujet refusés"],
        [
            [f"{s:.2f}", f"{sum(x < s for x in u)}/{len(u)}", f"{sum(x < s for x in h)}/{len(h)}"]
            for s in (0.20, 0.30, 0.35, 0.40, 0.45, 0.50, 0.60)
        ],
    )


# ------------------------------------------------------------------ analyses


def intervalle(differences, tirages=10_000) -> str:
    """Bootstrap apparié : intervalle à 95 % de la différence moyenne."""
    d = np.array(differences)
    moyennes = d[np.random.default_rng(0).integers(0, len(d), (tirages, len(d)))].mean(axis=1)
    bas, haut = np.percentile(moyennes, [2.5, 97.5])
    return f"{d.mean():+.3f} [{bas:+.3f} ; {haut:+.3f}]"


def inverses(moteur, cas) -> list[float]:
    return [1 / r if r else 0.0 for r in mesurer(moteur, cas)["rangs"]]


def accord_du_juge() -> None:
    lignes = (RESULTATS / "relecture.md").read_text(encoding="utf-8").splitlines()
    avis = [
        [c.strip() for c in ligne.split("|")[1:4]]
        for ligne in lignes
        if ligne.startswith("| ") and "?" in ligne
    ]
    comptes = {}
    for _, humain, juge in avis:
        cle = (humain == "Juste", juge == "Juste")
        comptes[cle] = comptes.get(cle, 0) + 1
    accord = comptes.get((True, True), 0) + comptes.get((False, False), 0)
    tableau(
        "LLM juge contre relecture",
        ["cas", "nombre"],
        [
            ["accord", f"{accord}/{len(avis)}"],
            ["juste, jugé faux", comptes.get((True, False), 0)],
            ["non juste, jugé juste", comptes.get((False, True), 0)],
        ],
    )


# ------------------------------------------------------------------ programme


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--embeddings", action="store_true")
    options = parser.parse_args()

    jeux = json.loads((RACINE / "evaluation/questions.json").read_text(encoding="utf-8"))
    bilan = json.loads((RACINE / "evaluation/questions_bilan.json").read_text(encoding="utf-8"))
    dev = jeux["dev"]
    pages = doc.lire_dossier(RACINE / "data/docs")
    gardees = doc.retirer_animations(pages)
    chunks = doc.decouper_par_page(gardees)
    mesures = ["MRR dev", "hit@1", "hit@5"]

    lignes = []
    for nom, decoupe, cheval in [
        ("blocs de 128 mots", doc.decouper_taille_fixe(gardees, 128), a_cheval(gardees, 128)),
        ("blocs de 200 mots", doc.decouper_taille_fixe(gardees, 200), a_cheval(gardees, 200)),
        ("une page (retenu)", chunks, "0%"),
    ]:
        moteur = v2(decoupe)
        lignes.append(
            [nom, len(decoupe), *scores_dev(moteur, dev), mots_envoyes(moteur, dev), cheval]
        )
    tableau(
        "Découpage, moteur V2",
        ["découpage", "passages", *mesures, "mots envoyés", "à cheval sur 2 pages"],
        lignes,
    )

    lignes = []
    for taille, recouvrement in [(100, 20), (150, 30), (200, 0), (200, 40), (200, 80), (300, 60), (500, 100)]:
        decoupe = doc.decouper_par_page(gardees, taille, recouvrement)
        moteur = v2(decoupe)
        lignes.append(
            [taille, recouvrement, len(decoupe), *scores_dev(moteur, dev), mots_envoyes(moteur, dev)]
        )
    tableau(
        "Taille maximale d'un passage (application : 200 / 40)",
        ["taille", "recouvrement", "passages", *mesures, "mots envoyés"],
        lignes,
    )

    lignes = []
    for seuil in (None, 0.80, 0.90, 0.95, 0.99):
        restantes = pages if seuil is None else doc.retirer_animations(pages, seuil)
        moteur = v2(doc.decouper_par_page(restantes))
        lignes.append([seuil or "aucun", len(restantes), *scores_dev(moteur, dev)])
    tableau("Retrait des animations (application : 0,95)", ["seuil", "pages", *mesures], lignes)

    lignes = []
    for nom, fonction in [
        ("complet (retenu)", rech.tokeniser),
        ("sans racinisation", sans_racinisation),
        ("mots vides conservés", sans_mots_vides),
        ("accents gardés", sans_retrait_des_accents),
    ]:
        with tokeniseur(fonction):
            seul = rech.MoteurElargi(rech.MoteurBM25(chunks))
            lignes.append([nom, *scores_dev(seul, dev), *scores_dev(v2(chunks), dev)])
    sans_nom = rech.MoteurElargi(sans_nom_de_document(rech.MoteurBM25, chunks))
    hybride_sans_nom = v2(
        chunks,
        sans_nom_de_document(rech.MoteurBM25, chunks),
        sans_nom_de_document(rech.MoteurLSA, chunks),
    )
    lignes.append(["sans nom du document", *scores_dev(sans_nom, dev), *scores_dev(hybride_sans_nom, dev)])
    tableau(
        "Prétraitement des mots : BM25 seul, puis V2",
        ["variante", "BM25 MRR", "hit@1", "hit@5", "V2 MRR", "hit@1", "hit@5"],
        lignes,
    )

    lignes = []
    for k1, b in [(0.9, 0.75), (1.2, 0.75), (1.5, 0.75), (2.0, 0.75), (1.5, 0.3), (1.5, 0.5), (1.5, 0.9)]:
        moteur = v2(chunks, bm25=bm25_regle(chunks, k1, b))
        lignes.append([k1, b, *scores_dev(moteur, dev)])
    tableau("Réglages de BM25, moteur V2 (application : 1,5 / 0,75)", ["k1", "b", *mesures], lignes)

    lignes = []
    for nom, reglage in [
        ("n-grammes 3-5, SVD 150 (retenu)", {}),
        ("SVD 50", {"dimensions": 50}),
        ("SVD 100", {"dimensions": 100}),
        ("SVD 300", {"dimensions": 300}),
        ("sans SVD", {"dimensions": None}),
        ("n-grammes 2-4", {"ngrammes": (2, 4)}),
        ("n-grammes 4-6", {"ngrammes": (4, 6)}),
        ("mots entiers", {"analyseur": "word", "ngrammes": (1, 1)}),
        ("TF non sous-linéaire", {"sous_lineaire": False}),
    ]:
        vecteurs = Vecteurs(chunks, **reglage)
        lignes.append(
            [nom, *scores_dev(vecteurs, dev), *scores_dev(v2(chunks, lsa=vecteurs), dev)]
        )
    tableau(
        "Moteur vectoriel : seul, puis dans la V2",
        ["variante", "seul MRR", "hit@1", "hit@5", "V2 MRR", "hit@1", "hit@5"],
        lignes,
    )

    lignes = [
        [f"rangs (RRF), constante {c}", *scores_dev(v2(chunks, constante=c), dev)]
        for c in (5, 10, 30, 60, 100)
    ]
    somme = rech.MoteurElargi(SommeDesScores([rech.MoteurBM25(chunks), rech.MoteurLSA(chunks)]))
    lignes.append(["somme des scores normalisés", *scores_dev(somme, dev)])
    tableau("Fusion des deux classements (application : RRF 60)", ["fusion", *mesures], lignes)

    moteur = v2(chunks)
    rangs = mesurer(moteur, dev)["rangs"]
    lignes = []
    for k in (1, 3, 5, 8, 10):
        mots = round(
            float(np.mean([
                sum(len(r.chunk.texte.split()) for r in rech.chercher(moteur, c["question"], k))
                for c in dev
            ]))
        )
        lignes.append([k, f"{sum(r is not None and r <= k for r in rangs) / len(rangs):.2f}", mots])
    tableau("Nombre de passages envoyés au LLM (application : 5)", ["k", "hit@k dev", "mots"], lignes)

    e5 = None
    if options.embeddings:
        from sentence_transformers import SentenceTransformer

        SentenceTransformer("intfloat/multilingual-e5-small")  # téléchargement hors chrono
        debut = time.perf_counter()
        e5 = rech.MoteurEmbeddings(chunks)
        duree_e5 = time.perf_counter() - debut

    # Comparaison finale des familles, sur les trois jeux.
    bm25, lsa = rech.MoteurBM25(chunks), rech.MoteurLSA(chunks)
    familles = {
        "TF-IDF, blocs de 128 mots (V1)": rech.MoteurTfidf(doc.decouper_taille_fixe(pages)),
        "BM25": bm25,
        "BM25 + glossaire": rech.MoteurElargi(bm25),
        "BM25 + LSA, sans glossaire": rech.MoteurHybride([bm25, lsa]),
        "BM25 + LSA + glossaire (V2)": v2(chunks),
    }
    if e5:
        familles["E5 seul"] = e5
        familles["E5 + glossaire"] = rech.MoteurElargi(e5)
        familles["BM25 glossaire + E5"] = rech.MoteurHybride([rech.MoteurElargi(bm25), e5])
        familles["BM25 + LSA + E5 + glossaire"] = rech.MoteurElargi(rech.MoteurHybride([bm25, lsa, e5]))
    ensembles = {"dev": dev, "test": jeux["test"], "bilan": bilan["questions"]}
    lignes = []
    for nom, m in familles.items():
        ligne = [nom]
        for cas in ensembles.values():
            r = mesurer(m, cas)
            ligne += [n(r["mrr"]), f"{r['hit5']:.2f}"]
        lignes.append(ligne)
    tableau(
        "Familles de moteurs",
        ["moteur", "dev MRR", "dev hit@5", "test MRR", "test hit@5", "bilan MRR", "bilan hit@5"],
        lignes,
    )

    frais = jeux["test"] + bilan["questions"]
    reference = inverses(familles["BM25 + LSA + glossaire (V2)"], frais)
    tableau(
        f"V2 moins chaque alternative, MRR sur test + bilan ({len(frais)} questions), IC 95 %",
        ["alternative", "différence [intervalle]"],
        [
            [nom, intervalle(np.subtract(reference, inverses(m, frais)))]
            for nom, m in familles.items()
            if not nom.endswith("(V2)")
        ],
    )

    reference = inverses(familles["BM25 + LSA + glossaire (V2)"], bilan["questions"])
    tableau(
        "V2 moins chaque alternative, MRR sur le bilan seul (30 questions), IC 95 %",
        ["alternative", "différence [intervalle]"],
        [
            [nom, intervalle(np.subtract(reference, inverses(m, bilan["questions"])))]
            for nom, m in familles.items()
            if not nom.endswith("(V2)")
        ],
    )

    # Les réglages meilleurs que la V2 sur dev tiennent-ils sur des questions non réglées ?
    candidats = [
        ("V2 (référence)", rech.tokeniser, lambda: v2(chunks)),
        ("mots vides conservés", sans_mots_vides, lambda: v2(chunks)),
        ("somme des scores", rech.tokeniser, lambda: rech.MoteurElargi(
            SommeDesScores([rech.MoteurBM25(chunks), rech.MoteurLSA(chunks)]))),
        ("n-grammes 4-6", rech.tokeniser, lambda: v2(chunks, lsa=Vecteurs(chunks, ngrammes=(4, 6)))),
        ("BM25 b = 0,3", rech.tokeniser, lambda: v2(chunks, bm25=bm25_regle(chunks, 1.5, 0.3))),
        ("blocs de 200 mots", rech.tokeniser, lambda: v2(doc.decouper_taille_fixe(gardees, 200))),
        ("passages 150 / 30", rech.tokeniser, lambda: v2(doc.decouper_par_page(gardees, 150, 30))),
        ("passages 300 / 60", rech.tokeniser, lambda: v2(doc.decouper_par_page(gardees, 300, 60))),
    ]
    lignes = []
    for nom, fonction, construire in candidats:
        with tokeniseur(fonction):
            m = construire()
            ligne = [nom]
            for cas in ensembles.values():
                r = mesurer(m, cas)
                ligne += [n(r["mrr"]), f"{r['hit5']:.2f}"]
        lignes.append(ligne)
    tableau(
        "Confirmation des réglages meilleurs sur dev",
        ["réglage", "dev MRR", "dev hit@5", "test MRR", "test hit@5", "bilan MRR", "bilan hit@5"],
        lignes,
    )

    sans_accents = [{**c, "question": rech.sans_accents(c["question"])} for c in dev]
    lignes = []
    for nom, fonction in [
        ("accents retirés (retenu)", rech.tokeniser),
        ("accents gardés", sans_retrait_des_accents),
    ]:
        with tokeniseur(fonction):
            seul = rech.MoteurElargi(rech.MoteurBM25(chunks))
            lignes.append([nom, *scores_dev(seul, dev), *scores_dev(seul, sans_accents)])
    tableau(
        "Robustesse : un étudiant qui tape sans accents (BM25 + glossaire, dev)",
        ["variante", "avec MRR", "hit@1", "hit@5", "sans MRR", "hit@1", "hit@5"],
        lignes,
    )

    if e5:
        lignes = []
        for nom, classe, duree in [("LSA", rech.MoteurLSA, None), ("E5", None, duree_e5)]:
            if classe:
                debut = time.perf_counter()
                m = classe(chunks)
                duree = time.perf_counter() - debut
            else:
                m = e5
            debut = time.perf_counter()
            for cas in dev:
                m.scores(cas["question"])
            requete = (time.perf_counter() - debut) / len(dev)
            lignes.append([nom, f"{duree:.1f}", f"{requete * 1000:.0f}"])
        tableau(
            "Coût sur cette machine (CPU)",
            ["moteur", "indexation (s)", "par question (ms)"],
            lignes,
        )

    experiences_garde_fou(chunks, jeux, bilan, e5)

    lignes = []
    for mot, equivalents in rech.GLOSSAIRE.items():
        motif = rf"\b{re.escape(mot)}s?\b"
        comptes = [
            sum(bool(re.search(motif, rech.sans_accents(c["question"]))) for c in cas)
            for cas in ensembles.values()
        ]
        lignes.append([mot, equivalents, *comptes])
    tableau(
        "Glossaire : nombre de questions où chaque entrée s'active",
        ["mot", "ajoute", "dev", "test", "bilan"],
        lignes,
    )

    accord_du_juge()

    sortie = ["# Résultats des expériences", "", "Produit par `scripts/experiences.py`.", ""]
    for titre, colonnes, lignes in TABLEAUX:
        sortie += [f"## {titre}", "", "| " + " | ".join(colonnes) + " |"]
        sortie += ["|" + "---|" * len(colonnes)]
        sortie += ["| " + " | ".join(str(v) for v in ligne) + " |" for ligne in lignes]
        sortie.append("")
    (RESULTATS / "experiences.md").write_text("\n".join(sortie), encoding="utf-8")


if __name__ == "__main__":
    main()
