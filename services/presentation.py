"""Preparación de datos para los documentos (PDF, Word y vista previa)."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from typing import Any

from models import quote as quote_model
from services import calc, files

CURRENCIES = {
    "COP": {"symbol": "$", "decimals": 0, "label": "Peso colombiano"},
    "USD": {"symbol": "US$", "decimals": 2, "label": "Dólar estadounidense"},
    "EUR": {"symbol": "€", "decimals": 2, "label": "Euro"},
    "MXN": {"symbol": "$", "decimals": 2, "label": "Peso mexicano"},
    "PEN": {"symbol": "S/", "decimals": 2, "label": "Sol peruano"},
    "CLP": {"symbol": "$", "decimals": 0, "label": "Peso chileno"},
}


def _decimal(value: Any, default: str = "0") -> Decimal:
    return calc.to_decimal(value, default)


def _group(value: Decimal, decimals: int) -> str:
    quant = Decimal(1).scaleb(-decimals)
    rounded = value.quantize(quant, rounding=ROUND_HALF_UP)
    text = f"{rounded:,.{decimals}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def money(value: Any, currency: str = "COP") -> str:
    meta = CURRENCIES.get((currency or "COP").upper(), CURRENCIES["COP"])
    number = _group(_decimal(value), meta["decimals"])
    return f"{meta['symbol']} {number}"


def qty(value: Any) -> str:
    number = _decimal(value)
    if number == number.to_integral():
        return _group(number, 0)
    return _group(number, 2).rstrip("0").rstrip(",")


def percent(value: Any) -> str:
    number = _decimal(value)
    text = f"{number:.2f}".rstrip("0").rstrip(".")
    return f"{text.replace('.', ',')}%"


def fmt_date(value: Any) -> str:
    if not value:
        return "—"
    if isinstance(value, (date, datetime)):
        return value.strftime("%d/%m/%Y")
    text = str(value)
    for pattern in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text, pattern).strftime("%d/%m/%Y")
        except ValueError:
            continue
    return text


def status_label(status: str | None) -> str:
    return quote_model.STATUSES.get(status or "borrador", "Borrador")


def initials(name: str) -> str:
    words = [word for word in (name or "").replace(".", " ").split() if word]
    if not words:
        return "EC"
    if len(words) == 1:
        return words[0][:2].upper()
    return (words[0][0] + words[1][0]).upper()


def safe_filename(text: str) -> str:
    cleaned = "".join(
        char if char.isalnum() or char in ("-", "_") else "_" for char in text
    )
    return cleaned.strip("_") or "cotizacion"


def client_type_label(client_type: Any) -> str:
    return "Persona natural" if str(client_type or "juridica").lower() == "natural" else "Persona jurídica"


def _client_fields(quote: dict[str, Any]) -> list[tuple[str, str]]:
    candidates = [
        ("Documento", quote.get("client_doc")),
    ]
    if (quote.get("client_type") or "juridica") == "juridica":
        candidates.extend(
            [
                ("Contacto", quote.get("client_contact")),
                ("Correo", quote.get("client_email")),
                ("Teléfono", quote.get("client_phone")),
                ("Dirección", quote.get("client_address")),
                ("Ciudad", quote.get("client_city")),
            ]
        )
    else:
        if quote.get("client_contact") and quote.get("client_contact") != quote.get("client_name"):
            candidates.append(("Contacto", quote.get("client_contact")))
        for label, value in (
            ("Correo", quote.get("client_email")),
            ("Teléfono", quote.get("client_phone")),
            ("Dirección", quote.get("client_address")),
            ("Ciudad", quote.get("client_city")),
        ):
            if value:
                candidates.append((label, value))
    return [(label, value) for label, value in candidates if value]


def _seller_fields(quote: dict[str, Any]) -> list[tuple[str, str]]:
    candidates = [
        ("Cargo", quote.get("seller_role")),
        ("Correo", quote.get("seller_email")),
        ("Teléfono", quote.get("seller_phone")),
    ]
    return [(label, value) for label, value in candidates if value]


def build_document(quote: dict[str, Any], company: dict[str, Any]) -> dict[str, Any]:
    """Construye una estructura lista para renderizar en HTML/PDF/Word."""
    currency = (quote.get("currency") or company.get("currency") or "COP").upper()
    meta_currency = CURRENCIES.get(currency, CURRENCIES["COP"])
    stored_items = quote.get("items", [])
    transport_amount = quote.get("transport_amount") if quote.get("transport_included") else 0

    items, totals = calc.compute(
        stored_items,
        global_discount=quote.get("global_discount") or 0,
        default_iva=quote.get("iva_rate", company.get("default_iva", 19)),
        transport=transport_amount,
    )

    item_rows: list[dict[str, Any]] = []
    item_details: list[dict[str, str]] = []
    for index, item in enumerate(items, start=1):
        target_type = item.get("target_type") or "cliente"
        target_name = (item.get("target_name") or "").strip()
        if target_type == "cuenta":
            target = f"Cuenta: {target_name}" if target_name else "Cuenta"
            target_note = target
        else:
            target = quote.get("client_name") or "Cliente"
            target_note = ""
        description = (item.get("description") or "").strip()
        discount_pct = _decimal(item.get("discount_pct") or 0)
        image_abs = files.abs_upload_path(item.get("image_path"))
        item_rows.append(
            {
                "index": index,
                "name": item.get("name") or "Ítem",
                "description": description,
                "target": target,
                "target_note": target_note,
                "quantity": qty(item.get("quantity")),
                "unit_price": money(item.get("unit_price"), currency),
                "discount": percent(discount_pct) if discount_pct > 0 else "",
                "iva": percent(item.get("iva_rate_effective") or 0),
                "line_total": money(item.get("line_total"), currency),
                "image_path": str(image_abs) if image_abs else None,
                "metadata": item,
            }
        )
        if description:
            item_details.append(
                {"index": str(index), "name": item.get("name") or "Ítem", "description": description}
            )

    has_images = any(row["image_path"] for row in item_rows)
    has_discounts = any(row["discount"] for row in item_rows)

    discount_total = _decimal(totals["item_discounts"]) + _decimal(totals["global_discount_amount"])
    total_rows: list[dict[str, str]] = [
        {"label": "Subtotal", "value": money(totals["subtotal"], currency)}
    ]
    if discount_total > 0:
        total_rows.append({"label": "Descuento", "value": f"- {money(discount_total, currency)}"})
    total_rows.append(
        {
            "label": f"IVA ({percent(totals['iva_rate'])})"
            if totals.get("uniform_rate")
            else "IVA",
            "value": money(totals["iva_total"], currency),
        }
    )
    if totals.get("has_transport"):
        total_rows.append(
            {
                "label": "Transporte (sin IVA)",
                "value": money(totals["transport"], currency),
            }
        )

    terms_raw = (quote.get("terms") or "").strip()
    terms_lines = [line.strip() for line in terms_raw.splitlines() if line.strip()]

    transport_note = (quote.get("transport_note") or "").strip()
    transport_condition = ""
    if totals.get("has_transport"):
        transport_condition = "Servicio adicional no incluido en la factura electrónica."
        if transport_note:
            transport_condition = f"{transport_note}. {transport_condition}"

    conditions = [
        {"label": "Forma de pago", "value": quote.get("payment_terms") or ""},
        {"label": "Tiempo de entrega", "value": quote.get("delivery_time") or ""},
        {"label": "Transporte", "value": transport_condition},
        {"label": "Validez de la oferta", "value": fmt_date(quote.get("valid_until"))},
        {"label": "Ubicación", "value": quote.get("location") or "—"},
    ]
    conditions = [row for row in conditions if row["value"]]

    logo_abs = files.abs_upload_path(company.get("logo_path"))
    watermark = None
    if company.get("watermark_path"):
        watermark_path = files.abs_upload_path(company.get("watermark_path"))
        watermark = str(watermark_path) if watermark_path else None

    return {
        "quote": quote,
        "company": company,
        "currency": currency,
        "currency_label": f"{currency} · {meta_currency['label']}",
        "currency_symbol": meta_currency["symbol"],
        "items": item_rows,
        "item_details": item_details,
        "has_images": has_images,
        "has_discounts": has_discounts,
        "totals": totals,
        "total_rows": total_rows,
        "conditions": conditions,
        "transport_included": bool(quote.get("transport_included")),
        "transport_amount": totals.get("transport", 0),
        "transport_note": (quote.get("transport_note") or "").strip(),
        "has_transport": totals.get("has_transport", False),
        "total_display": money(totals["total"], currency),
        "money": lambda value: money(value, currency),
        "client_fields": _client_fields(quote),
        "seller_fields": _seller_fields(quote),
        "client_type": str(quote.get("client_type") or "juridica"),
        "client_type_label": client_type_label(quote.get("client_type") or "juridica"),
        "client_name": quote.get("client_name") or "Cliente",
        "client_document": quote.get("client_doc") or "",
        "seller_name": quote.get("seller_name") or "Asesor comercial",
        "issue_date": fmt_date(quote.get("issue_date")),
        "valid_until": fmt_date(quote.get("valid_until")),
        "status": status_label(quote.get("status")),
        "terms_lines": terms_lines,
        "welcome_text": (company.get("welcome_text") or "").strip(),
        "notes": quote.get("notes") or "",
        "payment_terms": quote.get("payment_terms") or "",
        "has_payment": bool((quote.get("payment_terms") or "").strip()),
        "delivery_time": quote.get("delivery_time") or "",
        "location": quote.get("location") or "—",
        "logo_path": str(logo_abs) if logo_abs else None,
        "logo_width_mm": float(company.get("logo_width_mm") or 38),
        "watermark_path": watermark,
        "watermark_width_mm": float(company.get("watermark_width_mm") or 120),
        "watermark_opacity": float(company.get("watermark_opacity") or 0.07),
        "watermark_rotation": int(company.get("watermark_rotation") or 30),
        "company_initials": initials(company.get("name") or ""),
        "primary_color": company.get("primary_color") or "#0F3D5E",
        "accent_color": company.get("accent_color") or "#C8A24A",
        "footer_note": company.get("footer_note") or "",
        "quote_number": quote.get("number") or "",
        "meta": [
            {"label": "Fecha", "value": fmt_date(quote.get("issue_date"))},
            {"label": "Válida hasta", "value": fmt_date(quote.get("valid_until"))},
            {"label": "Ubicación", "value": quote.get("location") or "—"},
        ],
    }


def document_filename(quote: dict[str, Any], extension: str) -> str:
    client = safe_filename(quote.get("client_name") or "cliente")
    number = safe_filename(quote.get("number") or "cotizacion")
    return f"Cotizacion_{number}_{client}.{extension}"


def hex_to_rgb(color: str, fallback: tuple[int, int, int] = (15, 61, 94)) -> tuple[int, int, int]:
    try:
        value = color.lstrip("#")
        if len(value) == 3:
            value = "".join(char * 2 for char in value)
        return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except (ValueError, AttributeError):
        return fallback


def html_escape(value: Any) -> str:
    return escape(str(value or ""))
