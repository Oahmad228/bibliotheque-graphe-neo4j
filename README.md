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

Prérequis : Docker Desktop et Python 3.

```powershell
powershell -ExecutionPolicy Bypass -File .\lancer_tout.ps1
```

Neo4j Browser est ensuite accessible sur http://localhost:7474 (utilisateur `neo4j`, mot de passe de
démonstration défini dans `docker-compose.yml`, à usage local uniquement).

## Résultats principaux

- 10 719 nœuds et 76 548 relations chargés (7 types de nœuds, 9 types de relations).
- 20 requêtes métier, toutes sous 120 ms (médiane).
- 69 / 69 tests réussis, dont un test d'emprunts simultanés du dernier exemplaire.
- Export vers Hive : table ORC partitionnée par année, environ 12 fois plus compacte que le texte brut.
