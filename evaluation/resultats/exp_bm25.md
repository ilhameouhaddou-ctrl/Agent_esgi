# Réglages de BM25

Faut-il changer `k1` (répétitions) et `b` (longueur des passages) ?

On choisit sur `dev` ; `test` et `bilan` servent à confirmer.

| Version | Jeu | MRR | Bonne page envoyée | Mots envoyés | Refus à tort | Hors sujet refusés |
|---|---|---|---|---|---|---|
| **version finale** | dev | 0.711 | 0.85 | 734 | 1/20 | 7/8 |
| **version finale** | test | 0.665 | 0.85 | 815 | 0/20 | 5/8 |
| **version finale** | bilan | 0.648 | 0.77 | 715 | 1/30 | 2/10 |
| k1 = 0,9 | dev | 0.710 | 0.85 | 732 | 1/20 | 6/8 |
| k1 = 0,9 | test | 0.632 | 0.85 | 833 | 0/20 | 5/8 |
| k1 = 0,9 | bilan | 0.681 | 0.77 | 711 | 1/30 | 2/10 |
| k1 = 2 | dev | 0.711 | 0.85 | 743 | 1/20 | 7/8 |
| k1 = 2 | test | 0.669 | 0.90 | 800 | 0/20 | 5/8 |
| k1 = 2 | bilan | 0.634 | 0.80 | 714 | 1/30 | 2/10 |
| b = 0,3 | dev | 0.712 | 0.85 | 763 | 1/20 | 6/8 |
| b = 0,3 | test | 0.670 | 0.85 | 887 | 0/20 | 5/8 |
| b = 0,3 | bilan | 0.603 | 0.73 | 769 | 1/30 | 2/10 |
| b = 0,9 | dev | 0.714 | 0.85 | 724 | 1/20 | 7/8 |
| b = 0,9 | test | 0.640 | 0.85 | 793 | 0/20 | 5/8 |
| b = 0,9 | bilan | 0.646 | 0.80 | 690 | 1/30 | 2/10 |
