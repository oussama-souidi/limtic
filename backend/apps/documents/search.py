"""Lexical search (level 1, §26.2) on the pg_search BM25 index.

User text is never handed to a query-string parser: it is parsed here into clauses, and every
value is sent to Postgres as a bound parameter inside a `paradedb.boolean(...)` tree.

Two steps keep the ParadeDB custom scan (needed by `pdb.score` / `pdb.snippet`) in charge:
1. raw SQL on `documents_document` alone, with the visibility filter pushed into the index;
2. ORM filters (axe, auteur), facets and hydration on the resulting id set.
"""

import difflib
import html
import re
import time
import unicodedata
from dataclasses import dataclass, field

from django.conf import settings
from django.db import connection
from django.db.models import Count, Q

from .access import search_scope, searchable_documents
from .models import Document, RequeteLog, Visibilite

# §26.2 field weights; override with settings.SEARCH_FIELD_WEIGHTS.
DEFAULT_WEIGHTS = {
    "titre": 3.0,
    "mots_cles_texte": 2.5,
    "resume_auteur_fr": 2.0,
    "resume_auteur_en": 2.0,
    "resume_auto": 2.0,
    "auteurs_texte": 2.0,
    "texte": 1.0,
    "bibliographie": 0.2,
}
RESUME_FIELDS = ["resume_auteur_fr", "resume_auteur_en", "resume_auto"]
MARK_START, MARK_END = "\x02", "\x03"
MAX_CANDIDATES = 1000  # shortcut: facets are computed on the top 1000 hits; fine for a lab corpus
TOKEN_RE = re.compile(r'(-?)(?:(\w+):)?("[^"]*"?|\S+)')
FILTER_FIELDS = {"auteur", "annee", "type", "axe", "langue"}
# Dropped from implicit-AND queries (§26.1 "mots vides"); kept inside "exact phrases".
STOPWORDS = {"a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "how", "in", "is", "it", "of", "on", "or", "the", "to", "what", "when", "where", "which", "who", "why", "with", "we", "can", "do", "does", "au", "aux", "avec", "ce", "ces", "comment", "dans", "de", "des", "du", "elle", "en", "est", "et", "il", "la", "le", "les", "leur", "mais", "ou", "par", "pas", "pour", "quel", "quelle", "quels", "qui", "que", "sa", "se", "ses", "son", "sur", "un", "une"}
ELISION_RE = re.compile(r"^(?:[ldjmnstc]|qu)['’]", re.IGNORECASE)


def weights() -> dict[str, float]:
    return getattr(settings, "SEARCH_FIELD_WEIGHTS", DEFAULT_WEIGHTS)


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


@dataclass
class Clause:
    kind: str  # term | phrase | prefix
    value: str


@dataclass
class ParsedQuery:
    groups: list[list[Clause]] = field(default_factory=list)  # AND of ORs
    negated: list[Clause] = field(default_factory=list)
    filters: dict[str, str] = field(default_factory=dict)

    @property
    def positive(self) -> list[Clause]:
        return [c for g in self.groups for c in g]

    @property
    def empty(self) -> bool:
        return not self.groups and not self.negated


def parse_query(q: str) -> ParsedQuery:
    """Implicit AND, OR / OU, NOT / SAUF / -term, "exact phrase", trunc*, field:value."""
    pq = ParsedQuery()
    pending_or = negate_next = False
    for neg, fname, raw in TOKEN_RE.findall(q or ""):
        if not fname and raw in ("OR", "OU"):
            pending_or = bool(pq.groups)
            continue
        if not fname and raw in ("NOT", "SAUF", "ET", "AND"):
            negate_next = raw in ("NOT", "SAUF")
            continue
        if fname and fname.lower() in FILTER_FIELDS:
            pq.filters[fname.lower()] = raw.strip('"')
            continue
        if fname:  # unknown field: treat "foo:bar" as plain text
            raw = f"{fname} {raw}"
        if raw.startswith('"'):
            text = raw.strip('"').strip()
            clause = Clause("phrase", text) if " " in text else Clause("term", text)
        elif raw.endswith("*") and len(raw.rstrip("*")) >= 2:
            clause = Clause("prefix", re.sub(r"\W", "", fold(raw.rstrip("*"))))
        else:
            clause = Clause("term", ELISION_RE.sub("", raw).strip("?!.,;:()"))
            if clause.value.lower() in STOPWORDS and not pending_or:
                continue
        if not clause.value or not re.search(r"\w", clause.value):
            continue
        if neg or negate_next:
            pq.negated.append(clause)
        elif pending_or:
            pq.groups[-1].append(clause)
        else:
            pq.groups.append([clause])
        pending_or = negate_next = False
    return pq


def _clause_sql(c: Clause, fld: str, fuzzy: bool) -> tuple[str, list]:
    if c.kind == "phrase":
        return "paradedb.phrase(%s, %s)", [fld, c.value]
    if c.kind == "prefix":
        return "paradedb.regex(%s, %s)", [fld, c.value + ".*"]
    distance = (2 if len(c.value) >= 8 else 1) if fuzzy and len(c.value) >= 4 else 0
    if distance:
        return "paradedb.match(%s, %s, distance => %s)", [fld, c.value, distance]
    return "paradedb.match(%s, %s)", [fld, c.value]


def _any_field(c: Clause, fields: dict[str, float], fuzzy=False) -> tuple[str, list]:
    parts, params = [], []
    for fld, w in fields.items():
        sql, p = _clause_sql(c, fld, fuzzy)
        if w != 1:
            sql, p = f"paradedb.boost(%s, {sql})", [w, *p]
        parts.append(sql)
        params += p
    return f"paradedb.boolean(should => ARRAY[{', '.join(parts)}])", params


def build_expr(pq: ParsedQuery, fields: dict[str, float], fuzzy=False,
               positive_only=False, relaxed=False) -> tuple[str, list] | None:
    """A `paradedb.boolean` tree. `positive_only` ORs every positive clause (for snippets);
    `relaxed` turns the implicit AND between terms into OR (fallback when AND finds nothing)."""
    must, must_not, params = [], [], []
    if relaxed and len(pq.groups) > 1:
        pq = ParsedQuery([[c for g in pq.groups for c in g]], pq.negated, pq.filters)
    if positive_only:
        clauses = [_any_field(c, fields, fuzzy) for c in pq.positive]
        if not clauses:
            return None
        return (f"paradedb.boolean(should => ARRAY[{', '.join(s for s, _ in clauses)}])",
                [p for _, ps in clauses for p in ps])
    for group in pq.groups:
        alts = [_any_field(c, fields, fuzzy) for c in group]
        must.append(alts[0][0] if len(alts) == 1
                    else f"paradedb.boolean(should => ARRAY[{', '.join(s for s, _ in alts)}])")
        params += [p for _, ps in alts for p in ps]
    if pq.filters.get("auteur"):
        must.append("paradedb.match('auteurs_texte', %s, conjunction_mode => true)")
        params.append(pq.filters["auteur"])
    for c in pq.negated:
        sql, p = _any_field(c, fields)
        must_not.append(sql)
        params += p
    if not must and not must_not:
        return None
    args = [f"must => ARRAY[{', '.join(must or ['paradedb.all()'])}]"]
    if must_not:
        args.append(f"must_not => ARRAY[{', '.join(must_not)}]")
    return f"paradedb.boolean({', '.join(args)})", params


def highlight(snippet: str | None) -> str:
    """pdb.snippet output is already HTML-escaped; turn our markers into <mark>."""
    return (snippet or "").replace(MARK_START, "<mark>").replace(MARK_END, "</mark>")


def _sql_filters(pq: ParsedQuery, params: dict) -> tuple[list[str], list]:
    where, args = [], []
    f = {**pq.filters, **{k: v for k, v in params.items() if v}}
    if t := f.get("type"):
        where.append("type = %s")
        args.append(t.upper())
    if lang := f.get("langue"):
        where.append("langue = %s")
        args.append(lang.lower()[:5])
    if annee := f.get("annee"):
        years = [int(y) for y in re.findall(r"\d{4}", str(annee))]
        if years:
            where.append("annee >= %s AND annee <= %s")
            args += [min(years), max(years)]
    return where, args


def _candidates(user, pq, params, fuzzy=False, relaxed=False) -> list[tuple[int, float, str]]:
    """Step 1: (id, score, highlighted title) of every visible match, best first."""
    levels, own = search_scope(user)
    expr = build_expr(pq, weights(), fuzzy, relaxed=relaxed)
    where, args = _sql_filters(pq, params)
    where = ["statut = 'PUBLIE'", "(visibilite = ANY(%s) OR id = ANY(%s))", *where]
    args = [levels, own, *args]
    if expr is None:
        sql = (f"SELECT id, 0, '' FROM documents_document WHERE {' AND '.join(where)} "
               "ORDER BY publie_le DESC NULLS LAST, id DESC LIMIT %s")
        args.append(MAX_CANDIDATES)
    else:
        sql = (f"SELECT id, pdb.score(id), pdb.snippet(titre, start_tag => %s, end_tag => %s, "
               f"max_num_chars => 700) FROM documents_document WHERE id @@@ {expr[0]} AND "
               f"{' AND '.join(where)} ORDER BY 2 DESC, id LIMIT %s")
        args = [MARK_START, MARK_END, *expr[1], *args, MAX_CANDIDATES]
    with connection.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchall()


def explain_candidates_sql(user, q: str) -> str:
    """EXPLAIN output of step 1 (tests assert the ParadeDB scan is used)."""
    pq = parse_query(q)
    levels, own = search_scope(user)
    expr, args = build_expr(pq, weights())
    with connection.cursor() as cur:
        cur.execute(f"EXPLAIN SELECT id, pdb.score(id) FROM documents_document WHERE id @@@ {expr} "
                    "AND statut = 'PUBLIE' AND (visibilite = ANY(%s) OR id = ANY(%s)) "
                    "ORDER BY 2 DESC", [*args, levels, own])
        return "\n".join(r[0] for r in cur.fetchall())


def _snippets(pq: ParsedQuery, docs: list[Document]) -> dict[int, dict]:
    """Best passage per document (with page), or an abstract excerpt for PUBLIC_RESUME."""
    out: dict[int, dict] = {}
    full_text = [d.id for d in docs if d.visibilite != Visibilite.PUBLIC_RESUME]
    expr = build_expr(pq, {"texte": 1.0}, positive_only=True)
    if expr and full_text:
        sql = (f"SELECT document_id, page_debut, pdb.score(id), pdb.snippet(texte, start_tag => %s, "
               f"end_tag => %s, max_num_chars => 240) FROM documents_passage "
               f"WHERE id @@@ {expr[0]} AND document_id = ANY(%s) ORDER BY 3 DESC LIMIT 500")
        with connection.cursor() as cur:
            cur.execute(sql, [MARK_START, MARK_END, *expr[1], full_text])
            for doc_id, page, _, snip in cur.fetchall():
                if doc_id not in out and snip:
                    out[doc_id] = {"texte": highlight(snip), "page": page, "source": "texte"}
    missing = [d.id for d in docs if d.id not in out]
    expr = build_expr(pq, dict.fromkeys(RESUME_FIELDS, 1.0), positive_only=True)
    if expr and missing:
        cols = ", ".join(f"pdb.snippet({f}, start_tag => %s, end_tag => %s, max_num_chars => 240)"
                         for f in RESUME_FIELDS)
        sql = (f"SELECT id, {cols} FROM documents_document WHERE id @@@ {expr[0]} "
               "AND id = ANY(%s)")
        with connection.cursor() as cur:
            cur.execute(sql, [*[MARK_START, MARK_END] * len(RESUME_FIELDS), *expr[1], missing])
            for doc_id, *snips in cur.fetchall():
                if snip := next((s for s in snips if s), None):
                    out[doc_id] = {"texte": highlight(snip), "page": None, "source": "resume"}
    for d in docs:
        if d.id not in out:
            resume = d.resume_auteur_fr or d.resume_auteur_en or d.resume_auto
            if resume:
                out[d.id] = {"texte": html.escape(resume[:240]), "page": None, "source": "resume"}
    return out


def vocabulary(user) -> set[str]:
    """Words of titles and keywords of documents the user can see (for "Vouliez-vous dire")."""
    words = set()
    for titre, mots in searchable_documents(user).values_list("titre", "mots_cles_texte"):
        words.update(w.lower() for w in re.findall(r"\w{3,}", f"{titre} {mots}"))
    return words


def did_you_mean(user, q: str) -> str:
    pq = parse_query(q)
    terms = [c.value for c in pq.positive if c.kind == "term"]
    if not terms:
        return ""
    vocab = vocabulary(user)
    fixed = q
    for term in terms:
        if len(term) < 3 or term.lower() in vocab:
            continue
        match = difflib.get_close_matches(term.lower(), vocab, n=1, cutoff=0.75)
        if match:
            fixed = re.sub(rf"\b{re.escape(term)}\b", match[0], fixed)
    return fixed if fixed != q else ""


SORTS = {"annee": ("-annee", "titre"), "-annee": ("-annee",), "titre": ("titre",)}


def search(user, q: str, *, params: dict, sort: str = "", page: int = 1, page_size: int = 20,
           log: bool = True) -> dict:
    started = time.perf_counter()
    pq = parse_query(q)
    rows = _candidates(user, pq, params)
    fuzzy = relaxed = False
    # Feature flags (§31.4): each fallback can be switched off if it does not help the metrics.
    if not rows and len(pq.groups) > 1 and getattr(settings, "SEARCH_RELAXED_FALLBACK", True):
        rows, relaxed = _candidates(user, pq, params, relaxed=True), True
    if not rows and pq.positive and getattr(settings, "SEARCH_FUZZY_FALLBACK", True):
        rows, fuzzy = _candidates(user, pq, params, fuzzy=True, relaxed=relaxed), True
    scores = {r[0]: (r[1], r[2]) for r in rows}

    qs = Document.objects.filter(id__in=list(scores))
    if axe := params.get("axe") or pq.filters.get("axe"):
        qs = qs.filter(Q(axes__axe__slug=axe) | Q(axes__axe__intitule__icontains=axe),
                       axes__valide=True)
    if membre := params.get("membre"):
        qs = qs.filter(auteurs__membre__slug=membre)
    qs = qs.distinct()
    ids = set(qs.values_list("id", flat=True))
    facets = _facets(ids)

    if sort in SORTS:
        ordered = list(qs.order_by(*SORTS[sort]).values_list("id", flat=True))
    else:
        ordered = [r[0] for r in rows if r[0] in ids]
    total = len(ordered)
    page_ids = ordered[(page - 1) * page_size: page * page_size]
    docs = {d.id: d for d in Document.objects.filter(id__in=page_ids).select_related(
        "publication__venue").prefetch_related("auteurs__membre", "axes__axe")}
    page_docs = [docs[i] for i in page_ids]
    snippets = _snippets(pq, page_docs) if pq.positive else {}
    results = []
    for d in page_docs:
        score, title_snip = scores.get(d.id, (0, ""))
        results.append({
            "document": d,
            "score": round(float(score), 4),
            "titre_html": highlight(title_snip) if title_snip and MARK_START in title_snip
            else html.escape(d.titre),
            "extrait": snippets.get(d.id),
        })
    duration = int((time.perf_counter() - started) * 1000)
    if log and q.strip():
        RequeteLog.objects.create(texte=q[:500], mode="lexical", nb_resultats=total,
                                  duree_ms=duration)
    return {
        "count": total,
        "page": page,
        "page_size": page_size,
        "duree_ms": duration,
        "fuzzy": fuzzy,
        "relaxed": relaxed,
        "suggestion": did_you_mean(user, q) if total == 0 or fuzzy else "",
        "facettes": facets,
        "results": results,
    }


def _facets(ids: set[int]) -> dict[str, list[dict]]:
    """Counts over the visible, filtered result set only (§23.3)."""
    qs = Document.objects.filter(id__in=ids)
    labels = dict(Document.Type.choices)

    def counts(field_name, label=None, extra=None):
        rows = qs.filter(**(extra or {})).exclude(**{f"{field_name}__isnull": True}) \
            .values(field_name, *( [label] if label else [])) \
            .annotate(n=Count("id", distinct=True)).order_by("-n")
        return [{"valeur": str(r[field_name]), "libelle": str(r[label]) if label
                 else str(r[field_name]), "nombre": r["n"]} for r in rows if r[field_name] != ""]

    types = counts("type")
    for t in types:
        t["libelle"] = labels.get(t["valeur"], t["valeur"])
    annees = sorted(counts("annee"), key=lambda r: r["valeur"], reverse=True)
    auteurs = (qs.exclude(auteurs__membre__isnull=True)
               .values("auteurs__membre__slug", "auteurs__membre__prenom", "auteurs__membre__nom")
               .annotate(n=Count("id", distinct=True)).order_by("-n")[:20])
    return {
        "type": types,
        "annee": annees,
        "langue": counts("langue"),
        "axe": counts("axes__axe__slug", "axes__axe__intitule", {"axes__valide": True}),
        "auteur": [{"valeur": r["auteurs__membre__slug"], "nombre": r["n"],
                    "libelle": f'{r["auteurs__membre__prenom"]} {r["auteurs__membre__nom"]}'}
                   for r in auteurs],
        "classement": counts("publication__classement"),
    }
