"""Generación de la cotización en PDF con ReportLab."""
from __future__ import annotations

from functools import partial
from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as pdf_canvas
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    Image as RLImage,
    KeepTogether,
    NextPageTemplate,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from services import brand, presentation

PAGE_W, PAGE_H = A4
MARGIN_X = 16 * mm
CONTENT_W = PAGE_W - 2 * MARGIN_X  # 178 mm

DARK = colors.HexColor("#1F2937")
MUTED = colors.HexColor("#667788")
LIGHT_LINE = colors.HexColor("#E1E8EF")
SOFT_BG = colors.HexColor("#F4F7FA")
WHITE = colors.white


def _color(value: str | None, fallback: str) -> colors.Color:
    try:
        return colors.HexColor(value or fallback)
    except (ValueError, TypeError):
        return colors.HexColor(fallback)


def _tint(color: colors.Color, factor: float) -> colors.Color:
    red = color.red + (1 - color.red) * factor
    green = color.green + (1 - color.green) * factor
    blue = color.blue + (1 - color.blue) * factor
    return colors.Color(red, green, blue)


def _text(value: Any) -> str:
    """Escapa texto para el marcado de ReportLab."""
    return escape(str(value or "")).replace("\n", "<br/>")


def _fit_image(path: str, max_w: float, max_h: float) -> RLImage | None:
    try:
        reader = ImageReader(path)
        width, height = reader.getSize()
        if not width or not height:
            return None
        scale = min(max_w / width, max_h / height)
        return RLImage(path, width=width * scale, height=height * scale)
    except Exception:  # noqa: BLE001
        return None


def _styles(data: dict[str, Any]) -> dict[str, ParagraphStyle]:
    primary = _color(data["primary_color"], "#0F3D5E")
    return {
        "company_name": ParagraphStyle(
            "company_name",
            fontName="Helvetica-Bold",
            fontSize=13.5,
            leading=16,
            alignment=TA_RIGHT,
            textColor=primary,
            spaceAfter=2,
        ),
        "company_meta": ParagraphStyle(
            "company_meta",
            fontName="Helvetica",
            fontSize=7.6,
            leading=10.2,
            alignment=TA_RIGHT,
            textColor=MUTED,
        ),
        "doc_title": ParagraphStyle(
            "doc_title",
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=18,
            textColor=primary,
            spaceAfter=2,
        ),
        "doc_subtitle": ParagraphStyle(
            "doc_subtitle",
            fontName="Helvetica",
            fontSize=8.6,
            leading=11,
            textColor=MUTED,
        ),
        "meta_label": ParagraphStyle(
            "meta_label",
            fontName="Helvetica-Bold",
            fontSize=6.1,
            leading=8,
            textColor=colors.HexColor("#AFC4D5"),
        ),
        "meta_value": ParagraphStyle(
            "meta_value",
            fontName="Helvetica-Bold",
            fontSize=7.8,
            leading=10,
            textColor=WHITE,
        ),
        "card_title": ParagraphStyle(
            "card_title",
            fontName="Helvetica-Bold",
            fontSize=6.9,
            leading=9,
            textColor=primary,
        ),
        "card_name": ParagraphStyle(
            "card_name",
            fontName="Helvetica-Bold",
            fontSize=9.4,
            leading=12,
            textColor=DARK,
            spaceBefore=1,
        ),
        "card_body": ParagraphStyle(
            "card_body",
            fontName="Helvetica",
            fontSize=7.2,
            leading=10,
            textColor=colors.HexColor("#4B5B6B"),
        ),
        "section": ParagraphStyle(
            "section",
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=primary,
            spaceBefore=8,
            spaceAfter=2,
        ),
        "body": ParagraphStyle(
            "body",
            fontName="Helvetica",
            fontSize=7.6,
            leading=10.6,
            textColor=colors.HexColor("#405060"),
        ),
        "welcome": ParagraphStyle(
            "welcome",
            fontName="Helvetica",
            fontSize=8,
            leading=11.2,
            textColor=colors.HexColor("#405060"),
        ),
        "detail_name": ParagraphStyle(
            "detail_name",
            fontName="Helvetica-Bold",
            fontSize=7.8,
            leading=9.8,
            textColor=colors.HexColor("#243B4F"),
            spaceBefore=3,
        ),
        "detail_desc": ParagraphStyle(
            "detail_desc",
            fontName="Helvetica",
            fontSize=7.3,
            leading=9.6,
            textColor=colors.HexColor("#5A6B7B"),
            spaceAfter=1.5,
        ),
        "small": ParagraphStyle(
            "small",
            fontName="Helvetica",
            fontSize=6.9,
            leading=9.6,
            textColor=colors.HexColor("#5A6B7B"),
        ),
        "terms": ParagraphStyle(
            "terms",
            fontName="Helvetica",
            fontSize=6.6,
            leading=9.2,
            textColor=colors.HexColor("#5A6B7B"),
        ),
        "th": ParagraphStyle(
            "th",
            fontName="Helvetica-Bold",
            fontSize=6.6,
            leading=8.2,
            textColor=WHITE,
            alignment=TA_CENTER,
        ),
        "th_left": ParagraphStyle(
            "th_left",
            fontName="Helvetica-Bold",
            fontSize=6.6,
            leading=8.2,
            textColor=WHITE,
            alignment=TA_LEFT,
        ),
        "td": ParagraphStyle(
            "td",
            fontName="Helvetica",
            fontSize=7.2,
            leading=9.4,
            textColor=DARK,
        ),
        "td_center": ParagraphStyle(
            "td_center",
            fontName="Helvetica",
            fontSize=7.2,
            leading=9.4,
            textColor=DARK,
            alignment=TA_CENTER,
        ),
        "td_right": ParagraphStyle(
            "td_right",
            fontName="Helvetica",
            fontSize=7.2,
            leading=9.4,
            textColor=DARK,
            alignment=TA_RIGHT,
        ),
        "item_name": ParagraphStyle(
            "item_name",
            fontName="Helvetica-Bold",
            fontSize=7.6,
            leading=9.8,
            textColor=colors.HexColor("#243B4F"),
        ),
        "item_desc": ParagraphStyle(
            "item_desc",
            fontName="Helvetica",
            fontSize=6.5,
            leading=8.6,
            textColor=MUTED,
        ),
        "total_label": ParagraphStyle(
            "total_label",
            fontName="Helvetica",
            fontSize=7.4,
            leading=10,
            textColor=colors.HexColor("#4B5B6B"),
        ),
        "total_value": ParagraphStyle(
            "total_value",
            fontName="Helvetica-Bold",
            fontSize=7.8,
            leading=10,
            alignment=TA_RIGHT,
            textColor=DARK,
        ),
        "grand_label": ParagraphStyle(
            "grand_label",
            fontName="Helvetica-Bold",
            fontSize=8.8,
            leading=11,
            textColor=WHITE,
        ),
        "grand_value": ParagraphStyle(
            "grand_value",
            fontName="Helvetica-Bold",
            fontSize=10.6,
            leading=12,
            alignment=TA_RIGHT,
            textColor=WHITE,
        ),
        "signature": ParagraphStyle(
            "signature",
            fontName="Helvetica",
            fontSize=7,
            leading=9,
            alignment=TA_CENTER,
            textColor=MUTED,
        ),
    }


def _draw_watermark(canvas: pdf_canvas.Canvas, asset: tuple[str, int, int] | None, width_mm: float) -> None:
    if not asset:
        return
    path, px_w, px_h = asset
    try:
        width = min(max(width_mm, 25), 190) * mm
        height = width * px_h / px_w
        if height > 230 * mm:
            height = 230 * mm
            width = height * px_w / px_h
        x = (PAGE_W - width) / 2
        y = (PAGE_H - height) / 2
        canvas.saveState()
        canvas.drawImage(path, x, y, width=width, height=height, mask="auto")
        canvas.restoreState()
    except Exception:  # noqa: BLE001
        return


def _logo_cell(data: dict[str, Any], styles: dict[str, ParagraphStyle], width: float) -> Table | RLImage:
    logo = data.get("logo_path")
    if logo:
        image = _fit_image(logo, width, 23 * mm)
        if image is not None:
            wrapper = Table([[image]], colWidths=[width], rowHeights=[25 * mm])
            wrapper.setStyle(
                TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                        ("TOPPADDING", (0, 0), (-1, -1), 0),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                    ]
                )
            )
            return wrapper

    primary = _color(data["primary_color"], "#0F3D5E")
    monogram = Paragraph(
        f"<font size=17 color='#FFFFFF'><b>{escape(data['company_initials'])}</b></font>",
        ParagraphStyle("monogram", alignment=TA_CENTER, leading=20),
    )
    table = Table([[monogram]], colWidths=[31 * mm], rowHeights=[21 * mm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), primary),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LINEBELOW", (0, 0), (-1, -1), 1.4, _color(data["accent_color"], "#C8A24A")),
            ]
        )
    )
    return table


def _header(data: dict[str, Any], styles: dict[str, ParagraphStyle]) -> list[Any]:
    company = data["company"]
    meta_parts = [
        company.get("nit"),
        " · ".join(part for part in [company.get("address"), company.get("city")] if part),
        " · ".join(part for part in [company.get("phone"), company.get("email")] if part),
        company.get("website"),
    ]
    meta_parts = [part for part in meta_parts if part]
    meta_html = "<br/>".join(escape(str(part)) for part in meta_parts)

    company_block = [
        Paragraph(escape(company.get("name") or "MI EMPRESA"), styles["company_name"]),
        Paragraph(meta_html, styles["company_meta"]),
    ]
    header_table = Table(
        [[_logo_cell(data, styles, 52 * mm), company_block]],
        colWidths=[54 * mm, CONTENT_W - 54 * mm],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )
    return [
        header_table,
        Spacer(1, 2.5 * mm),
        HRFlowable(width="100%", thickness=1.7, color=_color(data["primary_color"], "#0F3D5E")),
        HRFlowable(width="100%", thickness=0.7, color=_color(data["accent_color"], "#C8A24A"), spaceBefore=0.8),
        Spacer(1, 5.5 * mm),
    ]


def _title_block(data: dict[str, Any], styles: dict[str, ParagraphStyle]) -> Table:
    primary = _color(data["primary_color"], "#0F3D5E")
    accent = _color(data["accent_color"], "#C8A24A")

    meta_rows = [
        [
            Paragraph(escape(row["label"]).upper(), styles["meta_label"]),
            Paragraph(escape(row["value"]), styles["meta_value"]),
        ]
        for row in data["meta"]
    ]
    meta_table = Table(meta_rows, colWidths=[25 * mm, 42 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), primary),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 4.2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4.2),
                ("LINEBEFORE", (0, 0), (0, -1), 1.6, accent),
                ("LINEBELOW", (0, 0), (-1, -2), 0.4, _tint(primary, 0.35)),
            ]
        )
    )

    title_cell = [
        Paragraph("COTIZACIÓN", styles["doc_title"]),
        Paragraph(
            f"<b>{escape(data['quote_number'])}</b> &nbsp;·&nbsp; {escape(data['status'])}",
            styles["doc_subtitle"],
        ),
    ]
    table = Table([[title_cell, meta_table]], colWidths=[CONTENT_W - 74 * mm, 74 * mm])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    return table


def _welcome(data: dict[str, Any], styles: dict[str, ParagraphStyle]) -> list[Any]:
    if not data["welcome_text"]:
        return []
    primary = _color(data["primary_color"], "#0F3D5E")
    accent = _color(data["accent_color"], "#C8A24A")
    box = Table(
        [[Paragraph(_text(data["welcome_text"]), styles["welcome"])]],
        colWidths=[CONTENT_W],
    )
    box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), _tint(primary, 0.93)),
                ("LINEBEFORE", (0, 0), (0, -1), 1.6, accent),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return [box]


def _item_details(data: dict[str, Any], styles: dict[str, ParagraphStyle]) -> list[Any]:
    if not data["item_details"]:
        return []
    parts: list[Any] = [Paragraph("DETALLE DE LA PROPUESTA", styles["section"])]
    for detail in data["item_details"]:
        parts.append(
            KeepTogether(
                [
                    Paragraph(
                        f"<b>{detail['index']}. {escape(detail['name'])}</b>",
                        styles["detail_name"],
                    ),
                    Paragraph(_text(detail["description"]), styles["detail_desc"]),
                ]
            )
        )
    return parts


def _info_card(
    title: str,
    name: str,
    fields: list[tuple[str, str]],
    width: float,
    styles: dict[str, ParagraphStyle],
    primary: colors.Color,
) -> Table:
    rows: list[list[Any]] = [[Paragraph(escape(title).upper(), styles["card_title"])]]
    rows.append([Paragraph(escape(name), styles["card_name"])])
    if fields:
        body = "<br/>".join(
            f"<font color='#7A8A99'>{escape(label)}</font>&nbsp;&nbsp;{escape(value)}"
            for label, value in fields
        )
        rows.append([Paragraph(body, styles["card_body"])])
    else:
        rows.append([Paragraph("&nbsp;", styles["card_body"])])

    table = Table(rows, colWidths=[width])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), _tint(primary, 0.9)),
                ("LINEBEFORE", (0, 0), (0, -1), 2, primary),
                ("BOX", (0, 0), (-1, -1), 0.4, LIGHT_LINE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
            ]
        )
    )
    return table


def _client_card(data: dict[str, Any], styles: dict[str, ParagraphStyle]) -> Table:
    return _info_card(
        "Cliente",
        data["client_name"],
        data["client_fields"],
        CONTENT_W,
        styles,
        _color(data["primary_color"], "#0F3D5E"),
    )


def _seller_card(data: dict[str, Any], styles: dict[str, ParagraphStyle]) -> Table:
    return _info_card(
        "Asesor comercial",
        data["seller_name"],
        data["seller_fields"],
        CONTENT_W,
        styles,
        _color(data["primary_color"], "#0F3D5E"),
    )


def _calc_summary_block(data: dict[str, Any], styles: dict[str, ParagraphStyle]) -> Table:
    rows = data.get("calc_summary") or [
        {"label": "Subtotal", "value": data["total_display"]},
        {"label": "Total", "value": data["total_display"]},
    ]
    table = Table(
        [[Paragraph(row["label"], styles["total_label"]), Paragraph(row["value"], styles["total_value"])] for row in rows],
        colWidths=[45 * mm, 33 * mm],
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SOFT_BG),
                ("LINEABOVE", (0, 0), (-1, 0), 0.35, LIGHT_LINE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 3.2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
            ]
        )
    )
    return table


def _items_table(data: dict[str, Any], styles: dict[str, ParagraphStyle]) -> Table:
    primary = _color(data["primary_color"], "#0F3D5E")
    accent = _color(data["accent_color"], "#C8A24A")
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
    aligns = ["CENTER"]
    if has_images:
        headers.append("Img")
        aligns.append("CENTER")
    headers.append("Producto")
    aligns.append("LEFT")
    headers.extend(["Cant.", "Vr. unitario"])
    aligns.extend(["CENTER", "RIGHT"])
    if has_discounts:
        headers.append("Dto.")
        aligns.append("CENTER")
    headers.extend(["IVA", "Vr. total"])
    aligns.extend(["CENTER", "RIGHT"])

    header_row = []
    for heading, align in zip(headers, aligns):
        style = styles["th_left"] if align == "LEFT" else styles["th"]
        header_row.append(Paragraph(heading, style))

    rows: list[list[Any]] = [header_row]
    for item in data["items"]:
        name_html = f"<b>{escape(item['name'])}</b>"
        if item["target_note"]:
            name_html += f"<br/><font size=6.2 color='#6B7C8C'>{_text(item['target_note'])}</font>"
        name = Paragraph(name_html, styles["item_name"])

        cells: list[Any] = [Paragraph(str(item["index"]), styles["td_center"])]
        if has_images:
            image = _fit_image(item["image_path"], 13 * mm, 11.5 * mm) if item["image_path"] else None
            cells.append(image or "")
        cells.extend(
            [
                name,
                Paragraph(item["quantity"], styles["td_center"]),
                Paragraph(item["unit_price"], styles["td_right"]),
            ]
        )
        if has_discounts:
            cells.append(Paragraph(item["discount"] or "—", styles["td_center"]))
        cells.extend(
            [
                Paragraph(item["iva"], styles["td_center"]),
                Paragraph(f"<b>{item['line_total']}</b>", styles["td_right"]),
            ]
        )
        rows.append(cells)

    table = Table(rows, colWidths=[width * mm for width in widths], repeatRows=1)
    style_commands = [
        ("BACKGROUND", (0, 0), (-1, 0), primary),
        ("LINEBELOW", (0, 0), (-1, 0), 1.4, accent),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.2),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("BOX", (0, 0), (-1, -1), 0.4, LIGHT_LINE),
        ("INNERGRID", (0, 1), (-1, -1), 0.35, LIGHT_LINE),
    ]
    for row_index in range(1, len(rows)):
        if row_index % 2 == 0:
            style_commands.append(
                ("BACKGROUND", (0, row_index), (-1, row_index), colors.HexColor("#F8FAFC"))
            )
    table.setStyle(TableStyle(style_commands))
    return table


def _totals_table(data: dict[str, Any], styles: dict[str, ParagraphStyle]) -> Table:
    primary = _color(data["primary_color"], "#0F3D5E")
    accent = _color(data["accent_color"], "#C8A24A")

    rows = [
        [Paragraph(row["label"], styles["total_label"]), Paragraph(row["value"], styles["total_value"])]
        for row in data["total_rows"]
    ]
    rows.append(
        [
            Paragraph(f"TOTAL {escape(data['currency'])}", styles["grand_label"]),
            Paragraph(escape(data["total_display"]), styles["grand_value"]),
        ]
    )
    table = Table(rows, colWidths=[45 * mm, 33 * mm])
    last = len(rows) - 1
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, last - 1), SOFT_BG),
                ("BACKGROUND", (0, last), (-1, last), primary),
                ("LINEBELOW", (0, 0), (-1, last - 1), 0.35, LIGHT_LINE),
                ("LINEABOVE", (0, last), (-1, last), 1.5, accent),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, last - 1), 3.2),
                ("BOTTOMPADDING", (0, 0), (-1, last - 1), 3.2),
                ("TOPPADDING", (0, last), (-1, last), 6),
                ("BOTTOMPADDING", (0, last), (-1, last), 6),
            ]
        )
    )
    return table


def _conditions_block(data: dict[str, Any], styles: dict[str, ParagraphStyle]) -> list[Any]:
    rows: list[list[Any]] = []
    conditions = [
        ("Forma de pago", data["payment_terms"]),
        ("Tiempo de entrega", data["delivery_time"]),
        ("Validez de la oferta", data["valid_until"]),
        ("Ubicación", data["location"]),
    ]
    for label, value in conditions:
        if value:
            rows.append(
                [
                    Paragraph(escape(label), styles["small"]),
                    Paragraph(_text(value), styles["body"]),
                ]
            )
    table = Table(rows, colWidths=[29 * mm, 65 * mm])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )
    return [table]


def _summary_block(data: dict[str, Any], styles: dict[str, ParagraphStyle]) -> Table:
    primary = _color(data["primary_color"], "#0F3D5E")
    left: list[Any] = []
    if data["notes"]:
        left.append(Paragraph("OBSERVACIONES", styles["section"]))
        left.append(Paragraph(_text(data["notes"]), styles["body"]))
        left.append(Spacer(1, 3.5 * mm))
    left.append(Paragraph("CONDICIONES COMERCIALES", styles["section"]))
    left.extend(_conditions_block(data, styles))

    right: list[Any] = [
        Paragraph("RESUMEN", styles["section"]),
        _totals_table(data, styles),
    ]

    outer = Table([[left, "", right]], colWidths=[96 * mm, 4 * mm, 78 * mm])
    outer.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    return outer


def _terms_block(data: dict[str, Any], styles: dict[str, ParagraphStyle]) -> list[Any]:
    if not data["terms_lines"]:
        return []
    paragraphs = [Paragraph("TÉRMINOS Y CONDICIONES", styles["section"])]
    for line in data["terms_lines"]:
        paragraphs.append(Paragraph(_text(line), styles["terms"]))
    return paragraphs


def _signatures(data: dict[str, Any], styles: dict[str, ParagraphStyle]) -> Table:
    line_color = colors.HexColor("#B9C6D2")
    left = Paragraph(
        f"<b>{escape(data['seller_name'])}</b><br/>Elaborado por",
        styles["signature"],
    )
    right = Paragraph(
        f"<b>{escape(data['client_name'])}</b><br/>Aprobado por",
        styles["signature"],
    )
    table = Table(
        [["", ""], [left, right]],
        colWidths=[84 * mm, 84 * mm],
        rowHeights=[6 * mm, None],
    )
    table.setStyle(
        TableStyle(
            [
                ("LINEBELOW", (0, 0), (0, 0), 0.8, line_color),
                ("LINEBELOW", (1, 0), (1, 0), 0.8, line_color),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 1), (-1, 1), "TOP"),
                ("TOPPADDING", (0, 1), (-1, 1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return table


class _NumberedCanvas(pdf_canvas.Canvas):
    def __init__(self, *args, footer_payload=None, **kwargs):
        pdf_canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []
        self._footer_payload = footer_payload or {}

    def showPage(self):  # noqa: N802 - API de ReportLab
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_footer(total)
            pdf_canvas.Canvas.showPage(self)
        pdf_canvas.Canvas.save(self)

    def _draw_footer(self, total: int) -> None:
        payload = self._footer_payload
        self.saveState()
        self.setStrokeColor(LIGHT_LINE)
        self.setLineWidth(0.6)
        self.line(MARGIN_X, 17 * mm, PAGE_W - MARGIN_X, 17 * mm)
        self.setStrokeColor(_color(payload.get("accent"), "#C8A24A"))
        self.setLineWidth(1.2)
        self.line(MARGIN_X, 17 * mm, MARGIN_X + 26 * mm, 17 * mm)
        self.setFillColor(MUTED)
        self.setFont("Helvetica", 6.5)
        self.drawString(MARGIN_X, 12.4 * mm, payload.get("company_line", "")[:110])
        self.setFont("Helvetica-Bold", 6.8)
        self.drawRightString(
            PAGE_W - MARGIN_X,
            12.4 * mm,
            f"Página {self._pageNumber} de {total}",
        )
        note = payload.get("note", "")
        if note:
            self.setFillColor(colors.HexColor("#8A99A8"))
            self.setFont("Helvetica", 5.9)
            self.drawCentredString(PAGE_W / 2, 8.6 * mm, note[:160])
        self.restoreState()


def build_pdf(quote: dict[str, Any], company: dict[str, Any]) -> BytesIO:
    data = presentation.build_document(quote, company)
    styles = _styles(data)
    primary = _color(data["primary_color"], "#0F3D5E")
    watermark = brand.watermark_asset(company)

    buffer = BytesIO()
    doc = BaseDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=14 * mm,
        bottomMargin=20 * mm,
        title=f"Cotización {data['quote_number']}",
        author=data["company"].get("name") or "",
        subject="Cotización comercial",
    )

    def draw_first(canvas_obj, _doc):
        _draw_watermark(canvas_obj, watermark, data["watermark_width_mm"])

    def draw_later(canvas_obj, _doc):
        _draw_watermark(canvas_obj, watermark, data["watermark_width_mm"])
        canvas_obj.saveState()
        canvas_obj.setFillColor(primary)
        canvas_obj.setFont("Helvetica-Bold", 7.8)
        canvas_obj.drawString(MARGIN_X, PAGE_H - 14 * mm, data["company"]["name"] or "")
        canvas_obj.setFillColor(MUTED)
        canvas_obj.setFont("Helvetica", 7.4)
        canvas_obj.drawRightString(
            PAGE_W - MARGIN_X,
            PAGE_H - 14 * mm,
            f"COTIZACIÓN {data['quote_number']}",
        )
        canvas_obj.setStrokeColor(primary)
        canvas_obj.setLineWidth(0.8)
        canvas_obj.line(MARGIN_X, PAGE_H - 16.5 * mm, PAGE_W - MARGIN_X, PAGE_H - 16.5 * mm)
        canvas_obj.restoreState()

    first_frame = Frame(
        MARGIN_X,
        20 * mm,
        CONTENT_W,
        PAGE_H - 20 * mm - 14 * mm,
        id="first_frame",
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )
    later_frame = Frame(
        MARGIN_X,
        20 * mm,
        CONTENT_W,
        PAGE_H - 20 * mm - 28 * mm,
        id="later_frame",
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )
    doc.addPageTemplates(
        [
            PageTemplate(id="first", frames=[first_frame], onPage=draw_first),
            PageTemplate(id="later", frames=[later_frame], onPage=draw_later),
        ]
    )

    story: list[Any] = []
    story.extend(_header(data, styles))
    story.append(_title_block(data, styles))
    story.append(Spacer(1, 5 * mm))
    story.append(_client_card(data, styles))
    welcome = _welcome(data, styles)
    if welcome:
        story.append(Spacer(1, 4 * mm))
        story.extend(welcome)
    story.append(Spacer(1, 5 * mm))
    story.append(NextPageTemplate("later"))
    story.append(_items_table(data, styles))
    story.append(Spacer(1, 5 * mm))
    story.append(KeepTogether(_summary_block(data, styles)))
    details = _item_details(data, styles)
    if details:
        story.append(Spacer(1, 4 * mm))
        story.extend(details)

    terms = _terms_block(data, styles)
    if terms:
        story.append(Spacer(1, 2 * mm))
        story.append(KeepTogether(terms))

    seller_card = _seller_card(data, styles)
    story.append(Spacer(1, 5 * mm))
    story.append(KeepTogether(seller_card))
    story.append(Spacer(1, 2.5 * mm))
    story.append(KeepTogether(_signatures(data, styles)))

    company_line_parts = [
        data["company"].get("name"),
        data["company"].get("nit"),
        data["company"].get("phone"),
        data["company"].get("email"),
    ]
    footer_payload = {
        "company_line": " · ".join(part for part in company_line_parts if part),
        "note": data["footer_note"],
        "accent": data["accent_color"],
    }

    doc.build(story, canvasmaker=partial(_NumberedCanvas, footer_payload=footer_payload))
    buffer.seek(0)
    return buffer
