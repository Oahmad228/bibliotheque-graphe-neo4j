# Résultats de `03_crud.cypher`

Date de référence : 2026-12-09 — 21 instructions

## 1. C1 - Créer un livre avec son auteur, sa catégorie, son éditeur et 2 exemplaires

```cypher
MATCH (cat:Categorie {id_categorie: 'C24'})          // NoSQL
MATCH (ed:Editeur {id_editeur: 'E13'})
MATCH (s1:Site {id_site: 'S1'}), (s2:Site {id_site: 'S2'})
MERGE (a:Auteur {id_auteur: 'A9001'})
  SET a.nom = 'Zahraoui', a.prenom = 'Karim', a.nationalite = 'Marocaine'
MERGE (l:Livre {id_livre: 'L9001'})
  SET l.titre = 'Bases de données graphes : théorie et pratique',
      l.annee_publication = 2026, l.langue = 'fr', l.nb_pages = 320,
      l.mots_cles = ['graphe', 'Neo4j', 'Cypher', 'NoSQL']   // propriété liste
MERGE (a)-[:A_ECRIT {ordre: 1}]->(l)
MERGE (l)-[:APPARTIENT_A]->(cat)
MERGE (l)-[:PUBLIE_PAR]->(ed)
MERGE (e1:Exemplaire {code: 'EX-9001-01'})
  SET e1.etat = 'Neuf', e1.date_acquisition = $aujourdhui
MERGE (e2:Exemplaire {code: 'EX-9001-02'})
  SET e2.etat = 'Neuf', e2.date_acquisition = $aujourdhui
MERGE (e1)-[:EXEMPLAIRE_DE]->(l)
MERGE (e2)-[:EXEMPLAIRE_DE]->(l)
MERGE (e1)-[:SITUE_A]->(s1)
MERGE (e2)-[:SITUE_A]->(s2)
RETURN l.id_livre AS id, l.titre AS titre, a.prenom + ' ' + a.nom AS auteur,
       cat.nom AS categorie, ed.nom AS editeur, [e1.code, e2.code] AS exemplaires
```

_1 ligne(s), 146 ms — nodes_created=4, relationships_created=7, properties_set=17, labels_added=4_

| id | titre | auteur | categorie | editeur | exemplaires |
|---|---|---|---|---|---|
| L9001 | Bases de données graphes : théorie et pratique | Karim Zahraoui | NoSQL | Presses de l'Océan | [EX-9001-01, EX-9001-02] |

## 2. C2 - Inscrire un nouvel adhérent (labels Adherent + Etudiant)

```cypher
MERGE (a:Adherent:Etudiant {id_adherent: 'AD9001'})
SET a.nom = 'Idrissi', a.prenom = 'Salma', a.email = 'salma.idrissi@mail.example',
    a.type = 'Etudiant', a.ville = 'Rabat', a.date_inscription = $aujourdhui,
    a.quota_emprunts = 5, a.duree_pret_jours = 21
RETURN a.id_adherent AS id, a.prenom + ' ' + a.nom AS adherent, labels(a) AS labels,
       a.quota_emprunts AS quota, a.duree_pret_jours AS duree_pret
```

_1 ligne(s), 13 ms — nodes_created=1, properties_set=9, labels_added=2_

| id | adherent | labels | quota | duree_pret |
|---|---|---|---|---|
| AD9001 | Salma Idrissi | [Adherent, Etudiant] | 5 | 21 |

## 3. C3 - Emprunter le livre L9001 (verrous + règles : quota de l'adhérent, exemplaire libre)

```cypher
MATCH (a:Adherent {id_adherent: 'AD9001'}), (l:Livre {id_livre: 'L9001'})
SET a._verrou = true REMOVE a._verrou          // verrou d'écriture sur l'adhérent (quota)
WITH a, l
MATCH (l)<-[:EXEMPLAIRE_DE]-(ex:Exemplaire)
SET ex._verrou = true REMOVE ex._verrou        // verrous sur les exemplaires du livre
WITH a, l, collect(ex) AS exemplaires          // tous les verrous sont pris avant les contrôles
WHERE COUNT { (a)-[:A_EMPRUNTE {statut: 'EN_COURS'}]->() } < a.quota_emprunts
UNWIND exemplaires AS ex
WITH a, l, ex
WHERE ex.etat <> 'Hors service'
  AND NOT EXISTS { (ex)<-[:A_EMPRUNTE {statut: 'EN_COURS'}]-() }
WITH a, l, ex ORDER BY ex.code LIMIT 1
CREATE (a)-[e:A_EMPRUNTE {id_emprunt: 'EMP900001', date_emprunt: $aujourdhui,
         date_retour_prevue: $aujourdhui + duration({days: a.duree_pret_jours}),
         statut: 'EN_COURS'}]->(ex)
RETURN e.id_emprunt AS emprunt, a.prenom + ' ' + a.nom AS adherent, l.titre AS livre,
       ex.code AS exemplaire, e.date_retour_prevue AS retour_prevu
```

_1 ligne(s), 275 ms — relationships_created=1, properties_set=10_

| emprunt | adherent | livre | exemplaire | retour_prevu |
|---|---|---|---|---|
| EMP900001 | Salma Idrissi | Bases de données graphes : théorie et pratique | EX-9001-01 | 2026-12-30 |

## 4. C4 - Un second adhérent emprunte le même livre (reçoit l'autre exemplaire)

```cypher
MATCH (a:Adherent {id_adherent: 'AD0261'}), (l:Livre {id_livre: 'L9001'})
SET a._verrou = true REMOVE a._verrou          // verrou d'écriture sur l'adhérent (quota)
WITH a, l
MATCH (l)<-[:EXEMPLAIRE_DE]-(ex:Exemplaire)
SET ex._verrou = true REMOVE ex._verrou        // verrous sur les exemplaires du livre
WITH a, l, collect(ex) AS exemplaires          // tous les verrous sont pris avant les contrôles
WHERE COUNT { (a)-[:A_EMPRUNTE {statut: 'EN_COURS'}]->() } < a.quota_emprunts
UNWIND exemplaires AS ex
WITH a, l, ex
WHERE ex.etat <> 'Hors service'
  AND NOT EXISTS { (ex)<-[:A_EMPRUNTE {statut: 'EN_COURS'}]-() }
WITH a, l, ex ORDER BY ex.code LIMIT 1
CREATE (a)-[e:A_EMPRUNTE {id_emprunt: 'EMP900002', date_emprunt: $aujourdhui,
         date_retour_prevue: $aujourdhui + duration({days: a.duree_pret_jours}),
         statut: 'EN_COURS'}]->(ex)
RETURN e.id_emprunt AS emprunt, a.prenom + ' ' + a.nom AS adherent, ex.code AS exemplaire,
       e.date_retour_prevue AS retour_prevu
```

_1 ligne(s), 200 ms — relationships_created=1, properties_set=10_

| emprunt | adherent | exemplaire | retour_prevu |
|---|---|---|---|
| EMP900002 | Isabelle Zniber | EX-9001-02 | 2026-12-30 |

## 5. C5 - Troisième demande : plus aucun exemplaire libre, l'emprunt est refusé (0 ligne)

```cypher
MATCH (a:Adherent {id_adherent: 'AD1684'}), (l:Livre {id_livre: 'L9001'})
SET a._verrou = true REMOVE a._verrou          // verrou d'écriture sur l'adhérent (quota)
WITH a, l
MATCH (l)<-[:EXEMPLAIRE_DE]-(ex:Exemplaire)
SET ex._verrou = true REMOVE ex._verrou        // verrous sur les exemplaires du livre
WITH a, l, collect(ex) AS exemplaires          // tous les verrous sont pris avant les contrôles
WHERE COUNT { (a)-[:A_EMPRUNTE {statut: 'EN_COURS'}]->() } < a.quota_emprunts
UNWIND exemplaires AS ex
WITH a, l, ex
WHERE ex.etat <> 'Hors service'
  AND NOT EXISTS { (ex)<-[:A_EMPRUNTE {statut: 'EN_COURS'}]-() }
WITH a, l, ex ORDER BY ex.code LIMIT 1
CREATE (a)-[e:A_EMPRUNTE {id_emprunt: 'EMP900003', date_emprunt: $aujourdhui,
         date_retour_prevue: $aujourdhui + duration({days: a.duree_pret_jours}),
         statut: 'EN_COURS'}]->(ex)
RETURN e.id_emprunt AS emprunt
```

_0 ligne(s), 186 ms — properties_set=6_

| emprunt |
|---|
| — |

## 6. C6 - L'adhérent place donc une réservation sur le livre

```cypher
MATCH (a:Adherent {id_adherent: 'AD1684'}), (l:Livre {id_livre: 'L9001'})
WHERE NOT EXISTS { (l)<-[:EXEMPLAIRE_DE]-(ex) WHERE NOT EXISTS { (ex)<-[:A_EMPRUNTE {statut: 'EN_COURS'}]-() } }
MERGE (a)-[r:A_RESERVE {date_reservation: $aujourdhui}]->(l)
SET r.statut = 'EN_ATTENTE'
RETURN a.prenom + ' ' + a.nom AS adherent, l.titre AS livre, r.statut AS statut
```

_1 ligne(s), 116 ms — relationships_created=1, properties_set=2_

| adherent | livre | statut |
|---|---|---|
| Fatoumata Benjelloun | Bases de données graphes : théorie et pratique | EN_ATTENTE |

## 7. R1 - Lire la fiche du livre L9001 et la disponibilité de ses exemplaires

```cypher
MATCH (l:Livre {id_livre: 'L9001'})<-[:EXEMPLAIRE_DE]-(ex:Exemplaire)-[:SITUE_A]->(s:Site)
OPTIONAL MATCH (ex)<-[e:A_EMPRUNTE {statut: 'EN_COURS'}]-(emprunteur:Adherent)
RETURN l.titre AS livre, ex.code AS exemplaire, s.nom AS site,
       CASE WHEN e IS NULL THEN 'Disponible' ELSE 'Emprunté' END AS disponibilite,
       emprunteur.id_adherent AS emprunte_par, e.date_retour_prevue AS retour_prevu
ORDER BY exemplaire
```

_2 ligne(s), 119 ms_

| livre | exemplaire | site | disponibilite | emprunte_par | retour_prevu |
|---|---|---|---|---|---|
| Bases de données graphes : théorie et pratique | EX-9001-01 | Bibliothèque Centrale | Emprunté | AD9001 | 2026-12-30 |
| Bases de données graphes : théorie et pratique | EX-9001-02 | Annexe Sciences & Techniques | Emprunté | AD0261 | 2026-12-30 |

## 8. R2 - Lire les emprunts en cours de l'adhérent AD9001

```cypher
MATCH (a:Adherent {id_adherent: 'AD9001'})-[e:A_EMPRUNTE {statut: 'EN_COURS'}]->(ex)-[:EXEMPLAIRE_DE]->(l)
RETURN a.prenom + ' ' + a.nom AS adherent, l.titre AS livre, ex.code AS exemplaire,
       e.date_emprunt AS depuis, e.date_retour_prevue AS a_rendre_le
```

_1 ligne(s), 67 ms_

| adherent | livre | exemplaire | depuis | a_rendre_le |
|---|---|---|---|---|
| Salma Idrissi | Bases de données graphes : théorie et pratique | EX-9001-01 | 2026-12-09 | 2026-12-30 |

## 9. U1 - Prolonger l'emprunt de AD9001 : refusé car le livre est réservé (0 ligne)

```cypher
MATCH (:Adherent {id_adherent: 'AD9001'})-[e:A_EMPRUNTE {statut: 'EN_COURS'}]->(ex)-[:EXEMPLAIRE_DE]->(l:Livre)
WHERE NOT EXISTS { (l)<-[:A_RESERVE {statut: 'EN_ATTENTE'}]-() }
SET e.date_retour_prevue = e.date_retour_prevue + duration({days: 14}), e.prolonge = true
RETURN e.id_emprunt AS emprunt, e.date_retour_prevue AS nouvelle_date
```

_0 ligne(s), 130 ms_

| emprunt | nouvelle_date |
|---|---|
| — | — |

## 10. U2 - Retour du livre par AD9001 : l'emprunt passe à RENDU, la réservation est notifiée

```cypher
MATCH (a:Adherent {id_adherent: 'AD9001'})-[e:A_EMPRUNTE {id_emprunt: 'EMP900001'}]->(ex)-[:EXEMPLAIRE_DE]->(l)
SET e.date_retour = $aujourdhui + duration({days: 10}), e.statut = 'RENDU'
WITH e, ex, l
OPTIONAL MATCH (suivant:Adherent)-[r:A_RESERVE {statut: 'EN_ATTENTE'}]->(l)
WITH e, ex, suivant, r ORDER BY r.date_reservation LIMIT 1
SET r.statut = 'DISPONIBLE', r.exemplaire_reserve = ex.code
RETURN e.id_emprunt AS emprunt, e.statut AS statut, e.date_retour AS rendu_le,
       suivant.id_adherent AS adherent_notifie, r.statut AS reservation
```

_1 ligne(s), 137 ms — properties_set=4_

| emprunt | statut | rendu_le | adherent_notifie | reservation |
|---|---|---|---|---|
| EMP900001 | RENDU | 2026-12-19 | AD1684 | DISPONIBLE |

## 11. U3 - Modifier les coordonnées d'un adhérent

```cypher
MATCH (a:Adherent {id_adherent: 'AD9001'})
SET a.email = 'salma.idrissi2026@mail.example', a.ville = 'Salé', a.telephone = '+212600000000'
RETURN a.id_adherent AS id, a.email AS email, a.ville AS ville, a.telephone AS telephone
```

_1 ligne(s), 13 ms — properties_set=3_

| id | email | ville | telephone |
|---|---|---|---|
| AD9001 | salma.idrissi2026@mail.example | Salé | +212600000000 |

## 12. U4 - Transférer un exemplaire vers un autre site (on remplace la relation)

```cypher
MATCH (ex:Exemplaire {code: 'EX-9001-02'})-[ancien:SITUE_A]->(s_old:Site)
MATCH (s_new:Site {id_site: 'S3'})
DELETE ancien
CREATE (ex)-[:SITUE_A]->(s_new)
RETURN ex.code AS exemplaire, s_old.nom AS ancien_site, s_new.nom AS nouveau_site
```

_1 ligne(s), 15 ms — relationships_created=1, relationships_deleted=1_

| exemplaire | ancien_site | nouveau_site |
|---|---|---|
| EX-9001-02 | Annexe Sciences & Techniques | Médiathèque Maarif |

## 13. U5 - Déclarer un exemplaire abîmé et ajouter un label Abime

```cypher
MATCH (ex:Exemplaire {code: 'EX-9001-01'})
SET ex.etat = 'Abîmé', ex:Abime
RETURN ex.code AS exemplaire, ex.etat AS etat, labels(ex) AS labels
```

_1 ligne(s), 14 ms — properties_set=1, labels_added=1_

| exemplaire | etat | labels |
|---|---|---|
| EX-9001-01 | Abîmé | [Exemplaire, Abime] |

## 14. U6 - Ajouter un avis de lecteur (note 5/5) après le retour

```cypher
MATCH (a:Adherent {id_adherent: 'AD9001'}), (l:Livre {id_livre: 'L9001'})
MERGE (a)-[n:A_NOTE]->(l)
SET n.note = 5, n.date_avis = $aujourdhui + duration({days: 10}),
    n.commentaire = 'Très clair, exemples Cypher utiles.'
RETURN a.id_adherent AS adherent, l.titre AS livre, n.note AS note, n.commentaire AS commentaire
```

_1 ligne(s), 16 ms — relationships_created=1, properties_set=3_

| adherent | livre | note | commentaire |
|---|---|---|---|
| AD9001 | Bases de données graphes : théorie et pratique | 5 | Très clair, exemples Cypher utiles. |

## 15. D1 - Supprimer l'avis du lecteur (suppression d'une relation)

```cypher
MATCH (:Adherent {id_adherent: 'AD9001'})-[n:A_NOTE]->(:Livre {id_livre: 'L9001'})
DELETE n
RETURN count(*) AS avis_supprimes
```

_1 ligne(s), 18 ms — relationships_deleted=1_

| avis_supprimes |
|---|
| 1 |

## 16. D2 - Tenter de supprimer un exemplaire avec historique sans DETACH (erreur attendue)

```cypher
MATCH (ex:Exemplaire {code: 'EX-9001-01'})
DELETE ex
```

_ERREUR_

**Erreur Neo4j** `Neo.ClientError.Schema.ConstraintValidationFailed` : Cannot delete node<10720>, because it still has relationships. To delete this node, you must first delete its relationships.

## 17. D3 - Supprimer un exemplaire et ses relations (DETACH DELETE)

```cypher
MATCH (ex:Exemplaire {code: 'EX-9001-01'})
DETACH DELETE ex
RETURN count(*) AS exemplaires_supprimes
```

_1 ligne(s), 13 ms — nodes_deleted=1, relationships_deleted=3_

| exemplaires_supprimes |
|---|
| 1 |

## 18. D4 - Supprimer une propriété (REMOVE) : le téléphone de l'adhérent

```cypher
MATCH (a:Adherent {id_adherent: 'AD9001'})
REMOVE a.telephone
RETURN a.id_adherent AS adherent, a.telephone AS telephone, keys(a) AS proprietes
```

_1 ligne(s), 56 ms — properties_set=1_

| adherent | telephone | proprietes |
|---|---|---|
| AD9001 | null | [ville, nom, prenom, email, duree_pret_jours, id_adherent, type, date_inscription, quota_emprunts] |

## 19. D5 - Nettoyage : supprimer toutes les données de test (livre, exemplaires, auteur, adhérent)

```cypher
MATCH (n)
WHERE n.id_livre = 'L9001' OR n.code STARTS WITH 'EX-9001' OR n.id_auteur = 'A9001'
   OR n.id_adherent = 'AD9001'
DETACH DELETE n
RETURN count(n) AS noeuds_supprimes
```

_1 ligne(s), 46 ms — nodes_deleted=4, relationships_deleted=7_

| noeuds_supprimes |
|---|
| 4 |

## 20. Vérification - il ne reste aucune donnée de test

```cypher
MATCH (n)
WHERE n.id_livre = 'L9001' OR n.code STARTS WITH 'EX-9001' OR n.id_auteur = 'A9001'
   OR n.id_adherent = 'AD9001'
RETURN count(n) AS restant
```

_1 ligne(s), 27 ms_

| restant |
|---|
| 0 |

## 21. Vérification - aucun emprunt de test ne subsiste

```cypher
MATCH ()-[e:A_EMPRUNTE]->() WHERE e.id_emprunt STARTS WITH 'EMP9'
RETURN count(e) AS emprunts_test_restants
```

_1 ligne(s), 7 ms_

| emprunts_test_restants |
|---|
| 0 |
