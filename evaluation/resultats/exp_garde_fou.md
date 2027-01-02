# Seuil du garde-fou

À partir de quel seuil refuser une question ?

On choisit sur `dev` ; `test` et `bilan` servent à confirmer.

| Version | Jeu | MRR | Bonne page envoyée | Mots envoyés | Refus à tort | Hors sujet refusés |
|---|---|---|---|---|---|---|
| **version finale** | dev | 0.711 | 0.85 | 734 | 1/20 | 7/8 |
| **version finale** | test | 0.665 | 0.85 | 815 | 0/20 | 5/8 |
| **version finale** | bilan | 0.648 | 0.77 | 715 | 1/30 | 2/10 |
| sans garde-fou | dev | 0.711 | 0.85 | 734 | 0/20 | 0/8 |
| sans garde-fou | test | 0.665 | 0.85 | 815 | 0/20 | 0/8 |
| sans garde-fou | bilan | 0.648 | 0.77 | 715 | 0/30 | 0/10 |
| seuil 0,20 | dev | 0.711 | 0.85 | 734 | 0/20 | 2/8 |
| seuil 0,20 | test | 0.665 | 0.85 | 815 | 0/20 | 0/8 |
| seuil 0,20 | bilan | 0.648 | 0.77 | 715 | 0/30 | 0/10 |
| seuil 0,30 | dev | 0.711 | 0.85 | 734 | 0/20 | 4/8 |
| seuil 0,30 | test | 0.665 | 0.85 | 815 | 0/20 | 1/8 |
| seuil 0,30 | bilan | 0.648 | 0.77 | 715 | 0/30 | 2/10 |
| seuil 0,50 | dev | 0.711 | 0.85 | 734 | 1/20 | 7/8 |
| seuil 0,50 | test | 0.665 | 0.85 | 815 | 3/20 | 5/8 |
| seuil 0,50 | bilan | 0.648 | 0.77 | 715 | 2/30 | 6/10 |
| seuil 0,60 | dev | 0.711 | 0.85 | 734 | 3/20 | 8/8 |
| seuil 0,60 | test | 0.665 | 0.85 | 815 | 4/20 | 6/8 |
| seuil 0,60 | bilan | 0.648 | 0.77 | 715 | 11/30 | 8/10 |
