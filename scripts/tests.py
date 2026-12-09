"""
Tests et évaluation de la base Neo4j "Bibliothèque".

1. Volumétrie       : le graphe contient exactement ce que contiennent les CSV.
2. Contraintes      : les doublons sont refusés par le SGBD.
3. Intégrité        : structure du graphe (chaque livre a un auteur, etc.).
4. Règles métier    : quotas, un exemplaire = un emprunt en cours, dates...
5. Fonctionnel      : la procédure d'emprunt (dans des transactions annulées).
6. Concurrence      : 8 emprunts simultanés du dernier exemplaire -> 1 seul gagnant.
7. Performance      : effet d'un index (PROFILE) et temps des requêtes métier.

Toutes les opérations d'écriture sont annulées (rollback) ou nettoyées : la base
est identique avant et après les tests.
Sortie : resultats/05_tests.md   Usage : python scripts/tests.py
"""
from __future__ import annotations

import csv
import statistics
import threading
import time
from datetime import date
from pathlib import Path

from neo4j import GraphDatabase
from neo4j.exceptions import ConstraintError, Neo4jError

from executer_cypher import AUTH, PARAMS, URI, decouper

RACINE = Path(__file__).resolve().parent.parent
IMPORT = RACINE / "donnees" / "import"
AUJ = PARAMS["aujourdhui"]

EMPRUNT = """
MATCH (a:Adherent {id_adherent: $adh}), (l:Livre {id_livre: $livre})
SET a._verrou = true REMOVE a._verrou
WITH a, l
MATCH (l)<-[:EXEMPLAIRE_DE]-(ex:Exemplaire)
SET ex._verrou = true REMOVE ex._verrou
WITH a, l, collect(ex) AS exemplaires
WHERE COUNT { (a)-[:A_EMPRUNTE {statut: 'EN_COURS'}]->() } < a.quota_emprunts
UNWIND exemplaires AS ex
WITH a, l, ex
WHERE ex.etat <> 'Hors service'
  AND NOT EXISTS { (ex)<-[:A_EMPRUNTE {statut: 'EN_COURS'}]-() }
WITH a, l, ex ORDER BY ex.code LIMIT 1
CREATE (a)-[e:A_EMPRUNTE {id_emprunt: $id, date_emprunt: $aujourdhui,
         date_retour_prevue: $aujourdhui + duration({days: a.duree_pret_jours}),
         statut: 'EN_COURS'}]->(ex)
RETURN ex.code AS exemplaire
"""

resultats: list[tuple[str, str, bool, str]] = []   # (famille, test, ok, détail)


def check(famille: str, nom: str, ok: bool, detail: str = "") -> None:
    resultats.append((famille, nom, ok, detail))
    print(f"[{'OK ' if ok else 'KO '}] {famille:<12} {nom} {('- ' + detail) if detail else ''}")


def nb_lignes(fichier: str) -> int:
    with open(IMPORT / fichier, encoding="utf-8") as f:
        return sum(1 for _ in f) - 1


def val(session, requete: str, **params):
    return session.run(requete, {**PARAMS, **params}).single()[0]


# ---------------------------------------------------------------------------
def tests_volumetrie(s) -> None:
    F = "Volumétrie"
    attendus = {"Site": "sites.csv", "Categorie": "categories.csv",
                "Editeur": "editeurs.csv", "Auteur": "auteurs.csv",
                "Livre": "livres.csv", "Exemplaire": "exemplaires.csv",
                "Adherent": "adherents.csv"}
    for label, fichier in attendus.items():
        n_csv, n_db = nb_lignes(fichier), val(s, f"MATCH (n:{label}) RETURN count(n)")
        check(F, f"{label} : {n_db} noeuds = {n_csv} lignes CSV", n_csv == n_db)
    rels = {"A_ECRIT": "ecrit.csv", "A_EMPRUNTE": "emprunts.csv", "A_NOTE": "notes.csv",
            "EXEMPLAIRE_DE": "exemplaires.csv", "SITUE_A": "exemplaires.csv",
            "APPARTIENT_A": "livres.csv", "PUBLIE_PAR": "livres.csv"}
    for typ, fichier in rels.items():
        n_csv, n_db = nb_lignes(fichier), val(s, f"MATCH ()-[r:{typ}]->() RETURN count(r)")
        check(F, f"{typ} : {n_db} relations = {n_csv} lignes CSV", n_csv == n_db)
    with open(IMPORT / "reservations.csv", encoding="utf-8") as f:
        distinctes = {(r["id_adherent"], r["id_livre"], r["date_reservation"])
                      for r in csv.DictReader(f)}
    n_db = val(s, "MATCH ()-[r:A_RESERVE]->() RETURN count(r)")
    check(F, f"A_RESERVE : {n_db} relations = {len(distinctes)} réservations distinctes",
          n_db == len(distinctes), f"{nb_lignes('reservations.csv') - len(distinctes)} doublon(s) CSV fusionné(s) par MERGE")
    with open(IMPORT / "categories.csv", encoding="utf-8") as f:
        n_csv = sum(1 for r in csv.DictReader(f) if r["id_parent"])
    n_db = val(s, "MATCH ()-[r:SOUS_CATEGORIE_DE]->() RETURN count(r)")
    check(F, f"SOUS_CATEGORIE_DE : {n_db} relations = {n_csv} catégories ayant un parent",
          n_csv == n_db)


def tests_contraintes(s) -> None:
    F = "Contraintes"
    cas = [
        ("Livre en double (id_livre L0001)", "CREATE (:Livre {id_livre: 'L0001', titre: 'Doublon'})"),
        ("Adhérent avec un email déjà utilisé",
         "MATCH (a:Adherent {id_adherent: 'AD0001'}) CREATE (:Adherent {id_adherent: 'AD9999', email: a.email})"),
        ("Exemplaire en double (code)",
         "MATCH (e:Exemplaire) WITH e LIMIT 1 CREATE (:Exemplaire {code: e.code})"),
        ("Emprunt en double (id_emprunt sur une relation)",
         "MATCH (a:Adherent {id_adherent: 'AD0002'}), (e:Exemplaire {code: 'EX-0001-01'}) "
         "CREATE (a)-[:A_EMPRUNTE {id_emprunt: 'EMP000001'}]->(e)"),
    ]
    for nom, requete in cas:
        try:
            s.run(requete).consume()
            check(F, f"{nom} : refusé", False, "aucune erreur levée")
        except ConstraintError as e:
            check(F, f"{nom} : refusé", True, e.code.split(".")[-1])


def tests_integrite(s) -> None:
    F = "Intégrité"
    regles = [
        ("Chaque livre a au moins un auteur",
         "MATCH (l:Livre) WHERE NOT (l)<-[:A_ECRIT]-() RETURN count(l)"),
        ("Chaque livre a exactement une catégorie",
         "MATCH (l:Livre) WHERE COUNT { (l)-[:APPARTIENT_A]->() } <> 1 RETURN count(l)"),
        ("Chaque livre a exactement un éditeur",
         "MATCH (l:Livre) WHERE COUNT { (l)-[:PUBLIE_PAR]->() } <> 1 RETURN count(l)"),
        ("Chaque exemplaire appartient à un seul livre",
         "MATCH (e:Exemplaire) WHERE COUNT { (e)-[:EXEMPLAIRE_DE]->() } <> 1 RETURN count(e)"),
        ("Chaque exemplaire est situé dans un seul site",
         "MATCH (e:Exemplaire) WHERE COUNT { (e)-[:SITUE_A]->() } <> 1 RETURN count(e)"),
        ("Chaque livre possède au moins un exemplaire",
         "MATCH (l:Livre) WHERE NOT (l)<-[:EXEMPLAIRE_DE]-() RETURN count(l)"),
        ("La hiérarchie des catégories est sans cycle",
         "MATCH (c:Categorie) WHERE (c)-[:SOUS_CATEGORIE_DE*1..10]->(c) RETURN count(c)"),
        ("Chaque catégorie remonte à un domaine racine",
         "MATCH (c:Categorie) WHERE NOT EXISTS { (c)-[:SOUS_CATEGORIE_DE*0..]->(r) "
         "WHERE NOT (r)-[:SOUS_CATEGORIE_DE]->() } RETURN count(c)"),
        ("Chaque adhérent a un label de type cohérent",
         "MATCH (a:Adherent) WHERE NOT a.type IN labels(a) RETURN count(a)"),
        ("Aucune propriété obligatoire manquante (titre, nom, email)",
         "MATCH (n) WHERE (n:Livre AND n.titre IS NULL) OR (n:Auteur AND n.nom IS NULL) "
         "OR (n:Adherent AND n.email IS NULL) RETURN count(n)"),
    ]
    for nom, requete in regles:
        n = val(s, requete)
        check(F, nom, n == 0, f"{n} anomalie(s)")


def tests_regles_metier(s) -> None:
    F = "Règles métier"
    regles = [
        ("Un exemplaire n'a jamais plus d'un emprunt en cours",
         "MATCH (e:Exemplaire) WHERE COUNT { (e)<-[:A_EMPRUNTE {statut: 'EN_COURS'}]-() } > 1 "
         "RETURN count(e)"),
        ("Aucun adhérent ne dépasse son quota d'emprunts simultanés",
         "MATCH (a:Adherent) WHERE COUNT { (a)-[:A_EMPRUNTE {statut: 'EN_COURS'}]->() } "
         "> a.quota_emprunts RETURN count(a)"),
        ("Statut cohérent avec la date de retour",
         "MATCH ()-[e:A_EMPRUNTE]->() WHERE (e.statut = 'EN_COURS') <> (e.date_retour IS NULL) "
         "RETURN count(e)"),
        ("Date de retour postérieure à la date d'emprunt",
         "MATCH ()-[e:A_EMPRUNTE]->() WHERE e.date_retour < e.date_emprunt RETURN count(e)"),
        ("Date de retour prévue = date d'emprunt + durée de prêt du type d'adhérent",
         "MATCH (a)-[e:A_EMPRUNTE]->() WHERE e.date_retour_prevue <> "
         "e.date_emprunt + duration({days: a.duree_pret_jours}) RETURN count(e)"),
        ("Aucun emprunt daté après la date de référence",
         "MATCH ()-[e:A_EMPRUNTE]->() WHERE e.date_emprunt > $aujourdhui RETURN count(e)"),
        ("Pas de chevauchement de deux emprunts sur un même exemplaire",
         "MATCH (e:Exemplaire)<-[p:A_EMPRUNTE]-() WITH e, p ORDER BY p.date_emprunt "
         "WITH e, collect(p) AS ps UNWIND range(0, size(ps) - 2) AS i "
         "WITH ps[i] AS p1, ps[i + 1] AS p2 "
         "WHERE p1.date_retour IS NULL OR p2.date_emprunt <= p1.date_retour RETURN count(*)"),
        ("Une adhésion précède toujours les emprunts",
         "MATCH (a:Adherent)-[e:A_EMPRUNTE]->() WHERE e.date_emprunt < a.date_inscription "
         "RETURN count(e)"),
        ("Les notes sont comprises entre 1 et 5",
         "MATCH ()-[n:A_NOTE]->() WHERE NOT n.note IN range(1, 5) RETURN count(n)"),
        ("Au plus un avis par adhérent et par livre",
         "MATCH (a)-[n:A_NOTE]->(l) WITH a, l, count(n) AS c WHERE c > 1 RETURN count(*)"),
    ]
    for nom, requete in regles:
        n = val(s, requete)
        check(F, nom, n == 0, f"{n} anomalie(s)")


def creer_fixture(tx, nb_exemplaires: int, nb_adherents: int) -> None:
    tx.run("""
        CREATE (l:Livre {id_livre: 'LTEST', titre: 'Livre de test'})
        WITH l UNWIND range(1, $n) AS i
        CREATE (:Exemplaire {code: 'EX-TEST-' + i, etat: 'Bon'})-[:EXEMPLAIRE_DE]->(l)
    """, n=nb_exemplaires).consume()
    tx.run("""
        UNWIND range(1, $n) AS i
        CREATE (:Adherent:Externe {id_adherent: 'ADTEST' + i, email: 'test' + i + '@mail.example',
                type: 'Externe', quota_emprunts: 3, duree_pret_jours: 14})
    """, n=nb_adherents).consume()


def tests_fonctionnels(driver) -> None:
    F = "Fonctionnel"
    with driver.session() as s:
        # 1) emprunt nominal
        tx = s.begin_transaction()
        creer_fixture(tx, 2, 1)
        r = tx.run(EMPRUNT, adh="ADTEST1", livre="LTEST", id="EMPTEST1", **PARAMS).data()
        prevu = tx.run("MATCH ()-[e:A_EMPRUNTE {id_emprunt:'EMPTEST1'}]->() "
                       "RETURN e.date_retour_prevue AS d").single()["d"]
        check(F, "Emprunt nominal : un exemplaire libre est attribué", len(r) == 1,
              f"exemplaire {r[0]['exemplaire'] if r else '-'}, retour prévu {prevu}")
        check(F, "Durée de prêt Externe = 14 jours", prevu.to_native() == date(2026, 12, 23))
        # 2) deuxième emprunt -> 2e exemplaire ; troisième -> refus (plus d'exemplaire)
        r2 = tx.run(EMPRUNT, adh="ADTEST1", livre="LTEST", id="EMPTEST2", **PARAMS).data()
        r3 = tx.run(EMPRUNT, adh="ADTEST1", livre="LTEST", id="EMPTEST3", **PARAMS).data()
        check(F, "Plus aucun exemplaire libre : emprunt refusé",
              len(r2) == 1 and len(r3) == 0, f"2e emprunt={len(r2)}, 3e emprunt={len(r3)}")
        tx.rollback()

        # 3) quota atteint : 3 emprunts en cours pour un Externe -> 4e refusé
        tx = s.begin_transaction()
        creer_fixture(tx, 5, 1)
        oks = [len(tx.run(EMPRUNT, adh="ADTEST1", livre="LTEST", id=f"EMPTQ{i}", **PARAMS).data())
               for i in range(4)]
        check(F, "Quota Externe (3) : le 4e emprunt simultané est refusé", oks == [1, 1, 1, 0],
              f"résultats successifs {oks}")
        # 4) retour puis nouvel emprunt possible
        tx.run("MATCH ()-[e:A_EMPRUNTE {id_emprunt:'EMPTQ0'}]->() "
               "SET e.statut = 'RENDU', e.date_retour = $aujourdhui", PARAMS).consume()
        r = tx.run(EMPRUNT, adh="ADTEST1", livre="LTEST", id="EMPTQ9", **PARAMS).data()
        check(F, "Après un retour, l'adhérent peut emprunter à nouveau", len(r) == 1)
        tx.rollback()

        # 5) exemplaire hors service jamais attribué
        tx = s.begin_transaction()
        creer_fixture(tx, 1, 1)
        tx.run("MATCH (e:Exemplaire {code:'EX-TEST-1'}) SET e.etat = 'Hors service'").consume()
        r = tx.run(EMPRUNT, adh="ADTEST1", livre="LTEST", id="EMPTHS", **PARAMS).data()
        check(F, "Un exemplaire hors service n'est jamais prêté", len(r) == 0)
        tx.rollback()

        # 6) atomicité : une transaction en erreur n'écrit rien
        avant = val(s, "MATCH ()-[e:A_EMPRUNTE]->() RETURN count(e)")
        try:
            with s.begin_transaction() as tx:
                tx.run("MATCH (a:Adherent {id_adherent:'AD0001'}), (e:Exemplaire {code:'EX-0001-01'}) "
                       "CREATE (a)-[:A_EMPRUNTE {id_emprunt:'EMPATOM', statut:'EN_COURS'}]->(e)").consume()
                tx.run("CREATE (:Livre {id_livre: 'L0001'})").consume()   # viole la contrainte
                tx.commit()
        except ConstraintError:
            pass
        apres = val(s, "MATCH ()-[e:A_EMPRUNTE]->() RETURN count(e)")
        check(F, "Atomicité (ACID) : une transaction en échec est entièrement annulée",
              avant == apres, f"emprunts avant={avant}, après={apres}")


def tests_concurrence(driver, requete: str = EMPRUNT) -> tuple[int, int]:
    F = "Concurrence"
    with driver.session() as s:
        s.execute_write(creer_fixture, 1, 8)            # 1 exemplaire, 8 adhérents
    gagnants, erreurs = [], []
    depart = threading.Barrier(8)

    def tenter(i: int) -> None:
        with driver.session() as s:
            depart.wait()
            try:
                r = s.execute_write(lambda tx: tx.run(
                    requete, adh=f"ADTEST{i}", livre="LTEST", id=f"EMPCONC{i}", **PARAMS).data())
                if r:
                    gagnants.append(i)
            except Neo4jError as e:
                erreurs.append(e.code)

    threads = [threading.Thread(target=tenter, args=(i,)) for i in range(1, 9)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    with driver.session() as s:
        en_cours = val(s, "MATCH (:Exemplaire {code:'EX-TEST-1'})<-[e:A_EMPRUNTE {statut:'EN_COURS'}]-() "
                          "RETURN count(e)")
        s.run("MATCH (n) WHERE n.id_livre = 'LTEST' OR n.code STARTS WITH 'EX-TEST' "
              "OR n.id_adherent STARTS WITH 'ADTEST' DETACH DELETE n").consume()
    if requete is EMPRUNT:
        check(F, "8 adhérents empruntent en même temps le dernier exemplaire : 1 seul réussit",
              len(gagnants) == 1 and en_cours == 1,
              f"gagnant(s)={len(gagnants)}, emprunts en cours sur l'exemplaire={en_cours}, "
              f"erreurs={len(erreurs)}")
    return len(gagnants), en_cours


def contre_epreuve_sans_verrou(driver, essais: int = 5) -> None:
    """Même scénario sans les verrous : montre la condition de course évitée."""
    sans = "\n".join(l for l in EMPRUNT.splitlines() if "_verrou" not in l)
    gagnants = [tests_concurrence(driver, sans)[0] for _ in range(essais)]
    perf.append(("Contre-épreuve : même scénario SANS verrou (5 essais)",
                 f"emprunts acceptés pour 1 seul exemplaire : {gagnants}"))
    print(f"[INFO] Concurrence  sans verrou : emprunts acceptés par essai = {gagnants}")


def profile(s, requete: str, **params):
    plan = s.run("PROFILE " + requete, params).consume().profile

    def total(p):
        return p.get("dbHits", 0) + sum(total(c) for c in p.get("children", []))

    def ops(p):
        return [p["operatorType"].split("@")[0]] + [o for c in p.get("children", []) for o in ops(c)]
    return total(plan), ops(plan)


def chrono(s, requete: str, n: int = 20, **params) -> float:
    s.run(requete, {**PARAMS, **params}).consume()            # préchauffage / cache du plan
    mesures = []
    for _ in range(n):
        t0 = time.perf_counter()
        s.run(requete, {**PARAMS, **params}).consume()
        mesures.append((time.perf_counter() - t0) * 1000)
    return statistics.median(mesures)


perf: list[tuple[str, str]] = []


def tests_performance(driver) -> None:
    F = "Performance"
    q = "MATCH (l:Livre {titre: $t}) RETURN l.id_livre"
    with driver.session() as s:
        s.run("DROP INDEX livre_titre_test IF EXISTS").consume()
        hits_sans, ops_sans = profile(s, q, t="Le Petit Prince")
        t_sans = chrono(s, q, 50, t="Le Petit Prince")
        s.run("CREATE INDEX livre_titre_test FOR (l:Livre) ON (l.titre)").consume()
        s.run("CALL db.awaitIndexes(120)").consume()
        hits_avec, ops_avec = profile(s, q, t="Le Petit Prince")
        t_avec = chrono(s, q, 50, t="Le Petit Prince")
        s.run("DROP INDEX livre_titre_test").consume()
    check(F, "Un index réduit le coût d'une recherche par titre", hits_avec < hits_sans,
          f"sans index : {hits_sans} db hits ({ops_sans[-1]}), {t_sans:.2f} ms ; "
          f"avec index : {hits_avec} db hits ({ops_avec[-1]}), {t_avec:.2f} ms")
    perf.append(("Recherche par titre SANS index", f"{hits_sans} db hits — {t_sans:.2f} ms ({ops_sans[-1]})"))
    perf.append(("Recherche par titre AVEC index", f"{hits_avec} db hits — {t_avec:.2f} ms ({ops_avec[-1]})"))

    # temps médian des requêtes métier (20 exécutions chacune, plan en cache)
    requetes = dict(decouper((RACINE / "cypher" / "04_requetes.cypher").read_text(encoding="utf-8")))
    with driver.session() as s:
        for titre, requete in requetes.items():
            ms = chrono(s, requete, 20)
            perf.append((titre, f"{ms:.1f} ms"))
            check(F, f"{titre.split(' - ')[0]} répond en moins de 500 ms", ms < 500, f"médiane {ms:.1f} ms")


def ecrire_rapport() -> None:
    ok = sum(1 for r in resultats if r[2])
    md = ["# Résultats des tests (`scripts/tests.py`)\n",
          f"**{ok} / {len(resultats)} tests réussis** — date de référence {AUJ}\n",
          "| Famille | Test | Résultat | Détail |", "|---|---|---|---|"]
    md += [f"| {f} | {n} | {'OK' if o else 'ÉCHEC'} | {d} |" for f, n, o, d in resultats]
    md += ["\n## Mesures de performance (médiane, plan d'exécution en cache)\n",
           "| Mesure | Valeur |", "|---|---|"]
    md += [f"| {a} | {b} |" for a, b in perf]
    (RACINE / "resultats" / "05_tests.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\n{ok}/{len(resultats)} tests réussis -> resultats/05_tests.md")


def main() -> int:
    with GraphDatabase.driver(URI, auth=AUTH) as driver:
        with driver.session() as s:
            tests_volumetrie(s)
            tests_contraintes(s)
            tests_integrite(s)
            tests_regles_metier(s)
        tests_fonctionnels(driver)
        tests_concurrence(driver)
        tests_performance(driver)
        contre_epreuve_sans_verrou(driver)
    ecrire_rapport()
    return 0 if all(r[2] for r in resultats) else 1


if __name__ == "__main__":
    raise SystemExit(main())
