"""
Figures du rapport (PNG haute résolution) générées depuis la base Neo4j.
Usage : python scripts/figures.py   ->  rapport/figures/*.png
"""
from __future__ import annotations

import re
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
from matplotlib.patches import FancyArrowPatch  # noqa: E402
from neo4j import GraphDatabase  # noqa: E402

from executer_cypher import AUTH, PARAMS, URI  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
FIG = RACINE / "rapport" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

# Palette catégorielle validée (ordre fixe), encres de texte
COUL = {"Adherent": "#257de0", "Exemplaire": "#f47230", "Livre": "#00b894",
        "Auteur": "#f2a600", "Categorie": "#ee7fac", "Editeur": "#008a17",
        "Site": "#6a4ce2"}
ENCRE, ENCRE2, GRILLE, BARRE = "#191919", "#666666", "#e6e6e6", "#1f3864"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "axes.edgecolor": GRILLE, "axes.labelcolor": ENCRE2,
                     "xtick.color": ENCRE2, "ytick.color": ENCRE2,
                     "axes.spines.top": False, "axes.spines.right": False})


def texte_sur(coul: str) -> str:
    return "#0b0b0b" if coul == "#f2a600" else "#ffffff"


# --------------------------------------------------------------------------
def _bord(c, autre, w, h):
    """Point du bord du rectangle centré en c (w x h) dans la direction de 'autre'."""
    dx, dy = autre[0] - c[0], autre[1] - c[1]
    k = min((w / 2) / abs(dx) if dx else 1e9, (h / 2) / abs(dy) if dy else 1e9)
    return c[0] + dx * k, c[1] + dy * k


def modele() -> None:
    from matplotlib.patches import FancyBboxPatch
    W, H = 4.8, 2.1
    pos = {"Adherent": (0, 4.2), "Exemplaire": (7, 4.2), "Livre": (15, 4.2),
           "Auteur": (21.5, 7.4), "Categorie": (21.5, 1.0), "Editeur": (15, -0.6),
           "Site": (3.5, -0.6)}
    props = {
        "Adherent": "id_adherent, email (uniques)\nnom, prénom, type, ville\nquota, durée de prêt\n+ :Etudiant|:Enseignant|:Externe",
        "Exemplaire": "code (unique)\nétat\ndate_acquisition",
        "Livre": "id_livre (unique)\ntitre (index plein texte)\nannée, langue, nb_pages",
        "Auteur": "id_auteur (unique)\nnom, prénom, nationalité\n[année de naissance]",
        "Categorie": "id_categorie (unique)\nnom",
        "Editeur": "id_editeur (unique)\nnom, pays",
        "Site": "id_site (unique)\nnom, ville",
    }
    rels = [  # source, cible, libellé, courbure, position du libellé
        ("Adherent", "Exemplaire", "A_EMPRUNTE\n{id_emprunt, date_emprunt,\ndate_retour_prevue, date_retour, statut}", 0.0, (4.4, 5.85)),
        ("Exemplaire", "Livre", "EXEMPLAIRE_DE", 0.0, (11.0, 4.55)),
        ("Auteur", "Livre", "A_ECRIT {ordre}", 0.0, (18.0, 6.35)),
        ("Livre", "Categorie", "APPARTIENT_A", 0.0, (18.0, 2.25)),
        ("Livre", "Editeur", "PUBLIE_PAR", 0.0, (16.1, 1.8)),
        ("Exemplaire", "Site", "SITUE_A", 0.0, (4.6, 2.05)),
        ("Adherent", "Livre", "A_RESERVE {date_reservation, statut}", -0.38, (7.5, 8.1)),
        ("Adherent", "Livre", "A_NOTE {note, date_avis}", 0.30, (11.2, 1.55)),
    ]
    fig, ax = plt.subplots(figsize=(14, 7.6), dpi=200)
    ax.set_xlim(-2.6, 26.0)
    ax.set_ylim(-2.2, 9.0)
    ax.set_aspect("equal")
    ax.axis("off")
    for src, dst, lab, rad, (lx, ly) in rels:
        if rad:   # arcs : départ / arrivée au milieu du bord haut (rad<0) ou bas (rad>0)
            dy = H / 2 if rad < 0 else -H / 2
            a, b = (pos[src][0], pos[src][1] + dy), (pos[dst][0], pos[dst][1] + dy)
        else:
            a, b = _bord(pos[src], pos[dst], W, H), _bord(pos[dst], pos[src], W, H)
        ax.add_patch(FancyArrowPatch(a, b, connectionstyle=f"arc3,rad={rad}", arrowstyle="-|>",
                                     mutation_scale=16, lw=1.5, color="#8a8a8a", zorder=1))
        ax.text(lx, ly, lab, ha="center", va="center", fontsize=8.2, color=ENCRE,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none"), zorder=3)
    x, y = pos["Categorie"]
    ax.add_patch(FancyArrowPatch((x + W / 2, y + 0.4), (x + W / 2, y - 0.4),
                                 connectionstyle="arc3,rad=-1.4", arrowstyle="-|>",
                                 mutation_scale=14, lw=1.5, color="#8a8a8a", zorder=1))
    ax.text(x + W / 2 + 0.6, y - 0.9, "SOUS_CATEGORIE_DE\n(hiérarchie)", fontsize=8.2,
            color=ENCRE, ha="left", va="center")
    for n, (x, y) in pos.items():
        ax.add_patch(FancyBboxPatch((x - W / 2, y - H / 2), W, H, boxstyle="round,pad=0,rounding_size=0.25",
                                    fc="white", ec=COUL[n], lw=1.8, zorder=4))
        ax.add_patch(FancyBboxPatch((x - W / 2, y + H / 2 - 0.55), W, 0.55,
                                    boxstyle="round,pad=0,rounding_size=0.25",
                                    fc=COUL[n], ec=COUL[n], lw=1.8, zorder=5))
        ax.text(x, y + H / 2 - 0.28, ":" + n, ha="center", va="center", fontsize=10,
                fontweight="bold", color=texte_sur(COUL[n]), zorder=6)
        ax.text(x, y - 0.28, props[n], ha="center", va="center", fontsize=7.3,
                color=ENCRE2, zorder=6, linespacing=1.3)
    ax.set_title("Modèle de graphe de propriétés de la base « Bibliothèque »",
                 fontsize=13, color=ENCRE, loc="left", pad=6)
    fig.savefig(FIG / "modele_graphe.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def voisinage(session) -> None:
    rows = session.run("""
        MATCH (l:Livre {id_livre: 'L0016'})
        CALL (l) {
          MATCH (l)-[r:APPARTIENT_A|PUBLIE_PAR]->(n) RETURN l AS a, type(r) AS t, n AS b
          UNION MATCH (n)-[r:A_ECRIT]->(l) RETURN n AS a, type(r) AS t, l AS b
          UNION MATCH (ex)-[r:EXEMPLAIRE_DE]->(l) RETURN ex AS a, type(r) AS t, l AS b
          UNION MATCH (l)<-[:EXEMPLAIRE_DE]-(ex)-[r:SITUE_A]->(s) RETURN ex AS a, type(r) AS t, s AS b
          UNION MATCH (l)<-[:EXEMPLAIRE_DE]-(ex)<-[r:A_EMPRUNTE {statut: 'EN_COURS'}]-(ad)
                RETURN ad AS a, type(r) AS t, ex AS b
          UNION MATCH (l)-[:APPARTIENT_A]->(c)-[r:SOUS_CATEGORIE_DE]->(p) RETURN c AS a, type(r) AS t, p AS b
        }
        RETURN a, t, b""").values()
    G = nx.DiGraph()

    def nom(n):
        lab = [x for x in n.labels if x in COUL][0]
        p = dict(n)
        txt = (p.get("titre") or (f"{p['prenom']} {p['nom']}" if p.get("prenom") else None)
               or p.get("code") or p.get("nom"))
        if lab == "Adherent":
            txt = f"{p['id_adherent']}\n({p['type']})"
        if lab == "Auteur":
            txt = txt.replace(" ", "\n", 1)
        if lab == "Livre":
            txt = "Introduction\nto Algorithms"
        if lab == "Site":
            txt = textwrap.fill(txt, 12)
        return n.element_id, lab, txt
    for a, t, b in rows:
        ia, la, ta = nom(a)
        ib, lb, tb = nom(b)
        G.add_node(ia, lab=la, txt=ta)
        G.add_node(ib, lab=lb, txt=tb)
        G.add_edge(ia, ib, t=t)
    pos = nx.kamada_kawai_layout(G.to_undirected())
    fig, ax = plt.subplots(figsize=(12, 9), dpi=200)
    ax.axis("off")
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#9a9a9a", width=1.3, arrows=True,
                           arrowsize=12, node_size=2700)
    nx.draw_networkx_edge_labels(G, pos, ax=ax, edge_labels=nx.get_edge_attributes(G, "t"),
                                 font_size=6.5, font_color=ENCRE2, bbox=dict(fc="white", ec="none", pad=0.5))
    for lab, coul in COUL.items():
        noeuds = [n for n, d in G.nodes(data=True) if d["lab"] == lab]
        if noeuds:
            nx.draw_networkx_nodes(G, pos, nodelist=noeuds, node_color=coul, node_size=2700,
                                   edgecolors="white", linewidths=2, ax=ax, label=lab)
            nx.draw_networkx_labels(G, pos, labels={n: G.nodes[n]["txt"] for n in noeuds},
                                    font_size=6.2, font_color=texte_sur(coul), ax=ax)
    ax.legend(loc="lower left", frameon=False, fontsize=8.5, markerscale=0.35,
              labelcolor=ENCRE2)
    ax.set_title("Voisinage du livre « Introduction to Algorithms » dans le graphe",
                 fontsize=13, color=ENCRE, loc="left")
    fig.savefig(FIG / "voisinage_livre.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def emprunts_mensuels(session) -> None:
    rows = session.run("""
        MATCH ()-[e:A_EMPRUNTE]->()
        WITH date({year: e.date_emprunt.year, month: e.date_emprunt.month, day: 1}) AS m, count(*) AS n
        RETURN m, n ORDER BY m""").values()
    xs = [r[0].to_native() for r in rows][:-1]       # décembre 2026 incomplet (9 jours)
    ys = [r[1] for r in rows][:-1]
    fig, ax = plt.subplots(figsize=(10, 3.6), dpi=200)
    ax.plot(xs, ys, color=BARRE, lw=2)
    ax.grid(axis="y", color=GRILLE, lw=0.8)
    ax.set_ylabel("emprunts par mois")
    ax.set_ylim(0, max(ys) * 1.15)
    ax.set_title("Emprunts mensuels, janvier 2024 – novembre 2026", fontsize=12, color=ENCRE, loc="left")
    i = ys.index(max(ys))
    ax.annotate(f"{ys[i]}", (xs[i], ys[i]), textcoords="offset points", xytext=(0, 6),
                ha="center", fontsize=8, color=ENCRE)
    fig.savefig(FIG / "emprunts_mensuels.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def retards(session) -> None:
    rows = session.run("""
        MATCH (a:Adherent)-[e:A_EMPRUNTE]->()
        WITH a.type AS type, CASE WHEN coalesce(e.date_retour, $aujourdhui) > e.date_retour_prevue
                                  THEN 1 ELSE 0 END AS r
        RETURN type, 100.0 * avg(r) AS taux ORDER BY taux DESC""", PARAMS).values()
    fig, ax = plt.subplots(figsize=(7, 2.6), dpi=200)
    ax.barh([r[0] for r in rows][::-1], [r[1] for r in rows][::-1], color=BARRE, height=0.55)
    for y, (t, v) in enumerate(rows[::-1]):
        ax.text(v + 0.4, y, f"{v:.1f} %", va="center", fontsize=9, color=ENCRE)
    ax.set_xlabel("part des emprunts rendus (ou dus) en retard, en %")
    ax.grid(axis="x", color=GRILLE, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_title("Taux de retard par type d'adhérent", fontsize=12, color=ENCRE, loc="left")
    fig.savefig(FIG / "retards_par_type.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def temps_requetes() -> None:
    md = (RACINE / "resultats" / "05_tests.md").read_text(encoding="utf-8")
    pts = re.findall(r"\| (Q\d+) - [^|]+\| ([\d.]+) ms \|", md)
    noms = [p[0] for p in pts][::-1]
    vals = [float(p[1]) for p in pts][::-1]
    fig, ax = plt.subplots(figsize=(7, 5.2), dpi=200)
    ax.barh(noms, vals, color=BARRE, height=0.6)
    for y, v in enumerate(vals):
        ax.text(v + 1, y, f"{v:.0f}", va="center", fontsize=7.5, color=ENCRE2)
    ax.set_xlabel("temps de réponse médian (ms), 20 exécutions")
    ax.grid(axis="x", color=GRILLE, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_title("Temps de réponse des 20 requêtes métier", fontsize=12, color=ENCRE, loc="left")
    fig.savefig(FIG / "temps_requetes.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def architecture() -> None:
    fig, ax = plt.subplots(figsize=(13, 3.6), dpi=200)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 3.6)
    ax.axis("off")
    blocs = [
        (0.2, "Générateur Python\n(données simulées)", "CSV"),
        (2.75, "Neo4j 5.26\nbase opérationnelle\n(LOAD CSV, Cypher)", "graphe"),
        (5.3, "Export Python\n(driver Bolt)\ndénormalisation", "TSV"),
        (7.85, "Stockage fichiers\n(HDFS dans un\ncluster réel)", "fichiers"),
        (10.4, "Apache Hive 4\ntables externes,\nORC partitionné, HiveQL", "analyses"),
    ]
    for x, txt, _ in blocs:
        ax.add_patch(plt.Rectangle((x, 1.0), 2.3, 1.6, fc="#f4f6fa", ec="#1f3864", lw=1.4))
        ax.text(x + 1.15, 1.8, txt, ha="center", va="center", fontsize=9, color=ENCRE)
    for i in range(len(blocs) - 1):
        x = blocs[i][0] + 2.3
        ax.annotate("", (blocs[i + 1][0], 1.8), (x, 1.8),
                    arrowprops=dict(arrowstyle="-|>", color="#8a8a8a", lw=1.5))
    ax.text(3.9, 0.55, "requêtes temps réel : prêts, recherche, recommandations",
            ha="center", fontsize=8.5, color=ENCRE2)
    ax.text(11.55, 0.55, "analyses massives sur l'historique", ha="center", fontsize=8.5, color=ENCRE2)
    ax.text(0.2, 3.25, "Architecture : Neo4j (OLTP orienté graphe) intégré à l'écosystème Hadoop / Hive (OLAP)",
            fontsize=12, color=ENCRE)
    fig.savefig(FIG / "architecture.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    modele()
    architecture()
    with GraphDatabase.driver(URI, auth=AUTH) as d, d.session() as s:
        voisinage(s)
        emprunts_mensuels(s)
        retards(s)
    temps_requetes()
    print("\n".join(sorted(p.name for p in FIG.glob("*.png"))))
