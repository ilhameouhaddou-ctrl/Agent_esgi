# Agent_esgi

Un chatbot qui répond aux questions des étudiants à partir des documents de l'école (RAG), en citant ses sources.
Projet NLP 2026, ESGI.

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # puis coller sa clé Groq dans LLM_API_KEY
```

Les documents de l'école sont déjà dans `data/docs/`. Lancer le chatbot :

```bash
streamlit run app.py              # interface Streamlit
chainlit run app_chainlit.py      # ou interface Chainlit
```

Pour ajouter des PDF ou des PowerPoint : `python scripts/convertir_en_md.py dossier/`.

Sans clé d'API, l'application affiche seulement les passages trouvés.

## Fonctionnement

1. **Lecture** : extraction du texte, masquage des données personnelles et des secrets, retrait des slides répétées par les animations.
2. **Découpage** : un passage par page, avec le nom du document et la page.
3. **Recherche** : glossaire des mots d'étudiants, puis fusion de BM25 et de vecteurs LSA.
4. **Garde-fou** : refus si la question est trop loin des documents.
5. **Rédaction** : le LLM suit les règles de `socle.md`, répond avec les 5 passages trouvés et cite ses sources.

## Évaluation

```bash
python scripts/evaluer_recherche.py   # MRR et hit@k de chaque version
python scripts/evaluer_refus.py       # questions hors sujet
python scripts/bilan.py               # bilan question par question
python scripts/evaluer_reponses.py    # réponses notées par un LLM juge (clé requise)
pytest                                # tests du code
```

Avec `pip install -r requirements-option.txt`, on peut ajouter `--embeddings` (E5 multilingue) et `--mlflow` à `evaluer_recherche.py`.

Les résultats sont dans `evaluation/resultats/`.

## Organisation

| Chemin | Rôle |
|---|---|
| `socle.md` | Contexte et règles de réponse du chatbot |
| `app.py` | Interface de chat Streamlit |
| `app_chainlit.py` | Interface de chat Chainlit |
| `src/agent_esgi/documents.py` | Lecture, nettoyage, découpage |
| `src/agent_esgi/recherche.py` | Moteurs de recherche et garde-fou |
| `src/agent_esgi/agent.py` | Enchaînement complet |
| `src/agent_esgi/llm.py` | Appel au LLM |
| `evaluation/` | Questions de test et résultats |

Les documents de `data/docs/` et le fichier `.env` ne sont pas versionnés.
