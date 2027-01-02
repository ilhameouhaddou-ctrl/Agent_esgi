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
chainlit run app_chainlit.py
```

Pour ajouter des PDF ou des PowerPoint : `python scripts/convertir_en_md.py dossier/`.

Sans clé d'API, l'application affiche seulement les passages trouvés.

Deux profils sont proposés en haut du chat :

- **Assistant** : le chat des étudiants.
- **Expériences** : compare la version finale à une variante (sans glossaire, autre découpage…) sur la question de son choix.

## Fonctionnement

1. **Lecture** des documents Markdown, avec masquage des données personnelles et des secrets.
2. **Découpage** : un passage par page, avec le nom du document et la page.
3. **Préparation du texte** : accents, mots vides et racines des mots.
4. **Recherche** : le glossaire ajoute les mots de l'école, puis BM25 garde les 5 meilleurs passages.
5. **Garde-fou** : refus si trop peu de mots de la question sont dans les passages.
6. **Rédaction** : le LLM suit les règles de `socle.md`, répond avec les passages et cite ses sources.

## Évaluation

```bash
pytest                                # tests du code
python scripts/evaluer_recherche.py   # MRR et hit@5 de la version finale
python scripts/evaluer_refus.py       # erreurs du garde-fou
python scripts/bilan.py               # bilan question par question
python scripts/evaluer_reponses.py    # réponses notées par un LLM juge (clé requise)
```

Chaque expérience compare la version finale à quelques variantes et se lance seule :

| Script | Question |
|---|---|
| `scripts/exp_moteurs.py` | TF-IDF ou BM25 ? |
| `scripts/exp_decoupage.py` | Par page ou en blocs fixes, et à quelle taille ? |
| `scripts/exp_pretraitement.py` | Chaque étape de préparation du texte est-elle utile ? |
| `scripts/exp_bm25.py` | Quelles valeurs pour `k1` et `b` ? |
| `scripts/exp_glossaire.py` | Le glossaire est-il utile ? |
| `scripts/exp_nb_passages.py` | Combien de passages envoyer au LLM ? |
| `scripts/exp_garde_fou.py` | Quel seuil de refus ? |
| `scripts/exp_embeddings.py` | Les embeddings font-ils mieux ? (`pip install -r requirements-option.txt`) |

L'option `--mlflow` garde aussi les mesures dans MLflow. Les résultats sont dans `evaluation/resultats/`, et les choix sont expliqués dans `docs/choix_et_experiences.md`.

## Organisation

| Chemin | Rôle |
|---|---|
| `socle.md` | Contexte et règles de réponse du chatbot |
| `app_chainlit.py` | Interface de chat |
| `app_experiences.py` | Profil « Expériences » du chat |
| `src/agent_esgi/agent.py` | Enchaînement complet |
| `src/agent_esgi/documents.py` | Lecture, nettoyage, découpage |
| `src/agent_esgi/texte.py` | Préparation du texte et glossaire |
| `src/agent_esgi/recherche.py` | Moteurs de recherche |
| `src/agent_esgi/garde_fou.py` | Détection des questions hors sujet |
| `src/agent_esgi/reglages.py` | Tous les réglages |
| `src/agent_esgi/llm.py` | Appel au LLM |
| `scripts/` | Conversion des documents, évaluations et expériences |
| `evaluation/` | Questions de test et résultats |
