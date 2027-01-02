# Embeddings

Les embeddings E5 font-ils mieux que BM25 ?

On choisit sur `dev` ; `test` et `bilan` servent à confirmer.

| Version | Jeu | MRR | Bonne page envoyée | Mots envoyés | Refus à tort | Hors sujet refusés |
|---|---|---|---|---|---|---|
| **version finale** | dev | 0.711 | 0.85 | 734 | 1/20 | 7/8 |
| **version finale** | test | 0.665 | 0.85 | 815 | 0/20 | 5/8 |
| **version finale** | bilan | 0.648 | 0.77 | 715 | 1/30 | 2/10 |
| E5 | dev | 0.647 | 0.85 | 543 | 3/20 | 7/8 |
| E5 | test | 0.515 | 0.65 | 571 | 6/20 | 6/8 |
| E5 | bilan | 0.466 | 0.60 | 408 | 6/30 | 7/10 |
| E5 sans glossaire | dev | 0.506 | 0.75 | 473 | 6/20 | 7/8 |
| E5 sans glossaire | test | 0.476 | 0.65 | 524 | 8/20 | 6/8 |
| E5 sans glossaire | bilan | 0.426 | 0.53 | 392 | 8/30 | 7/10 |
