"""Controlador de configuración de la empresa y la marca."""
from __future__ import annotations

import re
from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from models import company as company_model
from models.database import (
    DEFAULT_DELIVERY_TIME,
    DEFAULT_FOOTER,
    DEFAULT_PAYMENT_TERMS,
    DEFAULT_TERMS,
    DEFAULT_WELCOME,
)
from services import brand, files as file_service, presentation

bp = Blueprint("settings", __name__, url_prefix="/configuracion")

HEX_RE = re.compile(r"^#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def _normalize_color(value: str | None, fallback: str) -> str:
    value = (value or "").strip()
    if not HEX_RE.match(value):
        return fallback
    if not value.startswith("#"):
        value = f"#{value}"
    if len(value) == 4:
        value = "#" + "".join(char * 2 for char in value[1:])
    return value.upper()


def _clamp_float(value, minimum: float, maximum: float, fallback: float) -> float:
    try:
        number = float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return fallback
    return max(minimum, min(maximum, number))


def _clamp_int(value, minimum: int, maximum: int, fallback: int) -> int:
    try:
        number = int(float(str(value)))
    except (TypeError, ValueError):
        return fallback
    return max(minimum, min(maximum, number))


@bp.get("/")
def index():
    company = company_model.get_company()
    watermark_url = None
    asset = brand.watermark_asset(company)
    if asset:
        try:
            relative = Path(asset[0]).resolve().relative_to(
                Path(current_app.config["UPLOAD_ROOT"]).resolve()
            )
            watermark_url = url_for("static", filename=f"uploads/{relative.as_posix()}")
        except ValueError:
            watermark_url = None

    return render_template(
        "settings.html",
        company=company,
        watermark_url=watermark_url,
        watermark_px=(asset[1], asset[2]) if asset else None,
        defaults={
            "welcome_text": DEFAULT_WELCOME,
            "terms": DEFAULT_TERMS,
            "payment_terms": DEFAULT_PAYMENT_TERMS,
            "delivery_time": DEFAULT_DELIVERY_TIME,
            "footer_note": DEFAULT_FOOTER,
        },
    )


@bp.post("/")
def save():
    company = company_model.get_company()
    form = request.form

    logo_path = company.get("logo_path")
    watermark_path = company.get("watermark_path")

    logo_upload = request.files.get("logo")
    if logo_upload and logo_upload.filename:
        saved = file_service.save_upload(logo_upload, "branding")
        if saved:
            if company.get("logo_path") and company.get("logo_path") != saved:
                file_service.delete_upload(company.get("logo_path"))
            logo_path = saved
        else:
            flash("El logo no se pudo procesar. Usa PNG, JPG o WEBP.", "error")
    elif form.get("remove_logo"):
        file_service.delete_upload(logo_path)
        logo_path = None

    watermark_upload = request.files.get("watermark")
    if watermark_upload and watermark_upload.filename:
        saved = file_service.save_upload(watermark_upload, "branding")
        if saved:
            if company.get("watermark_path") and company.get("watermark_path") != saved:
                file_service.delete_upload(company.get("watermark_path"))
            watermark_path = saved
        else:
            flash("La marca de agua no se pudo procesar. Usa PNG o JPG.", "error")
    elif form.get("remove_watermark"):
        file_service.delete_upload(watermark_path)
        watermark_path = None

    prefix = (form.get("quote_prefix") or "COT").strip().upper()
    prefix = re.sub(r"[^A-Z0-9\-]", "", prefix)[:10] or "COT"

    currency = (form.get("currency") or "COP").upper()
    if currency not in presentation.CURRENCIES:
        currency = "COP"

    data = {
        "name": (form.get("name") or "").strip() or "MI EMPRESA S.A.S.",
        "nit": (form.get("nit") or "").strip(),
        "address": (form.get("address") or "").strip(),
        "city": (form.get("city") or "").strip(),
        "phone": (form.get("phone") or "").strip(),
        "email": (form.get("email") or "").strip(),
        "website": (form.get("website") or "").strip(),
        "logo_path": logo_path,
        "logo_width_mm": _clamp_float(form.get("logo_width_mm"), 15, 80, 38),
        "watermark_path": watermark_path,
        "watermark_width_mm": _clamp_float(
            form.get("watermark_width_mm"), 25, 190, 120
        ),
        "watermark_opacity": _clamp_float(form.get("watermark_opacity"), 2, 50, 7) / 100,
        "watermark_rotation": _clamp_int(form.get("watermark_rotation"), 0, 60, 30),
        "primary_color": _normalize_color(form.get("primary_color"), "#0F3D5E"),
        "accent_color": _normalize_color(form.get("accent_color"), "#C8A24A"),
        "default_iva": _clamp_float(form.get("default_iva"), 0, 100, 19),
        "currency": currency,
        "quote_prefix": prefix,
        "default_validity_days": _clamp_int(
            form.get("default_validity_days"), 1, 365, 15
        ),
        "welcome_text": (form.get("welcome_text") or "").strip(),
        "default_terms": (form.get("default_terms") or "").strip(),
        "default_payment_terms": (form.get("default_payment_terms") or "").strip(),
        "default_delivery_time": (form.get("default_delivery_time") or "").strip(),
        "footer_note": (form.get("footer_note") or "").strip(),
    }

    company_model.update_company(data)
    flash("Configuración guardada correctamente.", "success")
    return redirect(url_for("settings.index"))
