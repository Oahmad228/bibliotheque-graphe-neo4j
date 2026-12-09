"""
Génération du jeu de données du mini-projet "Réseau de bibliothèques" (Neo4j).

- Données synthétiques reproductibles (graine fixe) + un petit noyau d'oeuvres
  réelles (classiques et ouvrages de référence en informatique) pour que les
  exemples du rapport soient parlants.
- Le comportement des adhérents est simulé : chacun a des domaines préférés,
  les livres ont une popularité très inégale (loi de Pareto), un exemplaire ne
  peut pas être emprunté deux fois en même temps et chaque type d'adhérent a un
  quota d'emprunts simultanés.
- Sortie : fichiers CSV (UTF-8) dans donnees/import/, lus ensuite par LOAD CSV.

Usage : python scripts/generer_donnees.py
"""
from __future__ import annotations

import csv
import random
import unicodedata
from datetime import date, timedelta
from pathlib import Path

GRAINE = 2026
DATE_REFERENCE = date(2026, 12, 9)        # "aujourd'hui" pour toutes les requêtes
DEBUT_HISTORIQUE = date(2024, 1, 1)

NB_AUTEURS_SYNTH = 650
NB_LIVRES_SYNTH = 2500
NB_ADHERENTS = 2000
NB_DEMANDES_EMPRUNT = 52000

SORTIE = Path(__file__).resolve().parent.parent / "donnees" / "import"
rnd = random.Random(GRAINE)

# --------------------------------------------------------------------------
# Référentiels
# --------------------------------------------------------------------------
SITES = [
    ("S1", "Bibliothèque Centrale", "Rabat", 4),
    ("S2", "Annexe Sciences & Techniques", "Rabat", 3),
    ("S3", "Médiathèque Maarif", "Casablanca", 3),
    ("S4", "Annexe Lettres & Sciences Humaines", "Fès", 2),
    ("S5", "Médiathèque Gueliz", "Marrakech", 2),
    ("S6", "Point Lecture Agdal", "Rabat", 1),
]

# (id, nom, id_parent) - hiérarchie à profondeur variable
CATEGORIES = [
    ("C01", "Littérature", None),
    ("C02", "Roman", "C01"), ("C03", "Poésie", "C01"), ("C04", "Théâtre", "C01"),
    ("C05", "Littérature maghrébine", "C01"), ("C06", "Science-fiction", "C02"),
    ("C07", "Policier", "C02"),
    ("C10", "Sciences", None),
    ("C11", "Mathématiques", "C10"), ("C12", "Physique", "C10"),
    ("C13", "Biologie", "C10"), ("C14", "Chimie", "C10"),
    ("C20", "Informatique", None),
    ("C21", "Algorithmique", "C20"), ("C22", "Programmation", "C20"),
    ("C23", "Bases de données", "C20"), ("C24", "NoSQL", "C23"),
    ("C25", "Big Data", "C23"), ("C26", "Intelligence artificielle", "C20"),
    ("C27", "Réseaux", "C20"),
    ("C30", "Sciences humaines", None),
    ("C31", "Histoire", "C30"), ("C32", "Philosophie", "C30"),
    ("C33", "Sociologie", "C30"), ("C34", "Psychologie", "C30"),
    ("C40", "Économie & Gestion", None),
    ("C41", "Économie", "C40"), ("C42", "Management", "C40"),
    ("C43", "Finance", "C40"), ("C44", "Marketing", "C40"), ("C45", "Droit", "C40"),
    ("C50", "Jeunesse", None),
    ("C51", "Album", "C50"), ("C52", "Conte", "C50"), ("C53", "Bande dessinée", "C50"),
    ("C60", "Arts", None),
    ("C61", "Musique", "C60"), ("C62", "Cinéma", "C60"), ("C63", "Peinture", "C60"),
]
PARENT = {c: p for c, _, p in CATEGORIES}
FEUILLES = [c for c, _, _ in CATEGORIES if c not in {p for _, _, p in CATEGORIES if p}]


def domaine(cat: str) -> str:
    while PARENT[cat]:
        cat = PARENT[cat]
    return cat


DOMAINES = [c for c, _, p in CATEGORIES if p is None]

EDITEURS_REELS = [
    ("E01", "Gallimard", "France"), ("E02", "Le Livre de Poche", "France"),
    ("E03", "Seuil", "France"), ("E04", "Denoël", "France"),
    ("E05", "Albin Michel", "France"), ("E06", "Addison-Wesley", "États-Unis"),
    ("E07", "MIT Press", "États-Unis"), ("E08", "Prentice Hall", "États-Unis"),
    ("E09", "O'Reilly Media", "États-Unis"), ("E10", "Sindbad", "France"),
]
EDITEURS_SYNTH = [
    ("Éditions du Littoral", "Maroc"), ("Atlas Savoirs", "Maroc"),
    ("Presses de l'Océan", "Maroc"), ("Éditions Tensift", "Maroc"),
    ("Dunod Campus", "France"), ("Éditions Horizon", "France"),
    ("Presses Universitaires du Nord", "France"), ("Lumière & Papier", "Belgique"),
    ("Éditions Carthage", "Tunisie"), ("Maison du Sud", "Sénégal"),
    ("Éditions Saint-Laurent", "Canada"), ("TechBooks Press", "Royaume-Uni"),
    ("Éditions Zellige", "Maroc"), ("Plume d'Argan", "Maroc"),
    ("Éditions Méridien", "France"), ("Savoirs Partagés", "Suisse"),
]
EDITEURS = EDITEURS_REELS + [
    (f"E{11 + i:02d}", n, p) for i, (n, p) in enumerate(EDITEURS_SYNTH)
]

# Noyau d'oeuvres réelles : (id, titre, année 1re publication, langue, pages,
#                            catégorie, éditeur, [auteurs])
AUTEURS_REELS = {
    "A001": ("Hugo", "Victor", "Française", 1802),
    "A002": ("Camus", "Albert", "Française", 1913),
    "A003": ("de Saint-Exupéry", "Antoine", "Française", 1900),
    "A004": ("Orwell", "George", "Britannique", 1903),
    "A005": ("Chraïbi", "Driss", "Marocaine", 1926),
    "A006": ("Ben Jelloun", "Tahar", "Marocaine", 1944),
    "A007": ("Mahfouz", "Naguib", "Égyptienne", 1911),
    "A008": ("García Márquez", "Gabriel", "Colombienne", 1927),
    "A009": ("Slimani", "Leïla", "Franco-marocaine", 1981),
    "A010": ("Harari", "Yuval Noah", "Israélienne", 1976),
    "A011": ("Knuth", "Donald", "Américaine", 1938),
    "A012": ("Cormen", "Thomas H.", "Américaine", 1956),
    "A013": ("Leiserson", "Charles E.", "Américaine", 1953),
    "A014": ("Rivest", "Ronald L.", "Américaine", 1947),
    "A015": ("Stein", "Clifford", "Américaine", 1965),
    "A016": ("Kernighan", "Brian", "Canadienne", 1942),
    "A017": ("Ritchie", "Dennis", "Américaine", 1941),
    "A018": ("Goodfellow", "Ian", "Américaine", None),
    "A019": ("Bengio", "Yoshua", "Canadienne", 1964),
    "A020": ("Courville", "Aaron", "Canadienne", None),
    "A021": ("Kleppmann", "Martin", "Allemande", None),
    "A022": ("White", "Tom", "Britannique", None),
    "A023": ("Robinson", "Ian", "Britannique", None),
    "A024": ("Webber", "Jim", "Britannique", None),
    "A025": ("Eifrem", "Emil", "Suédoise", None),
    "A026": ("Ibn Khaldoun", "Abd al-Rahman", "Tunisienne", 1332),
}
LIVRES_REELS = [
    ("L0001", "Les Misérables", 1862, "fr", 1900, "C02", "E02", ["A001"]),
    ("L0002", "Notre-Dame de Paris", 1831, "fr", 940, "C02", "E02", ["A001"]),
    ("L0003", "L'Étranger", 1942, "fr", 185, "C02", "E01", ["A002"]),
    ("L0004", "La Peste", 1947, "fr", 352, "C02", "E01", ["A002"]),
    ("L0005", "Le Petit Prince", 1943, "fr", 120, "C52", "E01", ["A003"]),
    ("L0006", "1984", 1949, "fr", 400, "C06", "E01", ["A004"]),
    ("L0007", "La Ferme des animaux", 1945, "fr", 150, "C02", "E01", ["A004"]),
    ("L0008", "Le Passé simple", 1954, "fr", 280, "C05", "E04", ["A005"]),
    ("L0009", "La Nuit sacrée", 1987, "fr", 190, "C05", "E03", ["A006"]),
    ("L0010", "L'Enfant de sable", 1985, "fr", 210, "C05", "E03", ["A006"]),
    ("L0011", "Impasse des deux palais", 1956, "fr", 590, "C02", "E02", ["A007"]),
    ("L0012", "Cent ans de solitude", 1967, "fr", 460, "C02", "E03", ["A008"]),
    ("L0013", "Chanson douce", 2016, "fr", 240, "C02", "E01", ["A009"]),
    ("L0014", "Sapiens : une brève histoire de l'humanité", 2011, "fr", 512,
     "C31", "E05", ["A010"]),
    ("L0015", "The Art of Computer Programming, Vol. 1", 1968, "en", 672, "C21",
     "E06", ["A011"]),
    ("L0016", "Introduction to Algorithms", 1990, "en", 1312, "C21", "E07",
     ["A012", "A013", "A014", "A015"]),
    ("L0017", "The C Programming Language", 1978, "en", 272, "C22", "E08",
     ["A016", "A017"]),
    ("L0018", "Deep Learning", 2016, "en", 800, "C26", "E07",
     ["A018", "A019", "A020"]),
    ("L0019", "Designing Data-Intensive Applications", 2017, "en", 616, "C23",
     "E09", ["A021"]),
    ("L0020", "Hadoop: The Definitive Guide", 2009, "en", 756, "C25", "E09",
     ["A022"]),
    ("L0021", "Graph Databases", 2013, "en", 224, "C24", "E09",
     ["A023", "A024", "A025"]),
    ("L0022", "Al-Muqaddima (Discours sur l'histoire universelle)", 1377, "fr",
     1100, "C31", "E10", ["A026"]),
]

PRENOMS = """Youssef Amine Mehdi Omar Hamza Ayoub Anas Ilyas Othmane Zakaria Adam
Rayan Karim Nabil Hicham Said Rachid Khalid Mohamed Ahmed Ali Soufiane Yassine
Badr Walid Imane Salma Khadija Fatima Zahra Meryem Sara Hiba Aya Nada Ghita Kenza
Lina Rim Asmae Hajar Chaimae Oumaima Siham Nadia Leila Samira Fatoumata Aminata
Moussa Ibrahima Awa Mariam Jean Pierre Marie Claire Lucas Hugo Louis Emma Chloé
Julie Thomas Nicolas Camille Léa Manon Paul Antoine Sophie Isabelle""".split()
NOMS = ["El Amrani", "El Idrissi"] + """Alaoui Benali Bennani Berrada Chraibi Cherkaoui
Fassi Filali Guessous Haddad Jazouli Kabbaj Kettani Lahlou Lamrani Mansouri
Naciri Ouazzani Rami Saadi Sebti Slaoui Tazi Touimi Zniber Bouzid Amrani Benjelloun
Ouedraogo Diallo Traoré Sow Ndiaye Barry Keita Coulibaly Martin Bernard Dubois Durand
Lefebvre Moreau Laurent Simon Michel Garcia Rossi Müller Smith Brown Lopez Haddadi
Belkadi Ziani Mekki Tahiri Rifai Skalli Bekkali Hajji Bouchta Mernissi""".split()
NATIONALITES = (["Marocaine"] * 9 + ["Française"] * 5 + ["Algérienne", "Tunisienne",
                "Sénégalaise", "Burkinabè", "Belge", "Canadienne", "Américaine",
                "Britannique", "Espagnole", "Égyptienne", "Libanaise", "Ivoirienne"])

# Vocabulaire pour les titres synthétiques, par domaine
SUJETS = {
    "C01": ["la mémoire", "l'exil", "la mer", "la nuit", "Fès", "l'Atlas", "la médina",
            "l'oubli", "la pluie", "l'enfance", "Tanger", "la frontière", "l'hiver",
            "Mogador", "la poussière", "l'aube", "la caravane", "Essaouira"],
    "C10": ["l'algèbre linéaire", "la thermodynamique", "la génétique", "l'analyse",
            "les probabilités", "la mécanique quantique", "l'écologie", "l'optique",
            "la chimie organique", "la topologie", "les statistiques", "la biochimie"],
    "C20": ["Python", "Java", "Spark", "Hadoop", "Neo4j", "MongoDB", "SQL", "Kafka",
            "les réseaux de neurones", "les graphes", "Kubernetes", "le cloud",
            "la cybersécurité", "Linux", "les algorithmes", "Cassandra", "le NLP",
            "l'apprentissage automatique", "les microservices", "TCP/IP"],
    "C30": ["l'Empire almohade", "la Méditerranée", "la modernité", "la ville",
            "la conscience", "la mémoire collective", "le Maghreb", "la liberté",
            "l'identité", "les migrations", "l'Andalousie", "la Renaissance"],
    "C40": ["la finance islamique", "le marketing digital", "la stratégie",
            "le droit des affaires", "l'entrepreneuriat", "la comptabilité",
            "la gouvernance", "le commerce international", "la fiscalité",
            "la gestion de projet", "l'économie circulaire"],
    "C50": ["Petit Lion", "la tortue", "Nour", "le dragon de l'Atlas", "la lune",
            "Mimi la chatte", "le chameau bleu", "les étoiles", "Sami et Lina"],
    "C60": ["le malhoun", "le cinéma marocain", "Majorelle", "le jazz",
            "la musique gnaoua", "l'impressionnisme", "la photographie", "le zellige"],
}
MODELES = {
    "C01": ["{S} en héritage", "Le silence de {S}", "Les chemins de {S}",
            "Lettres de {S}", "Après {S}", "Une saison pour {S}", "Retour vers {S}"],
    "C10": ["Introduction à {S}", "Précis de {S}", "{S} : cours et exercices",
            "Fondements de {S}", "{S} pour l'ingénieur"],
    "C20": ["Maîtriser {S}", "{S} par la pratique", "Introduction à {S}",
            "{S} : le guide complet", "Apprendre {S} en 30 jours", "{S} : niveau avancé"],
    "C30": ["Histoire de {S}", "Penser {S}", "{S} : une enquête",
            "Essai sur {S}", "Comprendre {S}"],
    "C40": ["Manuel de {S}", "{S} : théorie et pratique", "Réussir {S}",
            "Les clés de {S}", "{S} au Maroc"],
    "C50": ["{S} et le grand voyage", "Le secret de {S}", "{S} apprend à lire",
            "Les aventures de {S}"],
    "C60": ["Regards sur {S}", "{S} : une histoire", "L'art et {S}",
            "Découvrir {S}"],
}
LANGUES = {"C01": ["fr"] * 6 + ["ar"] * 3 + ["en"], "C20": ["en"] * 5 + ["fr"] * 5,
           "default": ["fr"] * 6 + ["ar"] * 2 + ["en"] * 2}


SOUS_TITRES = ["nouvelle édition", "regards croisés", "approche critique",
               "perspectives", "notions essentielles", "études de cas",
               "édition augmentée", "repères", "le récit", "enjeux et débats",
               "carnets", "édition de poche"]
ELISIONS = [(" à les ", " aux "), (" à le ", " au "), (" de les ", " des "),
            (" de le ", " du ")]


def elisions(t: str) -> str:
    """Contractions et élisions du français (à le -> au, de Essaouira -> d'Essaouira)."""
    for a, b in ELISIONS:
        t = t.replace(a, b)
    mots = t.split(" ")
    for i in range(len(mots) - 1):
        if mots[i] in ("de", "De", "le", "Le") and mots[i + 1][:1] in "AEIOUÉaeiouéH"                 and mots[i + 1] not in ("Hadoop",):
            mots[i] = mots[i][0] + "'"
    return " ".join(mots).replace("' ", "'")


def sans_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn").lower().replace(" ", "")


def jour_aleatoire(debut: date, fin: date) -> date:
    return debut + timedelta(days=rnd.randint(0, (fin - debut).days))


def ecrire(nom: str, entetes: list[str], lignes: list[tuple]) -> None:
    with open(SORTIE / nom, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(entetes)
        for ligne in lignes:
            w.writerow(["" if v is None else v for v in ligne])
    print(f"  {nom:<20} {len(lignes):>7} lignes")


def main() -> None:
    SORTIE.mkdir(parents=True, exist_ok=True)

    # ------------------------------ Auteurs --------------------------------
    auteurs = [(aid, n, p, nat, a) for aid, (n, p, nat, a) in AUTEURS_REELS.items()]
    for i in range(NB_AUTEURS_SYNTH):
        auteurs.append((f"A{len(AUTEURS_REELS) + 1 + i:03d}", rnd.choice(NOMS),
                        rnd.choice(PRENOMS), rnd.choice(NATIONALITES),
                        rnd.randint(1930, 1998) if rnd.random() < 0.9 else None))
    ids_auteurs_synth = [a[0] for a in auteurs[len(AUTEURS_REELS):]]
    # chaque auteur synthétique a un domaine de prédilection
    domaine_auteur = {a: rnd.choice(DOMAINES) for a in ids_auteurs_synth}
    auteurs_par_domaine = {d: [a for a in ids_auteurs_synth if domaine_auteur[a] == d]
                           for d in DOMAINES}

    # ------------------------------ Livres ---------------------------------
    livres, ecrit = [], []
    popularite = {}
    titres_vus = set()
    for lid, titre, annee, langue, pages, cat, ed, auts in LIVRES_REELS:
        livres.append((lid, titre, annee, langue, pages, cat, ed))
        titres_vus.add(titre)
        for ordre, a in enumerate(auts, 1):
            ecrit.append((a, lid, ordre))
        popularite[lid] = rnd.uniform(25, 60)          # classiques très demandés
    feuilles_par_domaine = {d: [f for f in FEUILLES if domaine(f) == d] for d in DOMAINES}
    poids_domaine = {"C01": 30, "C10": 12, "C20": 22, "C30": 12, "C40": 12,
                     "C50": 7, "C60": 5}
    k = len(LIVRES_REELS)
    while len(livres) < len(LIVRES_REELS) + NB_LIVRES_SYNTH:
        d = rnd.choices(DOMAINES, weights=[poids_domaine[x] for x in DOMAINES])[0]
        titre = elisions(rnd.choice(MODELES[d]).format(S=rnd.choice(SUJETS[d])))
        titre = titre[0].upper() + titre[1:]
        if titre in titres_vus:                       # sous-titre, puis tome
            sep = " — " if ":" in titre else " : "
            libres = [f"{titre}{sep}{st}" for st in SOUS_TITRES
                      if f"{titre}{sep}{st}" not in titres_vus]
            if libres:
                titre = rnd.choice(libres)
            else:
                n = 2
                while f"{titre} - Tome {n}" in titres_vus:
                    n += 1
                titre = f"{titre} - Tome {n}"
        titres_vus.add(titre)
        k += 1
        lid = f"L{k:04d}"
        cat = rnd.choice(feuilles_par_domaine[d])
        langue = rnd.choice(LANGUES.get(d, LANGUES["default"]))
        pages = rnd.randint(40, 120) if d == "C50" else rnd.randint(90, 850)
        annee = rnd.choices([rnd.randint(1960, 1999), rnd.randint(2000, 2026)],
                            weights=[3, 7])[0]
        livres.append((lid, titre, annee, langue, pages, cat, rnd.choice(EDITEURS)[0]))
        nb_aut = rnd.choices([1, 2, 3], weights=[75, 20, 5])[0]
        pool = auteurs_par_domaine[d] or ids_auteurs_synth
        for ordre, a in enumerate(rnd.sample(pool, min(nb_aut, len(pool))), 1):
            ecrit.append((a, lid, ordre))
        popularite[lid] = rnd.paretovariate(1.3)
    cat_livre = {l[0]: l[5] for l in livres}

    # ---------------------------- Exemplaires ------------------------------
    exemplaires = []
    ex_par_livre: dict[str, list[str]] = {}
    poids_sites = [s[3] for s in SITES]
    etats = ["Neuf", "Bon", "Bon", "Bon", "Usé", "Usé", "Abîmé"]
    for lid, *_ in livres:
        p = popularite[lid]
        nb = 1 + min(6, int(p // 2)) + (1 if rnd.random() < 0.3 else 0)
        for j in range(nb):
            code = f"EX-{lid[1:]}-{j + 1:02d}"
            site = rnd.choices(SITES, weights=poids_sites)[0][0]
            exemplaires.append((code, lid, site, rnd.choice(etats),
                                jour_aleatoire(date(2010, 1, 1), date(2023, 12, 31))))
            ex_par_livre.setdefault(lid, []).append(code)

    # ----------------------------- Adhérents -------------------------------
    TYPES = {"Etudiant": (5, 21), "Enseignant": (10, 30), "Externe": (3, 14)}
    adherents, prefs = [], {}
    emails = set()
    for i in range(NB_ADHERENTS):
        aid = f"AD{i + 1:04d}"
        prenom, nom = rnd.choice(PRENOMS), rnd.choice(NOMS)
        email = f"{sans_accents(prenom)}.{sans_accents(nom)}"
        base, n = email, 1
        while email in emails:
            n += 1
            email = f"{base}{n}"
        emails.add(email)
        typ = rnd.choices(list(TYPES), weights=[70, 10, 20])[0]
        ville = rnd.choices(["Rabat", "Casablanca", "Fès", "Marrakech", "Salé",
                             "Kénitra"], weights=[35, 25, 12, 12, 10, 6])[0]
        adherents.append((aid, nom, prenom, f"{email}@mail.example", typ,
                          jour_aleatoire(date(2019, 9, 1), date(2025, 12, 31)), ville))
        prefs[aid] = rnd.sample(DOMAINES, 2)          # 2 domaines préférés

    # ------------------------- Emprunts simulés ----------------------------
    livres_par_domaine = {d: [l[0] for l in livres if domaine(l[5]) == d]
                          for d in DOMAINES}
    poids_livres = {d: [popularite[l] for l in livres_par_domaine[d]] for d in DOMAINES}
    activite = {a[0]: min(6.0, rnd.paretovariate(1.6)) for a in adherents}
    ids_adh = [a[0] for a in adherents]
    inscr = {a[0]: a[5] for a in adherents}
    type_adh = {a[0]: a[4] for a in adherents}

    demandes = []
    for _ in range(NB_DEMANDES_EMPRUNT):
        adh = rnd.choices(ids_adh, weights=[activite[a] for a in ids_adh])[0]
        debut = max(DEBUT_HISTORIQUE, inscr[adh])
        demandes.append((jour_aleatoire(debut, DATE_REFERENCE - timedelta(days=1)), adh))
    demandes.sort()

    libre_le: dict[str, date] = {}        # exemplaire -> date à laquelle il redevient libre
    prets_adh: dict[str, list[date]] = {}  # adhérent -> dates de fin des prêts
    emprunts, reservations, notes = [], [], {}
    deja_lu: dict[str, set] = {}
    for jour, adh in demandes:
        quota, duree = TYPES[type_adh[adh]]
        en_cours = [fin for fin in prets_adh.get(adh, []) if fin > jour]
        if len(en_cours) >= quota:
            continue
        d = rnd.choice(prefs[adh]) if rnd.random() < 0.85 else rnd.choice(DOMAINES)
        lid = rnd.choices(livres_par_domaine[d], weights=poids_livres[d])[0]
        if lid in deja_lu.get(adh, set()) and rnd.random() < 0.8:
            continue                                   # on relit rarement un livre
        libres = [e for e in ex_par_livre[lid] if libre_le.get(e, date.min) <= jour]
        if not libres:
            if (DATE_REFERENCE - jour).days <= 20:
                statut = "EN_ATTENTE"
            else:
                statut = rnd.choices(["HONOREE", "ANNULEE"], weights=[75, 25])[0]
            reservations.append((adh, lid, jour, statut))
            continue
        ex = rnd.choice(libres)
        prevu = jour + timedelta(days=duree)
        # retour : la plupart à l'heure ; taux de retard selon le type d'adhérent
        taux_retard = {"Etudiant": 0.15, "Enseignant": 0.08, "Externe": 0.24}
        if rnd.random() >= taux_retard[type_adh[adh]]:
            retour = jour + timedelta(days=rnd.randint(2, duree))
        else:
            retour = prevu + timedelta(days=rnd.randint(1, 40))
        date_retour = retour if retour < DATE_REFERENCE else None
        fin_occupation = retour if date_retour else date.max
        libre_le[ex] = fin_occupation if fin_occupation == date.max \
            else fin_occupation + timedelta(days=1)
        prets_adh.setdefault(adh, []).append(fin_occupation)
        deja_lu.setdefault(adh, set()).add(lid)
        emprunts.append((f"EMP{len(emprunts) + 1:06d}", adh, ex, jour, prevu, date_retour))
        # avis laissé après le retour dans ~25 % des cas
        if date_retour and rnd.random() < 0.25 and (adh, lid) not in notes:
            base = 3.2 + min(1.5, popularite[lid] / 20)
            note = max(1, min(5, round(rnd.gauss(base, 0.9))))
            notes[(adh, lid)] = (adh, lid, note,
                                 date_retour + timedelta(days=rnd.randint(0, 5)))

    # ------------------------------ Écriture -------------------------------
    print(f"Génération (graine={GRAINE}, date de référence={DATE_REFERENCE}) :")
    ecrire("sites.csv", ["id_site", "nom", "ville"], [s[:3] for s in SITES])
    ecrire("categories.csv", ["id_categorie", "nom", "id_parent"], CATEGORIES)
    ecrire("editeurs.csv", ["id_editeur", "nom", "pays"], EDITEURS)
    ecrire("auteurs.csv", ["id_auteur", "nom", "prenom", "nationalite",
                           "annee_naissance"], auteurs)
    ecrire("livres.csv", ["id_livre", "titre", "annee_publication", "langue",
                          "nb_pages", "id_categorie", "id_editeur"], livres)
    ecrire("ecrit.csv", ["id_auteur", "id_livre", "ordre"], ecrit)
    ecrire("exemplaires.csv", ["code", "id_livre", "id_site", "etat",
                               "date_acquisition"], exemplaires)
    ecrire("adherents.csv", ["id_adherent", "nom", "prenom", "email", "type",
                             "date_inscription", "ville"], adherents)
    ecrire("emprunts.csv", ["id_emprunt", "id_adherent", "code_exemplaire",
                            "date_emprunt", "date_retour_prevue", "date_retour"],
           emprunts)
    ecrire("reservations.csv", ["id_adherent", "id_livre", "date_reservation",
                                "statut"], reservations)
    ecrire("notes.csv", ["id_adherent", "id_livre", "note", "date_avis"],
           list(notes.values()))


if __name__ == "__main__":
    main()
