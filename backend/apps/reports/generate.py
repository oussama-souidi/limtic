"""Report files (§17): DOCX (python-docx), PDF (Gotenberg/LibreOffice), XLSX per table, ZIP."""

import hashlib
import io
import json
import logging
import zipfile

import requests
from django.conf import settings
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from openpyxl import Workbook
from openpyxl.styles import Font

from apps.core.files import write_private

log = logging.getLogger(__name__)
WATERMARK = "PROVISOIRE – NON VALIDÉ"


def _repeat_header(row):
    """Mark a table row as header: Word/LibreOffice repeat it on every page (§17.2)."""
    tr_pr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    tr_pr.append(el)


def _cell_text(value):
    return "" if value is None else str(value)


def build_docx(data: dict) -> bytes:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10)
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = sec.page_height, sec.page_width
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Cm(1.6))
    if data["provisoire"]:
        p = sec.header.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(WATERMARK)
        run.bold = True
        run.font.size = Pt(20)
        run.font.color.rgb = RGBColor(0xC0, 0x39, 0x2B)

    for line in data["entete"]:
        p = doc.add_paragraph(line)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h = doc.add_heading(data["titre"], level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    ident = data["identite"]
    for label, value in [
        ("Université/Centre de recherche/EPS", ident.get("universite")),
        ("Établissement", ident.get("etablissement")),
        ("Dénomination LR/UR", ident.get("denomination")),
        ("Code structure", ident.get("code")),
        ("Chef LR/UR", ident.get("chef_nom")),
        ("Grade", ident.get("chef_grade")),
        ("Fonction administrative", ident.get("fonction_administrative")),
        ("Tél. fixe", ident.get("telephone")), ("Fax", ident.get("fax")),
        ("E-mail", ident.get("email")), ("Site web LR/UR", ident.get("site_web")),
    ]:
        p = doc.add_paragraph()
        p.add_run(f"{label} : ").bold = True
        p.add_run(_cell_text(value))

    doc.add_heading("Résumé des activités du LR/UR", level=1)
    for label, key in [("Historique du LR/UR", "historique"),
                       ("Thématiques essentielles de recherche", "thematiques"),
                       ("Bilan global des activités de recherche", "bilan")]:
        doc.add_heading(label, level=2)
        doc.add_paragraph(data["resume"][key])

    doc.add_heading(f"Résumé du rapport {data['annee']}", level=1)
    recap = doc.add_table(rows=1, cols=2)
    recap.style = "Table Grid"
    recap.rows[0].cells[0].text, recap.rows[0].cells[1].text = "Rubrique", "Nombre"
    _repeat_header(recap.rows[0])
    for s in data["sections"]:
        row = recap.add_row().cells
        row[0].text = f"{s['code']} - {s['titre']}"
        row[0].paragraphs[0].runs[0].bold = True
        for t in s["tableaux"]:
            row = recap.add_row().cells
            row[0].text = f"{t['numero']} {t['titre']}"
            row[1].text = t["valeur"]

    for s in data["sections"]:
        doc.add_heading(f"{s['code']} - {s['titre']}", level=1)
        for t in s["tableaux"]:
            doc.add_heading(f"{t['numero']} {t['titre']}", level=2)
            cols = t["colonnes"]
            table = doc.add_table(rows=1, cols=len(cols))
            table.style = "Table Grid"
            for i, (_, label) in enumerate(cols):
                table.rows[0].cells[i].text = label
                table.rows[0].cells[i].paragraphs[0].runs[0].bold = True
            _repeat_header(table.rows[0])
            for r in t["lignes"]:
                cells = table.add_row().cells
                for i, (key, _) in enumerate(cols):
                    cells[i].text = _cell_text(r.get(key))  # never truncated (§17.3)
            if t["code"] == "budget":
                cells = table.add_row().cells
                cells[0].text = "Total"
                for i, key in ((1, "disponibles"), (2, "engages"), (3, "reliquat")):
                    cells[i].text = str(sum(float(r[key]) for r in t["lignes"]))
            elif t["total"]:
                doc.add_paragraph().add_run(f"{t['total']} : {t['valeur']}").bold = True
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def build_xlsx(table: dict) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = table["numero"]
    ws.append([table["titre"]])
    ws["A1"].font = Font(bold=True)
    ws.append([label for _, label in table["colonnes"]])
    for c in ws[2]:
        c.font = Font(bold=True)
    for r in table["lignes"]:
        ws.append([_cell_text(r.get(k)) for k, _ in table["colonnes"]])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def to_pdf(docx: bytes, name: str) -> bytes | None:
    """Convert with Gotenberg (LibreOffice) so the PDF matches the Word file (§17.2)."""
    url = settings.GOTENBERG_URL
    if not url:
        return None
    try:
        r = requests.post(f"{url.rstrip('/')}/forms/libreoffice/convert",
                          files={"files": (f"{name}.docx", docx)}, timeout=120)
        r.raise_for_status()
        return r.content
    except requests.RequestException as e:
        log.warning("PDF conversion failed: %s", e)
        return None


def generate_files(rapport, data: dict) -> dict:
    """Write all formats for a RapportGenere; returns the `fichiers` dict (path/size/sha256)."""
    base = rapport.nom_base + ("_avec_CIN" if rapport.avec_cin else "")
    folder = f"rapports/{rapport.campagne.annee}/v{rapport.version}{'_cin' if rapport.avec_cin else ''}"
    outputs = {"docx": build_docx(data)}
    pdf = to_pdf(outputs["docx"], base)
    if pdf:
        outputs["pdf"] = pdf
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{base}.docx", outputs["docx"])
        if pdf:
            z.writestr(f"{base}.pdf", pdf)
        for s in data["sections"]:
            for t in s["tableaux"]:
                z.writestr(f"tableaux/{t['numero']}_{t['code']}.xlsx", build_xlsx(t))
    outputs["zip"] = zbuf.getvalue()
    fichiers = {}
    for fmt, content in outputs.items():
        path = f"{folder}/{base}.{fmt}"
        write_private(path, content, encrypt=rapport.avec_cin)
        fichiers[fmt] = {"path": path, "nom": f"{base}.{fmt}", "size": len(content),
                         "sha256": hashlib.sha256(content).hexdigest()}
    return fichiers


def snapshot(data: dict, *, encrypt: bool) -> str:
    from cryptography.fernet import Fernet

    raw = json.dumps(data, ensure_ascii=False, default=str)
    return Fernet(settings.CIN_ENCRYPTION_KEY).encrypt(raw.encode()).decode() if encrypt else raw
