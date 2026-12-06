"""Report computation (§15). Every summary number is the row count of the matching detail table,
computed from the same queries — so summary and detail can never diverge (Annex D-1)."""

import re
from collections import Counter
from datetime import date
from decimal import Decimal

from django.db.models import Q

from apps.events.models import Evenement
from apps.lab.models import Encadrement, Membre
from apps.publications.gestion import normalise_titre
from apps.publications.models import Publication, WorkflowStatut

from .models import (
    Brevet,
    Campagne,
    Convention,
    GabaritRapport,
    Habilitation,
    LigneBudget,
    ObtentionVegetale,
    Projet,
    ResumeActivites,
    StructureIdentite,
    TableCorrespondance,
)

S = WorkflowStatut
DEFAULT_UNIVERSITE = "Université de Tunis El Manar"


def _statuts(include_soumis: bool):
    base = [S.VALIDE, S.VERROUILLE]
    return [*base, S.SOUMIS] if include_soumis else base


def _nom(m: Membre) -> str:
    return f"{m.nom.upper()} {m.prenom}"


def _actifs(qs, annee: int):
    """Member listed in year N if active at least one day of N (F3)."""
    return qs.filter(Q(date_entree__isnull=True) | Q(date_entree__lte=date(annee, 12, 31)),
                     Q(date_sortie__isnull=True) | Q(date_sortie__gte=date(annee, 1, 1)))


def _auteurs(p) -> str:
    return ", ".join(_nom(a.membre) if a.membre_id else a.nom_externe for a in p.auteurs.all())


class Report:
    """All tables of the report for one year. `rows[code]` → list of dict rows."""

    def __init__(self, campagne: Campagne, *, include_soumis=False, with_cin=False):
        self.c = campagne
        self.annee = campagne.annee
        self.include_soumis = include_soumis
        self.with_cin = with_cin
        self.corps = TableCorrespondance.as_dict("GRADE_CORPS")
        self.impact = TableCorrespondance.as_dict("INDEXATION_IMPACTEE")
        self.rubrique_conv = TableCorrespondance.as_dict("CONVENTION_RUBRIQUE")
        self.rows = self._compute()

    # --- people (F3–F6) ---------------------------------------------------------------------
    def _personne(self, m: Membre, grade=False):
        row = {"nom": _nom(m), "cin": m.cin if self.with_cin else "",
               "etablissement": m.etablissement.nom if m.etablissement else "",
               "universite": m.etablissement.universite if m.etablissement else DEFAULT_UNIVERSITE,
               "_id": m.pk}
        if grade:
            row["grade"] = m.get_grade_display()
        return row

    def _membres(self, categorie):
        qs = Membre.objects.filter(categorie=categorie).select_related("etablissement")
        return sorted(_actifs(qs, self.annee), key=lambda m: (m.nom.upper(), m.prenom))

    def _etudiants(self, type_):
        n = self.annee
        enc = Encadrement.objects.filter(type=type_, annee_premiere_inscription__lte=n).select_related(
            "etudiant__etablissement")
        keep = Q(statut=Encadrement.Statut.EN_COURS)
        if type_ == "MASTERE" or self.c.doctorants_soutenus_dans_effectif:
            keep |= Q(statut=Encadrement.Statut.SOUTENU, date_soutenance__year__gte=n)
        etudiants = {e.etudiant for e in enc.filter(keep)}
        return [self._personne(m) for m in sorted(etudiants, key=lambda m: (m.nom.upper(), m.prenom))]

    def _soutenances(self, type_):
        enc = Encadrement.objects.filter(type=type_, statut=Encadrement.Statut.SOUTENU,
                                         date_soutenance__year=self.annee).prefetch_related(
            "encadrants").select_related("etudiant")
        return [{"titre": e.titre or e.sujet, "annee": e.date_soutenance.year,
                 "inscription": e.annee_premiere_inscription, "sujet": e.sujet,
                 "encadrants": ", ".join(_nom(m) for m in e.encadrants.all()),
                 "etudiant": _nom(e.etudiant), "_id": e.pk, "_titre_manquant": not e.titre,
                 "_sans_encadrant": not e.encadrants.exists()}
                for e in enc.order_by("date_soutenance")]

    # --- productions (F7–F12) ---------------------------------------------------------------
    def publications(self):
        return Publication.objects.filter(
            annee=self.annee, statut__in=_statuts(self.include_soumis)
        ).select_related("venue").prefetch_related("auteurs__membre").order_by("titre")

    def _pub_row(self, p):
        return {"titre": p.titre, "revue": p.venue.nom if p.venue else "", "annee": p.annee,
                "indexation": p.get_indexation_display() if p.indexation else "",
                "auteurs": _auteurs(p), "editeur": p.editeur,
                "edition": p.titre_ouvrage or (p.venue.nom if p.venue else ""), "_id": p.pk}

    def _fiches(self, model, **filters):
        return model.objects.filter(statut__in=_statuts(self.include_soumis), **filters)

    def _compute(self):
        n = self.annee
        corps = self.corps
        ec = self._membres(Membre.Categorie.ENSEIGNANT_CHERCHEUR)
        pubs = list(self.publications())
        impactees = [p for p in pubs if p.est_impactee]
        chapitres = [p for p in pubs if p.type == "CHAPITRE"]
        if self.c.ii3_inclut_articles_non_impactes:
            chapitres += [p for p in pubs if not p.est_impactee
                          and p.type in ("JOURNAL", "CONF_INT", "CONF_NAT")]
        conventions = list(self._fiches(Convention, annee=n).order_by("annee", "reference"))
        projets = []
        if self.c.iii3_inclut_projets:
            projets = self._fiches(Projet).filter(
                Q(date_debut__isnull=True) | Q(date_debut__lte=date(n, 12, 31)),
                Q(date_fin__isnull=True) | Q(date_fin__gte=date(n, 1, 1)),
            ).filter(Q(date_debut__isnull=False) | Q(annee__lte=n)).select_related("coordinateur")
        budget = {b.rubrique: b for b in LigneBudget.objects.filter(campagne=self.c)}

        def conv_rows(rubrique):
            return [{"annee": c.annee, "reference": c.reference, "type": c.get_type_display(),
                     "intitule": c.reference, "coordinateur": c.partenaire, "_id": c.pk}
                    for c in conventions if self.rubrique_conv.get(c.type) == rubrique]

        budget_rows = []
        for code, label in LigneBudget.Rubrique.choices:
            b = budget.get(code)
            dispo = b.credits_disponibles if b else Decimal(0)
            eng = b.credits_engages if b else Decimal(0)
            budget_rows.append({"rubrique": label, "disponibles": dispo, "engages": eng,
                                "reliquat": dispo - eng})

        return {
            "ec_a": [self._personne(m, grade=True) for m in ec if corps.get(m.grade) == "A"],
            "ec_b": [self._personne(m, grade=True) for m in ec if corps.get(m.grade) == "B"],
            "doctorants": self._etudiants("THESE"),
            "masteriens": self._etudiants("MASTERE"),
            "cadres": [self._personne(m, grade=True)
                       for m in self._membres(Membre.Categorie.CADRE_ASSIMILE)],
            "impactees": [self._pub_row(p) for p in impactees],
            "ouvrages": [self._pub_row(p) for p in pubs if p.type == "OUVRAGE"],
            "chapitres": [self._pub_row(p) for p in chapitres],
            "brevets": [{"type": b.get_type_display(), "annee": b.annee, "reference": b.reference,
                         "_id": b.pk} for b in self._fiches(Brevet, annee=n)],
            "obtentions": [{"titre": o.titre, "annee": o.annee, "reference": o.reference,
                            "_id": o.pk} for o in self._fiches(ObtentionVegetale, annee=n)],
            "habilitations": [{"titre": h.titre, "titulaire": _nom(h.titulaire), "annee": h.annee,
                               "encadreur": _nom(h.encadreur), "_id": h.pk}
                              for h in self._fiches(Habilitation, annee=n)
                              .select_related("titulaire", "encadreur")],
            "theses": self._soutenances("THESE"),
            "masteres": self._soutenances("MASTERE"),
            "seminaires": [{"titre": e.titre, "annee": e.date_debut.year,
                            "organisateurs": e.organisateurs, "lieu": e.lieu, "_id": e.pk}
                           for e in Evenement.objects.filter(organise_par_labo=True,
                                                             date_debut__year=n)
                           .order_by("date_debut")],
            "conventions": conv_rows("conventions"),
            "cooperation": conv_rows("cooperation") + [
                {"intitule": p.intitule,
                 "coordinateur": _nom(p.coordinateur) if p.coordinateur else p.coordinateur_externe,
                 "_id": p.pk} for p in projets],
            "budget": budget_rows,
        }

    # --- summary ----------------------------------------------------------------------------
    def summary(self):
        """{code: number}. Budget = total remaining; everything else = number of rows."""
        out = {code: len(rows) for code, rows in self.rows.items() if code != "budget"}
        out["budget"] = sum((r["reliquat"] for r in self.rows["budget"]), Decimal(0))
        return out


def gabarit_actif():
    return GabaritRapport.objects.filter(actif=True).order_by("-cree_le").first()


def numerotation(structure: dict) -> dict:
    """{table_code: "II-3"} generated from template order (§17.1)."""
    return {t["code"]: f"{s['code']}-{i}" for s in structure["sections"]
            for i, t in enumerate(s["tableaux"], start=1)}


# --- checks (§15.3) --------------------------------------------------------------------------
BLOQUANT, AVERTISSEMENT = "BLOQUANT", "AVERTISSEMENT"
NOMBRES_BILAN = {
    "theses": r"(\d+)\s+th[èe]ses?",
    "masteres": r"(\d+)\s+(?:mast[èe]res?|masters?)",
    "impactees": r"(\d+)\s+publications?",
}


def checks(campagne: Campagne):
    """List of {niveau, code, message, lien}. Blocking checks prevent the final report.
    `lien` is the back-office page where the problem is fixed."""
    report = Report(campagne)
    out = []
    forms = f"/espace/rapports/{campagne.annee}?onglet=forms"

    def add(niveau, code, message, lien=""):
        out.append({"niveau": niveau, "code": code, "message": message, "lien": lien})

    ident = StructureIdentite.load()
    manquants = [f for f in ("universite", "etablissement", "denomination", "code", "email",
                             "site_web") if not getattr(ident, f)]
    if not ident.chef_effectif:
        manquants.append("chef")
    if manquants:
        add(BLOQUANT, "F1", f"Identité de la structure incomplète : {', '.join(manquants)}.", forms)
    resume = ResumeActivites.objects.filter(campagne=campagne).first()
    if not resume or not resume.historique or not resume.bilan:
        add(BLOQUANT, "F2", "Résumé des activités (historique, bilan) non renseigné.", forms)
    else:
        for champ in ("historique", "bilan"):
            if len(getattr(resume, champ)) > 500:
                add(BLOQUANT, "F2", f"Le champ « {champ} » dépasse 500 caractères.", forms)

    for code in ("ec_a", "ec_b", "doctorants", "masteriens", "cadres"):
        ids = [r["_id"] for r in report.rows[code]]
        sans_cin = Membre.objects.filter(pk__in=ids, cin_hash__isnull=True)
        for m in sans_cin:
            add(BLOQUANT, "CIN", f"CIN manquant : {_nom(m)}.", f"/espace/membres/{m.pk}")
        for m in Membre.objects.filter(pk__in=ids, etablissement__isnull=True):
            add(BLOQUANT, "ETABLISSEMENT", f"Établissement manquant : {_nom(m)}.",
                f"/espace/membres/{m.pk}")
    ec_sans_corps = Membre.objects.filter(
        categorie="ENSEIGNANT_CHERCHEUR", pk__in=_actifs(Membre.objects.all(), campagne.annee)
    ).exclude(grade__in=list(report.corps))
    for m in ec_sans_corps:
        add(BLOQUANT, "CORPS", f"Grade sans corps A/B (table de correspondance) : {_nom(m)}.",
            f"/espace/membres/{m.pk}")

    for p in report.publications():
        if not any(a.membre_id for a in p.auteurs.all()):
            add(BLOQUANT, "F7", f"Publication sans auteur interne : « {p.titre} ».",
                f"/espace/publications/{p.pk}")
        if not p.indexation:
            add(BLOQUANT, "F7", f"Indexation manquante : « {p.titre} ».", f"/espace/publications/{p.pk}")

    en_cours = (Publication.objects.filter(annee=campagne.annee,
                                           statut__in=[S.BROUILLON, S.SOUMIS]).count()
                + sum(m.objects.filter(annee=campagne.annee, statut__in=[S.BROUILLON, S.SOUMIS])
                      .count() for m in (Brevet, ObtentionVegetale, Habilitation, Convention,
                                         Projet)))
    if en_cours:
        add(BLOQUANT if campagne.soumis_bloquant else AVERTISSEMENT, "EN_COURS",
            f"{en_cours} enregistrement(s) de {campagne.annee} encore en brouillon ou soumis.",
            "/espace/publications")

    summary = report.summary()
    if resume and resume.bilan:
        for code, rx in NOMBRES_BILAN.items():
            for cite in re.findall(rx, resume.bilan, flags=re.IGNORECASE):
                if int(cite) != summary[code]:
                    add(AVERTISSEMENT, "F2_INCOHERENT",
                        f"Le bilan cite {cite} pour « {code} » alors que le calcul donne "
                        f"{summary[code]}.", forms)
    pubs = list(report.publications())
    titres = Counter(normalise_titre(p.titre) for p in pubs)
    dois = Counter(p.doi for p in pubs if p.doi)
    for t, k in titres.items():
        if k > 1:
            add(AVERTISSEMENT, "DOUBLON", f"Doublon probable de publication (titre) : « {t} ».")
    for d, k in dois.items():
        if k > 1:
            add(AVERTISSEMENT, "DOUBLON", f"Doublon probable de publication (DOI {d}).")
    budget = LigneBudget.objects.filter(campagne=campagne)
    if not budget.exists() or all(not b.credits_disponibles and not b.credits_engages
                                  for b in budget):
        add(AVERTISSEMENT, "F18", "Budget non renseigné.", forms)
    for b in budget:
        if b.credits_engages > b.credits_disponibles:
            add(AVERTISSEMENT, "F18",
                f"Crédits engagés supérieurs aux disponibles : {b.get_rubrique_display()}.", forms)
    for r in report.rows["theses"]:
        if r["_titre_manquant"]:
            add(AVERTISSEMENT, "F13", f"Thèse soutenue sans titre définitif : {r['etudiant']}.",
                "/espace/encadrements")
        if r["_sans_encadrant"]:
            add(AVERTISSEMENT, "F13", f"Thèse sans encadrant membre du laboratoire : "
                                      f"{r['etudiant']}.", "/espace/encadrements")
    return out


def thematiques_proposees() -> str:
    from apps.lab.models import AxeRecherche

    return "\n".join(f"- {a.intitule}" for a in AxeRecherche.objects.filter(actif=True))


def bilan_propose(campagne: Campagne) -> str:
    s = Report(campagne).summary()
    return (f"LIMTIC maintient une contribution significative dans l'encadrement des chercheurs "
            f"({s['masteres']} mastères et {s['theses']} thèses ont été soutenus en "
            f"{campagne.annee}). Durant la même année, la production scientifique du laboratoire "
            f"a atteint {s['impactees']} publications impactées.")


# Figures the model may use: (label in the prompt, stem that marks a mention in the reply).
# Aggregates only: no names, no CIN, nothing about a single person reaches the prompt.
FIGURES_BILAN = {
    "theses": ("thèses soutenues", r"th[èe]se"), "masteres": ("mastères soutenus", r"mast[èe]re"),
    "impactees": ("publications impactées", r"publication"),
    "ouvrages": ("ouvrages", r"ouvrage"), "chapitres": ("chapitres", r"chapitre"),
    "brevets": ("brevets", r"brevet"), "habilitations": ("habilitations", r"habilitation"),
    "seminaires": ("manifestations organisées", r"manifestation|s[ée]minaire"),
    "doctorants": ("doctorants inscrits", r"doctorant"),
    "conventions": ("conventions", r"convention"), "cooperation": ("projets de coopération", r"projet"),
}
BILAN_SYSTEM = (
    "Tu rédiges le bilan annuel d'un laboratoire de recherche universitaire, en français, ton "
    "administratif sobre. Cite seulement les chiffres non nuls fournis, écrits en chiffres "
    "arabes (jamais en lettres), sans en inventer ni en calculer d'autres. Pas de nom de "
    "personne. Un seul paragraphe de 2 ou 3 phrases, 350 caractères au maximum."
)


def _bilan_ok(text: str, s: dict, annee: int) -> bool:
    """Every mention of a counted item sits right after its exact figure, in digits: "1 thèse"
    passes, "une thèse" or "3 thèses" (when the count is 1) does not. Every number other than
    the year is followed by an item with that count, so "1 prix" fails even when some count is
    1. Quantities in words on unknown items ("un prix") cannot be caught: the admin rereads."""
    if not text or len(text) > 500:
        return False
    for m in re.finditer(r"\d+", text):
        if m.group(0) == str(annee):
            continue
        after = text[m.end():m.end() + 30]
        if not any(s[code] == int(m.group(0)) and re.match(rf"\W*(?:\w+\W+){{0,2}}?(?:{stem})",
                                                            after, flags=re.IGNORECASE)
                   for code, (_, stem) in FIGURES_BILAN.items()):
            return False
    for code, (_, stem) in FIGURES_BILAN.items():
        for m in re.finditer(stem, text, flags=re.IGNORECASE):
            before = re.findall(r"\d+", text[max(0, m.start() - 25):m.start()])
            if not before or before[-1] != str(s[code]):
                return False
    return True


def bilan_redige(campagne: Campagne) -> dict:
    """Draft of the F2 "bilan" by the local model, checked against the computed figures.

    {texte, source}: source is "modele" when the draft passed the checks, else "regles" (the
    rule-based proposal). Never saved here: the super-admin edits it first.
    """
    from apps.core import llm

    s = Report(campagne).summary()
    facts = "\n".join(f"- {label} : {s[code]}" for code, (label, _) in FIGURES_BILAN.items()
                      if s[code])
    text = llm.chat(BILAN_SYSTEM, f"Année {campagne.annee}. Chiffres :\n{facts}\n\nBilan :",
                    max_tokens=160)
    text = re.sub(r"\s+", " ", (text or "").strip().strip('"«» ')).strip()
    if _bilan_ok(text, s, campagne.annee):
        return {"texte": text, "source": "modele"}
    return {"texte": bilan_propose(campagne), "source": "regles"}
