// =====================================================================
// 01_schema.cypher - Contraintes et index de la base "Bibliothèque"
// Neo4j 5.26 Community. Exécution : cypher-shell -f /cypher/01_schema.cypher
// =====================================================================

// ---- Contraintes d'unicité (créent aussi un index) --------------------
// @titre: Contrainte d'unicité - identifiant de livre
CREATE CONSTRAINT livre_id IF NOT EXISTS
FOR (l:Livre) REQUIRE l.id_livre IS UNIQUE;

// @titre: Contrainte d'unicité - identifiant d'auteur
CREATE CONSTRAINT auteur_id IF NOT EXISTS
FOR (a:Auteur) REQUIRE a.id_auteur IS UNIQUE;

// @titre: Contrainte d'unicité - identifiant d'adhérent
CREATE CONSTRAINT adherent_id IF NOT EXISTS
FOR (a:Adherent) REQUIRE a.id_adherent IS UNIQUE;

// @titre: Contrainte d'unicité - email d'adhérent
CREATE CONSTRAINT adherent_email IF NOT EXISTS
FOR (a:Adherent) REQUIRE a.email IS UNIQUE;

// @titre: Contrainte d'unicité - code d'exemplaire
CREATE CONSTRAINT exemplaire_code IF NOT EXISTS
FOR (e:Exemplaire) REQUIRE e.code IS UNIQUE;

// @titre: Contrainte d'unicité - catégorie
CREATE CONSTRAINT categorie_id IF NOT EXISTS
FOR (c:Categorie) REQUIRE c.id_categorie IS UNIQUE;

// @titre: Contrainte d'unicité - éditeur
CREATE CONSTRAINT editeur_id IF NOT EXISTS
FOR (e:Editeur) REQUIRE e.id_editeur IS UNIQUE;

// @titre: Contrainte d'unicité - site de la bibliothèque
CREATE CONSTRAINT site_id IF NOT EXISTS
FOR (s:Site) REQUIRE s.id_site IS UNIQUE;

// @titre: Contrainte d'unicité sur une relation - identifiant d'emprunt
CREATE CONSTRAINT emprunt_id IF NOT EXISTS
FOR ()-[e:A_EMPRUNTE]-() REQUIRE e.id_emprunt IS UNIQUE;

// ---- Index de recherche ------------------------------------------------
// @titre: Index plein texte sur le titre des livres
CREATE FULLTEXT INDEX livre_titre_ft IF NOT EXISTS
FOR (l:Livre) ON EACH [l.titre];

// @titre: Index plein texte sur le nom des auteurs
CREATE FULLTEXT INDEX auteur_nom_ft IF NOT EXISTS
FOR (a:Auteur) ON EACH [a.nom, a.prenom];

// @titre: Index sur l'année de publication
CREATE INDEX livre_annee IF NOT EXISTS
FOR (l:Livre) ON (l.annee_publication);

// @titre: Index composite nom + prénom des adhérents
CREATE INDEX adherent_nom IF NOT EXISTS
FOR (a:Adherent) ON (a.nom, a.prenom);

// @titre: Index sur le statut des emprunts (EN_COURS / RENDU)
CREATE INDEX emprunt_statut IF NOT EXISTS
FOR ()-[e:A_EMPRUNTE]-() ON (e.statut);

// @titre: Index sur la date d'emprunt
CREATE INDEX emprunt_date IF NOT EXISTS
FOR ()-[e:A_EMPRUNTE]-() ON (e.date_emprunt);

// @titre: Index sur le statut des réservations
CREATE INDEX reservation_statut IF NOT EXISTS
FOR ()-[r:A_RESERVE]-() ON (r.statut);

// @titre: Attente de la mise en ligne des index
CALL db.awaitIndexes(300);

// @titre: Liste des contraintes créées
SHOW CONSTRAINTS YIELD name, type, entityType, labelsOrTypes, properties
RETURN name, type, entityType, labelsOrTypes, properties ORDER BY name;

// @titre: Liste des index créés
SHOW INDEXES YIELD name, type, entityType, labelsOrTypes, properties, state
RETURN name, type, entityType, labelsOrTypes, properties, state ORDER BY name;
