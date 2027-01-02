# Nombre de passages

Combien de passages faut-il envoyer au LLM ?

On choisit sur `dev` ; `test` et `bilan` servent à confirmer.

| Version | Jeu | MRR | Bonne page envoyée | Mots envoyés | Refus à tort | Hors sujet refusés |
|---|---|---|---|---|---|---|
| **version finale** | dev | 0.711 | 0.85 | 734 | 1/20 | 7/8 |
| **version finale** | test | 0.665 | 0.85 | 815 | 0/20 | 5/8 |
| **version finale** | bilan | 0.648 | 0.77 | 715 | 1/30 | 2/10 |
| 1 passage | dev | 0.711 | 0.55 | 143 | 1/20 | 7/8 |
| 1 passage | test | 0.665 | 0.50 | 150 | 0/20 | 5/8 |
| 1 passage | bilan | 0.648 | 0.53 | 137 | 1/30 | 3/10 |
| 3 passages | dev | 0.711 | 0.85 | 456 | 1/20 | 7/8 |
| 3 passages | test | 0.665 | 0.85 | 480 | 0/20 | 5/8 |
| 3 passages | bilan | 0.648 | 0.77 | 403 | 1/30 | 2/10 |
| 8 passages | dev | 0.711 | 0.90 | 1155 | 1/20 | 6/8 |
| 8 passages | test | 0.665 | 0.95 | 1317 | 0/20 | 5/8 |
| 8 passages | bilan | 0.648 | 0.83 | 1118 | 1/30 | 2/10 |
| 10 passages | dev | 0.711 | 1.00 | 1445 | 1/20 | 6/8 |
| 10 passages | test | 0.665 | 0.95 | 1662 | 0/20 | 5/8 |
| 10 passages | bilan | 0.648 | 0.83 | 1431 | 1/30 | 2/10 |
