"""Generates small synthetic PDFs for tests, the seed command and the evaluation corpus.

Every text here is invented for the demo; no real manuscript is used.
"""

import html
import io
from dataclasses import dataclass, field

import pymupdf

A4 = pymupdf.paper_rect("a4")
MARGIN = 54


@dataclass
class Paper:
    titre: str
    auteurs: list[str]
    abstract: str = ""
    resume: str = ""
    keywords: list[str] = field(default_factory=list)
    sections: list[tuple[str, str]] = field(default_factory=list)
    references: list[str] = field(default_factory=list)
    affiliation: str = "Laboratoire LIMTIC, Institut Supérieur d'Informatique, Ariana"
    header: str = "Journal of Synthetic Research, Vol. 3"
    doi: str = ""
    annee: int = 2024
    two_columns: bool = False


def _html(p: Paper) -> str:
    e = html.escape
    parts = [
        f'<h1 style="font-size:20pt">{e(p.titre)}</h1>',
        f'<p style="font-size:11pt">{e(", ".join(p.auteurs))}</p>',
        f'<p style="font-size:8pt">{e(p.affiliation)} — {p.annee}'
        + (f" — DOI: {e(p.doi)}" if p.doi else "") + "</p>",
    ]
    if p.abstract:
        parts.append(f'<p style="font-size:10pt"><b>Abstract</b></p><p>{e(p.abstract)}</p>')
    if p.resume:
        parts.append(f'<p style="font-size:10pt"><b>Résumé</b></p><p>{e(p.resume)}</p>')
    if p.keywords:
        parts.append(f"<p>Keywords: {e(', '.join(p.keywords))}</p>")
    for i, (heading, body) in enumerate(p.sections, start=1):
        parts.append(f'<p style="font-size:10pt"><b>{i}. {e(heading)}</b></p>')
        parts += [f"<p>{e(par)}</p>" for par in body.split("\n\n")]
    if p.references:
        parts.append('<p style="font-size:10pt"><b>References</b></p>')
        parts += [f"<p>[{i}] {e(r)}</p>" for i, r in enumerate(p.references, start=1)]
    return "".join(parts)


def build_pdf(p: Paper, *, password: str | None = None) -> bytes:
    css = "* {font-family: sans-serif; font-size: 9.5pt;} p {margin-bottom: 4pt;}"
    story = pymupdf.Story(_html(p), user_css=css)
    buf = io.BytesIO()
    writer = pymupdf.DocumentWriter(buf)
    body = A4 + (MARGIN, MARGIN + 10, -MARGIN, -MARGIN)
    gap = 14
    half = (body.width - gap) / 2
    cols = [
        pymupdf.Rect(body.x0, body.y0, body.x0 + half, body.y1),
        pymupdf.Rect(body.x0 + half + gap, body.y0, body.x1, body.y1),
    ]
    more = True
    while more:
        device = writer.begin_page(A4)
        for rect in (cols if p.two_columns else [body]):
            more, _ = story.place(rect)
            story.draw(device)
            if not more:
                break
        writer.end_page()
    writer.close()

    pdf = pymupdf.open("pdf", buf.getvalue())
    for n, page in enumerate(pdf, start=1):
        page.insert_text((MARGIN, 36), p.header, fontsize=8)
        page.insert_text((A4.width / 2, A4.height - 28), str(n), fontsize=8)
    pdf.set_metadata({"title": p.titre, "creationDate": f"D:{p.annee}0101000000"})
    out = io.BytesIO()
    if password:
        pdf.save(out, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw=password,
                 owner_pw=password + "-owner")
    else:
        pdf.save(out)
    return out.getvalue()


LOREM_EN = (
    "The proposed method is evaluated on a public benchmark and compared with strong baselines. "
    "Results show consistent improvements in accuracy while keeping the computational cost low. "
    "We discuss limitations, threats to validity and directions for future research in detail. "
)
LOREM_FR = (
    "La méthode proposée est évaluée sur un jeu de données public et comparée à des approches "
    "de référence. Les résultats montrent une amélioration nette de la précision pour un coût "
    "de calcul réduit. Nous discutons les limites et les perspectives de ce travail. "
)
