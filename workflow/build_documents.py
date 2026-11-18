"""Сборка Markdown-файлов защиты и отчётов в DOCX/PDF (вне приложения)."""

from pathlib import Path
from xml.sax.saxutils import escape

import markdown
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.shared import Cm, Pt
from lxml import html
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    XPreformatted,
)

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
for name, file in [
    ("Body", "DejaVuSans.ttf"),
    ("Bold", "DejaVuSans-Bold.ttf"),
    ("Code", "DejaVuSansMono.ttf"),
]:
    pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / file)))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Bold")


def text(node):
    return node.text_content().strip()


def inline(node):
    """Только безопасные элементы форматирования для ReportLab."""
    result = escape(node.text or "")
    for child in node:
        content = inline(child)
        if child.tag in ("strong", "b"):
            content = "<b>" + content + "</b>"
        elif child.tag == "code":
            content = '<font name="Code">' + content + "</font>"
        elif child.tag == "br":
            content = "<br/>"
        result += content + escape(child.tail or "")
    return result


def title_data(number):
    return [
        "МИНОБРНАУКИ РОССИИ",
        "Федеральное государственное бюджетное образовательное учреждение",
        "высшего образования",
        "«МИРЭА — Российский технологический университет»",
        "РТУ МИРЭА",
        "Институт перспективных технологий и индустриального программирования",
        "Кафедра индустриального программирования",
        f"Практическая работа № {number}",
        "по дисциплине «Технологии разработки приложений на базе фреймворков»",
        {
            9: "Модели Django, связи и операции через ORM",
            10: "Django Admin и дополнительные возможности ORM",
            11: "Формы в Django",
        }[number],
        "Индивидуальный проект CineMatch",
        "Выполнил: студент группы ЭФБО-17-24",
        "Епифанов Денис Андреевич",
        "Приняла: Ящун Татьяна Викторовна",
        "Москва, 2026",
    ]


def make_docx(nodes, target, report, number):
    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21)
    sec.top_margin = sec.bottom_margin = Cm(1.7)
    sec.left_margin = sec.right_margin = Cm(1.8)
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5 if report else 11)
    style.paragraph_format.space_after = Pt(6)
    if report:
        for i, line in enumerate(title_data(number)):
            p = doc.add_paragraph(line)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(12 if i < 7 else 20)
            if i == 7:
                p.runs[0].bold = True
                p.runs[0].font.size = Pt(18)
        doc.add_page_break()
    for node in nodes:
        tag = node.tag
        if tag in ("h1", "h2", "h3"):
            doc.add_heading(text(node), min(int(tag[1]), 3))
        elif tag == "p":
            p = doc.add_paragraph()

            # Сохраняем выделение и inline code простым проходом HTML.
            def add_runs(element):
                if element.text:
                    p.add_run(element.text)
                for child in element:
                    run = p.add_run(child.text_content())
                    run.bold = child.tag == "strong"
                    if child.tag == "code":
                        run.font.name = "DejaVu Sans Mono"
                        run.font.size = Pt(9)
                    if child.tail:
                        p.add_run(child.tail)

            add_runs(node)
        elif tag in ("ol", "ul"):
            for item in node:
                doc.add_paragraph(
                    text(item),
                    style="List Number" if tag == "ol" else "List Bullet",
                )
        elif tag == "pre":
            p = doc.add_paragraph()
            run = p.add_run(text(node))
            run.font.name = "DejaVu Sans Mono"
            run.font.size = Pt(8.5)
            p.paragraph_format.space_after = Pt(10)
        elif tag == "table":
            rows = node.xpath(".//tr")
            count = len(rows[0])
            table = doc.add_table(rows=0, cols=count)
            table.style = "Light Shading Accent 1"
            for index, row in enumerate(rows):
                cells = table.add_row().cells
                for cell, content in zip(cells, row):
                    cell.text = text(content)
                    for p in cell.paragraphs:
                        for run in p.runs:
                            run.font.size = Pt(8.5)
                if index == 0:
                    repeat = OxmlElement("w:tblHeader")
                    table.rows[0]._tr.get_or_add_trPr().append(repeat)
            doc.add_paragraph()
    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run(f"CineMatch · ПР{number} · ")
    fld = OxmlElement("w:fldSimple")
    fld.set(
        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}instr",
        "PAGE",
    )
    footer._p.append(fld)
    doc.save(target)


def make_pdf(nodes, target, report, number):
    normal = ParagraphStyle(
        "body",
        fontName="Body",
        fontSize=9.4 if report else 10,
        leading=13 if report else 14.5,
        spaceAfter=7,
    )
    headings = {
        "h1": ParagraphStyle(
            "h1x",
            parent=normal,
            fontName="Bold",
            fontSize=18,
            leading=23,
            spaceBefore=8,
            spaceAfter=15,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "h2x",
            parent=normal,
            fontName="Bold",
            fontSize=13,
            leading=16 if report else 18,
            spaceBefore=9 if report else 13,
            spaceAfter=6 if report else 8,
            keepWithNext=True,
        ),
        "h3": ParagraphStyle(
            "h3x",
            parent=normal,
            fontName="Bold",
            fontSize=10.5,
            leading=15,
            spaceBefore=9,
            spaceAfter=5,
            keepWithNext=True,
        ),
    }
    small = ParagraphStyle("smallx", parent=normal, fontSize=8.2, leading=11)
    code = ParagraphStyle(
        "codex",
        parent=normal,
        fontName="Code",
        fontSize=7.5,
        leading=10,
        backColor=colors.HexColor("#f1f3f5"),
        borderPadding=8,
        spaceAfter=12,
    )
    center = ParagraphStyle(
        "centerx",
        parent=normal,
        alignment=TA_CENTER,
        fontSize=11,
        leading=16,
        spaceAfter=12,
    )
    story = []
    if report:
        for i, line in enumerate(title_data(number)):
            if i in (7, 10, 13):
                story.append(Spacer(1, 16 * mm if i == 7 else 8 * mm))
            story.append(Paragraph(escape(line), center))
        story.append(PageBreak())
    width = A4[0] - 32 * mm
    for node in nodes:
        tag = node.tag
        if tag in headings:
            story.append(Paragraph(inline(node), headings[tag]))
        elif tag == "p":
            story.append(Paragraph(inline(node), normal))
        elif tag in ("ol", "ul"):
            for i, item in enumerate(node, 1):
                prefix = str(i) + ". " if tag == "ol" else "• "
                story.append(Paragraph(prefix + inline(item), normal))
        elif tag == "pre":
            story.append(XPreformatted(escape(text(node)), code))
        elif tag == "table":
            data = [
                [Paragraph(inline(cell), small) for cell in row]
                for row in node.xpath(".//tr")
            ]
            cols = len(data[0])
            if cols == 4:
                widths = [8 * mm, 33 * mm, 51 * mm, width - 92 * mm]
            elif cols == 3:
                widths = [8 * mm, 88 * mm, width - 96 * mm]
            else:
                widths = [width * 0.48, width * 0.52]
            table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
            table.setStyle(
                TableStyle(
                    [
                        (
                            "BACKGROUND",
                            (0, 0),
                            (-1, 0),
                            colors.HexColor("#dfe8ef"),
                        ),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.HexColor("#f7f8fa")],
                        ),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        (
                            "GRID",
                            (0, 0),
                            (-1, -1),
                            0.3,
                            colors.HexColor("#c7cdd3"),
                        ),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.extend([table, Spacer(1, 10)])

    def footer(canvas, doc):
        canvas.setFont("Body", 8)
        canvas.setFillColor(colors.HexColor("#687078"))
        canvas.drawString(16 * mm, 10 * mm, f"CineMatch · ПР{number}")
        canvas.drawRightString(A4[0] - 16 * mm, 10 * mm, str(doc.page))

    pdf = SimpleDocTemplate(
        str(target),
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=17 * mm,
        title=f"CineMatch — {target.stem}",
        author="Епифанов Денис Андреевич",
    )
    pdf.build(story, onFirstPage=footer, onLaterPages=footer)


def main():
    for number in (9, 10, 11):
        for name in ("Защита", "Отчет"):
            source = DOCS / f"{name}_ПР{number}.md"
            report = name == "Отчет"
            md = source.read_text()
            # Титульные сведения уже вынесены на отдельную страницу отчёта.
            if report:
                md = (
                    md[:md.index("\n\n**Тема:")]
                    + "\n\n"
                    + md[md.index("## Цель"):]
                )
            tree = html.fromstring(
                "<div>"
                + markdown.markdown(
                    md,
                    extensions=["tables", "fenced_code"],
                )
                + "</div>"
            )
            make_docx(list(tree), source.with_suffix(".docx"), report, number)
            make_pdf(list(tree), source.with_suffix(".pdf"), report, number)
            print(source.stem, "DOCX + PDF")


if __name__ == "__main__":
    main()
