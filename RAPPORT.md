# Rapport d'avancement

## Problème

- **Entrée** : une question en français.
- **Sortie** : une réponse courte avec ses sources, ou un refus si l'information est absente.
- **Corpus actuel** : 15 PDF du module NLP, soit 713 pages. Il mélange français et anglais.

## Méthode de mesure

- 40 questions dont on connaît le document et un extrait qui contient la réponse : 20 pour régler (`dev`), 20 pour mesurer (`test`).
- 16 questions hors sujet, réparties de la même façon.
- **MRR** : moyenne de l'inverse du rang du premier bon passage, sur 10 résultats.
- **hit@5** : part des questions dont un bon passage est dans les 5 premiers, c'est-à-dire ceux que reçoit le LLM.

## Recherche : de la V1 à la V2

| Version | MRR dev | hit@5 dev | MRR test | hit@5 test |
|---|---|---|---|---|
| 1. TF-IDF, blocs de 128 mots (V1) | 0,396 | 0,55 | 0,542 | 0,55 |
| 2. TF-IDF, une slide par passage | 0,350 | 0,55 | 0,463 | 0,60 |
| 3. BM25 avec racinisation | 0,541 | 0,75 | 0,670 | 0,85 |
| 4. LSA (n-grammes de caractères) | 0,562 | 0,80 | 0,593 | 0,80 |
| 5. Hybride BM25 + LSA | 0,561 | 0,80 | 0,700 | 0,90 |
| 6. BM25 + glossaire | 0,546 | 0,75 | 0,705 | 0,95 |
| 7. Version 8 avec animations gardées | 0,521 | 0,70 | 0,649 | 0,80 |
| **8. Hybride + glossaire (V2)** | **0,593** | **0,85** | **0,698** | **1,00** |

La version 8 est retenue car elle est la meilleure sur `dev`. Sur `test`, les versions 5 et 6 ont un MRR légèrement supérieur : avec 20 questions, cet écart n'est pas significatif.

### Ce qui a marché

- **Retirer les animations** : les PDF contiennent une page par étape d'animation. Ne garder que la slide complète évite de remplir les 5 résultats avec des copies (versions 7 et 8).
- **Ignorer accents et terminaisons** : c'est une différence majeure entre TF-IDF et BM25 ici.
- **Glossaire français-anglais** : « découpage » retrouve « chunking ».

### Ce qui n'a pas marché

- **Découper par slide avec TF-IDF seul** : le MRR baisse (version 2). Le nouveau découpage n'aide qu'avec un meilleur moteur.
- **Comprendre le sens** : « Comment utiliser un LLM comme juge ? » ne retrouve pas « LLM as judge ». La LSA compare des formes de mots, pas leur sens. Ajouter « juge » au glossaire après coup aurait faussé la mesure.
- **Mots trop courants** : « Que fait un assistant virtuel avec une phrase de l'utilisateur ? » trouve le bon cours, mais pas la bonne slide.

## Savoir dire non

Le garde-fou mesure la part des mots importants de la question présents dans les passages.

| Seuil | Bonnes questions refusées (dev) | Hors sujet refusé (dev) | Bonnes questions refusées (test) | Hors sujet refusé (test) |
|---|---|---|---|---|
| 0,28 | 4/20 | 6/8 | 5/20 | 6/8 |
| **0,18** | **1/20** | **3/8** | **3/20** | **4/8** |

Le premier seuil bloquait trop de bonnes questions. Le second a été choisi sur `dev` avec la règle « au plus 1 bonne question refusée sur 20 ». Les résultats de `test` avaient déjà été vus avec le premier seuil : ils sont donc un peu moins indépendants.

Ce garde-fou reste faible seul. Le LLM forme une seconde barrière, car il a pour consigne de refuser quand les passages ne suffisent pas.

## Sécurité

- Emails et téléphones français masqués à la lecture (par règles simples, donc sans garantie totale).
- Clé d'API dans `.env`, jamais versionnée.
- Aucun outil ni action : une injection de prompt ne peut pas exécuter de code.
- Conversations non enregistrées, sauf si l'utilisateur clique sur « Signaler un problème ».

## Limites

- 20 questions de test, c'est peu : une question pèse 5 points.
- Les questions ont été écrites en lisant les cours. De vraies questions d'étudiants seraient plus variées.
- Le texte contenu dans les images n'est pas lu.

## Reste à faire

- [ ] Mesurer la justesse des réponses du LLM (`evaluer_reponses.py`) et relire les erreurs.
- [ ] Comparer avec des embeddings neuronaux (`evaluer_recherche.py --embeddings`).
- [ ] Ajouter les documents définitifs et des questions posées par d'autres étudiants.
