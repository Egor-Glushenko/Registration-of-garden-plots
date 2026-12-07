"""Build the PR13, PR14 and PR15 reports on top of the title-page template."""
import pathlib
import shutil

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = pathlib.Path(r"C:\Users\samsu\Desktop\Registration-of-garden-plots-main")
TEMPLATE = pathlib.Path(r"C:\Users\samsu\Downloads\Template_Тит_лист (1).docx")
OUT = ROOT / "reports"
SHOTS = OUT / "screenshots"

FONT = "Times New Roman"
CODE = "Consolas"
STUDENT_SHORT = "Глущенко Е.И."
GROUP = "ЭФБО-09-24"


# --------------------------------------------------------------------------- #
# Title page helpers
# --------------------------------------------------------------------------- #
def fill_title_page(document, work_number, topic):
    paragraph = document.paragraphs[6]
    paragraph.runs[0].text = f"Практическое занятие № {work_number}"
    for run in paragraph.runs[1:]:
        run.text = ""
    paragraph.runs[0].font.name = FONT
    paragraph.runs[0].font.size = Pt(14)

    theme = document.paragraphs[9]
    theme.runs[0].text = "Тема работы: "
    for run in theme.runs[1:]:
        run.text = ""
    value_run = theme.add_run(topic)
    value_run.font.name = FONT
    value_run.font.size = Pt(14)

    table = document.tables[1]
    group_cell = table.cell(1, 2)
    group_cell.text = ""
    first = group_cell.paragraphs[0]
    first.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = first.add_run("студент группы")
    run.font.name = FONT
    run.font.size = Pt(12)
    second = group_cell.add_paragraph()
    second.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = second.add_run(GROUP)
    run.font.name = FONT
    run.font.size = Pt(12)
    run.bold = True

    name_cell = table.cell(1, 6)
    name_cell.text = ""
    name_paragraph = name_cell.paragraphs[0]
    name_paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = name_paragraph.add_run(STUDENT_SHORT)
    run.font.name = FONT
    run.font.size = Pt(12)


# --------------------------------------------------------------------------- #
# Content helpers
# --------------------------------------------------------------------------- #
def shade(element, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), fill)
    element.append(shd)


def paragraph(document, text="", *, bold=False, size=14, indent=True, align=None,
              space_after=0, space_before=0, italic=False, font=FONT):
    p = document.add_paragraph()
    fmt = p.paragraph_format
    fmt.first_line_indent = Cm(1.25) if indent else Cm(0)
    fmt.line_spacing = 1.5
    fmt.space_after = Pt(space_after)
    fmt.space_before = Pt(space_before)
    p.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.JUSTIFY
    if text:
        run = p.add_run(text)
        run.font.name = font
        run.font.size = Pt(size)
        run.bold = bold
        run.italic = italic
    return p


def heading(document, text, size=16):
    return paragraph(document, text, bold=True, size=size, indent=False,
                     align=WD_ALIGN_PARAGRAPH.LEFT, space_before=10, space_after=4)


def subheading(document, text, size=14):
    return paragraph(document, text, bold=True, size=size, indent=False,
                     align=WD_ALIGN_PARAGRAPH.LEFT, space_before=6, space_after=2)


def bullets(document, items, size=13.5):
    for item in items:
        try:
            p = document.add_paragraph(style="List Bullet")
        except KeyError:
            p = document.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.9)
            p.paragraph_format.first_line_indent = Cm(-0.45)
            marker = p.add_run("•  ")
            marker.font.name = FONT
            marker.font.size = Pt(size)
        fmt = p.paragraph_format
        fmt.line_spacing = 1.3
        fmt.space_after = Pt(2)
        run = p.add_run(item)
        run.font.name = FONT
        run.font.size = Pt(size)


def code(document, source, size=8.5):
    table = document.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    cell.width = Cm(16)
    shade(cell._tc.get_or_add_tcPr(), "F4F6F2")
    cell.text = ""
    p = cell.paragraphs[0]
    fmt = p.paragraph_format
    fmt.space_before = Pt(3)
    fmt.space_after = Pt(3)
    fmt.line_spacing = 1.0
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    lines = source.strip("\n").split("\n")
    for index, line in enumerate(lines):
        run = p.add_run(line)
        run.font.name = CODE
        run.font.size = Pt(size)
        if index < len(lines) - 1:
            run.add_break()
    paragraph(document, "", indent=False, space_after=2)


def _table_borders(table_obj):
    """Draw single borders; the title-page template has no «Table Grid» style."""
    tbl_pr = table_obj._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "808080")
        borders.append(element)
    tbl_pr.append(borders)


def table(document, headers, rows, widths, size=10, caption=None):
    table_obj = document.add_table(rows=1, cols=len(headers))
    try:
        table_obj.style = "Table Grid"
    except KeyError:
        _table_borders(table_obj)
    table_obj.alignment = WD_TABLE_ALIGNMENT.CENTER
    for index, header in enumerate(headers):
        cell = table_obj.rows[0].cells[index]
        cell.text = ""
        p = cell.paragraphs[0]
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(1)
        run = p.add_run(header)
        run.font.name = FONT
        run.font.size = Pt(size)
        run.bold = True
        shade(cell._tc.get_or_add_tcPr(), "E8EDE4")
    for row in rows:
        cells = table_obj.add_row().cells
        for index, value in enumerate(row):
            cell = cells[index]
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(1)
            run = p.add_run(str(value))
            run.font.name = FONT
            run.font.size = Pt(size)
    for row in table_obj.rows:
        for index, width in enumerate(widths):
            row.cells[index].width = Cm(width)
    if caption:
        p = paragraph(document, caption, size=11, indent=False, italic=True, space_before=2)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    paragraph(document, "", indent=False, space_after=2)


FIGURES = {"n": 0, "prefix": ""}


def reset_figures(prefix):
    FIGURES["n"] = 0
    FIGURES["prefix"] = prefix


def figure(document, relative_path, caption, width=16):
    path = SHOTS / relative_path
    if not path.exists():
        paragraph(document, f"[нет файла {relative_path}]", indent=False)
        return
    FIGURES["n"] += 1
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(4)
    p.add_run().add_picture(str(path), width=Cm(width))
    note = paragraph(document, f"Рисунок {FIGURES['prefix']}.{FIGURES['n']} – {caption}",
                     size=11, indent=False, italic=True, space_after=6)
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER


def appendix(document, title, figures):
    document.add_page_break()
    heading(document, title)
    for path, caption in figures:
        figure(document, path, caption)


def new_report():
    target = OUT / "_current.docx"
    shutil.copyfile(TEMPLATE, target)
    return Document(target)


def save_report(document, filename):
    path = OUT / filename
    document.save(path)
    (OUT / "_current.docx").unlink(missing_ok=True)
    print("saved", path.name)
