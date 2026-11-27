"""Controlador de cotizaciones: alta, edición y exportaciones."""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)

from models import client as client_model
from models import company as company_model
from models import product as product_model
from models import quote as quote_model
from models import seller as seller_model
from services import brand, calc, files as file_service, presentation
from services.docx_service import build_docx
from services.pdf_service import build_pdf

bp = Blueprint("quotes", __name__, url_prefix="/cotizaciones")


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------
def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value.strip())
    except (ValueError, AttributeError):
        return None


def _number(value, default: float = 0.0) -> float:
    return float(calc.to_decimal(value, str(default)))


def _clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def _blank_quote(company: dict) -> dict:
    today = date.today()
    validity = int(company.get("default_validity_days") or 15)
    last_quotes = quote_model.list_quotes(limit=1)
    seller = last_quotes[0] if last_quotes else {}
    if not seller:
        saved_sellers = seller_model.list_sellers()
        seller = saved_sellers[0] if saved_sellers else {}
    company_id = company.get("id")
    number, _counter = quote_model.generate_number(
        company.get("quote_prefix") or "COT", company_id=company_id
    )
    return {
        "id": None,
        "number": number,
        "issue_date": today.isoformat(),
        "valid_until": (today + timedelta(days=validity)).isoformat(),
        "company_id": company_id,
        "client_id": None,
        "seller_id": seller.get("id"),
        "client_type": "juridica",
        "client_name": "",
        "client_doc": "",
        "client_contact": "",
        "client_email": "",
        "client_phone": "",
        "client_address": "",
        "client_city": "",
        "seller_name": seller.get("seller_name") or "",
        "seller_role": seller.get("seller_role") or "",
        "seller_email": seller.get("seller_email") or "",
        "seller_phone": seller.get("seller_phone") or "",
        "location": company.get("city") or "",
        "currency": company.get("currency") or "COP",
        "iva_rate": company.get("default_iva") or 19,
        "global_discount": 0,
        "transport_included": 0,
        "transport_amount": 0,
        "transport_note": "",
        "notes": "",
        "terms": company.get("default_terms") or "",
        "payment_terms": company.get("default_payment_terms") or "",
        "delivery_time": company.get("default_delivery_time") or "",
        "status": "borrador",
        "items": [],
    }


def _quote_for_form(quote: dict, company: dict) -> dict:
    """Normaliza la cotización para el formulario (incluye estado de la fecha)."""
    today = date.today()
    quote = dict(quote)
    quote["items"] = quote.get("items", [])
    quote["use_today"] = quote.get("issue_date") == today.isoformat()
    quote.setdefault("company_id", company.get("id"))
    quote.setdefault("transport_included", 0)
    quote.setdefault("transport_amount", 0)
    quote.setdefault("transport_note", "")
    return quote


def _parse_items(form, upload_files) -> tuple[list[dict], list[str]]:
    uids: list[str] = []
    for key in form.keys():
        if key.startswith("item_name_"):
            uid = key[len("item_name_") :]
            if uid not in uids:
                uids.append(uid)

    items: list[dict] = []
    warnings: list[str] = []
    for uid in uids:
        name = (form.get(f"item_name_{uid}") or "").strip()
        if not name:
            continue

        image_path = form.get(f"item_image_existing_{uid}") or None
        if image_path and not file_service.abs_upload_path(image_path):
            image_path = None
        if form.get(f"item_remove_image_{uid}"):
            image_path = None
        upload = upload_files.get(f"item_image_{uid}")
        if upload and upload.filename:
            saved = file_service.save_upload(upload, "items")
            if saved:
                image_path = saved
            else:
                warnings.append(
                    f"La imagen del ítem «{name}» no se pudo procesar (usa PNG, JPG o WEBP)."
                )

        target_type = form.get(f"item_target_type_{uid}") or "cliente"
        if target_type not in {"cliente", "cuenta"}:
            target_type = "cliente"

        manual_iva = form.get(f"item_iva_manual_{uid}") in {"on", "1", "true"}
        iva_rate = _clamp(_number(form.get(f"item_iva_{uid}")), 0, 100) if manual_iva else None

        items.append(
            {
                "product_id": form.get(f"item_product_id_{uid}", type=int) or None,
                "image_path": image_path,
                "name": name,
                "description": (form.get(f"item_description_{uid}") or "").strip(),
                "target_type": target_type,
                "target_name": (form.get(f"item_target_name_{uid}") or "").strip(),
                "unit_price": max(_number(form.get(f"item_price_{uid}")), 0),
                "quantity": max(_number(form.get(f"item_qty_{uid}"), 1), 0),
                "discount_pct": _clamp(_number(form.get(f"item_discount_{uid}")), 0, 100),
                "iva_mode": "manual" if manual_iva else "auto",
                "iva_rate": iva_rate,
            }
        )
    return items, warnings


def _upload_url(relative: str | None) -> str | None:
    if not relative:
        return None
    return url_for("static", filename=f"uploads/{relative}")


# ---------------------------------------------------------------------------
# Listado y formulario
# ---------------------------------------------------------------------------
@bp.get("/")
def index():
    query = (request.args.get("q") or "").strip()
    status = (request.args.get("estado") or "").strip()
    quotes = quote_model.list_quotes(query or None, status or None)
    return render_template("quotes/index.html", quotes=quotes, query=query, status=status)


@bp.get("/nueva")
def new():
    company = company_model.get_company()
    quote = _blank_quote(company)

    client_id = request.args.get("cliente", type=int)
    if client_id:
        from models import client as client_model

        client = client_model.get_client(client_id)
        if client:
            quote.update(
                {
                    "client_id": client["id"],
                    "client_type": client.get("client_type") or "juridica",
                    "client_name": client["name"],
                    "client_doc": client_model.client_document(client),
                    "client_contact": client["contact"],
                    "client_email": client["email"],
                    "client_phone": client["phone"],
                    "client_address": client["address"],
                    "client_city": client["city"],
                }
            )

    seller_id = request.args.get("vendedor", type=int)
    if seller_id:
        seller = seller_model.get_seller(seller_id)
        if seller:
            quote.update(
                {
                    "seller_id": seller["id"],
                    "seller_name": seller["name"],
                    "seller_role": seller["role"],
                    "seller_email": seller["email"],
                    "seller_phone": seller["phone"],
                }
            )

    return render_template(
        "quotes/form.html",
        quote=quote,
        clients=_clients(),
        sellers=seller_model.list_sellers(),
        companies=company_model.list_companies(),
        products=product_model.list_products(active_only=True),
        is_new=True,
        company=company,
    )


@bp.get("/<int:quote_id>/editar")
def edit(quote_id: int):
    quote = quote_model.get_quote(quote_id)
    if quote is None:
        abort(404)
    company = company_model.get_company(quote.get("company_id"))
    return render_template(
        "quotes/form.html",
        quote=_quote_for_form(quote, company),
        clients=_clients(),
        sellers=seller_model.list_sellers(),
        companies=company_model.list_companies(),
        products=product_model.list_products(active_only=True),
        is_new=False,
        company=company,
    )


def _clients() -> list[dict]:
    from models import client as client_model

    return client_model.list_clients()


# ---------------------------------------------------------------------------
# Guardado
# ---------------------------------------------------------------------------
@bp.post("/guardar")
@bp.post("/<int:quote_id>/guardar")
def save(quote_id: int | None = None):
    form = request.form
    company_id = form.get("company_id", type=int) or company_model.get_default_company_id()
    company = company_model.get_company(company_id)
    company_id = company.get("id")
    is_new = quote_id is None
    existing = None
    if not is_new:
        existing = quote_model.get_quote(quote_id)
        if existing is None:
            abort(404)

    warnings: list[str] = []

    client_name = (form.get("client_name") or "").strip()
    if not client_name:
        flash("El nombre del cliente es obligatorio.", "error")
        return _back_to_form(quote_id)

    items, item_warnings = _parse_items(form, request.files)
    warnings.extend(item_warnings)
    if not items:
        flash("Agrega al menos un producto o servicio con nombre.", "error")
        return _back_to_form(quote_id)

    today = date.today()
    use_today = form.get("use_today") in {"on", "1", "true"}
    issue_date = today if use_today else (_parse_date(form.get("issue_date")) or today)
    validity_days = int(company.get("default_validity_days") or 15)
    supplied_validity = _parse_date(form.get("valid_until"))
    valid_until = supplied_validity or (issue_date + timedelta(days=validity_days))
    if valid_until < issue_date:
        valid_until = issue_date + timedelta(days=validity_days)
        warnings.append(
            "La fecha de validez no puede ser anterior a la fecha de emisión; "
            "se ajustó automáticamente."
        )

    currency = (form.get("currency") or company.get("currency") or "COP").upper()
    if currency not in presentation.CURRENCIES:
        currency = "COP"

    iva_rate = _clamp(_number(form.get("iva_rate"), company.get("default_iva") or 19), 0, 100)
    global_discount = _clamp(_number(form.get("global_discount")), 0, 100)
    transport_included = 1 if form.get("transport_included") in {"on", "1", "true"} else 0
    transport_amount = (
        max(_number(form.get("transport_amount")), 0) if transport_included else 0
    )
    transport_note = (form.get("transport_note") or "").strip()

    prefix = company.get("quote_prefix") or "COT"
    auto_number, counter = quote_model.generate_number(prefix, company_id=company_id)
    provided_number = (form.get("number") or "").strip()
    number = provided_number or auto_number

    duplicate = quote_model.get_quote_by_number(number)
    if duplicate and (is_new or duplicate["id"] != quote_id):
        if is_new:
            number = auto_number
            warnings.append(
                f"El número {provided_number or number} ya estaba en uso; se asignó {auto_number}."
            )
        else:
            flash(f"El número {number} ya está asignado a otra cotización.", "error")
            return _back_to_form(quote_id)

    client_id = form.get("client_id", type=int)
    seller_id = form.get("seller_id", type=int)
    client_type = (form.get("client_type") or "").strip().lower() or "juridica"
    client_address = (form.get("client_address") or "").strip()
    client_city = (form.get("client_city") or "").strip()
    client_doc = (form.get("client_doc") or "").strip()
    client_contact = (form.get("client_contact") or "").strip()
    client_email = (form.get("client_email") or "").strip()
    client_phone = (form.get("client_phone") or "").strip()
    if client_id:
        registered = client_model.get_client(client_id)
        if registered:
            client_type = (registered.get("client_type") or "juridica").lower()
            if not client_address:
                client_address = registered.get("address") or ""
            if not client_city:
                client_city = registered.get("city") or ""
            if not client_doc and registered.get("doc_type"):
                client_doc = f"{registered['doc_type']} {registered.get('doc_number', '')}".strip()
            if not client_contact:
                client_contact = registered.get("contact") or client_name
            if not client_email:
                client_email = registered.get("email") or ""
            if not client_phone:
                client_phone = registered.get("phone") or ""
    if client_type not in {"juridica", "natural"}:
        client_type = "juridica"
    if client_id:
        client = client_model.get_client(client_id)
        if client and not form.get("client_type"):
            client_type = (client.get("client_type") or "juridica").lower()
        elif client:
            client_type = (client.get("client_type") or client_type).lower() or "juridica"

    enriched, totals = calc.compute(items, global_discount, iva_rate, transport_amount)
    for item in enriched:
        item["iva_rate"] = item.get("iva_rate_effective")

    status = form.get("status") or "borrador"
    if status not in quote_model.STATUSES:
        status = "borrador"

    data = {
        "number": number,
        "issue_date": issue_date.isoformat(),
        "valid_until": valid_until.isoformat(),
        "company_id": company_id,
        "client_id": client_id,
        "seller_id": seller_id,
        "client_type": client_type,
        "client_name": client_name,
        "client_doc": client_doc,
        "client_contact": client_contact,
        "client_email": client_email,
        "client_phone": client_phone,
        "client_address": client_address,
        "client_city": client_city,
        "seller_name": (form.get("seller_name") or "").strip(),
        "seller_role": (form.get("seller_role") or "").strip(),
        "seller_email": (form.get("seller_email") or "").strip(),
        "seller_phone": (form.get("seller_phone") or "").strip(),
        "location": (form.get("location") or "").strip(),
        "currency": currency,
        "iva_rate": iva_rate,
        "global_discount": global_discount,
        "transport_included": transport_included,
        "transport_amount": totals["transport"],
        "transport_note": transport_note,
        "notes": (form.get("notes") or "").strip(),
        "terms": (form.get("terms") or "").strip(),
        "payment_terms": (form.get("payment_terms") or "").strip(),
        "delivery_time": (form.get("delivery_time") or "").strip(),
        "subtotal": totals["subtotal"],
        "item_discounts": totals["item_discounts"],
        "global_discount_amount": totals["global_discount_amount"],
        "taxable_base": totals["taxable_base"],
        "iva_total": totals["iva_total"],
        "total": totals["total"],
        "status": status,
    }

    if is_new:
        quote_id = quote_model.create_quote(data, enriched)
        quote_model.bump_counter(counter + 1, company_id)
        flash(f"Cotización {number} creada correctamente.", "success")
    else:
        quote_model.update_quote(quote_id, data, enriched)
        flash(f"Cotización {number} actualizada correctamente.", "success")

    for warning in warnings:
        flash(warning, "warning")

    action = form.get("action") or "save"
    if action == "preview":
        return redirect(url_for("quotes.preview", quote_id=quote_id))
    if action == "pdf":
        return redirect(url_for("quotes.pdf", quote_id=quote_id))
    if action == "docx":
        return redirect(url_for("quotes.docx", quote_id=quote_id))
    return redirect(url_for("quotes.preview", quote_id=quote_id))


def _back_to_form(quote_id: int | None):
    if quote_id:
        return redirect(url_for("quotes.edit", quote_id=quote_id))
    return redirect(url_for("quotes.new"))


# ---------------------------------------------------------------------------
# Vista y exportaciones
# ---------------------------------------------------------------------------
@bp.get("/<int:quote_id>")
def preview(quote_id: int):
    quote = quote_model.get_quote(quote_id)
    if quote is None:
        abort(404)
    company = company_model.get_company(quote.get("company_id"))
    data = presentation.build_document(quote, company)

    for item, source in zip(data["items"], quote.get("items", [])):
        item["image_url"] = _upload_url(source.get("image_path"))

    data["logo_url"] = _upload_url(company.get("logo_path"))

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
    data["watermark_url"] = watermark_url

    return render_template("quotes/preview.html", doc=data, quote=quote, company=company)


@bp.get("/<int:quote_id>/pdf")
def pdf(quote_id: int):
    quote = quote_model.get_quote(quote_id)
    if quote is None:
        abort(404)
    company = company_model.get_company(quote.get("company_id"))
    buffer = build_pdf(quote, company)
    inline = request.args.get("inline") in {"1", "true"}
    return send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=not inline,
        download_name=presentation.document_filename(quote, "pdf"),
        max_age=0,
    )


@bp.get("/<int:quote_id>/word")
def docx(quote_id: int):
    quote = quote_model.get_quote(quote_id)
    if quote is None:
        abort(404)
    company = company_model.get_company(quote.get("company_id"))
    buffer = build_docx(quote, company)
    return send_file(
        buffer,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        as_attachment=True,
        download_name=presentation.document_filename(quote, "docx"),
        max_age=0,
    )


# ---------------------------------------------------------------------------
# Acciones
# ---------------------------------------------------------------------------
@bp.post("/<int:quote_id>/estado")
def change_status(quote_id: int):
    quote = quote_model.get_quote(quote_id)
    if quote is None:
        abort(404)
    status = request.form.get("status") or ""
    if status in quote_model.STATUSES:
        quote_model.set_status(quote_id, status)
        flash("Estado actualizado.", "success")
    return redirect(request.referrer or url_for("quotes.preview", quote_id=quote_id))


@bp.post("/<int:quote_id>/duplicar")
def duplicate(quote_id: int):
    new_id = quote_model.duplicate_quote(quote_id)
    if new_id is None:
        abort(404)
    flash("Cotización duplicada. Ajusta los datos y guarda los cambios.", "success")
    return redirect(url_for("quotes.edit", quote_id=new_id))


@bp.post("/<int:quote_id>/eliminar")
def delete(quote_id: int):
    quote = quote_model.get_quote(quote_id)
    if quote is None:
        abort(404)
    image_paths = {
        item.get("image_path") for item in quote.get("items", []) if item.get("image_path")
    }
    quote_model.delete_quote(quote_id)
    # Una cotización duplicada comparte las imágenes: solo se borra el archivo
    # cuando ya ningún ítem lo referencia.
    for image_path in image_paths:
        if quote_model.count_image_references(image_path) == 0:
            file_service.delete_upload(image_path)
    flash("Cotización eliminada.", "success")
    return redirect(url_for("quotes.index"))
