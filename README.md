# AI Career Agent for Moroccan Students

Assistant de carrière pour étudiants en informatique : il analyse un CV (PDF), cherche de vraies offres de stage (Maroc et France), les classe selon le profil, indique les compétences manquantes, propose une roadmap et répond aux questions de candidature.

Le projet s'exécute **entièrement en local et gratuitement** : LLM sur CPU via Ollama, aucune API payante, 8 Go de RAM suffisent.

![Analyse du CV](docs/cv.png)
![Offres classées](docs/offres.png)
![Assistant](docs/assistant.png)

## Principe de conception

Le LLM (Qwen2.5 1,5B) est un composant parmi d'autres, pas le cerveau de tout. Un modèle de cette taille se trompe quand il reformule des listes et des chiffres : une première version de la synthèse des offres, écrite par le LLM, a inventé des lacunes de compétences. Elle a été remplacée par une synthèse écrite par le code.

| Tâche | Qui la fait |
|---|---|
| Choisir l'intention de la demande | Règles de code, puis LLM avec sortie structurée |
| Extraire compétences, projets, nom | Dictionnaire et règles, LLM pour la formation et les expériences |
| Chercher et classer les offres | Code (API Careerjet, formule de score documentée) |
| Résumer les résultats | Code |
| Conseils généraux de candidature | LLM, sans accès aux offres (il ne peut pas en inventer) |

## Fonctionnalités

- **CV** : extraction du texte (PyMuPDF), découpage en sections, profil structuré (Pydantic). Les informations absentes sont signalées, pas inventées.
- **Offres réelles** : API Careerjet pour le Maroc et la France, filtre des stages informatiques, dédoublonnage, cache de 12 h. Si l'API est indisponible, la dernière recherche enregistrée est réutilisée.
- **Mode démo** : 15 offres fictives, jamais mélangées aux vraies et toujours étiquetées.
- **Classement** : voir la section suivante.
- **Compétences manquantes et roadmap** : avec ressources gratuites.
- **Assistant** : six intentions (analyse du CV, offres, compétences manquantes, roadmap, conseils, hors sujet). Il comprend les fautes de frappe, l'anglais et un peu de darija.
- **Site web** : HTML, CSS et JavaScript servis par FastAPI, sans dépendance externe.

## Comment le score est calculé

Un pourcentage n'est affiché que s'il est mesuré.

1. **Mesuré** : si l'annonce contient au moins 3 compétences détectables, score = 0,7 × part des compétences obligatoires couvertes + 0,3 × part des souhaitées couvertes.
2. **Estimé d'après le titre** : les annonces sont courtes (environ 250 caractères) et citent peu de technologies. On déduit alors un métier du titre (`data/reference/role_profiles.json`) et on mesure la part de ses compétences-types que le profil couvre. L'interface affiche un libellé (« profil proche », « partiellement proche », « éloigné »), jamais un pourcentage.
3. **Non évaluée** : si rien n'est exploitable, aucun score n'est inventé.

À égalité, l'offre où le profil couvre le plus de compétences passe devant, puis la similarité sémantique (embeddings E5 Small) sert de dernier critère.

## Architecture

```
Navigateur (web/index.html)
        |  HTTP / JSON
        v
FastAPI : /cv/analyze  /jobs/ranked  /agent  /health
        |
        v
Agent LangGraph : route -> load_profile -> find_jobs | skills_gap | roadmap | advice -> respond
        |
        +-- router.py        intention (règles + LLM à sortie structurée, LangChain)
        +-- build_profile    PyMuPDF, sections, dictionnaire de compétences, LLM
        +-- job_sources      Careerjet, filtres, cache 12 h
        +-- job_matcher      score, estimation par titre, départage
        +-- skill_analyzer / roadmap_generator
        |
        +-- Ollama (Qwen2.5 1,5B)   +-- E5 Small (embeddings)   +-- SQLite
```

LangGraph orchestre le workflow, avec un routage explicite : le LLM ne décide que de l'intention, le graphe appelle ensuite des fonctions Python. LangChain fournit `ChatOllama`, les prompts et la sortie structurée.

## Installation

Prérequis : Windows, Python 3.11, [Ollama](https://ollama.com), un compte Careerjet partenaire (gratuit) pour les offres réelles.

```powershell
git clone <url-du-depot>
cd ai-career-agent
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
ollama pull qwen2.5:1.5b
Copy-Item .env.example .env      # puis renseigner les deux variables
uvicorn backend.main:app
```

Ouvrir http://127.0.0.1:8000. L'analyse d'un CV prend 30 secondes à 2 minutes sur CPU : fermer les applications lourdes.

`requirements-lock.txt` contient les versions exactes de l'environnement de développement.

### Careerjet

L'API exige que l'adresse IP de la machine soit déclarée dans le compte partenaire (onglet *Server IP addresses*, jusqu'à 8 adresses). Si ton IP change (autre réseau, redémarrage du routeur), l'API répond `403` : ajouter la nouvelle IP. En attendant, le site réutilise la dernière recherche enregistrée ou le mode démo.

## Évaluation

Scripts dans `scripts/`, résultats dans `data/evaluation/`.

| Mesure | Résultat | À lire avec |
|---|---|---|
| Routage d'intentions, 42 phrases | 81 % avant correction, 98 % après | Les règles ajoutées ont été écrites en regardant ces mêmes phrases : le second chiffre est optimiste |
| Hors sujet, 6 phrases | 17 % avant, 100 % après | Idem |
| Sorties structurées valides du LLM | 100 % (42/42) | |
| Extraction des compétences, F1 | 99 % sur 2 CV | CV fictifs, écrits par l'auteur, dictionnaire agrandi après les avoir lus : le chiffre est circulaire |
| Extraction des projets, F1 | 100 % sur 2 CV | Idem |
| Classement, Precision@5 | 100 % sur 3 profils (hasard : 84 %, 52 %, 27 %) | La pertinence est définie par les mots du titre, comme l'estimateur de métier |

Ce qu'il faut en retenir : la chaîne de traitement fonctionne de bout en bout et le classement est nettement meilleur que le hasard pour les profils web et cybersécurité. Ces chiffres ne prouvent pas la généralisation à des CV réels.

```powershell
pytest -q                                   # 56 tests
python -m scripts.eval_routing
python -m scripts.eval_extraction
python -m scripts.eval_matching FR
```

## Limites connues

- Peu d'offres au Maroc (6 à 8 par recherche) contre 50 à 70 en France.
- Les annonces Careerjet sont tronquées : la plupart des scores sont estimés d'après le titre, et ce n'est pas la même chose que les exigences réelles du poste.
- Le modèle de 1,5B écrit un français moyen, vouvoie parfois malgré la consigne et ne respecte pas toujours la longueur demandée. Les conseils de candidature sont donc génériques.
- Le routage a montré une réponse du LLM différente d'une exécution à l'autre pour une même phrase, malgré une température de 0. Cause non identifiée.
- L'extraction suppose un PDF avec du texte (pas un scan) et des titres de sections courants.
- Le dictionnaire contient environ 130 compétences : tout ce qui n'y figure pas n'est pas détecté.
- Le support de la darija est partiel.
- Évaluation sur CV fictifs : il manque des CV réels annotés à la main.

## Confidentialité

Le CV est traité sur la machine : le LLM et les embeddings tournent en local. Seules les requêtes de recherche (par exemple « stage cybersécurité ») sont envoyées à Careerjet. Les CV envoyés, le cache et la clé API sont exclus de Git (`.gitignore`).

## Structure

```
backend/
  agent/      graphe LangGraph, routeur, ciblage du métier, conseils
  api/        routes FastAPI et schémas Pydantic
  services/   CV, offres, score, compétences manquantes, roadmap
  rag/        embeddings
  database/   SQLite
web/          site (index.html)
data/         offres de démo, référentiels, évaluation
scripts/      évaluation et utilitaires
tests/
```

## Pistes d'amélioration

Annoter de vrais CV et étiqueter à la main des offres pour une évaluation indépendante, intégrer d'autres sources d'offres, détecter l'exigence réelle d'une annonce depuis la page complète (si les conditions du site le permettent), répondre aux questions fréquentes de candidature avec des modèles rédigés, ajouter une correction manuelle du profil extrait.
