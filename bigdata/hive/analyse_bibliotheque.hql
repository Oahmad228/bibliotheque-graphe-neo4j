-- =====================================================================
-- analyse_bibliotheque.hql - Analyse Big Data des données exportées de Neo4j
-- Exécution : docker exec biblio_hive beeline -u jdbc:hive2://localhost:10000
--                 -f /scripts/analyse_bibliotheque.hql
-- Les fichiers TSV (bigdata/export) sont montés dans /data/bibliotheque :
-- dans un cluster réel, ce serait un répertoire HDFS (hdfs dfs -put ...).
-- =====================================================================

CREATE DATABASE IF NOT EXISTS bibliotheque;
USE bibliotheque;

-- ---------- 1. Tables externes sur les fichiers exportés -------------
DROP TABLE IF EXISTS emprunts_ext;
CREATE EXTERNAL TABLE emprunts_ext (
  id_emprunt STRING, date_emprunt DATE, annee INT, mois INT,
  id_adherent STRING, type_adherent STRING, ville_adherent STRING,
  id_livre STRING, domaine STRING, categorie STRING, langue STRING,
  id_site STRING, site STRING, ville_site STRING,
  duree_jours INT, retard_jours INT, statut STRING)
ROW FORMAT DELIMITED FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE
LOCATION 'file:///data/bibliotheque/emprunts';

DROP TABLE IF EXISTS livres_ext;
CREATE EXTERNAL TABLE livres_ext (
  id_livre STRING, titre STRING, annee_publication INT, langue STRING, nb_pages INT,
  categorie STRING, domaine STRING, editeur STRING, nb_auteurs INT, nb_exemplaires INT,
  lecteurs_distincts INT, livres_co_empruntes INT)
ROW FORMAT DELIMITED FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE
LOCATION 'file:///data/bibliotheque/livres';

DROP TABLE IF EXISTS notes_ext;
CREATE EXTERNAL TABLE notes_ext (
  id_adherent STRING, id_livre STRING, note INT, date_avis DATE)
ROW FORMAT DELIMITED FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE
LOCATION 'file:///data/bibliotheque/notes';

SELECT 'emprunts' AS table_hive, COUNT(*) AS nb_lignes FROM emprunts_ext
UNION ALL SELECT 'livres', COUNT(*) FROM livres_ext
UNION ALL SELECT 'notes', COUNT(*) FROM notes_ext;

-- ---------- 2. Table optimisée : format ORC partitionné par année ----
SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;

DROP TABLE IF EXISTS emprunts;
CREATE TABLE emprunts (
  id_emprunt STRING, date_emprunt DATE, mois INT,
  id_adherent STRING, type_adherent STRING, ville_adherent STRING,
  id_livre STRING, domaine STRING, categorie STRING, langue STRING,
  id_site STRING, site STRING, ville_site STRING,
  duree_jours INT, retard_jours INT, statut STRING)
PARTITIONED BY (annee INT)
STORED AS ORC;

INSERT OVERWRITE TABLE emprunts PARTITION (annee)
SELECT id_emprunt, date_emprunt, mois, id_adherent, type_adherent, ville_adherent,
       id_livre, domaine, categorie, langue, id_site, site, ville_site,
       duree_jours, retard_jours, statut, annee
FROM emprunts_ext;

SHOW PARTITIONS emprunts;

-- ---------- 3. Analyses ----------------------------------------------
-- A1. Volume d'emprunts par année et par domaine
SELECT annee, domaine, COUNT(*) AS nb_emprunts
FROM emprunts
GROUP BY annee, domaine
ORDER BY annee, nb_emprunts DESC;

-- A2. Retards par type d'adhérent : taux et retard moyen
SELECT type_adherent,
       COUNT(*) AS emprunts,
       SUM(CASE WHEN retard_jours > 0 THEN 1 ELSE 0 END) AS en_retard,
       ROUND(100 * AVG(CASE WHEN retard_jours > 0 THEN 1 ELSE 0 END), 1) AS taux_retard_pct,
       ROUND(AVG(CASE WHEN retard_jours > 0 THEN retard_jours END), 1) AS retard_moyen_jours
FROM emprunts
GROUP BY type_adherent
ORDER BY taux_retard_pct DESC;

-- A3. Top 3 des livres par site (fonction de fenêtrage ROW_NUMBER)
SELECT site, rang, titre, nb_emprunts
FROM (
  SELECT e.site, l.titre, COUNT(*) AS nb_emprunts,
         ROW_NUMBER() OVER (PARTITION BY e.site ORDER BY COUNT(*) DESC, l.titre) AS rang
  FROM emprunts e JOIN livres_ext l ON e.id_livre = l.id_livre
  GROUP BY e.site, l.titre
) t
WHERE rang <= 3
ORDER BY site, rang;

-- A4. Durée moyenne de lecture selon le domaine (prêts rendus)
SELECT domaine, ROUND(AVG(duree_jours), 1) AS duree_moyenne_jours,
       PERCENTILE(duree_jours, 0.5) AS duree_mediane_jours
FROM emprunts
WHERE statut = 'RENDU'
GROUP BY domaine
ORDER BY duree_moyenne_jours DESC;

-- A5. Évolution d'une année sur l'autre (LAG) du nombre d'emprunts par site
SELECT site, annee, nb, LAG(nb) OVER (PARTITION BY site ORDER BY annee) AS nb_annee_precedente
FROM (SELECT site, annee, COUNT(*) AS nb FROM emprunts GROUP BY site, annee) t
ORDER BY site, annee;

-- A6. Croisement indicateurs du graphe x notes : les livres les plus
--     "connectés" (beaucoup de livres co-empruntés) sont-ils mieux notés ?
SELECT CASE WHEN l.livres_co_empruntes >= 500 THEN '1. >= 500 voisins'
            WHEN l.livres_co_empruntes >= 200 THEN '2. 200-499 voisins'
            WHEN l.livres_co_empruntes >= 50  THEN '3. 50-199 voisins'
            ELSE '4. < 50 voisins' END AS connectivite,
       COUNT(DISTINCT l.id_livre) AS nb_livres,
       ROUND(AVG(n.note), 2) AS note_moyenne,
       COUNT(n.note) AS nb_avis
FROM livres_ext l LEFT JOIN notes_ext n ON l.id_livre = n.id_livre
GROUP BY CASE WHEN l.livres_co_empruntes >= 500 THEN '1. >= 500 voisins'
              WHEN l.livres_co_empruntes >= 200 THEN '2. 200-499 voisins'
              WHEN l.livres_co_empruntes >= 50  THEN '3. 50-199 voisins'
              ELSE '4. < 50 voisins' END
ORDER BY connectivite;
