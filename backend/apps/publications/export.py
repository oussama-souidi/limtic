"""BibTeX and CSV export of publication lists (§3.7.3, RS-25)."""

import csv
import io
import re

BIB_TYPES = {"JOURNAL": "article", "CONF_INT": "inproceedings", "CONF_NAT": "inproceedings",
             "CHAPITRE": "incollection", "OUVRAGE": "book", "RAPPORT": "techreport"}


def _authors(pub):
    return [str(a.membre and f"{a.membre.nom}, {a.membre.prenom}" or a.nom_externe)
            for a in pub.auteurs.all()]


def _esc(value) -> str:
    return re.sub(r"([{}\\])", r"\\\1", str(value))


def to_bibtex(pubs) -> str:
    out = []
    for p in pubs:
        first = (_authors(p) or ["anon"])[0].split(",")[0]
        key = re.sub(r"[^A-Za-z0-9]", "", f"{first}{p.annee}{p.titre.split()[0]}")
        venue = p.venue.nom if p.venue else ""
        fields = {
            "title": p.titre, "author": " and ".join(_authors(p)), "year": p.annee,
            "journal" if p.type == "JOURNAL" else "booktitle": venue or p.titre_ouvrage,
            "volume": p.volume, "number": p.numero, "pages": p.pages, "publisher": p.editeur,
            "isbn": p.isbn, "doi": p.doi, "url": p.url, "institution": p.institution,
        }
        body = ",\n".join(f"  {k} = {{{_esc(v)}}}" for k, v in fields.items() if v)
        out.append(f"@{BIB_TYPES.get(p.type, 'misc')}{{{key}{p.pk},\n{body}\n}}")
    return "\n\n".join(out) + "\n"


def to_csv(pubs) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["Titre", "Auteurs", "Année", "Type", "Revue / conférence", "Classement",
                "Indexation", "DOI", "Citations"])
    for p in pubs:
        w.writerow([p.titre, "; ".join(_authors(p)), p.annee, p.get_type_display(),
                    p.venue.nom if p.venue else p.titre_ouvrage, p.classement,
                    p.get_indexation_display() if p.indexation else "", p.doi or "",
                    p.citations if p.citations is not None else ""])
    return "﻿" + buf.getvalue()
