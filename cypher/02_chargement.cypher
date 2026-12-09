// =====================================================================
// 02_chargement.cypher - Import des CSV (dossier /import) avec LOAD CSV
// Les fichiers sont produits par scripts/generer_donnees.py.
// MERGE rend le chargement ré-exécutable sans créer de doublons.
// =====================================================================

// @titre: Sites de la bibliothèque
LOAD CSV WITH HEADERS FROM 'file:///sites.csv' AS r
MERGE (s:Site {id_site: r.id_site})
SET s.nom = r.nom, s.ville = r.ville;

// @titre: Catégories
LOAD CSV WITH HEADERS FROM 'file:///categories.csv' AS r
MERGE (c:Categorie {id_categorie: r.id_categorie})
SET c.nom = r.nom;

// @titre: Hiérarchie des catégories (SOUS_CATEGORIE_DE)
LOAD CSV WITH HEADERS FROM 'file:///categories.csv' AS r
WITH r WHERE r.id_parent IS NOT NULL AND r.id_parent <> ''
MATCH (c:Categorie {id_categorie: r.id_categorie})
MATCH (p:Categorie {id_categorie: r.id_parent})
MERGE (c)-[:SOUS_CATEGORIE_DE]->(p);

// @titre: Éditeurs
LOAD CSV WITH HEADERS FROM 'file:///editeurs.csv' AS r
MERGE (e:Editeur {id_editeur: r.id_editeur})
SET e.nom = r.nom, e.pays = r.pays;

// @titre: Auteurs (année de naissance facultative : schéma flexible)
LOAD CSV WITH HEADERS FROM 'file:///auteurs.csv' AS r
MERGE (a:Auteur {id_auteur: r.id_auteur})
SET a.nom = r.nom, a.prenom = r.prenom, a.nationalite = r.nationalite,
    a.annee_naissance = toInteger(r.annee_naissance);

// @titre: Livres + liens vers catégorie et éditeur
LOAD CSV WITH HEADERS FROM 'file:///livres.csv' AS r
MERGE (l:Livre {id_livre: r.id_livre})
SET l.titre = r.titre, l.annee_publication = toInteger(r.annee_publication),
    l.langue = r.langue, l.nb_pages = toInteger(r.nb_pages)
WITH l, r
MATCH (c:Categorie {id_categorie: r.id_categorie})
MATCH (e:Editeur {id_editeur: r.id_editeur})
MERGE (l)-[:APPARTIENT_A]->(c)
MERGE (l)-[:PUBLIE_PAR]->(e);

// @titre: Relations auteur -> livre (A_ECRIT, avec l'ordre des auteurs)
LOAD CSV WITH HEADERS FROM 'file:///ecrit.csv' AS r
MATCH (a:Auteur {id_auteur: r.id_auteur})
MATCH (l:Livre {id_livre: r.id_livre})
MERGE (a)-[e:A_ECRIT]->(l)
SET e.ordre = toInteger(r.ordre);

// @titre: Exemplaires physiques + localisation
LOAD CSV WITH HEADERS FROM 'file:///exemplaires.csv' AS r
MATCH (l:Livre {id_livre: r.id_livre})
MATCH (s:Site {id_site: r.id_site})
MERGE (e:Exemplaire {code: r.code})
SET e.etat = r.etat, e.date_acquisition = date(r.date_acquisition)
MERGE (e)-[:EXEMPLAIRE_DE]->(l)
MERGE (e)-[:SITUE_A]->(s);

// @titre: Adhérents + label secondaire selon le type + règles de prêt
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
FOREACH (_ IN CASE WHEN r.type = 'Externe' THEN [1] ELSE [] END | SET a:Externe);

// @titre: Emprunts (35 892 relations, chargement par lots de 5 000)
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
} IN TRANSACTIONS OF 5000 ROWS;

// @titre: Réservations
LOAD CSV WITH HEADERS FROM 'file:///reservations.csv' AS r
CALL (r) {
  MATCH (a:Adherent {id_adherent: r.id_adherent})
  MATCH (l:Livre {id_livre: r.id_livre})
  MERGE (a)-[res:A_RESERVE {date_reservation: date(r.date_reservation)}]->(l)
  SET res.statut = r.statut
} IN TRANSACTIONS OF 5000 ROWS;

// @titre: Avis et notes des lecteurs
LOAD CSV WITH HEADERS FROM 'file:///notes.csv' AS r
CALL (r) {
  MATCH (a:Adherent {id_adherent: r.id_adherent})
  MATCH (l:Livre {id_livre: r.id_livre})
  MERGE (a)-[n:A_NOTE]->(l)
  SET n.note = toInteger(r.note), n.date_avis = date(r.date_avis)
} IN TRANSACTIONS OF 5000 ROWS;

// @titre: Bilan - nombre de noeuds par label
MATCH (n)
UNWIND labels(n) AS label
RETURN label, count(*) AS nb_noeuds
ORDER BY nb_noeuds DESC;

// @titre: Bilan - nombre de relations par type
MATCH ()-[r]->()
RETURN type(r) AS type_relation, count(*) AS nb_relations
ORDER BY nb_relations DESC;
