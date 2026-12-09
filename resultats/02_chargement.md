# Résultats de `02_chargement.cypher`

Date de référence : 2026-12-09 — 14 instructions

## 1. Sites de la bibliothèque

```cypher
LOAD CSV WITH HEADERS FROM 'file:///sites.csv' AS r
MERGE (s:Site {id_site: r.id_site})
SET s.nom = r.nom, s.ville = r.ville
```

_0 ligne(s), 698 ms — nodes_created=6, properties_set=18, labels_added=6_

_(aucune colonne retournée)_

## 2. Catégories

```cypher
LOAD CSV WITH HEADERS FROM 'file:///categories.csv' AS r
MERGE (c:Categorie {id_categorie: r.id_categorie})
SET c.nom = r.nom
```

_0 ligne(s), 232 ms — nodes_created=39, properties_set=78, labels_added=39_

_(aucune colonne retournée)_

## 3. Hiérarchie des catégories (SOUS_CATEGORIE_DE)

```cypher
LOAD CSV WITH HEADERS FROM 'file:///categories.csv' AS r
WITH r WHERE r.id_parent IS NOT NULL AND r.id_parent <> ''
MATCH (c:Categorie {id_categorie: r.id_categorie})
MATCH (p:Categorie {id_categorie: r.id_parent})
MERGE (c)-[:SOUS_CATEGORIE_DE]->(p)
```

_0 ligne(s), 798 ms — relationships_created=32_

_(aucune colonne retournée)_

## 4. Éditeurs

```cypher
LOAD CSV WITH HEADERS FROM 'file:///editeurs.csv' AS r
MERGE (e:Editeur {id_editeur: r.id_editeur})
SET e.nom = r.nom, e.pays = r.pays
```

_0 ligne(s), 182 ms — nodes_created=26, properties_set=78, labels_added=26_

_(aucune colonne retournée)_

## 5. Auteurs (année de naissance facultative : schéma flexible)

```cypher
LOAD CSV WITH HEADERS FROM 'file:///auteurs.csv' AS r
MERGE (a:Auteur {id_auteur: r.id_auteur})
SET a.nom = r.nom, a.prenom = r.prenom, a.nationalite = r.nationalite,
    a.annee_naissance = toInteger(r.annee_naissance)
```

_0 ligne(s), 1017 ms — nodes_created=676, properties_set=3380, labels_added=676_

_(aucune colonne retournée)_

## 6. Livres + liens vers catégorie et éditeur

```cypher
LOAD CSV WITH HEADERS FROM 'file:///livres.csv' AS r
MERGE (l:Livre {id_livre: r.id_livre})
SET l.titre = r.titre, l.annee_publication = toInteger(r.annee_publication),
    l.langue = r.langue, l.nb_pages = toInteger(r.nb_pages)
WITH l, r
MATCH (c:Categorie {id_categorie: r.id_categorie})
MATCH (e:Editeur {id_editeur: r.id_editeur})
MERGE (l)-[:APPARTIENT_A]->(c)
MERGE (l)-[:PUBLIE_PAR]->(e)
```

_0 ligne(s), 1923 ms — nodes_created=2522, relationships_created=5044, properties_set=12610, labels_added=2522_

_(aucune colonne retournée)_

## 7. Relations auteur -> livre (A_ECRIT, avec l'ordre des auteurs)

```cypher
LOAD CSV WITH HEADERS FROM 'file:///ecrit.csv' AS r
MATCH (a:Auteur {id_auteur: r.id_auteur})
MATCH (l:Livre {id_livre: r.id_livre})
MERGE (a)-[e:A_ECRIT]->(l)
SET e.ordre = toInteger(r.ordre)
```

_0 ligne(s), 989 ms — relationships_created=3315, properties_set=3315_

_(aucune colonne retournée)_

## 8. Exemplaires physiques + localisation

```cypher
LOAD CSV WITH HEADERS FROM 'file:///exemplaires.csv' AS r
MATCH (l:Livre {id_livre: r.id_livre})
MATCH (s:Site {id_site: r.id_site})
MERGE (e:Exemplaire {code: r.code})
SET e.etat = r.etat, e.date_acquisition = date(r.date_acquisition)
MERGE (e)-[:EXEMPLAIRE_DE]->(l)
MERGE (e)-[:SITUE_A]->(s)
```

_0 ligne(s), 1922 ms — nodes_created=5450, relationships_created=10900, properties_set=16350, labels_added=5450_

_(aucune colonne retournée)_

## 9. Adhérents + label secondaire selon le type + règles de prêt

```cypher
LOAD CSV WITH HEADERS FROM 'file:///adherents.csv' AS r
MERGE (a:Adherent {id_adherent: r.id_adherent})
SET a.nom = r.nom, a.prenom = r.prenom, a.email = r.email, a.type = r.type,
    a.date_inscription = date(r.date_inscription), a.ville = r.ville,
    a.quota_emprunts = CASE r.type WHEN 'Enseignant' THEN 10
                                   WHEN 'Etudiant' THEN 5 ELSE 3 END,
    a.duree_pret_jours = CASE r.type WHEN 'Enseignant' THEN 30
                                     WHEN 'Etudiant' THEN 21 ELSE 14 END
FOREACH (_ IN CASE WHEN r.type = 'Etudiant' THEN [1] ELSE [] END | SET a:Etudiant)
FOREACH (_ IN CASE WHEN r.type = 'Enseignant' THEN [1] ELSE [] END | SET a:Enseignant)
FOREACH (_ IN CASE WHEN r.type = 'Externe' THEN [1] ELSE [] END | SET a:Externe)
```

_0 ligne(s), 924 ms — nodes_created=2000, properties_set=18000, labels_added=4000_

_(aucune colonne retournée)_

## 10. Emprunts (35 892 relations, chargement par lots de 5 000)

```cypher
LOAD CSV WITH HEADERS FROM 'file:///emprunts.csv' AS r
CALL (r) {
  MATCH (a:Adherent {id_adherent: r.id_adherent})
  MATCH (e:Exemplaire {code: r.code_exemplaire})
  MERGE (a)-[p:A_EMPRUNTE {id_emprunt: r.id_emprunt}]->(e)
  SET p.date_emprunt = date(r.date_emprunt),
      p.date_retour_prevue = date(r.date_retour_prevue),
      p.date_retour = CASE WHEN r.date_retour IS NULL OR r.date_retour = ''
                           THEN null ELSE date(r.date_retour) END,
      p.statut = CASE WHEN r.date_retour IS NULL OR r.date_retour = ''
                      THEN 'EN_COURS' ELSE 'RENDU' END
} IN TRANSACTIONS OF 5000 ROWS
```

_0 ligne(s), 5793 ms — relationships_created=41362, properties_set=206810_

_(aucune colonne retournée)_

## 11. Réservations

```cypher
LOAD CSV WITH HEADERS FROM 'file:///reservations.csv' AS r
CALL (r) {
  MATCH (a:Adherent {id_adherent: r.id_adherent})
  MATCH (l:Livre {id_livre: r.id_livre})
  MERGE (a)-[res:A_RESERVE {date_reservation: date(r.date_reservation)}]->(l)
  SET res.statut = r.statut
} IN TRANSACTIONS OF 5000 ROWS
```

_0 ligne(s), 1122 ms — relationships_created=5699, properties_set=11404_

_(aucune colonne retournée)_

## 12. Avis et notes des lecteurs

```cypher
LOAD CSV WITH HEADERS FROM 'file:///notes.csv' AS r
CALL (r) {
  MATCH (a:Adherent {id_adherent: r.id_adherent})
  MATCH (l:Livre {id_livre: r.id_livre})
  MERGE (a)-[n:A_NOTE]->(l)
  SET n.note = toInteger(r.note), n.date_avis = date(r.date_avis)
} IN TRANSACTIONS OF 5000 ROWS
```

_0 ligne(s), 1066 ms — relationships_created=10196, properties_set=20392_

_(aucune colonne retournée)_

## 13. Bilan - nombre de noeuds par label

```cypher
MATCH (n)
UNWIND labels(n) AS label
RETURN label, count(*) AS nb_noeuds
ORDER BY nb_noeuds DESC
```

_10 ligne(s), 185 ms_

| label | nb_noeuds |
|---|---|
| Exemplaire | 5450 |
| Livre | 2522 |
| Adherent | 2000 |
| Etudiant | 1376 |
| Auteur | 676 |
| Externe | 402 |
| Enseignant | 222 |
| Categorie | 39 |
| Editeur | 26 |
| Site | 6 |

## 14. Bilan - nombre de relations par type

```cypher
MATCH ()-[r]->()
RETURN type(r) AS type_relation, count(*) AS nb_relations
ORDER BY nb_relations DESC
```

_9 ligne(s), 196 ms_

| type_relation | nb_relations |
|---|---|
| A_EMPRUNTE | 41362 |
| A_NOTE | 10196 |
| A_RESERVE | 5699 |
| EXEMPLAIRE_DE | 5450 |
| SITUE_A | 5450 |
| A_ECRIT | 3315 |
| APPARTIENT_A | 2522 |
| PUBLIE_PAR | 2522 |
| SOUS_CATEGORIE_DE | 32 |
