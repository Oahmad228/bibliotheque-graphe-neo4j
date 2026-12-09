# Résultats de `01_schema.cypher`

Date de référence : 2026-12-09 — 19 instructions

## 1. Contrainte d'unicité - identifiant de livre

```cypher
CREATE CONSTRAINT livre_id IF NOT EXISTS
FOR (l:Livre) REQUIRE l.id_livre IS UNIQUE
```

_0 ligne(s), 258 ms — constraints_added=1_

_(aucune colonne retournée)_

## 2. Contrainte d'unicité - identifiant d'auteur

```cypher
CREATE CONSTRAINT auteur_id IF NOT EXISTS
FOR (a:Auteur) REQUIRE a.id_auteur IS UNIQUE
```

_0 ligne(s), 81 ms — constraints_added=1_

_(aucune colonne retournée)_

## 3. Contrainte d'unicité - identifiant d'adhérent

```cypher
CREATE CONSTRAINT adherent_id IF NOT EXISTS
FOR (a:Adherent) REQUIRE a.id_adherent IS UNIQUE
```

_0 ligne(s), 81 ms — constraints_added=1_

_(aucune colonne retournée)_

## 4. Contrainte d'unicité - email d'adhérent

```cypher
CREATE CONSTRAINT adherent_email IF NOT EXISTS
FOR (a:Adherent) REQUIRE a.email IS UNIQUE
```

_0 ligne(s), 71 ms — constraints_added=1_

_(aucune colonne retournée)_

## 5. Contrainte d'unicité - code d'exemplaire

```cypher
CREATE CONSTRAINT exemplaire_code IF NOT EXISTS
FOR (e:Exemplaire) REQUIRE e.code IS UNIQUE
```

_0 ligne(s), 80 ms — constraints_added=1_

_(aucune colonne retournée)_

## 6. Contrainte d'unicité - catégorie

```cypher
CREATE CONSTRAINT categorie_id IF NOT EXISTS
FOR (c:Categorie) REQUIRE c.id_categorie IS UNIQUE
```

_0 ligne(s), 76 ms — constraints_added=1_

_(aucune colonne retournée)_

## 7. Contrainte d'unicité - éditeur

```cypher
CREATE CONSTRAINT editeur_id IF NOT EXISTS
FOR (e:Editeur) REQUIRE e.id_editeur IS UNIQUE
```

_0 ligne(s), 70 ms — constraints_added=1_

_(aucune colonne retournée)_

## 8. Contrainte d'unicité - site de la bibliothèque

```cypher
CREATE CONSTRAINT site_id IF NOT EXISTS
FOR (s:Site) REQUIRE s.id_site IS UNIQUE
```

_0 ligne(s), 78 ms — constraints_added=1_

_(aucune colonne retournée)_

## 9. Contrainte d'unicité sur une relation - identifiant d'emprunt

```cypher
CREATE CONSTRAINT emprunt_id IF NOT EXISTS
FOR ()-[e:A_EMPRUNTE]-() REQUIRE e.id_emprunt IS UNIQUE
```

_0 ligne(s), 83 ms — constraints_added=1_

_(aucune colonne retournée)_

## 10. Index plein texte sur le titre des livres

```cypher
CREATE FULLTEXT INDEX livre_titre_ft IF NOT EXISTS
FOR (l:Livre) ON EACH [l.titre]
```

_0 ligne(s), 432 ms — indexes_added=1_

_(aucune colonne retournée)_

## 11. Index plein texte sur le nom des auteurs

```cypher
CREATE FULLTEXT INDEX auteur_nom_ft IF NOT EXISTS
FOR (a:Auteur) ON EACH [a.nom, a.prenom]
```

_0 ligne(s), 77 ms — indexes_added=1_

_(aucune colonne retournée)_

## 12. Index sur l'année de publication

```cypher
CREATE INDEX livre_annee IF NOT EXISTS
FOR (l:Livre) ON (l.annee_publication)
```

_0 ligne(s), 83 ms — indexes_added=1_

_(aucune colonne retournée)_

## 13. Index composite nom + prénom des adhérents

```cypher
CREATE INDEX adherent_nom IF NOT EXISTS
FOR (a:Adherent) ON (a.nom, a.prenom)
```

_0 ligne(s), 61 ms — indexes_added=1_

_(aucune colonne retournée)_

## 14. Index sur le statut des emprunts (EN_COURS / RENDU)

```cypher
CREATE INDEX emprunt_statut IF NOT EXISTS
FOR ()-[e:A_EMPRUNTE]-() ON (e.statut)
```

_0 ligne(s), 63 ms — indexes_added=1_

_(aucune colonne retournée)_

## 15. Index sur la date d'emprunt

```cypher
CREATE INDEX emprunt_date IF NOT EXISTS
FOR ()-[e:A_EMPRUNTE]-() ON (e.date_emprunt)
```

_0 ligne(s), 62 ms — indexes_added=1_

_(aucune colonne retournée)_

## 16. Index sur le statut des réservations

```cypher
CREATE INDEX reservation_statut IF NOT EXISTS
FOR ()-[r:A_RESERVE]-() ON (r.statut)
```

_0 ligne(s), 58 ms — indexes_added=1_

_(aucune colonne retournée)_

## 17. Attente de la mise en ligne des index

```cypher
CALL db.awaitIndexes(300)
```

_0 ligne(s), 104 ms_

_(aucune colonne retournée)_

## 18. Liste des contraintes créées

```cypher
SHOW CONSTRAINTS YIELD name, type, entityType, labelsOrTypes, properties
RETURN name, type, entityType, labelsOrTypes, properties ORDER BY name
```

_9 ligne(s), 377 ms_

| name | type | entityType | labelsOrTypes | properties |
|---|---|---|---|---|
| adherent_email | UNIQUENESS | NODE | [Adherent] | [email] |
| adherent_id | UNIQUENESS | NODE | [Adherent] | [id_adherent] |
| auteur_id | UNIQUENESS | NODE | [Auteur] | [id_auteur] |
| categorie_id | UNIQUENESS | NODE | [Categorie] | [id_categorie] |
| editeur_id | UNIQUENESS | NODE | [Editeur] | [id_editeur] |
| emprunt_id | RELATIONSHIP_UNIQUENESS | RELATIONSHIP | [A_EMPRUNTE] | [id_emprunt] |
| exemplaire_code | UNIQUENESS | NODE | [Exemplaire] | [code] |
| livre_id | UNIQUENESS | NODE | [Livre] | [id_livre] |
| site_id | UNIQUENESS | NODE | [Site] | [id_site] |

## 19. Liste des index créés

```cypher
SHOW INDEXES YIELD name, type, entityType, labelsOrTypes, properties, state
RETURN name, type, entityType, labelsOrTypes, properties, state ORDER BY name
```

_18 ligne(s), 186 ms_

| name | type | entityType | labelsOrTypes | properties | state |
|---|---|---|---|---|---|
| adherent_email | RANGE | NODE | [Adherent] | [email] | ONLINE |
| adherent_id | RANGE | NODE | [Adherent] | [id_adherent] | ONLINE |
| adherent_nom | RANGE | NODE | [Adherent] | [nom, prenom] | ONLINE |
| auteur_id | RANGE | NODE | [Auteur] | [id_auteur] | ONLINE |
| auteur_nom_ft | FULLTEXT | NODE | [Auteur] | [nom, prenom] | ONLINE |
| categorie_id | RANGE | NODE | [Categorie] | [id_categorie] | ONLINE |
| editeur_id | RANGE | NODE | [Editeur] | [id_editeur] | ONLINE |
| emprunt_date | RANGE | RELATIONSHIP | [A_EMPRUNTE] | [date_emprunt] | ONLINE |
| emprunt_id | RANGE | RELATIONSHIP | [A_EMPRUNTE] | [id_emprunt] | ONLINE |
| emprunt_statut | RANGE | RELATIONSHIP | [A_EMPRUNTE] | [statut] | ONLINE |
| exemplaire_code | RANGE | NODE | [Exemplaire] | [code] | ONLINE |
| index_343aff4e | LOOKUP | NODE | null | null | ONLINE |
| index_f7700477 | LOOKUP | RELATIONSHIP | null | null | ONLINE |
| livre_annee | RANGE | NODE | [Livre] | [annee_publication] | ONLINE |
| livre_id | RANGE | NODE | [Livre] | [id_livre] | ONLINE |
| livre_titre_ft | FULLTEXT | NODE | [Livre] | [titre] | ONLINE |
| reservation_statut | RANGE | RELATIONSHIP | [A_RESERVE] | [statut] | ONLINE |
| site_id | RANGE | NODE | [Site] | [id_site] | ONLINE |
