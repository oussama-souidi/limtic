"""Historical data import (§17.8, RA-15): one CSV per category, line-by-line report.

People are referenced by "NOM Prénom"; several names are separated by "|". Unknown internal
authors become external authors. Imported productions are created as validated records.
"""

import csv
import io

from django.db import transaction

from apps.events.models import Evenement
from apps.lab.gestion import MembreAdminSerializer
from apps.lab.models import Encadrement, Etablissement, Membre
from apps.publications.models import Publication, PublicationAuteur, Venue, WorkflowStatut

from .models import Convention, Projet, TableCorrespondance

CATEGORIES = ("membres", "encadrements", "publications", "conventions", "projets", "evenements")


def _membre(nom_complet: str) -> Membre | None:
    nom_complet = nom_complet.strip()
    for m in Membre.objects.all().only("nom", "prenom"):
        if f"{m.nom.upper()} {m.prenom}".lower() == nom_complet.lower():
            return m
    return None


def _names(cell):
    return [n.strip() for n in (cell or "").split("|") if n.strip()]


def _membre_req(nom):
    m = _membre(nom)
    if not m:
        raise ValueError(f"Membre inconnu : {nom}")
    return m


def import_membres(row, user):
    etab = row.pop("etablissement", "")
    if etab:
        row["etablissement"] = Etablissement.objects.get_or_create(
            nom=etab, defaults={"universite": row.pop("universite", "") or "Université de Tunis El Manar"}
        )[0].pk
    row.pop("universite", None)
    s = MembreAdminSerializer(data={k: v for k, v in row.items() if v})
    if not s.is_valid():
        raise ValueError(s.errors)
    return s.save()


def import_encadrements(row, user):
    e = Encadrement.objects.create(
        etudiant=_membre_req(row["etudiant"]), type=row["type"], sujet=row["sujet"],
        titre=row.get("titre", ""), annee_premiere_inscription=int(row["annee_premiere_inscription"]),
        promotion=row.get("promotion", ""), statut=row.get("statut") or "EN_COURS",
        date_soutenance=row.get("date_soutenance") or None, mention=row.get("mention", ""),
    )
    e.encadrants.set([_membre_req(n) for n in _names(row.get("encadrants"))])
    return e


def import_publications(row, user):
    if not row.get("annee") or not row.get("indexation"):
        raise ValueError("Année et indexation obligatoires (Annexe D-4).")
    impact = TableCorrespondance.as_dict("INDEXATION_IMPACTEE")
    venue = None
    if row.get("revue"):
        kind = "JOURNAL" if row["type"] == "JOURNAL" else "CONFERENCE"
        venue = Venue.objects.get_or_create(type=kind, nom=row["revue"])[0]
    p = Publication.objects.create(
        type=row["type"], titre=row["titre"], annee=int(row["annee"]), venue=venue,
        indexation=row["indexation"], editeur=row.get("editeur", ""),
        titre_ouvrage=row.get("titre_ouvrage", ""), doi=row.get("doi") or None,
        est_impactee=impact.get(row["indexation"]) == "oui", statut=WorkflowStatut.VALIDE,
        cree_par=user,
    )
    names = _names(row.get("auteurs"))
    if not names:
        raise ValueError("Auteurs obligatoires.")
    seen = set()
    for i, n in enumerate(names, start=1):
        m = _membre(n)
        if m and m.pk in seen:  # Annex D-6: same author repeated
            raise ValueError(f"Auteur répété : {n}")
        if m:
            seen.add(m.pk)
        PublicationAuteur.objects.create(publication=p, ordre=i, membre=m,
                                         nom_externe="" if m else n)
    if not seen:
        raise ValueError("Au moins un auteur interne.")
    return p


def import_conventions(row, user):
    return Convention.objects.create(annee=int(row["annee"]), reference=row["reference"],
                                     type=row["type"], partenaire=row.get("partenaire", ""),
                                     statut=WorkflowStatut.VALIDE, cree_par=user)


def import_projets(row, user):
    coord = _membre(row.get("coordinateur", ""))
    return Projet.objects.create(
        annee=int(row["annee"]), intitule=row["intitule"], type=row["type"], coordinateur=coord,
        coordinateur_externe="" if coord else row.get("coordinateur", ""),
        date_debut=row.get("date_debut") or None, date_fin=row.get("date_fin") or None,
        statut=WorkflowStatut.VALIDE, cree_par=user)


def import_evenements(row, user):
    return Evenement.objects.create(
        titre=row["titre"], type=row["type"], date_debut=row["date_debut"],
        lieu=row.get("lieu", ""), organise_par_labo=row.get("organise_par_labo", "oui") == "oui",
        organisateurs=row.get("organisateurs") or "LIMTIC")


IMPORTERS = {c: globals()[f"import_{c}"] for c in CATEGORIES}


def import_csv(categorie: str, text: str, user) -> dict:
    lines = text.lstrip("﻿").splitlines()
    delim = ";" if lines and lines[0].count(";") >= lines[0].count(",") else ","
    rapport = []
    for i, row in enumerate(csv.DictReader(io.StringIO("\n".join(lines)), delimiter=delim),
                            start=2):
        row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
        try:
            with transaction.atomic():
                obj = IMPORTERS[categorie](row, user)
            rapport.append({"ligne": i, "statut": "importee", "objet": str(obj)})
        except Exception as e:  # noqa: BLE001 — every failure is reported for its own line
            doublon = "unique" in str(e).lower() or "déjà" in str(e)
            rapport.append({"ligne": i, "statut": "doublon" if doublon else "rejetee",
                            "erreurs": str(e)})
    return {"importees": sum(r["statut"] == "importee" for r in rapport), "lignes": rapport}
