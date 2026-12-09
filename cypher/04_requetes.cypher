// =====================================================================
// 04_requetes.cypher - Requêtes d'exploitation (besoins métier)
// Chaque requête correspond à un besoin identifié lors de la
// modélisation orientée requêtes (voir rapport, section 4).
// Paramètre : :param aujourdhui => date('2026-12-09')
// =====================================================================

// ---------------- A. Catalogue et recherche ---------------------------

// @titre: Q1 - Fiche complète d'un livre : auteurs, catégorie (chemin complet), éditeur, exemplaires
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
       nb_exemplaires, disponibles;

// @titre: Q2 - Recherche plein texte tolérante aux fautes : « grafes » et « hadop » mal orthographiés
CALL db.index.fulltext.queryNodes('livre_titre_ft', 'grafes~ OR hadop~')
YIELD node, score
MATCH (node)-[:APPARTIENT_A]->(c:Categorie)
RETURN node.id_livre AS id, node.titre AS titre, c.nom AS categorie, round(score, 2) AS score
ORDER BY score DESC LIMIT 10;

// @titre: Q3 - Disponibilité d'un livre par site (où aller l'emprunter ?)
MATCH (l:Livre {id_livre: 'L0003'})<-[:EXEMPLAIRE_DE]-(ex:Exemplaire)-[:SITUE_A]->(s:Site)
WITH s, ex, EXISTS { (ex)<-[:A_EMPRUNTE {statut: 'EN_COURS'}]-() } AS emprunte
RETURN s.nom AS site, s.ville AS ville, count(ex) AS exemplaires,
       sum(CASE WHEN emprunte THEN 0 ELSE 1 END) AS disponibles
ORDER BY disponibles DESC, site;

// @titre: Q4 - Les livres d'un auteur et ses co-auteurs
MATCH (a:Auteur {id_auteur: 'A012'})-[:A_ECRIT]->(l:Livre)
OPTIONAL MATCH (l)<-[:A_ECRIT]-(co:Auteur) WHERE co <> a
RETURN a.prenom + ' ' + a.nom AS auteur, l.titre AS livre, l.annee_publication AS annee,
       collect(co.prenom + ' ' + co.nom) AS co_auteurs;

// ---------------- B. Gestion des prêts --------------------------------

// @titre: Q5 - Emprunts en retard au jour de référence, avec pénalité (2 DH par jour)
MATCH (a:Adherent)-[e:A_EMPRUNTE {statut: 'EN_COURS'}]->(ex:Exemplaire)-[:EXEMPLAIRE_DE]->(l:Livre)
WHERE e.date_retour_prevue < $aujourdhui
WITH a, e, ex, l, duration.inDays(e.date_retour_prevue, $aujourdhui).days AS jours_retard
RETURN a.id_adherent AS adherent, a.prenom + ' ' + a.nom AS nom, a.type AS type,
       l.titre AS livre, e.date_retour_prevue AS prevu_le, jours_retard,
       jours_retard * 2 AS penalite_dh
ORDER BY jours_retard DESC LIMIT 15;

// @titre: Q6 - Synthèse des retards par type d'adhérent
MATCH (a:Adherent)-[e:A_EMPRUNTE]->()
WITH a.type AS type, e,
     CASE WHEN e.statut = 'RENDU' THEN e.date_retour > e.date_retour_prevue
          ELSE e.date_retour_prevue < $aujourdhui END AS en_retard
RETURN type, count(e) AS emprunts, sum(CASE WHEN en_retard THEN 1 ELSE 0 END) AS retards,
       round(100.0 * sum(CASE WHEN en_retard THEN 1 ELSE 0 END) / count(e), 1) AS taux_retard_pct
ORDER BY taux_retard_pct DESC;

// @titre: Q7 - Historique des 10 derniers emprunts d'un adhérent
MATCH (a:Adherent {id_adherent: 'AD0261'})-[e:A_EMPRUNTE]->(ex)-[:EXEMPLAIRE_DE]->(l:Livre)
RETURN l.titre AS livre, e.date_emprunt AS emprunte_le, e.date_retour AS rendu_le, e.statut AS statut
ORDER BY e.date_emprunt DESC LIMIT 10;

// @titre: Q8 - Taux d'occupation des exemplaires par site
MATCH (s:Site)<-[:SITUE_A]-(ex:Exemplaire)
WITH s, count(ex) AS total,
     count(CASE WHEN EXISTS { (ex)<-[:A_EMPRUNTE {statut: 'EN_COURS'}]-() } THEN 1 END) AS sortis
RETURN s.nom AS site, s.ville AS ville, total AS exemplaires, sortis AS en_pret,
       round(100.0 * sortis / total, 1) AS taux_occupation_pct
ORDER BY taux_occupation_pct DESC;

// @titre: Q9 - Livres en tension : réservations en attente vs exemplaires (achats à prévoir)
MATCH (l:Livre)<-[r:A_RESERVE {statut: 'EN_ATTENTE'}]-()
WITH l, count(r) AS reservations_en_attente
MATCH (l)<-[:EXEMPLAIRE_DE]-(ex)
RETURN l.titre AS livre, reservations_en_attente, count(ex) AS exemplaires
ORDER BY reservations_en_attente DESC, exemplaires LIMIT 10;

// ---------------- C. Statistiques -------------------------------------

// @titre: Q10 - Top 10 des livres les plus empruntés
MATCH (l:Livre)<-[:EXEMPLAIRE_DE]-()<-[e:A_EMPRUNTE]-()
RETURN l.titre AS livre, count(e) AS nb_emprunts
ORDER BY nb_emprunts DESC LIMIT 10;

// @titre: Q11 - Emprunts par domaine (remontée de la hiérarchie de catégories)
MATCH (l:Livre)-[:APPARTIENT_A]->(:Categorie)-[:SOUS_CATEGORIE_DE*0..]->(d:Categorie)
WHERE NOT (d)-[:SOUS_CATEGORIE_DE]->()
MATCH (l)<-[:EXEMPLAIRE_DE]-()<-[e:A_EMPRUNTE]-()
RETURN d.nom AS domaine, count(e) AS nb_emprunts
ORDER BY nb_emprunts DESC;

// @titre: Q12 - Livres les mieux notés (au moins 15 avis)
MATCH (l:Livre)<-[n:A_NOTE]-()
WITH l, avg(n.note) AS moyenne, count(n) AS nb_avis
WHERE nb_avis >= 15
RETURN l.titre AS livre, round(moyenne, 2) AS note_moyenne, nb_avis
ORDER BY note_moyenne DESC, nb_avis DESC LIMIT 10;

// @titre: Q13 - Activité mensuelle de l'année 2026
MATCH ()-[e:A_EMPRUNTE]->()
WHERE e.date_emprunt >= date('2026-01-01')
RETURN e.date_emprunt.month AS mois, count(e) AS nb_emprunts
ORDER BY mois;

// @titre: Q14 - Adhérents inactifs depuis plus d'un an (relance)
MATCH (a:Adherent)
OPTIONAL MATCH (a)-[e:A_EMPRUNTE]->()
WITH a, max(e.date_emprunt) AS dernier_emprunt
WHERE dernier_emprunt IS NULL OR dernier_emprunt < $aujourdhui - duration({years: 1})
RETURN a.type AS type, count(a) AS adherents_inactifs
ORDER BY adherents_inactifs DESC;

// ---------------- D. Requêtes propres au graphe -----------------------

// @titre: Q15 - Recommandation collaborative : ce que lisent les lecteurs aux goûts proches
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
ORDER BY score DESC, lecteurs_proches DESC LIMIT 10;

// @titre: Q16 - Recommandation par contenu : mêmes auteurs ou même catégorie que les livres aimés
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
ORDER BY force DESC, note_moyenne DESC LIMIT 10;

// @titre: Q17 - "Les lecteurs de ce livre ont aussi emprunté..."
MATCH (l:Livre {id_livre: 'L0019'})<-[:EXEMPLAIRE_DE]-()<-[:A_EMPRUNTE]-(lecteur:Adherent)
MATCH (lecteur)-[:A_EMPRUNTE]->()-[:EXEMPLAIRE_DE]->(autre:Livre)
WHERE autre <> l
RETURN autre.titre AS aussi_emprunte, count(DISTINCT lecteur) AS lecteurs_communs
ORDER BY lecteurs_communs DESC LIMIT 10;

// @titre: Q18 - Plus court chemin entre deux auteurs (via livres et lecteurs)
MATCH (a1:Auteur {id_auteur: 'A001'}), (a2:Auteur {id_auteur: 'A021'})
MATCH p = shortestPath((a1)-[:A_ECRIT|EXEMPLAIRE_DE|A_EMPRUNTE*..10]-(a2))
RETURN length(p) AS longueur, p AS chemin;

// @titre: Q19 - Réseau de co-écriture : auteurs ayant le plus de co-auteurs distincts
MATCH (a:Auteur)-[:A_ECRIT]->(:Livre)<-[:A_ECRIT]-(co:Auteur)
RETURN a.prenom + ' ' + a.nom AS auteur, count(DISTINCT co) AS nb_co_auteurs
ORDER BY nb_co_auteurs DESC, auteur LIMIT 10;

// @titre: Q20 - Arborescence des catégories (parcours à profondeur variable)
MATCH p = (feuille:Categorie)-[:SOUS_CATEGORIE_DE*]->(racine:Categorie)
WHERE NOT (racine)-[:SOUS_CATEGORIE_DE]->() AND NOT ()-[:SOUS_CATEGORIE_DE]->(feuille)
RETURN racine.nom AS domaine, length(p) AS profondeur,
       reduce(s = '', n IN reverse(nodes(p)) | s + CASE s WHEN '' THEN '' ELSE ' > ' END + n.nom) AS chemin
ORDER BY domaine, chemin;
