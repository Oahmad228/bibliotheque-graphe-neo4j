# Mini-projet NoSQL – Base orientée graphe Neo4j pour un réseau de bibliothèques

Mini-projet du module **Big Data** (École d'Ingénierie HIGH-TECH, filière MIAGE, 5e année, 2026-2027),
encadré par le Pr. A. EL OUARDIGHI.

Réalisé par **OUEDRAOGO Amine Ahmad** et **BARRY Fatoumata Diaraye**.

## Objet

Modéliser, créer, manipuler et évaluer une base de données NoSQL pour un cas concret : la gestion d'un
réseau de six bibliothèques (catalogue, exemplaires, adhérents, emprunts, réservations, avis, recommandations).
La base retenue est **Neo4j 5.26** (orientée graphe), intégrée à l'écosystème Big Data via **Apache Hive 4.0.1**.

Ce dépôt contient le code et les résultats d'exécution ; le rapport est remis séparément à l'encadrant.

## Contenu

| Dossier / fichier | Rôle |
|---|---|
| `docker-compose.yml` | Neo4j 5.26 Community et Hive 4.0.1 (profil `bigdata`) |
| `lancer_tout.ps1` | Rejoue tout le projet de bout en bout |
| `scripts/generer_donnees.py` | Génère le jeu de données (graine fixe, donc reproductible) |
| `cypher/01_schema.cypher` | Contraintes d'unicité et index |
| `cypher/02_chargement.cypher` | Import des CSV avec `LOAD CSV` |
| `cypher/03_crud.cypher` | Scénario CRUD complet (emprunt, réservation, retour…) |
| `cypher/04_requetes.cypher` | 20 requêtes d'exploitation |
| `scripts/tests.py` | 69 tests automatisés (cohérence, concurrence, performance) |
| `scripts/exporter_vers_hive.py` | Export du graphe vers des fichiers pour Hive |
| `bigdata/hive/analyse_bibliotheque.hql` | Tables externes, table ORC partitionnée, analyses HiveQL |
| `scripts/figures.py` | Figures d'analyse (modèle, voisinage, emprunts mensuels, temps de réponse) |
| `resultats/` | Résultats bruts de chaque script |

## Exécution

### Prérequis

- **Windows** avec PowerShell ;
- **[Docker Desktop](https://www.docker.com/products/docker-desktop/)**, installé et **démarré** ;
- **[Python](https://www.python.org/downloads/) 3.12 ou plus récent**, accessible avec la commande `python` ;
- **[Git](https://git-scm.com/downloads)**, pour récupérer le projet (facultatif, voir l'étape 1) ;
- les ports 7474, 7687, 10000 et 10002 libres.

### 1. Récupérer le projet

```powershell
git clone https://github.com/Oahmad228/bibliotheque-graphe-neo4j.git
```

Sans Git : bouton **Code > Download ZIP** en haut de cette page, puis extraire l'archive.

### 2. Se placer dans le dossier du projet

Cette étape est indispensable : le script `lancer_tout.ps1` se trouve dans ce dossier.

```powershell
cd bibliotheque-graphe-neo4j
```

Avec l'archive ZIP, se placer dans le dossier extrait qui contient `lancer_tout.ps1`
(il s'appelle `bibliotheque-graphe-neo4j-main`).

### 3. Lancer

```powershell
powershell -ExecutionPolicy Bypass -File .\lancer_tout.ps1
```

Le script installe les dépendances Python, génère les données, démarre Neo4j, charge le graphe, exécute le
scénario CRUD et les 20 requêtes, lance les tests, puis exporte les données vers Hive et exécute les analyses.
Compter environ 7 minutes, et davantage au premier lancement, car Docker télécharge les images de Neo4j et de Hive.
Il se termine par le message « Terminé ».

> **Attention :** la base Neo4j du projet est supprimée puis recréée à chaque lancement, et les fichiers du
> dossier `resultats/` sont réécrits (les temps de réponse varient d'une machine à l'autre).

### 4. Consulter la base

Ouvrir Neo4j Browser sur http://localhost:7474 et se connecter avec :

| Champ | Valeur |
|---|---|
| Connection URL | `neo4j://localhost:7687` |
| Database user | `neo4j` |
| Password | `biblio2026` |

Ce mot de passe de démonstration, défini dans `docker-compose.yml`, est réservé à un usage local.
Exemple de requête :

```cypher
MATCH p = (:Adherent)-[:A_EMPRUNTE]->(:Exemplaire)-[:EXEMPLAIRE_DE]->(:Livre) RETURN p LIMIT 25
```

### 5. Arrêter

```powershell
docker compose --profile bigdata down
```

Ajouter `-v` à la fin de la commande pour supprimer aussi les données.

### En cas de problème

| Message | Solution |
|---|---|
| `The argument '.\lancer_tout.ps1' to the -File parameter does not exist` | Le terminal n'est pas dans le dossier du projet : refaire l'étape 2. |
| `Docker ne répond pas` | Démarrer Docker Desktop, attendre qu'il soit prêt, puis relancer. |
| `Python 3.12 ou plus récent est requis` | Installer Python en cochant « Add python.exe to PATH », puis rouvrir le terminal. |
| `The client is unauthorized due to authentication failure` | Mot de passe incorrect : utiliser celui de l'étape 4. |
| `port is already allocated` | Un autre programme utilise l'un des ports : l'arrêter, puis relancer. |

## Résultats principaux

- 10 719 nœuds et 76 548 relations chargés (7 types de nœuds, 9 types de relations).
- 20 requêtes métier, toutes sous 120 ms (médiane).
- 69 / 69 tests réussis, dont un test d'emprunts simultanés du dernier exemplaire.
- Export vers Hive : table ORC partitionnée par année, environ 12 fois plus compacte que le texte brut.
