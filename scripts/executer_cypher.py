"""
Exécute un script Cypher instruction par instruction et enregistre, pour
chacune, la requête, le résultat (tableau) et le temps d'exécution dans
resultats/<script>.md (repris dans le rapport).

Convention des scripts : chaque instruction se termine par ';' en fin de
ligne et peut être précédée d'une ligne "// @titre: ..." qui lui donne un nom.
Le paramètre $aujourdhui vaut la date de référence du jeu de données
(2026-12-09) ; dans cypher-shell :  :param aujourdhui => date('2026-12-09')

Usage : python scripts/executer_cypher.py cypher/04_requetes.cypher [--quiet]
"""
from __future__ import annotations

import re
import sys
import time
from datetime import date
from pathlib import Path

from neo4j import GraphDatabase
from neo4j.exceptions import Neo4jError

URI, AUTH = "bolt://localhost:7687", ("neo4j", "biblio2026")
PARAMS = {"aujourdhui": date(2026, 12, 9)}
RACINE = Path(__file__).resolve().parent.parent
MAX_LIGNES = 25


def decouper(texte: str) -> list[tuple[str, str]]:
    """Retourne [(titre, requête)] à partir du texte d'un script."""
    blocs, courant, titre = [], [], ""
    for ligne in texte.splitlines():
        m = re.match(r"\s*//\s*@titre:\s*(.*)", ligne)
        if m and not any(l.strip() and not l.strip().startswith("//") for l in courant):
            titre, courant = m.group(1).strip(), []
            continue
        courant.append(ligne)
        if ligne.rstrip().endswith(";"):
            corps = "\n".join(l for l in courant if not l.strip().startswith("//")).strip()
            if corps.rstrip(";").strip():
                blocs.append((titre or f"Instruction {len(blocs) + 1}",
                              corps.rstrip().rstrip(";")))
            courant, titre = [], ""
    return blocs


def formater(valeur) -> str:
    if valeur is None:
        return "null"
    if isinstance(valeur, float):
        return f"{valeur:.2f}"
    if isinstance(valeur, list):
        return "[" + ", ".join(formater(v) for v in valeur) + "]"
    if hasattr(valeur, "iso_format"):
        return valeur.iso_format()
    if hasattr(valeur, "nodes") and hasattr(valeur, "relationships"):   # Path
        morceaux = []
        for i, n in enumerate(valeur.nodes):
            props = dict(n)
            nom = props.get("titre") or props.get("nom") or props.get("code") \
                or props.get("id_adherent")
            if props.get("prenom"):
                nom = f"{props['prenom']} {props['nom']}"
            morceaux.append(f"({':'.join(sorted(n.labels))} {nom})")
            if i < len(valeur.relationships):
                r = valeur.relationships[i]
                if r.start_node.element_id == n.element_id:
                    morceaux.append(f"-[:{r.type}]->")
                else:
                    morceaux.append(f"<-[:{r.type}]-")
        return "".join(morceaux)
    return str(valeur).replace("|", "\\|").replace("\n", " ")


def tableau_md(cles, lignes) -> str:
    if not cles:
        return "_(aucune colonne retournée)_"
    out = ["| " + " | ".join(cles) + " |", "|" + "---|" * len(cles)]
    for l in lignes[:MAX_LIGNES]:
        out.append("| " + " | ".join(formater(l[k]) for k in cles) + " |")
    if len(lignes) > MAX_LIGNES:
        out.append(f"\n_… {len(lignes) - MAX_LIGNES} lignes supplémentaires non affichées_")
    if not lignes:
        out.append("| " + " | ".join("—" for _ in cles) + " |")
    return "\n".join(out)


def compteurs(summary) -> str:
    c = summary.counters
    champs = ["nodes_created", "nodes_deleted", "relationships_created",
              "relationships_deleted", "properties_set", "labels_added",
              "constraints_added", "indexes_added"]
    morceaux = [f"{k}={getattr(c, k)}" for k in champs if getattr(c, k)]
    return ", ".join(morceaux)


def executer(fichier: Path, quiet: bool = False) -> bool:
    blocs = decouper(fichier.read_text(encoding="utf-8"))
    sortie = RACINE / "resultats" / (fichier.stem + ".md")
    sortie.parent.mkdir(exist_ok=True)
    md = [f"# Résultats de `{fichier.name}`\n",
          f"Date de référence : {PARAMS['aujourdhui']} — {len(blocs)} instructions\n"]
    tout_ok = True
    with GraphDatabase.driver(URI, auth=AUTH) as driver, driver.session() as session:
        for i, (titre, requete) in enumerate(blocs, 1):
            t0 = time.perf_counter()
            try:
                res = session.run(requete, PARAMS)
                lignes = list(res)
                cles = res.keys()
                summary = res.consume()
                duree = (time.perf_counter() - t0) * 1000
                corps = tableau_md(cles, lignes)
                stats = compteurs(summary)
                etat = f"{len(lignes)} ligne(s), {duree:.0f} ms" + (f" — {stats}" if stats else "")
            except Neo4jError as e:
                duree = (time.perf_counter() - t0) * 1000
                corps = f"**Erreur Neo4j** `{e.code}` : {e.message}"
                etat = "ERREUR"
                if "@attendu-erreur" not in requete and "attendue" not in titre.lower():
                    tout_ok = False
            md += [f"## {i}. {titre}\n", "```cypher", requete, "```\n",
                   f"_{etat}_\n", corps, ""]
            if not quiet:
                print(f"[{i:02d}] {titre[:70]:<70} {etat}")
    sortie.write_text("\n".join(md), encoding="utf-8")
    print(f"-> {sortie.relative_to(RACINE)}")
    return tout_ok


if __name__ == "__main__":
    ok = all(executer(Path(f).resolve(), "--quiet" in sys.argv)
             for f in sys.argv[1:] if not f.startswith("--"))
    sys.exit(0 if ok else 1)
