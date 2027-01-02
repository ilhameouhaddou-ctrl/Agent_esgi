# Moteur de recherche

TF-IDF suffit-il, ou faut-il BM25 ?

On choisit sur `dev` ; `test` et `bilan` servent à confirmer.

| Version | Jeu | MRR | Bonne page envoyée | Mots envoyés | Refus à tort | Hors sujet refusés |
|---|---|---|---|---|---|---|
| **version finale** | dev | 0.711 | 0.85 | 734 | 1/20 | 7/8 |
| **version finale** | test | 0.665 | 0.85 | 815 | 0/20 | 5/8 |
| **version finale** | bilan | 0.648 | 0.77 | 715 | 1/30 | 2/10 |
| V1 : TF-IDF, blocs de 128 mots, sans glossaire | dev | 0.425 | 0.65 | 623 | 3/20 | 7/8 |
| V1 : TF-IDF, blocs de 128 mots, sans glossaire | test | 0.310 | 0.45 | 633 | 6/20 | 5/8 |
| V1 : TF-IDF, blocs de 128 mots, sans glossaire | bilan | 0.350 | 0.60 | 608 | 5/30 | 3/10 |
| TF-IDF | dev | 0.567 | 0.75 | 735 | 1/20 | 7/8 |
| TF-IDF | test | 0.618 | 0.80 | 797 | 2/20 | 6/8 |
| TF-IDF | bilan | 0.428 | 0.57 | 750 | 6/30 | 6/10 |
