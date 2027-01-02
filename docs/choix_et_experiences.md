# Agent ESGI : choix techniques et expériences

Ce document explique les choix de la version finale, ce qui a été essayé à la place et ce que les mesures permettent vraiment de dire.

## 1. Comment on mesure

| Jeu | Contenu | Rôle |
|---|---|---|
| `dev` | 20 questions + 8 hors sujet | choisir les réglages |
| `test` | 20 questions + 8 hors sujet | confirmer |
| `bilan` | 30 questions + 10 hors sujet | confirmer |

- **MRR** : moyenne de 1/rang du premier bon passage. 1 = la bonne page est toujours première.
- **hit@5** : part des questions dont une bonne page est parmi les 5 passages envoyés au LLM. Sans elle, le LLM ne peut pas répondre.
- **Bon passage** : il vient du bon document et contient l'extrait attendu.
- Avec 20 questions, **une seule question vaut 5 points** de hit@5.

## 2. Les trois versions

| Version | Recherche | dev MRR / hit@5 | test | bilan |
|---|---|---|---|---|
| V1 | TF-IDF, blocs de 128 mots | 0,425 / 0,65 | 0,310 / 0,45 | 0,350 / 0,60 |
| V2 | BM25 + LSA fusionnés, glossaire, par page | 0,698 / 0,90 | 0,606 / 0,85 | 0,613 / 0,80 |
| **Finale** | BM25, glossaire, par page | 0,711 / 0,85 | 0,665 / 0,85 | 0,648 / 0,77 |

**Pourquoi simplifier la V2 ?** LSA et la fusion des classements rendaient le code plus difficile à expliquer, sans gain démontré.

- On gagne : bonne page mieux classée sur les trois jeux, démarrage plus rapide, moins de code.
- On perd : une question en hit@5 sur `dev` et une sur `bilan`. Le garde-fou refuse aussi moins de hors sujet sur `bilan` (2 sur 10 au lieu de 4).
- Ces écarts tiennent à une ou deux questions : aucune des deux versions n'est nettement meilleure.

## 3. Les choix, un par un

Chaque partie correspond à un script, qui se lance seul et écrit son tableau dans `evaluation/resultats/`.

### Moteur de recherche (`exp_moteurs.py`)

| Moteur | dev | test | bilan |
|---|---|---|---|
| V1 : TF-IDF, blocs, sans glossaire | 0,425 / 0,65 | 0,310 / 0,45 | 0,350 / 0,60 |
| TF-IDF, mêmes passages que la version finale | 0,567 / 0,75 | 0,618 / 0,80 | 0,428 / 0,57 |
| **BM25** | 0,711 / 0,85 | 0,665 / 0,85 | 0,648 / 0,77 |

BM25 est meilleur sur les trois jeux. C'est aussi le conseil du cours : TF-IDF pour comprendre, BM25 en pratique. Ce test ne sépare pas tout : notre TF-IDF ne retire ni les mots vides ni les terminaisons.

### Découpage (`exp_decoupage.py`)

| Découpage | dev | test | bilan | Mots envoyés (dev) |
|---|---|---|---|---|
| blocs de 128 mots | 0,683 / 0,85 | 0,597 / 0,75 | 0,546 / 0,67 | 620 |
| blocs de 200 mots | 0,696 / 0,95 | 0,541 / 0,75 | 0,644 / 0,73 | 932 |
| **une page, 200 mots max** | 0,711 / 0,85 | 0,665 / 0,85 | 0,648 / 0,77 | 734 |
| une page, 500 mots max | 0,772 / 0,95 | 0,667 / 0,90 | 0,708 / 0,80 | 1054 |

- **Une page par passage** permet de citer la bonne page. Un bloc fixe peut couvrir deux pages.
- Les blocs de 200 mots sont très bons sur `dev` et moins bons ailleurs : choisir sur un seul jeu aurait été une erreur.
- **Piste** : des passages de 500 mots font mieux sur les trois jeux, pour environ 40 % de texte en plus. Un long passage contient aussi plus facilement l'extrait attendu. À vérifier avec de nouvelles questions.

### Préparation du texte (`exp_pretraitement.py`)

| Variante | dev | test | bilan |
|---|---|---|---|
| **version finale** | 0,711 / 0,85 | 0,665 / 0,85 | 0,648 / 0,77 |
| sans racinisation | 0,640 / 0,85 | 0,662 / 0,75 | 0,597 / 0,83 |
| mots vides gardés | 0,782 / 0,80 | 0,734 / 0,85 | 0,542 / 0,73 |
| accents gardés | 0,713 / 0,85 | 0,690 / 0,90 | 0,628 / 0,77 |
| sans le nom du document | 0,700 / 0,80 | 0,593 / 0,85 | 0,617 / 0,77 |

- **Racinisation** : « absences » retrouve « absence ». Meilleur MRR, mais hit@5 variable.
- **Mots vides** : résultats partagés. Les garder affaiblit le garde-fou : 4 hors sujet refusés sur 8 au lieu de 7 sur `dev`.
- **Accents** : pas d'effet démontré. On les retire pour les étudiants qui écrivent sans accents.

### Réglages de BM25 (`exp_bm25.py`)

`k1` règle l'effet des répétitions, `b` celui de la longueur du passage. Le MRR sur `dev` ne bouge presque pas (0,710 à 0,714) : on garde les valeurs habituelles, 1,5 et 0,75.

### Glossaire (`exp_glossaire.py`)

| | dev | test | bilan |
|---|---|---|---|
| sans glossaire | 0,626 / 0,80 | 0,578 / 0,60 | 0,634 / 0,80 |
| **avec glossaire** | 0,711 / 0,85 | 0,665 / 0,85 | 0,648 / 0,77 |

Il relie les mots des étudiants à ceux de l'école (« prof » et « intervenant »).

**Réserve importante** : le gain est fort sur `test` et presque nul sur `bilan`. Des mots ont sans doute été ajoutés en connaissant les questions de `test`. Le résultat de `bilan` est donc le plus honnête. Neuf mots ne servent à aucune de nos 70 questions.

### Nombre de passages (`exp_nb_passages.py`)

| Passages envoyés | 1 | 3 | **5** | 8 | 10 |
|---|---|---|---|---|---|
| bonne page envoyée, dev | 0,55 | 0,85 | **0,85** | 0,90 | 1,00 |
| bonne page envoyée, test | 0,50 | 0,85 | **0,85** | 0,95 | 0,95 |
| bonne page envoyée, bilan | 0,53 | 0,77 | **0,77** | 0,83 | 0,83 |
| mots envoyés, dev | 143 | 456 | **734** | 1155 | 1445 |

5 est un compromis entre la bonne page et la quantité de texte. Sur nos questions, 3 passages suffiraient. On garde 5, car une réponse peut dépendre de plusieurs pages, ce que nos questions mesurent mal.

### Garde-fou (`exp_garde_fou.py`)

Il calcule la part des mots de la question présents dans le meilleur passage. Les mots rares comptent plus (IDF).

| Seuil | Bonnes questions refusées (dev, test, bilan) | Hors sujet refusés (dev, test, bilan) |
|---|---|---|
| 0,30 | 0/20, 0/20, 0/30 | 4/8, 1/8, 2/10 |
| **0,40** | 1/20, 0/20, 1/30 | 7/8, 5/8, 2/10 |
| 0,50 | 1/20, 3/20, 2/30 | 7/8, 5/8, 6/10 |
| 0,60 | 3/20, 4/20, 11/30 | 8/8, 6/8, 8/10 |

- On préfère un seuil bas : le LLM peut encore refuser ensuite, alors qu'une bonne question refusée est perdue.
- **Limite** : le garde-fou compare des mots, pas le sens. « Comment installer Windows 11 ? » passe, car ces mots existent dans les documents.

### Embeddings (`exp_embeddings.py`)

| | dev | test | bilan |
|---|---|---|---|
| E5 (`multilingual-e5-small`), avec glossaire | 0,647 / 0,85 | 0,515 / 0,65 | 0,466 / 0,60 |
| **BM25** | 0,711 / 0,85 | 0,665 / 0,85 | 0,648 / 0,77 |

E5 est moins bon que BM25 sur nos questions, et il demande d'installer PyTorch. On ne le garde pas. Un seul modèle a été essayé.

## 4. Ce qui n'a pas marché

Mesures détaillées dans `evaluation/resultats/anciennes_experiences.md`. Le code est dans l'historique git.

| Essai | Résultat |
|---|---|
| LSA ajouté à BM25 | pas de gain démontré, MRR plus bas sur les trois jeux |
| Fusion des classements par rangs (RRF) | moins bonne que la somme des scores ; inutile avec un seul moteur |
| Retrait des slides animées | 3 pages sur 397, aucun effet sur la version finale |
| Blocs de taille fixe | bons sur `dev`, moins bons sur les autres jeux |

## 5. Les réponses du LLM

30 questions du jeu `bilan`, notées par un LLM juge puis relues (`evaluation/resultats/relecture.md`).

| Avis après relecture | V2 | Version finale |
|---|---|---|
| Juste | 22 | 22 |
| Partielle | 2 | 1 |
| Fausse | 1 | **3** |
| Refus à tort | 5 | 4 |
| Hors sujet refusés, avec le LLM | 9/10 | 9/10 |

- Autant de réponses justes, mais **deux réponses fausses de plus**. C'est le point faible de la version finale : une réponse fausse est plus gênante qu'un refus.
- Causes des 3 réponses fausses : la bonne page n'était pas envoyée au LLM (préavis, dossier de bourse), ou le graphique était mal extrait du PDF (part de femmes en IA).
- Les 4 refus à tort viennent de la recherche : la bonne page n'était pas dans les 5 passages.
- Le juge est d'accord avec la relecture dans 29 cas sur 30.
- Une seule exécution par version : un écart d'une ou deux réponses peut être dû au hasard.

## 6. Limites

- Peu de questions : la plupart des écarts tiennent à une ou deux d'entre elles.
- `test` et `bilan` ont servi à comparer plusieurs versions, y compris pour choisir la version finale. Ils ne sont plus vraiment neufs : il faudrait de nouvelles questions.
- Non mesurés : le choix du modèle, `socle.md`, la température 0 et la reformulation des questions de suivi.

## 7. Usage de l'IA

La charte de l'école demande de le mentionner. Une IA a aidé pour le code, les tests, les questions, les expériences et la rédaction de ce document. À relire, comprendre et valider par le groupe avant de les présenter.
