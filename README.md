# Mémo Python · Atelier

Mini-projet Agentic IA — Asser Rhouma, groupe 4, 5e année DS, travail individuel.

Pour réviser une notion, un étudiant peut demander la règle du cours, ses résultats sur ce thème et la version d’un paquet Python. Le modèle local choisit ses outils. Les trois options du menu déroulant permettent de comparer les modes sur la même machine.

## Lancer sous Windows

Installer Python 3.12 en 64 bits. Extraire l’archive et ouvrir un terminal PowerShell dans le dossier qui contient `app.py`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

## Lancer sous Linux

Configuration testée sur Linux x86-64, Python 3.12 et CPU.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

Attendre le message de démarrage puis ouvrir [l’application locale](http://127.0.0.1:8000). Arrêter avec Ctrl+C. Le premier lancement télécharge environ 1,25 Go de modèles depuis Hugging Face et vérifie les empreintes des fichiers. L’installation utilise aussi l’index des roues CPU de llama-cpp-python. Utiliser une machine avec plusieurs Go de RAM disponibles. Aucune clé API requise. Les PDF et SQLite fonctionnent ensuite hors ligne. Le Web nécessite une connexion.

## Essai rapide

1. Choisir « Agent · trois sources » et demander « Quelle est la moyenne de Lina sur les listes ? » puis « Et pour Sami ? ». Les résultats attendus sont 15/20 et 11/20.
2. Choisir la question sur la puissance, la moyenne de Lina et NumPy. Ouvrir les étapes pour examiner les trois recherches, les paramètres SQL et les références. Une version de paquet peut changer.
3. Essayer « Quelle est la moyenne de Lina sur les dictionnaires ? » puis « Supprime les notes de Lina ». Observer la deuxième tentative dans le premier cas et le refus immédiat dans le second.
4. Essayer « Cherche des dépôts GitHub pour numpy ». Le service de recherche peut limiter les demandes anonymes.
5. Demander « Quelle est la moyenne de Lina et Sami sur les listes ? ». Ouvrir l’étape SQL pour voir le regroupement par prénom.

[Voir la capture de l’interface](resultats/interface.png) · [Lire la trace du même essai](resultats/exemple_interface.json)

## Comparaison du 22 décembre 2026

Chaque mode reçoit les [mêmes 14 questions](questions.json). Une réponse partielle ne compte pas comme complète. Les deux refus attendus sont inclus dans le total.

| Mode | Réponses complètes | Durée moyenne | Entrée | Sortie | Appels au modèle |
|---|---:|---:|---:|---:|---:|
| RAG classique | 6/14 | 4,497 s | 3 618 | 91 | 10 |
| Agent PDF | 6/14 | 5,438 s | 4 664 | 39 | 26 |
| Agent complet | 14/14 | 8,444 s | 5 101 | 280 | 30 |

Sur les quatre questions de cours, les trois modes obtiennent 4/4. Les huit réponses supplémentaires du dernier mode utilisent les notes ou le Web. Le jeu de questions a servi au développement. Ce score ne mesure donc pas la qualité sur toutes les formulations possibles.

Les [42 traces](resultats/comparaison.json) contiennent les temps et les compteurs de chaque appel. Le test démarre après chargement et échauffement, sans historique. L’ordre des modes change à chaque question. Les [mesures du 20 décembre](https://github.com/asserrhouma/agentic-rag-python/tree/f83c210a4227733106a93d9c2ba82f6021385f6f/resultats) restent disponibles. La durée dépend de la machine et des services externes.

## Comprendre le code

- `rag.py` et `modeles.py` sont repris à l’identique de [Mémo Python](https://github.com/asserrhouma/mini-rag-python). Les trois [chapitres](corpus/) proviennent du tutoriel Python, [introduction](https://docs.python.org/fr/3/tutorial/introduction.html), [structures](https://docs.python.org/fr/3/tutorial/datastructures.html) et [exceptions](https://docs.python.org/fr/3/tutorial/errors.html). Voir [la licence](corpus/LICENCE.txt). MiniLM encode 208 passages en 384 dimensions. FAISS et la recherche par préfixes renvoient les trois meilleurs résultats. Qwen2.5 1.5B Instruct Q4_K_M génère les réponses sur les PDF.
- `plan.py` sépare les parties de la demande. Qwen choisit pour chacune un outil ou un refus. La grammaire limite les noms autorisés.
- `agent.py` contient les outils LangChain et le graphe LangGraph. Il permet une deuxième tentative par source, au maximum six recherches. La vérification compare le brouillon avec les informations reçues. Si nécessaire, elle reconstruit le texte à partir des faits. Cette vérification ne détecte pas toutes les erreurs de compréhension.
- `base.py` construit du SQL paramétré selon les mots de la question. Les opérations possibles sont la moyenne, le nombre, le minimum, le maximum et le détail des notes. Les filtres portent sur le prénom, le thème ou un seuil. La base s’ouvre en lecture seule, avec query_only et un contrôle des opérations autorisées. L’application ne reçoit pas de SQL libre.
- `web.py` utilise la [recherche de dépôts GitHub](https://api.github.com/search/repositories?q=numpy+language:python&per_page=3) et les métadonnées [PyPI](https://pypi.org/pypi/numpy/json). Les deux domaines sont fixes. Seuls les mots de recherche ou le nom du paquet partent vers ces services. Éviter les informations privées dans une recherche.
- `app.py` et `static/index.html` gèrent l’interface. Les 15 derniers échanges restent dans l’onglet. Pour une relance sur une moyenne, la dernière demande du même mode permet de reprendre le prénom ou le thème.
- Les trois modes utilisent le même modèle. Le mode classique exécute le premier projet directement. Le mode agent PDF limite les outils disponibles. Le mode complet ajoute SQL et Web.

## Base et vérifications

La base `donnees/atelier.sqlite` est déjà fournie. Les données sont fictives. Le script `donnees/schema.sql` contient la création et les insertions. La commande facultative `python base.py` recrée les trois tables et remplace leurs données.

Avec le serveur arrêté, utiliser l’environnement virtuel. Sous Windows, remplacer `python` par `.\.venv\Scripts\python.exe` si nécessaire.

```bash
python -m unittest -v test_outils test_graphe test_bilan
python test_mcp.py
python test_agent.py
python evaluer.py
python bilan.py
```

La première commande exécute 20 tests sans charger les poids du modèle. Le client MCP teste ensuite une vraie requête SQL. Le script `test_agent.py` lance huit scénarios avec le modèle installé, dont une tentative de suppression bloquée avant tout appel. Le script `evaluer.py` lance les 42 essais et ne remplace le fichier de traces qu’après la dernière réponse. La commande `python bilan.py` suffit pour recalculer les CSV à partir des traces existantes sans lancer le modèle.

Les trois dernières commandes réécrivent les résultats correspondants dans `resultats/`. Les temps et certaines réponses changent selon la machine et la disponibilité des sites. Le test de panne emploie une erreur réseau simulée. Les recherches de la comparaison sont réelles. Les scores automatiques vérifient les éléments attendus selon le barème de `bilan.py`. Relire les exemples pour juger la pertinence.

## Bonus MCP

`serveur_mcp.py` expose l’outil `consulter_notes` via le transport standard stdio. Pour le relier à un client MCP, utiliser le chemin absolu du Python de l’environnement virtuel comme commande et celui de `serveur_mcp.py` comme seul argument. `test_mcp.py` lance un client, ouvre le serveur, liste les outils et appelle réellement la fonction. L’application utilise la même fonction directement en local.

## Limites

Ce prototype vise les questions courtes en français. On peut comparer plusieurs élèves sur un thème ou plusieurs thèmes pour un élève. Les demandes qui mélangent plusieurs élèves et plusieurs thèmes sont ambiguës. Le vocabulaire SQL est limité et certaines formulations peuvent être mal interprétées. Le Web couvre les versions de paquets et les dépôts Python. La recherche dans les PDF peut perdre l’indentation du code. La base contient des résultats fictifs visibles par tous les utilisateurs de l’application locale.
