"""Modelo de la empresa / configuración de marca."""
from __future__ import annotations

from typing import Any

from models.database import get_db, update_row

COMPANY_FIELDS = (
    "name",
    "nit",
    "address",
    "city",
    "phone",
    "email",
    "website",
    "logo_path",
    "logo_width_mm",
    "watermark_path",
    "watermark_width_mm",
    "watermark_opacity",
    "watermark_rotation",
    "primary_color",
    "accent_color",
    "default_iva",
    "currency",
    "quote_prefix",
    "quote_counter",
    "default_validity_days",
    "welcome_text",
    "default_terms",
    "default_payment_terms",
    "default_delivery_time",
    "footer_note",
)


def get_company() -> dict[str, Any]:
    row = get_db().execute("SELECT * FROM company WHERE id = 1").fetchone()
    return dict(row) if row else {}


def update_company(data: dict[str, Any]) -> None:
    db = get_db()
    clean = {key: value for key, value in data.items() if key in COMPANY_FIELDS}
    update_row(db, "company", 1, clean)
    db.commit()


def company_initials(name: str) -> str:
    words = [word for word in (name or "").replace(".", " ").split() if word]
    if not words:
        return "EC"
    if len(words) == 1:
        return words[0][:2].upper()
    return (words[0][0] + words[1][0]).upper()
