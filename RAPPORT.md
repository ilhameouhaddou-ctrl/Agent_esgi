# Rapport d'avancement

## Problème

Les informations de l'école (règlements, calendriers, chartes, guides) sont réparties dans des dizaines de PDF sur MyGES. Agent ESGI répond à une question d'étudiant à partir de ces documents.

- **Entrée** : une question en français.
- **Sortie** : une réponse courte avec ses sources, ou un refus si l'information est absente.

## Corpus

- 33 documents annuels de MyGES et 3 pages du site esgi.fr, convertis en Markdown avec `convertir_en_md.py`. Total : 397 pages, 633 passages.
- Écartés : les listes nominatives d'étudiants, une image sans texte et une ancienne brochure (vers 2019), pour ne pas donner d'informations périmées.
- Les cours du module ne sont pas dans le corpus. Ils ont servi à un premier prototype, dont les mesures sont dans `evaluation/prototype_cours/`.

## Méthode de mesure

- 40 questions avec l'extrait qui contient la réponse : 20 pour régler (`dev`), 20 pour mesurer (`test`).
- 16 questions hors sujet, réparties de la même façon.
- **MRR** : moyenne de l'inverse du rang du premier bon passage, sur 10 résultats.
- **hit@5** : part des questions dont un bon passage est parmi les 5 envoyés au LLM.

## Recherche : de la V1 à la V2

| Version | MRR dev | hit@5 dev | MRR test | hit@5 test |
|---|---|---|---|---|
| 1. TF-IDF, chunks fixes (V1) | 0,425 | 0,65 | 0,310 | 0,45 |
| 2. TF-IDF, slides sans animations | 0,404 | 0,60 | 0,417 | 0,55 |
| 3. BM25 | 0,628 | 0,85 | 0,578 | 0,60 |
| 4. LSA | 0,608 | 0,85 | 0,459 | 0,50 |
| 5. Hybride BM25 + LSA | 0,646 | 0,85 | 0,478 | 0,70 |
| 6. BM25 + glossaire | 0,711 | 0,85 | 0,665 | 0,85 |
| 7. Comme 8, animations gardées | 0,671 | 0,90 | 0,596 | 0,80 |
| **8. Hybride + glossaire (V2)** | 0,671 | 0,90 | 0,606 | 0,85 |

La version 8 est retenue pour son hit@5 sur `dev`, car c'est ce que reçoit le LLM. La version 6 a un meilleur MRR et un hit@5 égal sur `test` : avec 20 questions, l'écart entre les deux n'est pas concluant.

### Ce qui a marché

- **Passer de TF-IDF à BM25 avec racinisation** : « absences » retrouve « absence ».
- **Ajouter un glossaire** : les étudiants disent « prof » ou « tricher », les documents disent « intervenant » ou « fraude ». C'est le plus gros gain sur `test`.

### Ce qui n'a pas marché

- **Le glossaire du prototype** traduisait le français vers l'anglais des cours. Il ne servait plus à rien avec ces documents et a été réécrit.
- **Retirer les animations** était utile sur les slides de cours, mais change très peu de choses ici (versions 7 et 8).
- **« L'épreuve d'anglais dure combien de temps ? »** échoue : le tableau des épreuves écrit « Partiel » et « 1h30 », sans le mot « dure ».
- **« Qui contacter si je suis harcelé ? »** renvoie vers un long guide national avant la procédure de l'école.

## Savoir dire non

Le garde-fou mesure la part des mots importants de la question présents dans les passages. Son seuil (0,40) est choisi sur `dev` avec la règle « au plus 1 bonne question refusée sur 20 ».

Sur `test`, il refuse 1 bonne question sur 20 et 5 questions hors sujet sur 8. Le LLM forme une seconde barrière, car il doit refuser quand les passages ne suffisent pas.

La première version de ce garde-fou contenait un bug : elle ignorait le glossaire et refusait « Il faut combien au TOEIC ? ». Il a été corrigé après une première mesure sur `test`, qui refusait 5 bonnes questions sur 20. Ce jeu n'est donc plus totalement neuf pour le garde-fou.

## Bilan sur de nouvelles questions

Après tous les réglages, 30 nouvelles questions et 10 questions hors sujet ont été posées, sans rien modifier ensuite dans l'agent.

| Résultat | Nombre | Part |
|---|---|---|
| Bonne page en premier | 15 | 50 % |
| Bonne page entre 2 et 5 | 9 | 30 % |
| Mauvaises pages | 4 | 13 % |
| Refus à tort | 2 | 7 % |

- La bonne page est donc dans les 5 premières pour 80 % des questions, proche des 85 % de `test`.
- Seules 4 questions hors sujet sur 10 sont refusées : le garde-fou est trop faible seul.
- L'agent échoue quand les mots diffèrent (« préavis » contre « prévenance ») ou quand la réponse est dans un tableau (rattrapages, pré-rentrées).
- La correction a été complétée après un premier calcul : deux présentations donnent les mêmes informations et une seule était acceptée. Cela fait passer 3 questions de « entre 2 et 5 » à « en premier ».
- Ce bilan mesure seulement les pages trouvées. Les réponses écrites sont évaluées dans la partie suivante.

Le détail est dans `evaluation/resultats/bilan.md`.

## Réponses rédigées par le LLM

Les mêmes 30 questions ont été posées à l'agent complet, avec `openai/gpt-oss-120b` sur Groq. Chaque réponse a été relue (`evaluation/resultats/relecture.md`).

| Avis après relecture | Nombre | Part |
|---|---|---|
| Juste | 22 | 73 % |
| Partielle | 2 | 7 % |
| Fausse | 1 | 3 % |
| Refus alors que la réponse existe | 5 | 17 % |

- **Hors sujet** : 9 questions sur 10 sont refusées, contre 4 sans le LLM. La seconde barrière est donc indispensable.
- « Qui a écrit Les Misérables ? » a été refusée une fois et acceptée une autre : la température par défaut rendait les réponses instables. Elle est maintenant à 0, ce qui reste à mesurer.
- **La réponse fausse est la plus gênante** : sur le préavis, l'agent cite de vraies pages, mais confond la procédure légale de l'apprentissage et le délai d'un mois du règlement. Citer ses sources ne garantit pas une réponse juste.
- **Le LLM juge** annonce 70 % : il a refusé 2 réponses justes et accepté 1 réponse partielle. Il ne remplace pas une relecture.

## Socle de réponse

Après ce test, les consignes du LLM ont été sorties du code et placées dans `socle.md` : contexte de l'école, façon de répondre, cas délicats, refus et sécurité.

Chaque cas délicat vient d'une erreur observée ou d'un risque repéré dans les documents : tableaux mal lus, classes mélangées, loi confondue avec le règlement, documents contradictoires.

Les résultats ci-dessus ont été mesurés **avant** ce socle. Son effet reste à mesurer.

## Sécurité et données personnelles

- Certains documents contenaient un mot de passe et des codes de porte : ils sont masqués dès la conversion.
- Les emails nominatifs et les numéros de mobile sont masqués. Les contacts de service et les numéros d'aide publics sont gardés.
- Ce masquage suit des règles simples : il ne garantit pas de tout trouver. Les noms du personnel restent visibles.
- Les documents et la clé d'API ne sont pas versionnés.
- L'agent n'a aucun outil d'action : une injection de prompt ne peut pas exécuter de code.

## Limites

- 20 questions de test, c'est peu : une question pèse 5 points.
- Les questions et le glossaire ont été écrits à partir des mêmes documents, ce qui avantage la V2. Il faut de vraies questions d'étudiants.
- Des documents se contredisent : le règlement pédagogique annonce une ouverture de 8h à 18h, la présentation de pré-rentrée de 8h à 20h45.
- Le texte contenu dans les images n'est pas lu.

## Usage de l'IA

Comme le demande la charte de déontologie de l'école, nous déclarons qu'un assistant d'IA générative a contribué à ce projet : code, tests, questions d'évaluation, rédaction du rapport et des slides.

À compléter par le groupe : ce que chacun a relu, vérifié, modifié et décidé.

## Reste à faire

- [ ] Refaire le test des réponses avec le socle, la température à 0 et de nouvelles questions.
- [ ] Mieux lire les tableaux et compléter le glossaire (« préavis », « prévenance »).
- [ ] Comparer avec des embeddings neuronaux (`evaluer_recherche.py --embeddings`).
- [ ] Ajouter des questions posées par d'autres étudiants.
