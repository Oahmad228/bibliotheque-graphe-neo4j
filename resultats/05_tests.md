# Résultats des tests (`scripts/tests.py`)

**69 / 69 tests réussis** — date de référence 2026-12-09

| Famille | Test | Résultat | Détail |
|---|---|---|---|
| Volumétrie | Site : 6 noeuds = 6 lignes CSV | OK |  |
| Volumétrie | Categorie : 39 noeuds = 39 lignes CSV | OK |  |
| Volumétrie | Editeur : 26 noeuds = 26 lignes CSV | OK |  |
| Volumétrie | Auteur : 676 noeuds = 676 lignes CSV | OK |  |
| Volumétrie | Livre : 2522 noeuds = 2522 lignes CSV | OK |  |
| Volumétrie | Exemplaire : 5450 noeuds = 5450 lignes CSV | OK |  |
| Volumétrie | Adherent : 2000 noeuds = 2000 lignes CSV | OK |  |
| Volumétrie | A_ECRIT : 3315 relations = 3315 lignes CSV | OK |  |
| Volumétrie | A_EMPRUNTE : 41362 relations = 41362 lignes CSV | OK |  |
| Volumétrie | A_NOTE : 10196 relations = 10196 lignes CSV | OK |  |
| Volumétrie | EXEMPLAIRE_DE : 5450 relations = 5450 lignes CSV | OK |  |
| Volumétrie | SITUE_A : 5450 relations = 5450 lignes CSV | OK |  |
| Volumétrie | APPARTIENT_A : 2522 relations = 2522 lignes CSV | OK |  |
| Volumétrie | PUBLIE_PAR : 2522 relations = 2522 lignes CSV | OK |  |
| Volumétrie | A_RESERVE : 5699 relations = 5699 réservations distinctes | OK | 6 doublon(s) CSV fusionné(s) par MERGE |
| Volumétrie | SOUS_CATEGORIE_DE : 32 relations = 32 catégories ayant un parent | OK |  |
| Contraintes | Livre en double (id_livre L0001) : refusé | OK | ConstraintValidationFailed |
| Contraintes | Adhérent avec un email déjà utilisé : refusé | OK | ConstraintValidationFailed |
| Contraintes | Exemplaire en double (code) : refusé | OK | ConstraintValidationFailed |
| Contraintes | Emprunt en double (id_emprunt sur une relation) : refusé | OK | ConstraintValidationFailed |
| Intégrité | Chaque livre a au moins un auteur | OK | 0 anomalie(s) |
| Intégrité | Chaque livre a exactement une catégorie | OK | 0 anomalie(s) |
| Intégrité | Chaque livre a exactement un éditeur | OK | 0 anomalie(s) |
| Intégrité | Chaque exemplaire appartient à un seul livre | OK | 0 anomalie(s) |
| Intégrité | Chaque exemplaire est situé dans un seul site | OK | 0 anomalie(s) |
| Intégrité | Chaque livre possède au moins un exemplaire | OK | 0 anomalie(s) |
| Intégrité | La hiérarchie des catégories est sans cycle | OK | 0 anomalie(s) |
| Intégrité | Chaque catégorie remonte à un domaine racine | OK | 0 anomalie(s) |
| Intégrité | Chaque adhérent a un label de type cohérent | OK | 0 anomalie(s) |
| Intégrité | Aucune propriété obligatoire manquante (titre, nom, email) | OK | 0 anomalie(s) |
| Règles métier | Un exemplaire n'a jamais plus d'un emprunt en cours | OK | 0 anomalie(s) |
| Règles métier | Aucun adhérent ne dépasse son quota d'emprunts simultanés | OK | 0 anomalie(s) |
| Règles métier | Statut cohérent avec la date de retour | OK | 0 anomalie(s) |
| Règles métier | Date de retour postérieure à la date d'emprunt | OK | 0 anomalie(s) |
| Règles métier | Date de retour prévue = date d'emprunt + durée de prêt du type d'adhérent | OK | 0 anomalie(s) |
| Règles métier | Aucun emprunt daté après la date de référence | OK | 0 anomalie(s) |
| Règles métier | Pas de chevauchement de deux emprunts sur un même exemplaire | OK | 0 anomalie(s) |
| Règles métier | Une adhésion précède toujours les emprunts | OK | 0 anomalie(s) |
| Règles métier | Les notes sont comprises entre 1 et 5 | OK | 0 anomalie(s) |
| Règles métier | Au plus un avis par adhérent et par livre | OK | 0 anomalie(s) |
| Fonctionnel | Emprunt nominal : un exemplaire libre est attribué | OK | exemplaire EX-TEST-1, retour prévu 2026-12-23 |
| Fonctionnel | Durée de prêt Externe = 14 jours | OK |  |
| Fonctionnel | Plus aucun exemplaire libre : emprunt refusé | OK | 2e emprunt=1, 3e emprunt=0 |
| Fonctionnel | Quota Externe (3) : le 4e emprunt simultané est refusé | OK | résultats successifs [1, 1, 1, 0] |
| Fonctionnel | Après un retour, l'adhérent peut emprunter à nouveau | OK |  |
| Fonctionnel | Un exemplaire hors service n'est jamais prêté | OK |  |
| Fonctionnel | Atomicité (ACID) : une transaction en échec est entièrement annulée | OK | emprunts avant=41362, après=41362 |
| Concurrence | 8 adhérents empruntent en même temps le dernier exemplaire : 1 seul réussit | OK | gagnant(s)=1, emprunts en cours sur l'exemplaire=1, erreurs=0 |
| Performance | Un index réduit le coût d'une recherche par titre | OK | sans index : 5046 db hits (NodeByLabelScan), 6.36 ms ; avec index : 3 db hits (NodeIndexSeek), 3.90 ms |
| Performance | Q1 répond en moins de 500 ms | OK | médiane 4.4 ms |
| Performance | Q2 répond en moins de 500 ms | OK | médiane 12.1 ms |
| Performance | Q3 répond en moins de 500 ms | OK | médiane 4.4 ms |
| Performance | Q4 répond en moins de 500 ms | OK | médiane 4.0 ms |
| Performance | Q5 répond en moins de 500 ms | OK | médiane 71.7 ms |
| Performance | Q6 répond en moins de 500 ms | OK | médiane 119.2 ms |
| Performance | Q7 répond en moins de 500 ms | OK | médiane 6.0 ms |
| Performance | Q8 répond en moins de 500 ms | OK | médiane 46.0 ms |
| Performance | Q9 répond en moins de 500 ms | OK | médiane 5.2 ms |
| Performance | Q10 répond en moins de 500 ms | OK | médiane 30.1 ms |
| Performance | Q11 répond en moins de 500 ms | OK | médiane 30.0 ms |
| Performance | Q12 répond en moins de 500 ms | OK | médiane 14.6 ms |
| Performance | Q13 répond en moins de 500 ms | OK | médiane 12.4 ms |
| Performance | Q14 répond en moins de 500 ms | OK | médiane 34.1 ms |
| Performance | Q15 répond en moins de 500 ms | OK | médiane 94.8 ms |
| Performance | Q16 répond en moins de 500 ms | OK | médiane 13.1 ms |
| Performance | Q17 répond en moins de 500 ms | OK | médiane 22.5 ms |
| Performance | Q18 répond en moins de 500 ms | OK | médiane 6.4 ms |
| Performance | Q19 répond en moins de 500 ms | OK | médiane 16.6 ms |
| Performance | Q20 répond en moins de 500 ms | OK | médiane 6.6 ms |

## Mesures de performance (médiane, plan d'exécution en cache)

| Mesure | Valeur |
|---|---|
| Recherche par titre SANS index | 5046 db hits — 6.36 ms (NodeByLabelScan) |
| Recherche par titre AVEC index | 3 db hits — 3.90 ms (NodeIndexSeek) |
| Q1 - Fiche complète d'un livre : auteurs, catégorie (chemin complet), éditeur, exemplaires | 4.4 ms |
| Q2 - Recherche plein texte tolérante aux fautes : « grafes » et « hadop » mal orthographiés | 12.1 ms |
| Q3 - Disponibilité d'un livre par site (où aller l'emprunter ?) | 4.4 ms |
| Q4 - Les livres d'un auteur et ses co-auteurs | 4.0 ms |
| Q5 - Emprunts en retard au jour de référence, avec pénalité (2 DH par jour) | 71.7 ms |
| Q6 - Synthèse des retards par type d'adhérent | 119.2 ms |
| Q7 - Historique des 10 derniers emprunts d'un adhérent | 6.0 ms |
| Q8 - Taux d'occupation des exemplaires par site | 46.0 ms |
| Q9 - Livres en tension : réservations en attente vs exemplaires (achats à prévoir) | 5.2 ms |
| Q10 - Top 10 des livres les plus empruntés | 30.1 ms |
| Q11 - Emprunts par domaine (remontée de la hiérarchie de catégories) | 30.0 ms |
| Q12 - Livres les mieux notés (au moins 15 avis) | 14.6 ms |
| Q13 - Activité mensuelle de l'année 2026 | 12.4 ms |
| Q14 - Adhérents inactifs depuis plus d'un an (relance) | 34.1 ms |
| Q15 - Recommandation collaborative : ce que lisent les lecteurs aux goûts proches | 94.8 ms |
| Q16 - Recommandation par contenu : mêmes auteurs ou même catégorie que les livres aimés | 13.1 ms |
| Q17 - "Les lecteurs de ce livre ont aussi emprunté..." | 22.5 ms |
| Q18 - Plus court chemin entre deux auteurs (via livres et lecteurs) | 6.4 ms |
| Q19 - Réseau de co-écriture : auteurs ayant le plus de co-auteurs distincts | 16.6 ms |
| Q20 - Arborescence des catégories (parcours à profondeur variable) | 6.6 ms |
| Contre-épreuve : même scénario SANS verrou (5 essais) | emprunts acceptés pour 1 seul exemplaire : [8, 4, 8, 8, 8] |