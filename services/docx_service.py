"""Generación de la cotización en Word (.docx) con python-docx."""
from __future__ import annotations

from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Emu, Mm, Pt, RGBColor
from PIL import Image

from services import brand, presentation

CONTENT_W_MM = 182
MM_TO_TWIPS = 56.6929


# ---------------------------------------------------------------------------
# Utilidades de formato
# ---------------------------------------------------------------------------
def _rgb(value: str | None, fallback: str) -> RGBColor:
    raw = (value or fallback).lstrip("#")
    if len(raw) == 3:
        raw = "".join(char * 2 for char in raw)
    try:
        return RGBColor.from_string(raw.upper())
    except ValueError:
        return RGBColor.from_string(fallback.lstrip("#").upper())


def _tint(value: str | None, factor: float, fallback: str = "#0F3D5E") -> RGBColor:
    red, green, blue = presentation.hex_to_rgb(value or fallback)
    blend = lambda channel: int(channel + (255 - channel) * factor)  # noqa: E731
    return RGBColor(blend(red), blend(green), blend(blue))


def _shade(cell, color: RGBColor) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    for old in tc_pr.findall(qn("w:shd")):
        tc_pr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), str(color))
    tc_pr.append(shd)


def _para_shade(paragraph, color: RGBColor) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), str(color))
    p_pr.append(shd)


def _table_borders(
    table, color: str = "DCE4EB", size: int = 4, inside: bool = True
) -> None:
    tbl_pr = table._tbl.tblPr
    for old in tbl_pr.findall(qn("w:tblBorders")):
        tbl_pr.remove(old)
    borders = OxmlElement("w:tblBorders")
    edges = ["top", "left", "bottom", "right"]
    if inside:
        edges += ["insideH", "insideV"]
    for edge in edges:
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), str(size))
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)
        borders.append(element)
    tbl_pr.append(borders)


def _no_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    for old in tbl_pr.findall(qn("w:tblBorders")):
        tbl_pr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "nil")
        borders.append(element)
    tbl_pr.append(borders)


def _cell_margins(cell, top=1.4, bottom=1.4, left=2.0, right=2.0) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    for old in tc_pr.findall(qn("w:tcMar")):
        tc_pr.remove(old)
    margins = OxmlElement("w:tcMar")
    for side, value in (
        ("top", top),
        ("bottom", bottom),
        ("left", left),
        ("right", right),
    ):
        element = OxmlElement(f"w:{side}")
        element.set(qn("w:w"), str(int(value * MM_TO_TWIPS)))
        element.set(qn("w:type"), "dxa")
        margins.append(element)
    tc_pr.append(margins)


def _cell_borders(
    cell,
    bottom: str | None = None,
    top: str | None = None,
    left: str | None = None,
    right: str | None = None,
    size: int = 4,
) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge, color in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        if not color:
            continue
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), str(size))
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color.lstrip("#"))
        borders.append(element)
    if len(borders):
        tc_pr.append(borders)


def _fixed_layout(table) -> None:
    tbl_pr = table._tbl.tblPr
    for old in tbl_pr.findall(qn("w:tblLayout")):
        tbl_pr.remove(old)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)


def _set_widths(table, widths_mm: list[float]) -> None:
    table.autofit = False
    _fixed_layout(table)
    for index, width in enumerate(widths_mm):
        table.columns[index].width = Mm(width)
    for row in table.rows:
        for index, width in enumerate(widths_mm):
            if index < len(row.cells):
                row.cells[index].width = Mm(width)


def _clear_cell(cell) -> None:
    for paragraph in list(cell.paragraphs):
        paragraph._element.getparent().remove(paragraph._element)


def _tiny_paragraph(cell) -> None:
    paragraph = cell.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = Pt(1)
    run = paragraph.add_run("")
    run.font.size = Pt(1)


def _write(
    cell,
    text: str,
    size: float = 8,
    bold: bool = False,
    color: RGBColor | None = None,
    align: WD_ALIGN_PARAGRAPH | None = None,
    space_before: float = 0,
    space_after: float = 0,
    first: bool = True,
    italic: bool = False,
):
    if first and cell.paragraphs:
        paragraph = cell.paragraphs[0]
    else:
        paragraph = cell.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(space_before)
    paragraph.paragraph_format.space_after = Pt(space_after)
    paragraph.paragraph_format.line_spacing = 1.05
    if align is not None:
        paragraph.alignment = align
    run = paragraph.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    return paragraph


def _para_border(paragraph, edge: str, color: str, size: int) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    for old in p_pr.findall(qn("w:pBdr")):
        p_pr.remove(old)
    borders = OxmlElement("w:pBdr")
    element = OxmlElement(f"w:{edge}")
    element.set(qn("w:val"), "single")
    element.set(qn("w:sz"), str(size))
    element.set(qn("w:space"), "1")
    element.set(qn("w:color"), color.lstrip("#"))
    borders.append(element)
    p_pr.append(borders)


def _spacer(container, millimeters: float = 3) -> None:
    paragraph = container.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(millimeters * 2.83)
    paragraph.paragraph_format.line_spacing = Pt(1)
    run = paragraph.add_run("")
    run.font.size = Pt(1)


def _fit_mm(path: str, max_w: float, max_h: float) -> tuple[float, float]:
    with Image.open(path) as image:
        width, height = image.size
    if not width or not height:
        return max_w, max_h
    scale = min(max_w / width, max_h / height)
    return width * scale, height * scale


def _field(paragraph, instruction: str) -> None:
    """Inserta un campo de Word (por ejemplo PAGE o NUMPAGES)."""

    def _run_with(element):
        run = paragraph.add_run()
        run.font.size = Pt(6.5)
        run._r.append(element)
        return run

    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    _run_with(begin)

    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    _run_with(instr)

    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    _run_with(separate)

    text = OxmlElement("w:t")
    text.text = "1"
    _run_with(text)

    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    _run_with(end)


# ---------------------------------------------------------------------------
# Encabezado, marca de agua y pie
# ---------------------------------------------------------------------------
def _watermark_xml(rel_id: str, width_mm: float, height_mm: float) -> str:
    cx = int(Mm(width_mm))
    cy = int(Mm(height_mm))
    return f"""
    <w:drawing xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
               xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
               xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
               xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"
               xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
      <wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0"
                 relativeHeight="0" behindDoc="1" locked="0" layoutInCell="1" allowOverlap="1">
        <wp:simplePos x="0" y="0"/>
        <wp:positionH relativeFrom="page"><wp:align>center</wp:align></wp:positionH>
        <wp:positionV relativeFrom="page"><wp:align>center</wp:align></wp:positionV>
        <wp:extent cx="{cx}" cy="{cy}"/>
        <wp:effectExtent l="0" t="0" r="0" b="0"/>
        <wp:wrapNone/>
        <wp:docPr id="1001" name="Marca de agua"/>
        <wp:cNvGraphicFramePr>
          <a:graphicFrameLocks noChangeAspect="1"/>
        </wp:cNvGraphicFramePr>
        <a:graphic>
          <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
            <pic:pic>
              <pic:nvPicPr>
                <pic:cNvPr id="1001" name="Marca de agua"/>
                <pic:cNvPicPr/>
              </pic:nvPicPr>
              <pic:blipFill>
                <a:blip r:embed="{rel_id}"/>
                <a:stretch><a:fillRect/></a:stretch>
              </pic:blipFill>
              <pic:spPr>
                <a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
                <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
              </pic:spPr>
            </pic:pic>
          </a:graphicData>
        </a:graphic>
      </wp:anchor>
    </w:drawing>
    """


def _build_header(section, data: dict[str, Any]) -> None:
    header = section.header
    header.is_linked_to_previous = False
    primary = _rgb(data["primary_color"], "#0F3D5E")
    accent = _rgb(data["accent_color"], "#C8A24A")

    # Párrafo inicial: aloja la marca de agua anclada (no ocupa espacio real).
    watermark_paragraph = header.paragraphs[0]
    watermark_paragraph.paragraph_format.space_before = Pt(0)
    watermark_paragraph.paragraph_format.space_after = Pt(0)
    watermark_paragraph.paragraph_format.line_spacing = Pt(1)
    run = watermark_paragraph.add_run("")
    run.font.size = Pt(1)

    asset = brand.watermark_asset(data["company"])
    if asset:
        path, px_w, px_h = asset
        try:
            width_mm = min(max(data["watermark_width_mm"], 25), 190)
            height_mm = width_mm * px_h / px_w
            if height_mm > 225:
                height_mm = 225
                width_mm = height_mm * px_w / px_h
            rel_id, _image = header.part.get_or_add_image(path)
            drawing = parse_xml(_watermark_xml(rel_id, width_mm, height_mm))
            run._r.append(drawing)
        except Exception:  # noqa: BLE001
            pass

    table = header.add_table(rows=1, cols=2, width=Mm(CONTENT_W_MM))
    _no_borders(table)
    _set_widths(table, [52, CONTENT_W_MM - 52])
    left_cell, right_cell = table.rows[0].cells
    for cell in (left_cell, right_cell):
        _cell_margins(cell, top=0, bottom=0.5, left=0, right=0)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    logo = data.get("logo_path")
    if logo:
        try:
            width_mm, height_mm = _fit_mm(logo, 44, 18)
            left_cell.paragraphs[0].add_run().add_picture(
                logo, width=Mm(width_mm), height=Mm(height_mm)
            )
        except Exception:  # noqa: BLE001
            logo = None
    if not logo:
        _shade(left_cell, primary)
        _write(
            left_cell,
            data["company_initials"],
            size=19,
            bold=True,
            color=RGBColor(0xFF, 0xFF, 0xFF),
            align=WD_ALIGN_PARAGRAPH.CENTER,
        )
        left_cell.paragraphs[0].paragraph_format.space_before = Pt(4)
        left_cell.paragraphs[0].paragraph_format.space_after = Pt(4)

    company = data["company"]
    _write(
        right_cell,
        company.get("name") or "MI EMPRESA",
        size=12.5,
        bold=True,
        color=primary,
        align=WD_ALIGN_PARAGRAPH.RIGHT,
    )
    meta_parts = [
        company.get("nit"),
        " · ".join(part for part in [company.get("address"), company.get("city")] if part),
        " · ".join(part for part in [company.get("phone"), company.get("email")] if part),
        company.get("website"),
    ]
    meta_parts = [part for part in meta_parts if part]
    for index, part in enumerate(meta_parts):
        _write(
            right_cell,
            str(part),
            size=7,
            color=_rgb("#667788", "#667788"),
            align=WD_ALIGN_PARAGRAPH.RIGHT,
            first=False,
            space_after=0.5,
        )

    rule = header.add_paragraph()
    rule.paragraph_format.space_before = Pt(1)
    rule.paragraph_format.space_after = Pt(0)
    rule.paragraph_format.line_spacing = Pt(1)
    rule.add_run("").font.size = Pt(1)
    _para_border(rule, "bottom", str(primary), 14)

    accent_rule = header.add_paragraph()
    accent_rule.paragraph_format.space_before = Pt(0)
    accent_rule.paragraph_format.space_after = Pt(0)
    accent_rule.paragraph_format.line_spacing = Pt(1)
    accent_rule.add_run("").font.size = Pt(1)
    _para_border(accent_rule, "bottom", str(accent), 5)


def _build_footer(section, data: dict[str, Any]) -> None:
    footer = section.footer
    footer.is_linked_to_previous = False
    paragraph = footer.paragraphs[0]
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(1)
    _para_border(paragraph, "top", "DCE4EB", 4)

    company_parts = [
        data["company"].get("name"),
        data["company"].get("nit"),
        data["company"].get("phone"),
        data["company"].get("email"),
    ]
    company_line = " · ".join(part for part in company_parts if part)
    run = paragraph.add_run(company_line[:120])
    run.font.size = Pt(6.3)
    run.font.color.rgb = _rgb("#667788", "#667788")

    run = paragraph.add_run("\tPágina ")
    run.font.size = Pt(6.3)
    run.font.color.rgb = _rgb("#667788", "#667788")
    _field(paragraph, "PAGE")
    run = paragraph.add_run(" de ")
    run.font.size = Pt(6.3)
    run.font.color.rgb = _rgb("#667788", "#667788")
    _field(paragraph, "NUMPAGES")

    paragraph.paragraph_format.tab_stops.add_tab_stop(
        Mm(CONTENT_W_MM), alignment=WD_TAB_ALIGNMENT.RIGHT
    )

    note = data.get("footer_note") or ""
    if note:
        note_paragraph = footer.add_paragraph()
        note_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        note_paragraph.paragraph_format.space_before = Pt(0)
        note_paragraph.paragraph_format.space_after = Pt(0)
        note_run = note_paragraph.add_run(note[:180])
        note_run.font.size = Pt(5.8)
        note_run.italic = True
        note_run.font.color.rgb = _rgb("#8A99A8", "#8A99A8")


# ---------------------------------------------------------------------------
# Bloques del documento
# ---------------------------------------------------------------------------
def _title_band(document, data, styles):
    primary = _rgb(data["primary_color"], "#0F3D5E")
    light = _rgb("#AFC4D5", "#AFC4D5")
    table = document.add_table(rows=1, cols=2)
    _no_borders(table)
    _set_widths(table, [110, 72])
    left, right = table.rows[0].cells
    for cell in (left, right):
        _shade(cell, primary)
        _cell_margins(cell, top=3.4, bottom=3.4, left=4.2, right=4.2)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    _write(
        left,
        "COTIZACIÓN",
        size=14,
        bold=True,
        color=RGBColor(0xFF, 0xFF, 0xFF),
    )
    _write(
        left,
        f"{data['quote_number']}   ·   {data['status']}",
        size=8,
        color=light,
        first=False,
        space_before=1,
    )
    for index, row in enumerate(data["meta"]):
        paragraph = right.paragraphs[0] if index == 0 else right.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(1.2)
        label = paragraph.add_run(f"{row['label'].upper()}   ")
        label.font.size = Pt(5.8)
        label.bold = True
        label.font.color.rgb = light
        value = paragraph.add_run(row["value"])
        value.font.size = Pt(7.4)
        value.bold = True
        value.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)


def _card(container_cell, title, name, fields, width_mm, primary, accent, clear=True):
    if clear:
        _clear_cell(container_cell)
    card = container_cell.add_table(rows=3, cols=1)
    _set_widths(card, [width_mm])
    _table_borders(card, "E1E8EF", size=4, inside=False)
    title_cell, name_cell, body_cell = (card.rows[i].cells[0] for i in range(3))
    for cell in (title_cell, name_cell, body_cell):
        _cell_margins(cell, top=1.8, bottom=1.6, left=2.6, right=2.6)

    _shade(title_cell, _tint(str(primary), 0.9))
    _cell_borders(title_cell, left=str(primary), size=14)
    _write(
        title_cell,
        title.upper(),
        size=6.6,
        bold=True,
        color=primary,
    )
    _write(name_cell, name, size=9, bold=True, color=_rgb("#1F2937", "#1F2937"))
    if fields:
        for index, (label, value) in enumerate(fields):
            paragraph = body_cell.paragraphs[0] if index == 0 else body_cell.add_paragraph()
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(0.8)
            label_run = paragraph.add_run(f"{label}  ")
            label_run.font.size = Pt(6.4)
            label_run.font.color.rgb = _rgb("#7A8A99", "#7A8A99")
            value_run = paragraph.add_run(value)
            value_run.font.size = Pt(7.1)
            value_run.font.color.rgb = _rgb("#4B5B6B", "#4B5B6B")
    else:
        _write(body_cell, " ", size=6.5)
    _tiny_paragraph(container_cell)


def _client_card(document, data, styles):
    primary = _rgb(data["primary_color"], "#0F3D5E")
    accent = _rgb(data["accent_color"], "#C8A24A")
    _card(document, "Cliente", data["client_name"], data["client_fields"], 182, primary, accent, clear=False)


def _seller_card(document, data, styles):
    primary = _rgb(data["primary_color"], "#0F3D5E")
    accent = _rgb(data["accent_color"], "#C8A24A")
    _card(document, "Asesor comercial", data["seller_name"], data["seller_fields"], 182, primary, accent, clear=False)


def _calc_summary(document, data):
    primary = _rgb(data["primary_color"], "#0F3D5E")
    table = document.add_table(rows=len(data["calc_summary"]), cols=2)
    _no_borders(table)
    _set_widths(table, [48, 134])
    for index, row in enumerate(data["calc_summary"]):
        label_cell, value_cell = table.rows[index].cells
        _cell_margins(label_cell, top=1.2, bottom=1.2, left=2.4, right=2.4)
        _cell_margins(value_cell, top=1.2, bottom=1.2, left=2.4, right=2.4)
        _write(label_cell, row["label"], size=8.6, color=_rgb("#4B5B6B", "#4B5B6B"), bold=True)
        _write(value_cell, row["value"], size=9.6, color=primary, bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT)


def _welcome(document, data):
    if not data["welcome_text"]:
        return
    accent = _rgb(data["accent_color"], "#C8A24A")
    table = document.add_table(rows=1, cols=1)
    _no_borders(table)
    _set_widths(table, [182])
    cell = table.rows[0].cells[0]
    _shade(cell, _tint(data["primary_color"], 0.93))
    _cell_borders(cell, left=str(accent), size=18)
    _cell_margins(cell, top=2.4, bottom=2.4, left=3.4, right=3.4)
    _write(
        cell,
        data["welcome_text"],
        size=8,
        color=_rgb("#405060", "#405060"),
    )


def _item_details(document, data):
    if not data["item_details"]:
        return
    _section_heading(document, "Detalle de la propuesta", data, space_before=6)
    for detail in data["item_details"]:
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_before = Pt(2)
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run(f"{detail['index']}. {detail['name']}")
        run.bold = True
        run.font.size = Pt(7.8)
        run.font.color.rgb = _rgb("#243B4F", "#243B4F")
        description = document.add_paragraph()
        description.paragraph_format.space_before = Pt(0.5)
        description.paragraph_format.space_after = Pt(1.5)
        run = description.add_run(detail["description"])
        run.font.size = Pt(7.3)
        run.font.color.rgb = _rgb("#5A6B7B", "#5A6B7B")


def _items_table(document, data):
    primary = _rgb(data["primary_color"], "#0F3D5E")
    accent = _rgb(data["accent_color"], "#C8A24A")
    has_images = data["has_images"]
    has_discounts = data["has_discounts"]

    if has_images and has_discounts:
        widths = [7, 15, 70, 12, 28, 12, 11, 23]
    elif has_images:
        widths = [7, 15, 78, 13, 30, 13, 22]
    elif has_discounts:
        widths = [7, 82, 12, 28, 12, 11, 26]
    else:
        widths = [7, 90, 12, 30, 12, 27]

    headers = ["#"]
    aligns = ["C"]
    if has_images:
        headers.append("Img")
        aligns.append("C")
    headers.append("Producto")
    aligns.append("L")
    headers.extend(["Cant.", "Vr. unitario"])
    aligns.extend(["C", "R"])
    if has_discounts:
        headers.append("Dto.")
        aligns.append("C")
    headers.extend(["IVA", "Vr. total"])
    aligns.extend(["C", "R"])

    table = document.add_table(rows=1, cols=len(widths))
    _set_widths(table, widths)
    _table_borders(table, "DCE4EB", size=4, inside=True)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    header_row = table.rows[0]
    header_tr = header_row._tr
    tr_pr = header_tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)

    for index, (label, align) in enumerate(zip(headers, aligns)):
        cell = header_row.cells[index]
        _shade(cell, primary)
        _cell_margins(cell, top=2.1, bottom=2.1, left=1.3, right=1.3)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        paragraph = cell.paragraphs[0]
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.alignment = (
            WD_ALIGN_PARAGRAPH.LEFT
            if align == "L"
            else WD_ALIGN_PARAGRAPH.RIGHT
            if align == "R"
            else WD_ALIGN_PARAGRAPH.CENTER
        )
        run = paragraph.add_run(label)
        run.font.size = Pt(6.2)
        run.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for position, item in enumerate(data["items"], start=1):
        row = table.add_row()
        tr = row._tr
        tr_pr = tr.get_or_add_trPr()
        cant_split = OxmlElement("w:cantSplit")
        tr_pr.append(cant_split)

        for cell in row.cells:
            _cell_margins(cell, top=1.8, bottom=1.8, left=1.9, right=1.9)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if position % 2 == 0:
                _shade(cell, _rgb("#F8FAFC", "#F8FAFC"))

        _write(
            row.cells[0],
            str(item["index"]),
            size=6.9,
            align=WD_ALIGN_PARAGRAPH.CENTER,
        )

        col = 1
        if has_images:
            image_cell = row.cells[1]
            if item["image_path"]:
                try:
                    width_mm, height_mm = _fit_mm(item["image_path"], 12.5, 11)
                    image_cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                    image_cell.paragraphs[0].add_run().add_picture(
                        item["image_path"], width=Mm(width_mm), height=Mm(height_mm)
                    )
                except Exception:  # noqa: BLE001
                    pass
            col = 2

        name_cell = row.cells[col]
        paragraph = name_cell.paragraphs[0]
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        name_run = paragraph.add_run(item["name"])
        name_run.font.size = Pt(7.4)
        name_run.bold = True
        name_run.font.color.rgb = _rgb("#243B4F", "#243B4F")
        if item["target_note"]:
            paragraph.add_run().add_break()
            note_run = paragraph.add_run(item["target_note"])
            note_run.font.size = Pt(6.2)
            note_run.font.color.rgb = _rgb("#667788", "#667788")
        col += 1

        _write(row.cells[col], item["quantity"], size=6.9, align=WD_ALIGN_PARAGRAPH.CENTER)
        col += 1
        _write(row.cells[col], item["unit_price"], size=6.9, align=WD_ALIGN_PARAGRAPH.RIGHT)
        col += 1
        if has_discounts:
            _write(
                row.cells[col],
                item["discount"] or "—",
                size=6.9,
                align=WD_ALIGN_PARAGRAPH.CENTER,
            )
            col += 1
        _write(row.cells[col], item["iva"], size=6.9, align=WD_ALIGN_PARAGRAPH.CENTER)
        col += 1
        _write(
            row.cells[col],
            item["line_total"],
            size=6.9,
            bold=True,
            align=WD_ALIGN_PARAGRAPH.RIGHT,
        )

    return table


def _summary(document, data):
    primary = _rgb(data["primary_color"], "#0F3D5E")
    accent = _rgb(data["accent_color"], "#C8A24A")
    outer = document.add_table(rows=1, cols=3)
    _no_borders(outer)
    _set_widths(outer, [96, 4, 82])
    left, middle, right = outer.rows[0].cells
    for cell in (left, middle, right):
        _cell_margins(cell, 0, 0, 0, 0)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP

    # Columna izquierda: observaciones y condiciones comerciales.
    _clear_cell(left)
    has_notes = bool(data["notes"])
    if has_notes:
        paragraph = left.add_paragraph()
        paragraph.paragraph_format.space_before = Pt(4)
        paragraph.paragraph_format.space_after = Pt(2)
        run = paragraph.add_run("OBSERVACIONES")
        run.bold = True
        run.font.size = Pt(7.8)
        run.font.color.rgb = primary
        for line in data["notes"].splitlines():
            if not line.strip():
                continue
            _write(
                left,
                line.strip(),
                size=6.9,
                color=_rgb("#405060", "#405060"),
                first=False,
                space_after=1,
            )

    heading = left.add_paragraph()
    heading.paragraph_format.space_before = Pt(4)
    heading.paragraph_format.space_after = Pt(2)
    run = heading.add_run("CONDICIONES COMERCIALES")
    run.bold = True
    run.font.size = Pt(7.8)
    run.font.color.rgb = primary

    conditions = [
        ("Forma de pago", data["payment_terms"]),
        ("Tiempo de entrega", data["delivery_time"]),
        ("Validez de la oferta", data["valid_until"]),
        ("Ubicación", data["location"]),
    ]
    conditions = [(label, value) for label, value in conditions if value]
    if conditions:
        cond_table = left.add_table(rows=len(conditions), cols=2)
        _no_borders(cond_table)
        _set_widths(cond_table, [27, 65])
        for index, (label, value) in enumerate(conditions):
            label_cell, value_cell = cond_table.rows[index].cells
            for cell in (label_cell, value_cell):
                _cell_margins(cell, top=0.7, bottom=0.7, left=0, right=1)
            _write(label_cell, label, size=6.4, color=_rgb("#7A8A99", "#7A8A99"))
            _write(value_cell, value, size=6.9, color=_rgb("#405060", "#405060"))
        _tiny_paragraph(left)

    # Columna derecha: resumen de totales.
    _clear_cell(right)
    heading = right.add_paragraph()
    heading.paragraph_format.space_before = Pt(4)
    heading.paragraph_format.space_after = Pt(2)
    run = heading.add_run("RESUMEN")
    run.bold = True
    run.font.size = Pt(7.8)
    run.font.color.rgb = primary

    total_rows = len(data["total_rows"]) + 1
    totals = right.add_table(rows=total_rows, cols=2)
    _table_borders(totals, "DCE4EB", size=4, inside=True)
    _set_widths(totals, [48, 34])
    for index, row in enumerate(data["total_rows"]):
        label_cell, value_cell = totals.rows[index].cells
        _shade(label_cell, _rgb("#F4F7FA", "#F4F7FA"))
        _shade(value_cell, _rgb("#F4F7FA", "#F4F7FA"))
        for cell in (label_cell, value_cell):
            _cell_margins(cell, top=1.5, bottom=1.5, left=2.2, right=2.2)
        _write(label_cell, row["label"], size=7.1, color=_rgb("#4B5B6B", "#4B5B6B"))
        _write(
            value_cell,
            row["value"],
            size=7.3,
            bold=True,
            align=WD_ALIGN_PARAGRAPH.RIGHT,
        )

    label_cell, value_cell = totals.rows[total_rows - 1].cells
    _shade(label_cell, primary)
    _shade(value_cell, primary)
    for cell in (label_cell, value_cell):
        _cell_margins(cell, top=2.6, bottom=2.6, left=2.4, right=2.4)
        _cell_borders(cell, top=str(accent), size=12)
    _write(
        label_cell,
        f"TOTAL {data['currency']}",
        size=8.6,
        bold=True,
        color=RGBColor(0xFF, 0xFF, 0xFF),
    )
    _write(
        value_cell,
        data["total_display"],
        size=10,
        bold=True,
        color=RGBColor(0xFF, 0xFF, 0xFF),
        align=WD_ALIGN_PARAGRAPH.RIGHT,
    )
    _tiny_paragraph(right)


def _section_heading(document, text, data, space_before=8):
    primary = _rgb(data["primary_color"], "#0F3D5E")
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(space_before)
    paragraph.paragraph_format.space_after = Pt(2)
    run = paragraph.add_run(text.upper())
    run.bold = True
    run.font.size = Pt(7.8)
    run.font.color.rgb = primary
    _para_border(paragraph, "bottom", "E1E8EF", 4)


def _terms(document, data):
    if not data["terms_lines"]:
        return
    _section_heading(document, "Términos y condiciones", data, space_before=8)
    for line in data["terms_lines"]:
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(1.2)
        run = paragraph.add_run(line)
        run.font.size = Pt(6.4)
        run.font.color.rgb = _rgb("#5A6B7B", "#5A6B7B")


def _signatures(document, data):
    table = document.add_table(rows=2, cols=2)
    _no_borders(table)
    _set_widths(table, [91, 91])
    table.rows[0].height = Mm(5)
    for cell in table.rows[0].cells:
        _cell_borders(cell, bottom="B9C6D2", size=6)
        _cell_margins(cell, 0, 0, 0, 0)
    for index, (name, role) in enumerate(
        [
            (data["seller_name"], "Elaborado por"),
            (data["client_name"], "Aprobado por"),
        ]
    ):
        cell = table.rows[1].cells[index]
        _cell_margins(cell, top=1.5, bottom=0, left=2, right=2)
        _write(
            cell,
            name,
            size=6.7,
            bold=True,
            color=_rgb("#405060", "#405060"),
            align=WD_ALIGN_PARAGRAPH.CENTER,
        )
        _write(
            cell,
            role,
            size=5.6,
            color=_rgb("#7A8A99", "#7A8A99"),
            align=WD_ALIGN_PARAGRAPH.CENTER,
            first=False,
        )


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------
def build_docx(quote: dict[str, Any], company: dict[str, Any]) -> BytesIO:
    data = presentation.build_document(quote, company)
    document = Document()

    section = document.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.left_margin = Mm(14)
    section.right_margin = Mm(14)
    section.top_margin = Mm(32)
    section.bottom_margin = Mm(18)
    section.header_distance = Mm(6)
    section.footer_distance = Mm(7)

    normal = document.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(9)
    normal.font.color.rgb = _rgb("#1F2937", "#1F2937")
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1.05

    properties = document.core_properties
    properties.title = f"Cotización {data['quote_number']}"
    properties.author = company.get("name") or ""
    properties.subject = "Cotización comercial"
    properties.comments = "Documento generado por el Cotizador"

    # Actualizar campos (numeración de página) al abrir el documento.
    settings = document.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)

    _build_header(section, data)
    _build_footer(section, data)

    _title_band(document, data, {})
    _spacer(document, 4)
    _client_card(document, data, {})
    _spacer(document, 5)
    _welcome(document, data)
    _spacer(document, 5)
    _items_table(document, data)
    _spacer(document, 5)
    _summary(document, data)
    _spacer(document, 4)
    _item_details(document, data)
    _spacer(document, 5)
    _terms(document, data)
    _spacer(document, 5)
    _seller_card(document, data, {})
    _spacer(document, 5)
    _signatures(document, data)

    buffer = BytesIO()
    document.save(buffer)
    buffer.seek(0)
    return buffer
