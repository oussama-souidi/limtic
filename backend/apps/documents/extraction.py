"""PDF text and metadata extraction with PyMuPDF (§25.2–25.6). Pure functions, no database."""

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field

import pymupdf


class ExtractionError(Exception):
    """Permanent failure (protected, corrupt, empty PDF): retrying won't help."""


DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+)", re.IGNORECASE)
YEAR_RE = re.compile(r"\b(19[89]\d|20[0-4]\d)\b")
PAGE_NUMBER_RE = re.compile(r"^\s*(page\s*)?\d{1,4}(\s*(/|of|sur)\s*\d{1,4})?\s*$", re.IGNORECASE)
BIBLIO_RE = re.compile(
    r"^\s*(\d+\.?\s*)?(references|bibliography|bibliographie|r[ée]f[ée]rences"
    r"( bibliographiques)?)\s*$", re.IGNORECASE,
)
ABSTRACT_RE = re.compile(r"^\s*(abstract|summary|r[ée]sum[ée])\s*[:.—–-]?\s*(.*)$", re.IGNORECASE)
KEYWORDS_RE = re.compile(
    r"^\s*(keywords|key words|index terms|mots[- ]cl[ée]s)\s*[:.—–-]?\s*(.*)$", re.IGNORECASE
)
HEADING_RE = re.compile(
    r"^\s*(((\d+(\.\d+)*\.?)|([IVX]+\.))\s+[A-ZÀ-Ý][^\n]{0,80}"
    r"|(introduction|conclusions?|related work|background|methodology|méthodologie"
    r"|acknowledg(e)?ments?|remerciements|table des matières|contents))\s*$",
    re.IGNORECASE,
)
AFFILIATION_WORDS = re.compile(
    r"universit|institut|department|d[ée]partement|laborato|school|facult|ecole|école|"
    r"@|tunis|street|avenue|centre|center", re.IGNORECASE,
)


def normalize(text: str) -> str:
    """NFKC, then de-hyphenate words split across lines."""
    # PostgreSQL text columns reject NUL; some PDF fonts emit it.
    text = unicodedata.normalize("NFKC", text).replace("\x00", "")
    text = re.sub(r"(\w)-\n\s*(\w)", r"\1\2", text)
    return re.sub(r"[ \t]+", " ", text)


def fold(text: str) -> str:
    """Lowercase, accents removed: for name matching and comparisons."""
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def open_pdf(path) -> pymupdf.Document:
    try:
        pdf = pymupdf.open(path)
    except Exception as exc:  # PyMuPDF raises several types for broken files
        raise ExtractionError("Fichier PDF corrompu ou illisible.") from exc
    if pdf.needs_pass or pdf.is_encrypted:
        raise ExtractionError("PDF protégé par mot de passe : retirez la protection et relancez.")
    if pdf.page_count == 0:
        raise ExtractionError("Fichier PDF corrompu : aucune page lisible.")
    return pdf


def _ordered_blocks(page) -> list[str]:
    """Text blocks in reading order; two-column pages are read left column then right."""
    blocks = [b for b in page.get_text("blocks") if b[6] == 0 and b[4].strip()]
    mid = page.rect.width / 2
    left = [b for b in blocks if b[2] <= mid + 10]
    right = [b for b in blocks if b[0] >= mid - 10]
    if len(left) >= 2 and len(right) >= 2:
        cols_top = min(b[1] for b in left + right)
        full = [b for b in blocks if b not in left and b not in right]
        above = sorted([b for b in full if b[1] < cols_top], key=lambda b: b[1])
        below = sorted([b for b in full if b[1] >= cols_top], key=lambda b: b[1])
        ordered = above + sorted(left, key=lambda b: b[1]) + sorted(right, key=lambda b: b[1])
        ordered += below
    else:
        ordered = sorted(blocks, key=lambda b: (round(b[1]), b[0]))
    return [b[4] for b in ordered]


def _edge_key(line: str) -> str:
    return re.sub(r"\d+", "#", line.strip().lower())


def _remove_headers_footers(pages: list[list[str]]) -> list[list[str]]:
    """Drop lines repeated at the top or bottom of many pages, and bare page numbers."""
    counts = Counter()
    for lines in pages:
        edges = {_edge_key(x) for x in lines[:2] + lines[-2:] if x.strip()}
        counts.update(edges)
    threshold = max(2, len(pages) // 2)
    repeated = {k for k, n in counts.items() if n >= threshold} if len(pages) >= 2 else set()
    out = []
    for lines in pages:
        kept = []
        for i, line in enumerate(lines):
            at_edge = i < 2 or i >= len(lines) - 2
            if PAGE_NUMBER_RE.match(line) or (at_edge and _edge_key(line) in repeated):
                continue
            kept.append(line)
        out.append(kept)
    return out


@dataclass
class Extracted:
    pages: list[str]  # cleaned body text per page (bibliography removed)
    bibliographie: str
    nb_pages: int
    pdf_title: str = ""
    pdf_year: int | None = None


def extract_text(path) -> Extracted:
    pdf = open_pdf(path)
    raw = []
    for page in pdf:
        text = "\n".join(_ordered_blocks(page))
        raw.append([x for x in normalize(text).split("\n")])
    if not any(line.strip() for lines in raw for line in lines):
        if pdf.is_repaired:
            raise ExtractionError("Fichier PDF corrompu ou incomplet.")
        raise ExtractionError(
            "Aucun texte extractible (PDF scanné ?) : l'OCR n'est pas encore disponible."
        )
    cleaned = _remove_headers_footers(raw)
    pages = ["\n".join(lines).strip() for lines in cleaned]
    biblio = ""
    # Bibliography: the last matching heading, in the second half of the document.
    for p in range(len(pages) - 1, len(pages) // 2 - 1, -1):
        lines = pages[p].split("\n")
        idx = next((i for i in range(len(lines) - 1, -1, -1) if BIBLIO_RE.match(lines[i])), None)
        if idx is not None:
            biblio = "\n".join(lines[idx + 1:] + [pg for pg in pages[p + 1:]])
            pages[p] = "\n".join(lines[:idx]).strip()
            pages[p + 1:] = ["" for _ in pages[p + 1:]]
            break
    meta = pdf.metadata or {}
    year = None
    if m := YEAR_RE.search(meta.get("creationDate", "") or ""):
        year = int(m.group(1))
    return Extracted(pages, biblio.strip(), pdf.page_count, normalize(meta.get("title") or "").strip(), year)


@dataclass
class Metadata:
    titre: str = ""
    auteurs: list[str] = field(default_factory=list)
    doi: str = ""
    annee: int | None = None
    mots_cles: list[str] = field(default_factory=list)
    resume_fr: str = ""
    resume_en: str = ""
    confiance: dict = field(default_factory=dict)


def _first_page_lines(path) -> list[tuple[str, float]]:
    """(text, font size) for each line of page 1, in reading order."""
    pdf = open_pdf(path)
    out = []
    for block in pdf[0].get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            # Rotated margin text (e.g. the arXiv stamp) is never title or authors.
            if abs(line["dir"][1]) > 0.1:
                continue
            spans = [s for s in line["spans"] if s["text"].strip()]
            if spans:
                text = normalize(" ".join(s["text"] for s in spans)).strip()
                if not re.search(r"[^\W\d_]{2}", text):  # line numbers, page marks
                    continue
                out.append((text, max(s["size"] for s in spans)))
    return out


def _split_names(line: str) -> list[str]:
    line = re.sub(r"[\d*†‡§¹²³⁴⁵⁶⁷⁸⁹]+", " ", line)
    parts = re.split(r",|;| and | et |&", line)
    names = []
    for p in (x.strip() for x in parts):
        words = p.split()
        if 2 <= len(words) <= 5 and not AFFILIATION_WORDS.search(p) and p[0].isupper():
            names.append(" ".join(words))
    return names


def _section_after(lines: list[str], start: int, first: str) -> str:
    """Text after a heading up to the next heading or keyword line."""
    body = [first] if first else []
    for line in lines[start + 1:]:
        if KEYWORDS_RE.match(line) or ABSTRACT_RE.match(line) or HEADING_RE.match(line):
            break
        body.append(line)
        if sum(len(x) for x in body) > 4000:
            break
    return re.sub(r"\s+", " ", " ".join(body)).strip()


def extract_metadata(path, extracted: Extracted, *, is_thesis=False, detect=None) -> Metadata:
    meta = Metadata()
    lines = _first_page_lines(path)

    # Title: the largest text on page 1.
    if lines:
        sizes = [s for _, s in lines]
        biggest = max(sizes)
        title_idx = [i for i, (_, s) in enumerate(lines) if s >= biggest - 0.5]
        meta.titre = re.sub(r"(\w)- (\w)", r"\1-\2",
                            " ".join(lines[i][0] for i in title_idx))[:700]
        median = sorted(sizes)[len(sizes) // 2]
        meta.confiance["titre"] = "vert" if biggest >= 1.3 * median and len(meta.titre) > 8 \
            else "orange"
        # Authors: the lines just after the title, before the abstract.
        for text, _ in lines[title_idx[-1] + 1: title_idx[-1] + 4]:
            if ABSTRACT_RE.match(text) or AFFILIATION_WORDS.search(text):
                break
            meta.auteurs += _split_names(text)
    if not meta.titre and extracted.pdf_title:
        meta.titre, meta.confiance["titre"] = extracted.pdf_title, "orange"
    meta.confiance.setdefault("titre", "rouge")
    meta.confiance["auteurs"] = "orange" if meta.auteurs else "rouge"

    head_pages = extracted.pages[: 15 if is_thesis else 3]
    head = "\n".join(head_pages)
    if m := DOI_RE.search(head):
        meta.doi, meta.confiance["doi"] = m.group(1).rstrip(".,;)"), "vert"
    else:
        meta.confiance["doi"] = "rouge"
    years = [int(y) for y in YEAR_RE.findall(extracted.pages[0] if extracted.pages else "")]
    if years:
        meta.annee, meta.confiance["annee"] = max(years), "orange"
    elif extracted.pdf_year:
        meta.annee, meta.confiance["annee"] = extracted.pdf_year, "orange"
    else:
        meta.confiance["annee"] = "rouge"

    head_lines = head.split("\n")
    for i, line in enumerate(head_lines):
        if (m := KEYWORDS_RE.match(line)) and not meta.mots_cles:
            text = _section_after(head_lines, i, m.group(2))[:600]
            meta.mots_cles = [k.strip(" .") for k in re.split(r"[,;·•]", text) if k.strip(" .")]
            meta.mots_cles = [k for k in meta.mots_cles if len(k) <= 80][:15]
        elif m := ABSTRACT_RE.match(line):
            text = _section_after(head_lines, i, m.group(2))
            if len(text) < 80:
                continue
            word = fold(m.group(1))
            lang = detect(text) if detect else ("fr" if word == "resume" else "en")
            if lang == "fr" and not meta.resume_fr:
                meta.resume_fr = text
            elif lang == "en" and not meta.resume_en:
                meta.resume_en = text
    meta.confiance["mots_cles"] = "vert" if meta.mots_cles else "rouge"
    meta.confiance["resume"] = "vert" if (meta.resume_fr or meta.resume_en) else "rouge"
    return meta


def split_passages(pages: list[str], size=250, overlap=45) -> list[dict]:
    """~250-word passages, ~18 % overlap, never crossing a section heading (§25.6)."""
    sections: list[tuple[str, list[tuple[str, int]]]] = [("", [])]
    for number, text in enumerate(pages, start=1):
        for line in text.split("\n"):
            if HEADING_RE.match(line) and len(line) < 90:
                sections.append((line.strip()[:255], []))
            sections[-1][1].extend((w, number) for w in line.split())
    passages = []
    for title, words in sections:
        start = 0
        while start < len(words):
            chunk = words[start: start + size]
            passages.append({
                "section": title,
                "page_debut": chunk[0][1],
                "page_fin": chunk[-1][1],
                "texte": " ".join(w for w, _ in chunk),
            })
            if start + size >= len(words):
                break
            start += size - overlap
    return passages


def match_names(names: list[str], membres) -> list[tuple[str, object | None]]:
    """Pair extracted names with `Membre` objects by normalised, order-insensitive name."""
    index = {frozenset(fold(f"{m.prenom} {m.nom}").split()): m for m in membres}
    return [(n, index.get(frozenset(fold(n).split()))) for n in names]
