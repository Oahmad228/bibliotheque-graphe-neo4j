"""
Intégration dans l'écosystème Big Data : export Neo4j -> fichiers plats -> Hive.

Neo4j est la base opérationnelle (prêts, recherche, recommandations).
Pour les analyses massives sur l'historique, on dénormalise le graphe en
tables plates (TSV) que Hive expose comme tables externes, exactement comme
des fichiers déposés dans HDFS. On exporte aussi des indicateurs calculés
grâce au graphe (lecteurs distincts, livres "voisins" co-empruntés) que Hive
pourra croiser avec les données de prêt.

Usage : python scripts/exporter_vers_hive.py
Sortie : bigdata/export/<table>/<table>.tsv (sans en-tête, séparateur tabulation)
"""
from __future__ import annotations

from pathlib import Path

from neo4j import GraphDatabase

from executer_cypher import AUTH, PARAMS, URI

SORTIE = Path(__file__).resolve().parent.parent / "bigdata" / "export"

EXPORTS = {
    # Table de faits : un emprunt par ligne, avec tout son contexte (dénormalisé)
    "emprunts": """
        MATCH (a:Adherent)-[e:A_EMPRUNTE]->(ex:Exemplaire)-[:EXEMPLAIRE_DE]->(l:Livre),
              (ex)-[:SITUE_A]->(s:Site),
              (l)-[:APPARTIENT_A]->(c:Categorie)-[:SOUS_CATEGORIE_DE*0..]->(d:Categorie)
        WHERE NOT (d)-[:SOUS_CATEGORIE_DE]->()
        RETURN e.id_emprunt, toString(e.date_emprunt), e.date_emprunt.year, e.date_emprunt.month,
               a.id_adherent, a.type, a.ville, l.id_livre, d.nom, c.nom, l.langue,
               s.id_site, s.nom, s.ville,
               CASE WHEN e.date_retour IS NULL THEN null
                    ELSE duration.inDays(e.date_emprunt, e.date_retour).days END,
               CASE WHEN coalesce(e.date_retour, $aujourdhui) > e.date_retour_prevue
                    THEN duration.inDays(e.date_retour_prevue, coalesce(e.date_retour, $aujourdhui)).days
                    ELSE 0 END,
               e.statut
        ORDER BY e.id_emprunt""",
    # Dimension livre, enrichie d'indicateurs calculés par parcours du graphe
    "livres": """
        MATCH (l:Livre)-[:APPARTIENT_A]->(c:Categorie)-[:SOUS_CATEGORIE_DE*0..]->(d:Categorie),
              (l)-[:PUBLIE_PAR]->(ed:Editeur)
        WHERE NOT (d)-[:SOUS_CATEGORIE_DE]->()
        CALL (l) {
          OPTIONAL MATCH (l)<-[:EXEMPLAIRE_DE]-()<-[:A_EMPRUNTE]-(lecteur:Adherent)
          RETURN count(DISTINCT lecteur) AS lecteurs_distincts
        }
        CALL (l) {
          OPTIONAL MATCH (l)<-[:EXEMPLAIRE_DE]-()<-[:A_EMPRUNTE]-(:Adherent)
                         -[:A_EMPRUNTE]->()-[:EXEMPLAIRE_DE]->(voisin:Livre)
          WHERE voisin <> l
          RETURN count(DISTINCT voisin) AS livres_co_empruntes
        }
        RETURN l.id_livre, l.titre, l.annee_publication, l.langue, l.nb_pages, c.nom, d.nom,
               ed.nom, COUNT { (l)<-[:A_ECRIT]-() }, COUNT { (l)<-[:EXEMPLAIRE_DE]-() },
               lecteurs_distincts, livres_co_empruntes
        ORDER BY l.id_livre""",
    "notes": """
        MATCH (a:Adherent)-[n:A_NOTE]->(l:Livre)
        RETURN a.id_adherent, l.id_livre, n.note, toString(n.date_avis)
        ORDER BY a.id_adherent, l.id_livre""",
}


def nettoyer(v) -> str:
    if v is None:
        return "\\N"                       # valeur NULL pour Hive
    return str(v).replace("\t", " ").replace("\n", " ")


def main() -> None:
    with GraphDatabase.driver(URI, auth=AUTH) as driver, driver.session() as s:
        for table, requete in EXPORTS.items():
            dossier = SORTIE / table
            dossier.mkdir(parents=True, exist_ok=True)
            lignes = s.run(requete, PARAMS).values()
            with open(dossier / f"{table}.tsv", "w", encoding="utf-8", newline="\n") as f:
                for ligne in lignes:
                    f.write("\t".join(nettoyer(v) for v in ligne) + "\n")
            print(f"  {table:<10} {len(lignes):>7} lignes -> {dossier.relative_to(SORTIE.parent.parent)}")


if __name__ == "__main__":
    main()
