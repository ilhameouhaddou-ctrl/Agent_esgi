# Agent ESGI : choix techniques et expériences

Chaque choix de la version actuelle (V2), ce qui a été essayé à la place, le résultat et ce que ce résultat permet vraiment de dire. Tous les chiffres des parties 2 à 4 sortent de `evaluation/resultats/experiences.md`, reproductible avec :

```bash
pip install -r requirements.txt -r requirements-option.txt
python scripts/experiences.py --embeddings
```

## 1. Méthode

| Jeu | Contenu | Rôle |
|---|---|---|
| `dev` | 20 questions + 8 hors sujet | choisir les réglages |
| `test` | 20 questions + 8 hors sujet | confirmer |
| bilan | 30 questions + 10 hors sujet | confirmer sur des questions écrites après les réglages |

- **hit@5** : part des questions dont un bon passage est parmi les 5 envoyés au LLM. C'est la mesure qui compte le plus : hors de ces 5 passages, le LLM ne peut pas répondre.
- **MRR** : moyenne de 1/rang du premier bon passage (sur 10 résultats). 1 = toujours premier.
- **Bon passage** : il vient du document attendu et contient l'extrait attendu.
- **Intervalle à 95 %** : on retire au sort les questions avec remise, 10 000 fois, et on recalcule l'écart entre deux moteurs (bootstrap apparié). Si l'intervalle contient 0, on ne peut pas départager les moteurs.
- Avec 20 questions, **une question vaut 5 points** de hit@5.

## 2. Synthèse

| Choix retenu | Alternative principale | Niveau de preuve |
|---|---|---|
| V2 plutôt que V1 (TF-IDF, blocs) | V1 | **Solide** |
| Un passage par page | blocs de 128 ou 200 mots | **Solide** |
| Mots vides retirés | les garder | **Solide** |
| 5 passages envoyés au LLM | 3 ou 8 | **Solide** |
| BM25 avec k1 = 1,5 et b = 0,75 | autres valeurs | **Solide** (peu d'effet) |
| 200 mots max, recouvrement 40 | 150/30, 300/60 | Fragile |
| Racinisation | aucune | Fragile |
| Glossaire | aucun | Fragile |
| LSA plutôt qu'embeddings E5 | E5 | Compromis assumé |
| Garde-fou par couverture des mots, seuil 0,40 | score BM25, cosinus | Fragile |
| Retrait des animations | aucun | Effet marginal |
| Retrait des accents | les garder | Non démontré |
| Ajouter LSA à BM25 | BM25 seul | **Non démontré** |
| Fusion par rangs (RRF) | somme des scores | **Non démontré** |
| LLM, température 0, `socle.md`, reformulation | | **Non mesuré** |

## 3. Les choix, un par un

### 3.1 De la V1 à la V2

| Moteur | dev MRR / hit@5 | test | bilan |
|---|---|---|---|
| V1 : TF-IDF, blocs de 128 mots | 0,425 / 0,65 | 0,310 / 0,45 | 0,350 / 0,60 |
| V2 : BM25 + LSA + glossaire, par page | 0,698 / 0,90 | 0,606 / 0,85 | 0,613 / 0,80 |

Écart de MRR sur test + bilan (50 questions) : **+0,276, intervalle [+0,157 ; +0,394]**. C'est le résultat le plus solide du projet.

### 3.2 Découpage : un passage par page

| Découpage (moteur V2) | dev hit@5 | test hit@5 | bilan hit@5 | Blocs à cheval sur 2 pages |
|---|---|---|---|---|
| blocs de 128 mots | 0,85 | | | 40 % |
| blocs de 200 mots | **1,00** | 0,55 | 0,70 | 54 % |
| une page (retenu) | 0,90 | **0,85** | **0,80** | 0 % |

- **Justification 1, les citations.** Un bloc de taille fixe prend le numéro de sa première page. Environ un bloc sur deux couvre deux pages : la page citée peut être fausse.
- **Justification 2, la généralisation.** Les blocs de 200 mots sont les meilleurs sur `dev` et s'effondrent sur `test`. C'est un bon exemple de réglage choisi sur trop peu de questions.

### 3.3 Taille des passages : 200 mots, recouvrement 40

| Taille / recouvrement | dev MRR / hit@5 | test | bilan |
|---|---|---|---|
| 100 / 20 | 0,621 / 0,90 | | |
| 150 / 30 | 0,746 / 0,95 | 0,582 / 0,80 | 0,504 / 0,80 |
| **200 / 40** | 0,698 / 0,90 | 0,606 / 0,85 | 0,613 / 0,80 |
| 300 / 60 | 0,746 / 0,90 | 0,609 / 0,85 | 0,594 / 0,83 |
| 500 / 100 | 0,746 / 0,95 | | |

D'autres tailles font mieux sur `dev`, sans que `test` et le bilan le confirment. On garde 200, qui limite aussi le texte envoyé au LLM (748 mots pour 5 passages, contre 934 à 300). Le recouvrement n'a pas d'effet démontré (0, 40 et 80 : MRR 0,692, 0,698, 0,668).

### 3.4 Retrait des animations (seuil 0,95)

Sans retrait : 397 pages, MRR dev 0,671. Avec : 394 pages, 0,698. Le hit@5 ne change pas. La règle venait des slides de cours ; sur les documents de l'école, elle ne retire que 3 pages.

### 3.5 Préparation des mots

| Variante (V2, dev) | MRR | hit@5 |
|---|---|---|
| complet (retenu) | 0,698 | 0,90 |
| sans racinisation | 0,643 | 0,95 |
| mots vides conservés | 0,778 | 0,90 |
| accents gardés | 0,653 | 0,90 |
| sans le nom du document | 0,698 | 0,85 |

- **Mots vides** : les garder améliore le MRR sur `dev` (0,778) et `test` (0,707), mais fait sortir de bonnes pages du top 5 : hit@5 0,75 contre 0,85 sur `test`, 0,67 contre 0,80 sur le bilan (MRR 0,508 contre 0,613). On les retire. Sans le troisième jeu, on aurait pu conclure l'inverse.
- **Racinisation** (Snowball français) : « absences » retrouve « absence ». Elle améliore le MRR, pas le hit@5.
- **Accents** : un test avec les questions tapées sans accents ne montre **aucune différence** (BM25 + glossaire : 0,716 en les gardant, 0,711 en les retirant). Le choix est prudent, pas prouvé.

### 3.6 BM25

`score = Σ IDF(mot) · f·(k1+1) / (f + k1·(1 − b + b·longueur/longueur moyenne))`, où f est la fréquence du mot dans le passage. `k1` règle la saturation des répétitions, `b` la pénalité des passages longs.

En faisant varier k1 (0,9 à 2,0) puis b (0,3 à 0,9), le MRR dev reste entre 0,694 et 0,727 et le hit@5 à 0,90. Le moteur y est peu sensible : on garde les valeurs par défaut de `rank_bm25`.

### 3.7 LSA : n-grammes de caractères et SVD à 150 dimensions

TF-IDF sur des suites de 3 à 5 caractères, puis réduction par SVD (décomposition en valeurs singulières), puis cosinus.

| Variante (dans la V2, dev) | MRR | hit@5 |
|---|---|---|
| 3-5, SVD 150 (retenu) | 0,698 | 0,90 |
| SVD 50 / 100 / 300 | 0,584 / 0,637 / 0,658 | 0,85 / 0,85 / 0,95 |
| sans SVD | 0,673 | 0,90 |
| n-grammes 2-4 / 4-6 | 0,638 / 0,698 | 0,90 / 0,95 |
| mots entiers | 0,603 | 0,90 |
| sans TF sous-linéaire | 0,593 | 0,90 |

Les n-grammes tolèrent les variantes d'un mot (« redoubler », « redoublement »). 150 dimensions donnent le meilleur MRR parmi 50, 100, 150 et 300.

### 3.8 Hybride : ajouter LSA à BM25

| Moteur (avec glossaire) | dev | test | bilan |
|---|---|---|---|
| BM25 seul | 0,711 / 0,85 | 0,665 / 0,85 | 0,649 / 0,77 |
| BM25 + LSA (V2) | 0,698 / 0,90 | 0,606 / 0,85 | 0,613 / 0,80 |

**À dire honnêtement : l'apport de LSA n'est pas démontré.** BM25 seul a un meilleur MRR partout. La V2 ne gagne qu'une question en hit@5 sur `dev` et sur le bilan. Écart V2 − BM25 sur 50 questions : −0,045 [−0,133 ; +0,033].

### 3.9 Fusion : Reciprocal Rank Fusion

`score(passage) = Σ sur les moteurs de 1 / (60 + rang)`. Elle n'utilise que les rangs, donc pas besoin de mettre les scores BM25 et cosinus à la même échelle. 60 est la valeur de l'article d'origine (Cormack et al., 2009) ; de 5 à 100, le MRR dev bouge de 0,692 à 0,698.

| Fusion | dev | test | bilan |
|---|---|---|---|
| RRF (retenu) | 0,698 / 0,90 | 0,606 / 0,85 | 0,613 / 0,80 |
| somme des scores ramenés entre 0 et 1 | 0,780 / 0,90 | 0,684 / 0,85 | 0,632 / 0,80 |

**La somme des scores fait mieux en MRR sur les trois jeux**, à hit@5 égal. RRF se défend par sa simplicité, pas par nos mesures. C'est l'amélioration la plus prometteuse à essayer.

### 3.10 Glossaire des mots d'étudiants

| V2 | dev | test | bilan |
|---|---|---|---|
| sans glossaire | 0,652 / 0,90 | 0,476 / 0,65 | 0,569 / 0,80 |
| avec glossaire | 0,698 / 0,90 | 0,606 / 0,85 | 0,613 / 0,80 |

- Il relie le vocabulaire des étudiants à celui des documents (« prof » et « intervenant »).
- **Réserve importante** : le gain de MRR est de +0,13 sur `test`, contre +0,05 sur `dev` et +0,04 sur le bilan, où le hit@5 ne change pas. Des entrées ont probablement été écrites en connaissant les questions de `test`. L'historique git ne permet pas de le vérifier. Le chiffre à retenir est celui du bilan : **+0,044 [0,000 ; +0,106]**, un gain faible.
- 9 entrées ne s'activent sur aucune des 70 questions.

### 3.11 LSA plutôt que des embeddings neuronaux (E5)

Modèle comparé : `intfloat/multilingual-e5-small`.

| Moteur | dev | test | bilan |
|---|---|---|---|
| V2 (BM25 + LSA) | 0,698 / 0,90 | 0,606 / 0,85 | 0,613 / 0,80 |
| E5 seul | 0,508 / 0,75 | 0,476 / 0,65 | 0,427 / 0,53 |
| BM25 + E5 | 0,672 / 0,90 | 0,588 / 0,75 | 0,751 / 0,80 |
| BM25 + LSA + E5 | 0,756 / 0,90 | 0,637 / 0,85 | 0,714 / 0,80 |

| Coût mesuré sur CPU (une mesure) | indexation | par question |
|---|---|---|
| LSA | 5 s | 13 ms |
| E5 | 48 s | 13 ms |

- E5 **seul** est nettement moins bon que la V2.
- **BM25 + LSA + E5** classe mieux (MRR plus haut sur les trois jeux), mais le hit@5 est **identique**. Sur le bilan, l'écart en sa faveur est de 0,101 [0,020 ; 0,195] ; sur test + bilan, il n'est plus net.
- **Décision** : rester sur LSA. Le LLM recevrait autant de bons passages, et E5 ajoute PyTorch, un modèle à télécharger et une indexation dix fois plus longue.

### 3.12 Cinq passages

| k | 1 | 3 | **5** | 8 | 10 |
|---|---|---|---|---|---|
| hit@k dev | 0,55 | 0,80 | **0,90** | 0,95 | 0,95 |
| mots envoyés | 157 | 453 | **748** | 1167 | 1478 |

Passer de 5 à 8 gagne une question sur 20 pour 56 % de texte en plus.

### 3.13 Garde-fou : couverture des mots de la question

`couverture = somme des IDF des mots de la question présents dans le passage / somme des IDF de tous ses mots`, sur le meilleur des 5 passages, avec `IDF = log(1 + N / (1 + nombre de passages contenant le mot))`.

| Signal | AUC dev | AUC test | AUC bilan | Refus à tort sur le bilan* |
|---|---|---|---|---|
| couverture (retenu) | **0,981** | 0,869 | 0,805 | **4/30** |
| meilleur score BM25 | 0,956 | 0,881 | 0,877 | 16/30 |
| meilleur cosinus LSA | 0,931 | 0,662 | 0,693 | 13/30 |
| meilleur cosinus E5 | 0,919 | 0,938 | 0,823 | 6/30 |

AUC : probabilité qu'une bonne question ait un score plus haut qu'une question hors sujet (1 = parfait, 0,5 = hasard).
\* Au seuil le plus strict qui ne refuse qu'une bonne question de `dev`.

- **Pourquoi la couverture** : meilleure sur `dev`, et son seuil se transporte mieux d'un jeu à l'autre que celui d'un score BM25, qui dépend de la longueur de la question.
- **Seuil 0,40** : de 0,35 à 0,50, `dev` donne le même résultat (1 refus à tort, 7 hors sujet refusés sur 8). On reste dans ce palier sans monter, car le LLM forme une seconde barrière.
- **Limite** : hors sujet refusés : 7/8 sur `dev`, 5/8 sur `test`, **4/10 sur le bilan**. Le garde-fou se généralise mal. Avec le LLM : 9/10.

## 4. Évaluation des réponses

| Avis après relecture (30 questions) | Nombre |
|---|---|
| Juste | 22 |
| Partielle | 2 |
| Fausse | 1 |
| Refus à tort | 5 |

Le LLM juge est d'accord avec la relecture dans 27 cas sur 30 : il a rejeté 2 réponses justes et accepté 1 réponse partielle. Ces chiffres viennent de l'exécution enregistrée dans le dépôt ; elle n'a pas été relancée (clé d'API nécessaire) et a précédé `socle.md`, d'après le rapport.

## 5. Ce qui n'est pas mesuré

| Choix | Expérience à faire |
|---|---|
| Modèle `gpt-oss-120b` | mêmes 30 questions avec 2 autres modèles : justesse, refus, latence |
| Température 0 | 3 passages à 0 et 3 à 1 : compter les réponses qui changent |
| `socle.md` | mêmes questions avec une consigne minimale, puis avec le socle |
| Reformulation des questions de suivi | une dizaine de dialogues à 2 tours : hit@5 avec et sans |
| Masquage des données | compter les oublis sur un échantillon de pages relues à la main |
| Extraction PDF (`pypdfium2`) | comparer à une autre bibliothèque sur quelques PDF avec tableaux |

## 6. Limites de ces expériences

- Peu de questions : la plupart des écarts tiennent à une ou deux d'entre elles.
- Beaucoup de comparaisons ont été faites : un écart « net » isolé peut être dû au hasard.
- `test` et le bilan ont maintenant servi à comparer des variantes. **Avant de changer un réglage, écrire de nouvelles questions**, si possible avec d'autres étudiants.
- Les passages longs contiennent plus facilement l'extrait attendu, ce qui peut les avantager.
- Les questions ont été écrites à partir des documents, avec l'aide d'une IA.

## 7. Usage de l'IA

La charte de l'école demande de le mentionner. Le rapport déclare déjà l'aide d'une IA pour le code, les tests, les questions et la rédaction. Les expériences de ce document, `scripts/experiences.py` et ce texte ont été produits avec une IA ; à relire, comprendre et valider par le groupe avant de les présenter.
