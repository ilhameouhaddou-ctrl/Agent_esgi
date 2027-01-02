# Expériences de la V2 (trace des essais abandonnés)

Mesurées sur la V2 : BM25 + LSA fusionnés par rangs (RRF), avec glossaire et retrait des animations.
Le code de LSA, de RRF et du retrait des animations a été supprimé ensuite : il reste dans l'historique git.
Les expériences de la version finale sont dans les fichiers `exp_*.md`.

## Découpage, moteur V2

| découpage | passages | MRR dev | hit@1 | hit@5 | mots envoyés | à cheval sur 2 pages |
|---|---|---|---|---|---|---|
| blocs de 128 mots | 683 | 0.727 | 0.60 | 0.85 | 613 | 40% |
| blocs de 200 mots | 443 | 0.721 | 0.55 | 1.00 | 926 | 54% |
| une page (retenu) | 633 | 0.698 | 0.55 | 0.90 | 748 | 0% |

## Taille maximale d'un passage (application : 200 / 40)

| taille | recouvrement | passages | MRR dev | hit@1 | hit@5 | mots envoyés |
|---|---|---|---|---|---|---|
| 100 | 20 | 1054 | 0.621 | 0.45 | 0.90 | 478 |
| 150 | 30 | 773 | 0.746 | 0.60 | 0.95 | 622 |
| 200 | 0 | 604 | 0.692 | 0.50 | 0.95 | 743 |
| 200 | 40 | 633 | 0.698 | 0.55 | 0.90 | 748 |
| 200 | 80 | 686 | 0.668 | 0.50 | 0.90 | 800 |
| 300 | 60 | 515 | 0.746 | 0.65 | 0.90 | 934 |
| 500 | 100 | 433 | 0.746 | 0.60 | 0.95 | 1105 |

## Retrait des animations (application : 0,95)

| seuil | pages | MRR dev | hit@1 | hit@5 |
|---|---|---|---|---|
| aucun | 397 | 0.671 | 0.50 | 0.90 |
| 0.8 | 391 | 0.670 | 0.50 | 0.85 |
| 0.9 | 393 | 0.674 | 0.50 | 0.85 |
| 0.95 | 394 | 0.698 | 0.55 | 0.90 |
| 0.99 | 394 | 0.698 | 0.55 | 0.90 |

## Prétraitement des mots : BM25 seul, puis V2

| variante | BM25 MRR | hit@1 | hit@5 | V2 MRR | hit@1 | hit@5 |
|---|---|---|---|---|---|---|
| complet (retenu) | 0.711 | 0.55 | 0.85 | 0.698 | 0.55 | 0.90 |
| sans racinisation | 0.640 | 0.50 | 0.85 | 0.643 | 0.45 | 0.95 |
| mots vides conservés | 0.783 | 0.75 | 0.80 | 0.778 | 0.70 | 0.90 |
| accents gardés | 0.713 | 0.60 | 0.85 | 0.653 | 0.45 | 0.90 |
| sans nom du document | 0.701 | 0.55 | 0.80 | 0.698 | 0.55 | 0.85 |

## Réglages de BM25, moteur V2 (application : 1,5 / 0,75)

| k1 | b | MRR dev | hit@1 | hit@5 |
|---|---|---|---|---|
| 0.9 | 0.75 | 0.721 | 0.60 | 0.90 |
| 1.2 | 0.75 | 0.694 | 0.55 | 0.90 |
| 1.5 | 0.75 | 0.698 | 0.55 | 0.90 |
| 2.0 | 0.75 | 0.698 | 0.55 | 0.90 |
| 1.5 | 0.3 | 0.727 | 0.60 | 0.90 |
| 1.5 | 0.5 | 0.703 | 0.55 | 0.90 |
| 1.5 | 0.9 | 0.698 | 0.55 | 0.90 |

## Moteur vectoriel : seul, puis dans la V2

| variante | seul MRR | hit@1 | hit@5 | V2 MRR | hit@1 | hit@5 |
|---|---|---|---|---|---|---|
| n-grammes 3-5, SVD 150 (retenu) | 0.633 | 0.50 | 0.85 | 0.698 | 0.55 | 0.90 |
| SVD 50 | 0.375 | 0.20 | 0.75 | 0.584 | 0.40 | 0.85 |
| SVD 100 | 0.548 | 0.35 | 0.85 | 0.637 | 0.45 | 0.85 |
| SVD 300 | 0.529 | 0.40 | 0.70 | 0.658 | 0.45 | 0.95 |
| sans SVD | 0.563 | 0.50 | 0.65 | 0.673 | 0.50 | 0.90 |
| n-grammes 2-4 | 0.396 | 0.20 | 0.75 | 0.638 | 0.45 | 0.90 |
| n-grammes 4-6 | 0.739 | 0.60 | 0.95 | 0.698 | 0.50 | 0.95 |
| mots entiers | 0.367 | 0.20 | 0.55 | 0.603 | 0.35 | 0.90 |
| TF non sous-linéaire | 0.424 | 0.20 | 0.70 | 0.593 | 0.35 | 0.90 |

## Fusion des deux classements (application : RRF 60)

| fusion | MRR dev | hit@1 | hit@5 |
|---|---|---|---|
| rangs (RRF), constante 5 | 0.692 | 0.55 | 0.90 |
| rangs (RRF), constante 10 | 0.693 | 0.55 | 0.90 |
| rangs (RRF), constante 30 | 0.696 | 0.55 | 0.90 |
| rangs (RRF), constante 60 | 0.698 | 0.55 | 0.90 |
| rangs (RRF), constante 100 | 0.698 | 0.55 | 0.90 |
| somme des scores normalisés | 0.780 | 0.70 | 0.90 |

## Nombre de passages envoyés au LLM (application : 5)

| k | hit@k dev | mots |
|---|---|---|
| 1 | 0.55 | 157 |
| 3 | 0.80 | 453 |
| 5 | 0.90 | 748 |
| 8 | 0.95 | 1167 |
| 10 | 0.95 | 1478 |

## Familles de moteurs

| moteur | dev MRR | dev hit@5 | test MRR | test hit@5 | bilan MRR | bilan hit@5 |
|---|---|---|---|---|---|---|
| TF-IDF, blocs de 128 mots (V1) | 0.425 | 0.65 | 0.310 | 0.45 | 0.350 | 0.60 |
| BM25 | 0.628 | 0.85 | 0.578 | 0.60 | 0.635 | 0.80 |
| BM25 + glossaire | 0.711 | 0.85 | 0.665 | 0.85 | 0.649 | 0.77 |
| BM25 + LSA, sans glossaire | 0.652 | 0.90 | 0.476 | 0.65 | 0.569 | 0.80 |
| BM25 + LSA + glossaire (V2) | 0.698 | 0.90 | 0.606 | 0.85 | 0.613 | 0.80 |
| E5 seul | 0.508 | 0.75 | 0.476 | 0.65 | 0.427 | 0.53 |
| E5 + glossaire | 0.647 | 0.85 | 0.540 | 0.65 | 0.467 | 0.60 |
| BM25 glossaire + E5 | 0.672 | 0.90 | 0.588 | 0.75 | 0.751 | 0.80 |
| BM25 + LSA + E5 + glossaire | 0.756 | 0.90 | 0.637 | 0.85 | 0.714 | 0.80 |

## V2 moins chaque alternative, MRR sur test + bilan (50 questions), IC 95 %

| alternative | différence [intervalle] |
|---|---|
| TF-IDF, blocs de 128 mots (V1) | +0.276 [+0.157 ; +0.394] |
| BM25 | -0.002 [-0.108 ; +0.102] |
| BM25 + glossaire | -0.045 [-0.133 ; +0.033] |
| BM25 + LSA, sans glossaire | +0.079 [+0.025 ; +0.142] |
| E5 seul | +0.164 [+0.035 ; +0.298] |
| E5 + glossaire | +0.114 [-0.012 ; +0.246] |
| BM25 glossaire + E5 | -0.076 [-0.182 ; +0.032] |
| BM25 + LSA + E5 + glossaire | -0.073 [-0.161 ; +0.014] |

## V2 moins chaque alternative, MRR sur le bilan seul (30 questions), IC 95 %

| alternative | différence [intervalle] |
|---|---|
| TF-IDF, blocs de 128 mots (V1) | +0.263 [+0.119 ; +0.404] |
| BM25 | -0.022 [-0.144 ; +0.094] |
| BM25 + glossaire | -0.036 [-0.149 ; +0.069] |
| BM25 + LSA, sans glossaire | +0.044 [+0.000 ; +0.106] |
| E5 seul | +0.186 [+0.043 ; +0.341] |
| E5 + glossaire | +0.146 [+0.016 ; +0.288] |
| BM25 glossaire + E5 | -0.138 [-0.269 ; -0.014] |
| BM25 + LSA + E5 + glossaire | -0.101 [-0.195 ; -0.020] |

## Confirmation des réglages meilleurs sur dev

| réglage | dev MRR | dev hit@5 | test MRR | test hit@5 | bilan MRR | bilan hit@5 |
|---|---|---|---|---|---|---|
| V2 (référence) | 0.698 | 0.90 | 0.606 | 0.85 | 0.613 | 0.80 |
| mots vides conservés | 0.778 | 0.90 | 0.707 | 0.75 | 0.508 | 0.67 |
| somme des scores | 0.780 | 0.90 | 0.684 | 0.85 | 0.632 | 0.80 |
| n-grammes 4-6 | 0.698 | 0.95 | 0.638 | 0.80 | 0.645 | 0.80 |
| BM25 b = 0,3 | 0.727 | 0.90 | 0.635 | 0.85 | 0.606 | 0.80 |
| blocs de 200 mots | 0.721 | 1.00 | 0.534 | 0.55 | 0.583 | 0.70 |
| passages 150 / 30 | 0.746 | 0.95 | 0.582 | 0.80 | 0.504 | 0.80 |
| passages 300 / 60 | 0.746 | 0.90 | 0.609 | 0.85 | 0.594 | 0.83 |

## Robustesse : un étudiant qui tape sans accents (BM25 + glossaire, dev)

| variante | avec MRR | hit@1 | hit@5 | sans MRR | hit@1 | hit@5 |
|---|---|---|---|---|---|---|
| accents retirés (retenu) | 0.711 | 0.55 | 0.85 | 0.711 | 0.55 | 0.85 |
| accents gardés | 0.713 | 0.60 | 0.85 | 0.716 | 0.60 | 0.85 |

## Coût sur cette machine (CPU)

| moteur | indexation (s) | par question (ms) |
|---|---|---|
| LSA | 4.7 | 13 |
| E5 | 47.9 | 13 |

## Garde-fou : quel signal sépare le mieux ? (seuil le plus strict avec 1 refus à tort sur dev)

| signal | AUC dev | AUC test | AUC bilan | HS refusés dev | HS refusés test | HS refusés bilan | refus à tort test | refus à tort bilan |
|---|---|---|---|---|---|---|---|---|
| couverture des mots (retenu) | 0.981 | 0.869 | 0.805 | 7/8 | 5/8 | 6/10 | 4/20 | 4/30 |
| meilleur score BM25 | 0.956 | 0.881 | 0.877 | 8/8 | 6/8 | 10/10 | 6/20 | 16/30 |
| meilleur cosinus LSA | 0.931 | 0.662 | 0.693 | 7/8 | 6/8 | 7/10 | 9/20 | 13/30 |
| meilleur cosinus E5 | 0.919 | 0.938 | 0.823 | 6/8 | 7/8 | 6/10 | 3/20 | 6/30 |

## Garde-fou : choix du seuil sur dev (application : 0.4)

| seuil | bonnes refusées | hors sujet refusés |
|---|---|---|
| 0.20 | 0/20 | 2/8 |
| 0.30 | 0/20 | 6/8 |
| 0.35 | 1/20 | 7/8 |
| 0.40 | 1/20 | 7/8 |
| 0.45 | 1/20 | 7/8 |
| 0.50 | 1/20 | 7/8 |
| 0.60 | 3/20 | 8/8 |

## Glossaire : nombre de questions où chaque entrée s'active

| mot | ajoute | dev | test | bilan |
|---|---|---|---|---|
| etudiant | apprenant | 0 | 0 | 0 |
| eleve | apprenant | 0 | 0 | 0 |
| prof | intervenant | 0 | 1 | 0 |
| professeur | intervenant | 0 | 0 | 0 |
| matiere | unite valeur UV | 0 | 1 | 0 |
| examen | partiel epreuve | 2 | 0 | 0 |
| partiel | examen epreuve | 1 | 1 | 1 |
| tricher | fraude | 0 | 0 | 0 |
| triche | fraude | 1 | 0 | 0 |
| rater | absence | 0 | 0 | 0 |
| rate | absence | 0 | 1 | 0 |
| malade | maladie medical absence | 0 | 1 | 0 |
| vire | exclusion exclu | 0 | 1 | 0 |
| renvoye | exclusion exclu | 0 | 0 | 0 |
| redoubler | redoublement | 0 | 1 | 0 |
| justifier | justificatif | 1 | 0 | 0 |
| chatgpt | IA generative | 1 | 0 | 0 |
| nlp | traitement automatique langues naturelles | 1 | 0 | 0 |
| handicape | handicap amenagement | 1 | 0 | 0 |
| classe | salle | 1 | 0 | 0 |
| manger | repas nourriture dejeuner | 1 | 0 | 0 |
| stage | entreprise | 0 | 0 | 1 |
| boulot | entreprise | 0 | 0 | 0 |
| rompre | rupture | 0 | 1 | 0 |
| fumer | tabac | 0 | 1 | 1 |
| cybersecurite | security | 0 | 1 | 0 |
| journee | day | 1 | 1 | 0 |
| bourse | aide financement | 1 | 1 | 1 |
| argent | aide financement bourse | 0 | 0 | 0 |
| vacances | conges | 0 | 0 | 0 |

## LLM juge contre relecture

| cas | nombre |
|---|---|
| accord | 27/30 |
| juste, jugé faux | 2 |
| non juste, jugé juste | 1 |
