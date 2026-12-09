# Résultats de `04_requetes.cypher`

Date de référence : 2026-12-09 — 20 instructions

## 1. Q1 - Fiche complète d'un livre : auteurs, catégorie (chemin complet), éditeur, exemplaires

```cypher
MATCH (l:Livre {id_livre: 'L0016'})
MATCH (l)-[:APPARTIENT_A]->(c:Categorie)
MATCH chemin = (c)-[:SOUS_CATEGORIE_DE*0..]->(racine:Categorie)
WHERE NOT (racine)-[:SOUS_CATEGORIE_DE]->()
MATCH (l)-[:PUBLIE_PAR]->(ed:Editeur)
CALL (l) {
  MATCH (a:Auteur)-[e:A_ECRIT]->(l)
  WITH a, e ORDER BY e.ordre
  RETURN collect(a.prenom + ' ' + a.nom) AS auteurs
}
CALL (l) {
  MATCH (l)<-[:EXEMPLAIRE_DE]-(ex:Exemplaire)
  RETURN count(ex) AS nb_exemplaires,
         count(CASE WHEN NOT EXISTS { (ex)<-[:A_EMPRUNTE {statut: 'EN_COURS'}]-() }
                    THEN 1 END) AS disponibles
}
RETURN l.titre AS titre, auteurs, l.annee_publication AS annee,
       reverse([n IN nodes(chemin) | n.nom]) AS categorie, ed.nom AS editeur,
       nb_exemplaires, disponibles
```

_1 ligne(s), 81 ms_

| titre | auteurs | annee | categorie | editeur | nb_exemplaires | disponibles |
|---|---|---|---|---|---|---|
| Introduction to Algorithms | [Thomas H. Cormen, Charles E. Leiserson, Ronald L. Rivest, Clifford Stein] | 1990 | [Informatique, Algorithmique] | MIT Press | 7 | 6 |

## 2. Q2 - Recherche plein texte tolérante aux fautes : « grafes » et « hadop » mal orthographiés

```cypher
CALL db.index.fulltext.queryNodes('livre_titre_ft', 'grafes~ OR hadop~')
YIELD node, score
MATCH (node)-[:APPARTIENT_A]->(c:Categorie)
RETURN node.id_livre AS id, node.titre AS titre, c.nom AS categorie, round(score, 2) AS score
ORDER BY score DESC LIMIT 10
```

_10 ligne(s), 49 ms_

| id | titre | categorie | score |
|---|---|---|---|
| L0126 | Maîtriser Hadoop | NoSQL | 2.17 |
| L2430 | Maîtriser Hadoop : carnets | Big Data | 1.97 |
| L0244 | Maîtriser Hadoop : perspectives | Programmation | 1.97 |
| L0130 | Hadoop : niveau avancé | Algorithmique | 1.97 |
| L0064 | Introduction à Hadoop | NoSQL | 1.97 |
| L0689 | Maîtriser Hadoop : repères | Algorithmique | 1.97 |
| L0674 | Introduction à Hadoop : repères | Big Data | 1.81 |
| L1608 | Hadoop : niveau avancé — repères | Réseaux | 1.81 |
| L1588 | Maîtriser Hadoop : notions essentielles | Programmation | 1.81 |
| L0188 | Hadoop par la pratique | Algorithmique | 1.81 |

## 3. Q3 - Disponibilité d'un livre par site (où aller l'emprunter ?)

```cypher
MATCH (l:Livre {id_livre: 'L0003'})<-[:EXEMPLAIRE_DE]-(ex:Exemplaire)-[:SITUE_A]->(s:Site)
WITH s, ex, EXISTS { (ex)<-[:A_EMPRUNTE {statut: 'EN_COURS'}]-() } AS emprunte
RETURN s.nom AS site, s.ville AS ville, count(ex) AS exemplaires,
       sum(CASE WHEN emprunte THEN 0 ELSE 1 END) AS disponibles
ORDER BY disponibles DESC, site
```

_4 ligne(s), 8 ms_

| site | ville | exemplaires | disponibles |
|---|---|---|---|
| Annexe Sciences & Techniques | Rabat | 3 | 1 |
| Bibliothèque Centrale | Rabat | 1 | 1 |
| Médiathèque Gueliz | Marrakech | 1 | 1 |
| Médiathèque Maarif | Casablanca | 2 | 1 |

## 4. Q4 - Les livres d'un auteur et ses co-auteurs

```cypher
MATCH (a:Auteur {id_auteur: 'A012'})-[:A_ECRIT]->(l:Livre)
OPTIONAL MATCH (l)<-[:A_ECRIT]-(co:Auteur) WHERE co <> a
RETURN a.prenom + ' ' + a.nom AS auteur, l.titre AS livre, l.annee_publication AS annee,
       collect(co.prenom + ' ' + co.nom) AS co_auteurs
```

_1 ligne(s), 7 ms_

| auteur | livre | annee | co_auteurs |
|---|---|---|---|
| Thomas H. Cormen | Introduction to Algorithms | 1990 | [Clifford Stein, Charles E. Leiserson, Ronald L. Rivest] |

## 5. Q5 - Emprunts en retard au jour de référence, avec pénalité (2 DH par jour)

```cypher
MATCH (a:Adherent)-[e:A_EMPRUNTE {statut: 'EN_COURS'}]->(ex:Exemplaire)-[:EXEMPLAIRE_DE]->(l:Livre)
WHERE e.date_retour_prevue < $aujourdhui
WITH a, e, ex, l, duration.inDays(e.date_retour_prevue, $aujourdhui).days AS jours_retard
RETURN a.id_adherent AS adherent, a.prenom + ' ' + a.nom AS nom, a.type AS type,
       l.titre AS livre, e.date_retour_prevue AS prevu_le, jours_retard,
       jours_retard * 2 AS penalite_dh
ORDER BY jours_retard DESC LIMIT 15
```

_15 ligne(s), 85 ms_

| adherent | nom | type | livre | prevu_le | jours_retard | penalite_dh |
|---|---|---|---|---|---|---|
| AD0936 | Said Zniber | Externe | L'écologie : cours et exercices — notions essentielles | 2026-10-30 | 40 | 80 |
| AD1276 | Moussa Cherkaoui | Etudiant | Fondements de l'analyse : repères | 2026-11-01 | 38 | 76 |
| AD0973 | Paul El Idrissi | Etudiant | La comptabilité : théorie et pratique | 2026-11-03 | 36 | 72 |
| AD0213 | Isabelle Bouzid | Etudiant | Les chemins de l'Atlas : études de cas | 2026-11-04 | 35 | 70 |
| AD1926 | Oumaima Mernissi | Etudiant | Manuel de la stratégie : édition augmentée | 2026-11-04 | 35 | 70 |
| AD0154 | Hicham Chraibi | Etudiant | Les chemins de la caravane : regards croisés | 2026-11-05 | 34 | 68 |
| AD0582 | Isabelle Sebti | Externe | Essai sur la liberté : notions essentielles | 2026-11-05 | 34 | 68 |
| AD1685 | Othmane Lamrani | Enseignant | L'économie circulaire : théorie et pratique — approche critique | 2026-11-05 | 34 | 68 |
| AD1765 | Jean Durand | Externe | La gestion de projet au Maroc : repères | 2026-11-05 | 34 | 68 |
| AD1909 | Leila Ouazzani | Etudiant | La finance islamique : théorie et pratique — études de cas | 2026-11-05 | 34 | 68 |
| AD0212 | Hugo Sow | Etudiant | Maîtriser le NLP | 2026-11-06 | 33 | 66 |
| AD0373 | Ayoub Barry | Etudiant | Retour vers Mogador : repères | 2026-11-06 | 33 | 66 |
| AD1842 | Moussa Tahiri | Externe | Regards sur la photographie : édition augmentée | 2026-11-07 | 32 | 64 |
| AD0592 | Walid Lahlou | Etudiant | Fondements de la génétique : approche critique | 2026-11-08 | 31 | 62 |
| AD1272 | Marie Slaoui | Etudiant | La musique gnaoua : une histoire — repères | 2026-11-08 | 31 | 62 |

## 6. Q6 - Synthèse des retards par type d'adhérent

```cypher
MATCH (a:Adherent)-[e:A_EMPRUNTE]->()
WITH a.type AS type, e,
     CASE WHEN e.statut = 'RENDU' THEN e.date_retour > e.date_retour_prevue
          ELSE e.date_retour_prevue < $aujourdhui END AS en_retard
RETURN type, count(e) AS emprunts, sum(CASE WHEN en_retard THEN 1 ELSE 0 END) AS retards,
       round(100.0 * sum(CASE WHEN en_retard THEN 1 ELSE 0 END) / count(e), 1) AS taux_retard_pct
ORDER BY taux_retard_pct DESC
```

_3 ligne(s), 129 ms_

| type | emprunts | retards | taux_retard_pct |
|---|---|---|---|
| Externe | 8169 | 1943 | 23.80 |
| Etudiant | 28627 | 4279 | 14.90 |
| Enseignant | 4566 | 388 | 8.50 |

## 7. Q7 - Historique des 10 derniers emprunts d'un adhérent

```cypher
MATCH (a:Adherent {id_adherent: 'AD0261'})-[e:A_EMPRUNTE]->(ex)-[:EXEMPLAIRE_DE]->(l:Livre)
RETURN l.titre AS livre, e.date_emprunt AS emprunte_le, e.date_retour AS rendu_le, e.statut AS statut
ORDER BY e.date_emprunt DESC LIMIT 10
```

_10 ligne(s), 13 ms_

| livre | emprunte_le | rendu_le | statut |
|---|---|---|---|
| Les clés du commerce international : études de cas | 2026-12-07 | null | EN_COURS |
| Mimi la chatte apprend à lire : édition augmentée | 2026-12-01 | null | EN_COURS |
| Le commerce international au Maroc | 2026-11-07 | 2026-11-12 | RENDU |
| Manuel du marketing digital : perspectives | 2026-11-06 | 2026-11-20 | RENDU |
| La stratégie : théorie et pratique — nouvelle édition | 2026-09-19 | 2026-09-30 | RENDU |
| Les clés du droit des affaires : nouvelle édition | 2026-08-26 | 2026-09-15 | RENDU |
| Fondements de la topologie : notions essentielles | 2026-08-25 | 2026-09-03 | RENDU |
| La finance islamique : théorie et pratique | 2026-08-21 | 2026-09-02 | RENDU |
| La comptabilité au Maroc | 2026-08-21 | 2026-09-01 | RENDU |
| Réussir la comptabilité : nouvelle édition | 2026-07-27 | 2026-07-29 | RENDU |

## 8. Q8 - Taux d'occupation des exemplaires par site

```cypher
MATCH (s:Site)<-[:SITUE_A]-(ex:Exemplaire)
WITH s, count(ex) AS total,
     count(CASE WHEN EXISTS { (ex)<-[:A_EMPRUNTE {statut: 'EN_COURS'}]-() } THEN 1 END) AS sortis
RETURN s.nom AS site, s.ville AS ville, total AS exemplaires, sortis AS en_pret,
       round(100.0 * sortis / total, 1) AS taux_occupation_pct
ORDER BY taux_occupation_pct DESC
```

_6 ligne(s), 73 ms_

| site | ville | exemplaires | en_pret | taux_occupation_pct |
|---|---|---|---|---|
| Médiathèque Gueliz | Marrakech | 704 | 105 | 14.90 |
| Annexe Lettres & Sciences Humaines | Fès | 692 | 96 | 13.90 |
| Médiathèque Maarif | Casablanca | 1108 | 153 | 13.80 |
| Annexe Sciences & Techniques | Rabat | 1101 | 150 | 13.60 |
| Point Lecture Agdal | Rabat | 348 | 45 | 12.90 |
| Bibliothèque Centrale | Rabat | 1497 | 180 | 12.00 |

## 9. Q9 - Livres en tension : réservations en attente vs exemplaires (achats à prévoir)

```cypher
MATCH (l:Livre)<-[r:A_RESERVE {statut: 'EN_ATTENTE'}]-()
WITH l, count(r) AS reservations_en_attente
MATCH (l)<-[:EXEMPLAIRE_DE]-(ex)
RETURN l.titre AS livre, reservations_en_attente, count(ex) AS exemplaires
ORDER BY reservations_en_attente DESC, exemplaires LIMIT 10
```

_10 ligne(s), 12 ms_

| livre | reservations_en_attente | exemplaires |
|---|---|---|
| Après l'hiver : perspectives | 47 | 7 |
| Le Petit Prince | 8 | 7 |
| Introduction à la mécanique quantique : études de cas | 7 | 7 |
| La tortue et le grand voyage : enjeux et débats | 5 | 8 |
| Petit Lion et le grand voyage : enjeux et débats | 4 | 7 |
| Regards sur le zellige : le récit | 3 | 7 |
| Sapiens : une brève histoire de l'humanité | 3 | 7 |
| L'art et la musique gnaoua | 2 | 1 |
| Le zellige : une histoire — carnets | 2 | 1 |
| La fiscalité : théorie et pratique — carnets | 2 | 1 |

## 10. Q10 - Top 10 des livres les plus empruntés

```cypher
MATCH (l:Livre)<-[:EXEMPLAIRE_DE]-()<-[e:A_EMPRUNTE]-()
RETURN l.titre AS livre, count(e) AS nb_emprunts
ORDER BY nb_emprunts DESC LIMIT 10
```

_10 ligne(s), 56 ms_

| livre | nb_emprunts |
|---|---|
| La tortue et le grand voyage : enjeux et débats | 440 |
| Après l'hiver : perspectives | 421 |
| Introduction à la mécanique quantique : études de cas | 405 |
| Petit Lion et le grand voyage : enjeux et débats | 382 |
| Le Petit Prince | 361 |
| Regards sur la photographie : édition augmentée | 355 |
| L'analyse pour l'ingénieur : études de cas | 352 |
| Sapiens : une brève histoire de l'humanité | 340 |
| Introduction à Cassandra : études de cas | 315 |
| Regards sur le zellige : le récit | 289 |

## 11. Q11 - Emprunts par domaine (remontée de la hiérarchie de catégories)

```cypher
MATCH (l:Livre)-[:APPARTIENT_A]->(:Categorie)-[:SOUS_CATEGORIE_DE*0..]->(d:Categorie)
WHERE NOT (d)-[:SOUS_CATEGORIE_DE]->()
MATCH (l)<-[:EXEMPLAIRE_DE]-()<-[e:A_EMPRUNTE]-()
RETURN d.nom AS domaine, count(e) AS nb_emprunts
ORDER BY nb_emprunts DESC
```

_7 ligne(s), 45 ms_

| domaine | nb_emprunts |
|---|---|
| Économie & Gestion | 6750 |
| Informatique | 6671 |
| Sciences humaines | 6419 |
| Sciences | 6120 |
| Jeunesse | 5391 |
| Arts | 5175 |
| Littérature | 4836 |

## 12. Q12 - Livres les mieux notés (au moins 15 avis)

```cypher
MATCH (l:Livre)<-[n:A_NOTE]-()
WITH l, avg(n.note) AS moyenne, count(n) AS nb_avis
WHERE nb_avis >= 15
RETURN l.titre AS livre, round(moyenne, 2) AS note_moyenne, nb_avis
ORDER BY note_moyenne DESC, nb_avis DESC LIMIT 10
```

_10 ligne(s), 32 ms_

| livre | note_moyenne | nb_avis |
|---|---|---|
| Maîtriser Kafka : édition de poche | 4.72 | 18 |
| Deep Learning | 4.69 | 29 |
| Graph Databases | 4.68 | 25 |
| Une saison pour l'exil : édition augmentée | 4.68 | 22 |
| Le silence de l'aube | 4.65 | 20 |
| Introduction à Java | 4.65 | 20 |
| Retour vers l'aube | 4.60 | 68 |
| Introduction au cloud : études de cas | 4.59 | 17 |
| Introduction à Spark : édition augmentée | 4.58 | 33 |
| Après l'hiver : perspectives | 4.57 | 106 |

## 13. Q13 - Activité mensuelle de l'année 2026

```cypher
MATCH ()-[e:A_EMPRUNTE]->()
WHERE e.date_emprunt >= date('2026-01-01')
RETURN e.date_emprunt.month AS mois, count(e) AS nb_emprunts
ORDER BY mois
```

_12 ligne(s), 18 ms_

| mois | nb_emprunts |
|---|---|
| 1 | 1429 |
| 2 | 1266 |
| 3 | 1385 |
| 4 | 1344 |
| 5 | 1385 |
| 6 | 1315 |
| 7 | 1354 |
| 8 | 1350 |
| 9 | 1315 |
| 10 | 1307 |
| 11 | 1295 |
| 12 | 347 |

## 14. Q14 - Adhérents inactifs depuis plus d'un an (relance)

```cypher
MATCH (a:Adherent)
OPTIONAL MATCH (a)-[e:A_EMPRUNTE]->()
WITH a, max(e.date_emprunt) AS dernier_emprunt
WHERE dernier_emprunt IS NULL OR dernier_emprunt < $aujourdhui - duration({years: 1})
RETURN a.type AS type, count(a) AS adherents_inactifs
ORDER BY adherents_inactifs DESC
```

_3 ligne(s), 58 ms_

| type | adherents_inactifs |
|---|---|
| Etudiant | 8 |
| Externe | 3 |
| Enseignant | 1 |

## 15. Q15 - Recommandation collaborative : ce que lisent les lecteurs aux goûts proches

```cypher
MATCH (moi:Adherent {id_adherent: 'AD0261'})-[:A_EMPRUNTE]->()-[:EXEMPLAIRE_DE]->(l:Livre)
WITH moi, collect(DISTINCT l) AS mes_livres
UNWIND mes_livres AS l
MATCH (l)<-[:EXEMPLAIRE_DE]-()<-[:A_EMPRUNTE]-(autre:Adherent)
WHERE autre <> moi
WITH moi, mes_livres, autre, count(DISTINCT l) AS en_commun
WHERE en_commun >= 3
MATCH (autre)-[:A_EMPRUNTE]->()-[:EXEMPLAIRE_DE]->(reco:Livre)
WHERE NOT reco IN mes_livres
RETURN reco.titre AS livre_recommande, count(DISTINCT autre) AS lecteurs_proches,
       sum(en_commun) AS score
ORDER BY score DESC, lecteurs_proches DESC LIMIT 10
```

_10 ligne(s), 153 ms_

| livre_recommande | lecteurs_proches | score |
|---|---|---|
| Introduction à la mécanique quantique : études de cas | 121 | 700 |
| Après l'hiver : perspectives | 113 | 641 |
| Sapiens : une brève histoire de l'humanité | 110 | 571 |
| La finance islamique : théorie et pratique — études de cas | 96 | 563 |
| Regards sur la photographie : édition augmentée | 100 | 543 |
| Réussir la gestion de projet | 95 | 520 |
| Nour apprend à lire | 90 | 511 |
| La tortue apprend à lire : enjeux et débats | 91 | 506 |
| Retour vers l'aube | 79 | 413 |
| L'art et Majorelle | 80 | 403 |

## 16. Q16 - Recommandation par contenu : mêmes auteurs ou même catégorie que les livres aimés

```cypher
MATCH (moi:Adherent {id_adherent: 'AD0261'})-[n:A_NOTE]->(aime:Livre)
WHERE n.note >= 4
MATCH (aime)-[:APPARTIENT_A|A_ECRIT]-(lien)-[:APPARTIENT_A|A_ECRIT]-(reco:Livre)
WHERE reco <> aime
  AND NOT EXISTS { (moi)-[:A_EMPRUNTE]->()-[:EXEMPLAIRE_DE]->(reco) }
WITH reco, count(DISTINCT aime) AS force, collect(DISTINCT labels(lien)[0]) AS via
CALL (reco) {
  OPTIONAL MATCH (reco)<-[x:A_NOTE]-()
  RETURN coalesce(avg(x.note), 0) AS note_moyenne
}
RETURN reco.titre AS livre_recommande, via, force, round(note_moyenne, 2) AS note_moyenne
ORDER BY force DESC, note_moyenne DESC LIMIT 10
```

_10 ligne(s), 25 ms_

| livre_recommande | via | force | note_moyenne |
|---|---|---|---|
| Les clés de l'économie circulaire : carnets | [Auteur, Categorie] | 2 | 5.00 |
| La gouvernance : théorie et pratique | [Categorie, Auteur] | 2 | 4.00 |
| Réussir la finance islamique : carnets | [Auteur, Categorie] | 2 | 4.00 |
| Manuel de la finance islamique : notions essentielles | [Categorie, Auteur] | 2 | 4.00 |
| Réussir l'économie circulaire : perspectives | [Categorie, Auteur] | 2 | 3.67 |
| Réussir la finance islamique : édition de poche | [Auteur, Categorie] | 2 | 3.60 |
| Les clés du marketing digital : notions essentielles | [Categorie, Auteur] | 2 | 3.50 |
| Manuel de la stratégie : repères | [Auteur, Categorie] | 2 | 3.50 |
| Manuel du droit des affaires : perspectives | [Categorie, Auteur] | 2 | 3.50 |
| L'entrepreneuriat : théorie et pratique — carnets | [Auteur, Categorie] | 2 | 3.33 |

## 17. Q17 - "Les lecteurs de ce livre ont aussi emprunté..."

```cypher
MATCH (l:Livre {id_livre: 'L0019'})<-[:EXEMPLAIRE_DE]-()<-[:A_EMPRUNTE]-(lecteur:Adherent)
MATCH (lecteur)-[:A_EMPRUNTE]->()-[:EXEMPLAIRE_DE]->(autre:Livre)
WHERE autre <> l
RETURN autre.titre AS aussi_emprunte, count(DISTINCT lecteur) AS lecteurs_communs
ORDER BY lecteurs_communs DESC LIMIT 10
```

_10 ligne(s), 29 ms_

| aussi_emprunte | lecteurs_communs |
|---|---|
| Introduction à Cassandra : études de cas | 44 |
| Introduction à Spark : édition augmentée | 33 |
| L'apprentissage automatique : le guide complet | 28 |
| Introduction to Algorithms | 27 |
| The Art of Computer Programming, Vol. 1 | 26 |
| Introduction à la mécanique quantique : études de cas | 23 |
| La tortue et le grand voyage : enjeux et débats | 22 |
| Graph Databases | 21 |
| Introduction à Kubernetes : édition de poche | 21 |
| Deep Learning | 20 |

## 18. Q18 - Plus court chemin entre deux auteurs (via livres et lecteurs)

```cypher
MATCH (a1:Auteur {id_auteur: 'A001'}), (a2:Auteur {id_auteur: 'A021'})
MATCH p = shortestPath((a1)-[:A_ECRIT|EXEMPLAIRE_DE|A_EMPRUNTE*..10]-(a2))
RETURN length(p) AS longueur, p AS chemin
```

_1 ligne(s), 14 ms_

| longueur | chemin |
|---|---|
| 6 | (Auteur Victor Hugo)-[:A_ECRIT]->(Livre Notre-Dame de Paris)<-[:EXEMPLAIRE_DE]-(Exemplaire EX-0002-04)<-[:A_EMPRUNTE]-(Adherent:Etudiant Said Tahiri)-[:A_EMPRUNTE]->(Exemplaire EX-0019-06)-[:EXEMPLAIRE_DE]->(Livre Designing Data-Intensive Applications)<-[:A_ECRIT]-(Auteur Martin Kleppmann) |

## 19. Q19 - Réseau de co-écriture : auteurs ayant le plus de co-auteurs distincts

```cypher
MATCH (a:Auteur)-[:A_ECRIT]->(:Livre)<-[:A_ECRIT]-(co:Auteur)
RETURN a.prenom + ' ' + a.nom AS auteur, count(DISTINCT co) AS nb_co_auteurs
ORDER BY nb_co_auteurs DESC, auteur LIMIT 10
```

_10 ligne(s), 26 ms_

| auteur | nb_co_auteurs |
|---|---|
| Camille Zniber | 14 |
| Lina Bennani | 13 |
| Rachid Mernissi | 13 |
| Hajar Moreau | 12 |
| Ahmed Garcia | 11 |
| Badr Simon | 11 |
| Chloé Belkadi | 11 |
| Claire Zniber | 11 |
| Mehdi Bekkali | 11 |
| Paul Bernard | 11 |

## 20. Q20 - Arborescence des catégories (parcours à profondeur variable)

```cypher
MATCH p = (feuille:Categorie)-[:SOUS_CATEGORIE_DE*]->(racine:Categorie)
WHERE NOT (racine)-[:SOUS_CATEGORIE_DE]->() AND NOT ()-[:SOUS_CATEGORIE_DE]->(feuille)
RETURN racine.nom AS domaine, length(p) AS profondeur,
       reduce(s = '', n IN reverse(nodes(p)) | s + CASE s WHEN '' THEN '' ELSE ' > ' END + n.nom) AS chemin
ORDER BY domaine, chemin
```

_30 ligne(s), 18 ms_

| domaine | profondeur | chemin |
|---|---|---|
| Arts | 1 | Arts > Cinéma |
| Arts | 1 | Arts > Musique |
| Arts | 1 | Arts > Peinture |
| Informatique | 1 | Informatique > Algorithmique |
| Informatique | 2 | Informatique > Bases de données > Big Data |
| Informatique | 2 | Informatique > Bases de données > NoSQL |
| Informatique | 1 | Informatique > Intelligence artificielle |
| Informatique | 1 | Informatique > Programmation |
| Informatique | 1 | Informatique > Réseaux |
| Jeunesse | 1 | Jeunesse > Album |
| Jeunesse | 1 | Jeunesse > Bande dessinée |
| Jeunesse | 1 | Jeunesse > Conte |
| Littérature | 1 | Littérature > Littérature maghrébine |
| Littérature | 1 | Littérature > Poésie |
| Littérature | 2 | Littérature > Roman > Policier |
| Littérature | 2 | Littérature > Roman > Science-fiction |
| Littérature | 1 | Littérature > Théâtre |
| Sciences | 1 | Sciences > Biologie |
| Sciences | 1 | Sciences > Chimie |
| Sciences | 1 | Sciences > Mathématiques |
| Sciences | 1 | Sciences > Physique |
| Sciences humaines | 1 | Sciences humaines > Histoire |
| Sciences humaines | 1 | Sciences humaines > Philosophie |
| Sciences humaines | 1 | Sciences humaines > Psychologie |
| Sciences humaines | 1 | Sciences humaines > Sociologie |

_… 5 lignes supplémentaires non affichées_
