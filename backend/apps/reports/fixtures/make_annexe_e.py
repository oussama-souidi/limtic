"""Builds the anonymised Annex E dataset (fake names, fake CINs) reproducing the totals of the
2025 report. Run: `uv run python apps/reports/fixtures/make_annexe_e.py`. Never put real data here.
"""

import csv
import random
from pathlib import Path

OUT = Path(__file__).parent / "annexe_e"
rng = random.Random(2025)
NOMS = ["BEN ALI", "TRABELSI", "GHARBI", "JEBALI", "SASSI", "MANSOUR", "HAMDI", "KHALFA",
        "BOUAZIZ", "CHERIF", "DRIDI", "FERCHICHI", "GUESMI", "HAJJI", "JLASSI", "KAROUI"]
PRENOMS = ["Amel", "Sami", "Nour", "Hedi", "Ines", "Karim", "Leila", "Mehdi", "Rim", "Walid",
           "Yosra", "Zied", "Asma", "Bilel", "Dorra", "Fares"]
used, cins = set(), set()


def person():
    while True:
        n, p = rng.choice(NOMS), rng.choice(PRENOMS) + rng.choice(["", " A.", " B.", " M."])
        if (n, p) not in used:
            used.add((n, p))
            return n, p.strip()


def cin():
    while True:
        c = f"{rng.randint(0, 99_999_999):08d}"
        if c not in cins:
            cins.add(c)
            return c


def write(name, header, rows):
    with (OUT / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(header)
        w.writerows(rows)


membres, ec = [], []
for grade, n in [("PES", 5), ("MC", 7), ("MA", 26), ("TECHNOLOGUE", 4)]:  # A=12, B=30
    for _ in range(n):
        nom, prenom = person()
        membres.append([nom, prenom, "ENSEIGNANT_CHERCHEUR", grade, cin(), "ISI", "2015-09-01"])
        ec.append(f"{nom} {prenom}")
for _ in range(15):
    nom, prenom = person()
    membres.append([nom, prenom, "CADRE_ASSIMILE", "ASSISTANT", cin(), "ISI", "2020-09-01"])
docs, masters = [], []
for _ in range(27):
    nom, prenom = person()
    membres.append([nom, prenom, "DOCTORANT", "", cin(), "FST", ""])
    docs.append(f"{nom} {prenom}")
for _ in range(15):
    nom, prenom = person()
    membres.append([nom, prenom, "MASTERIEN", "", cin(), "ISI", ""])
    masters.append(f"{nom} {prenom}")
write("membres", ["nom", "prenom", "categorie", "grade", "cin", "etablissement", "date_entree"],
      membres)

enc = []
for i, d in enumerate(docs):  # 7 defended in 2025, still counted in the 27 (I-3)
    soutenu = i < 7
    enc.append([d, "THESE", f"Sujet de thèse {i + 1}", f"Thèse {i + 1}" if soutenu else "",
                2020 + i % 5, "SOUTENU" if soutenu else "EN_COURS",
                "2025-06-15" if soutenu else "", rng.choice(ec)])
for i, m in enumerate(masters):  # 14 defended in 2025
    soutenu = i < 14
    enc.append([m, "MASTERE", f"Sujet de mastère {i + 1}", "", 2024,
                "SOUTENU" if soutenu else "EN_COURS", "2025-07-01" if soutenu else "",
                rng.choice(ec)])
write("encadrements", ["etudiant", "type", "sujet", "titre", "annee_premiere_inscription",
                       "statut", "date_soutenance", "encadrants"], enc)

pubs = []
for i in range(47):
    pubs.append(["JOURNAL" if i % 3 else "CONF_INT", f"Publication de démonstration {i + 1}",
                 2025, f"Revue démo {i % 9}", "WOS_JCR", "", "",
                 f"{rng.choice(ec)}|Co-Author {i}"])
for i in range(3):
    pubs.append(["CHAPITRE", f"Chapitre de démonstration {i + 1}", 2025, "", "AUTRE", "Springer",
                 "Ouvrage collectif", rng.choice(ec)])
write("publications", ["type", "titre", "annee", "revue", "indexation", "editeur",
                       "titre_ouvrage", "auteurs"], pubs)
write("conventions", ["annee", "reference", "type", "partenaire"],
      [[2025, f"Convention {i + 1}", "SOCIO_ECONOMIQUE", f"Entreprise {i + 1}"]
       for i in range(5)])
write("projets", ["annee", "intitule", "type", "coordinateur", "date_debut", "date_fin"],
      [[2024, f"Projet {i + 1}", "INTERNATIONAL", rng.choice(ec), "2024-01-01", "2026-12-31"]
       for i in range(5)])
write("evenements", ["titre", "type", "date_debut", "lieu", "organise_par_labo"],
      [["Journée scientifique LIMTIC 2025", "JOURNEE", "2025-04-10T09:00:00+01:00", "ISI", "oui"]])
print("ok", len(membres), "membres")
