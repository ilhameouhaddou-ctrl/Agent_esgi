# Découpage des documents

Faut-il couper par page ou en blocs fixes, et à quelle taille ?

On choisit sur `dev` ; `test` et `bilan` servent à confirmer.

| Version | Jeu | MRR | Bonne page envoyée | Mots envoyés | Refus à tort | Hors sujet refusés |
|---|---|---|---|---|---|---|
| **version finale** | dev | 0.711 | 0.85 | 734 | 1/20 | 7/8 |
| **version finale** | test | 0.665 | 0.85 | 815 | 0/20 | 5/8 |
| **version finale** | bilan | 0.648 | 0.77 | 715 | 1/30 | 2/10 |
| blocs de 128 mots | dev | 0.683 | 0.85 | 620 | 1/20 | 7/8 |
| blocs de 128 mots | test | 0.597 | 0.75 | 632 | 0/20 | 4/8 |
| blocs de 128 mots | bilan | 0.546 | 0.67 | 623 | 0/30 | 2/10 |
| blocs de 200 mots | dev | 0.696 | 0.95 | 932 | 1/20 | 6/8 |
| blocs de 200 mots | test | 0.541 | 0.75 | 967 | 0/20 | 5/8 |
| blocs de 200 mots | bilan | 0.644 | 0.73 | 946 | 1/30 | 2/10 |
| page, 100 mots max | dev | 0.742 | 0.85 | 487 | 1/20 | 6/8 |
| page, 100 mots max | test | 0.733 | 0.90 | 512 | 0/20 | 4/8 |
| page, 100 mots max | bilan | 0.606 | 0.73 | 450 | 1/30 | 2/10 |
| page, 300 mots max | dev | 0.727 | 0.90 | 864 | 0/20 | 6/8 |
| page, 300 mots max | test | 0.660 | 0.85 | 1023 | 0/20 | 5/8 |
| page, 300 mots max | bilan | 0.655 | 0.77 | 840 | 1/30 | 2/10 |
| page, 500 mots max | dev | 0.772 | 0.95 | 1054 | 0/20 | 6/8 |
| page, 500 mots max | test | 0.667 | 0.90 | 1254 | 0/20 | 4/8 |
| page, 500 mots max | bilan | 0.708 | 0.80 | 1011 | 1/30 | 2/10 |
| sans chevauchement | dev | 0.729 | 0.90 | 712 | 1/20 | 7/8 |
| sans chevauchement | test | 0.646 | 0.90 | 839 | 0/20 | 4/8 |
| sans chevauchement | bilan | 0.631 | 0.77 | 700 | 0/30 | 2/10 |
