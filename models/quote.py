"""Modelo de cotizaciones (cabecera e ítems)."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from models.database import (
    dict_rows,
    get_db,
    insert_row,
    update_row,
)

STATUSES = {
    "borrador": "Borrador",
    "enviada": "Enviada",
    "aprobada": "Aprobada",
    "rechazada": "Rechazada",
}

QUOTE_FIELDS = (
    "number",
    "issue_date",
    "valid_until",
    "company_id",
    "client_id",
    "seller_id",
    "client_type",
    "client_name",
    "client_doc",
    "client_contact",
    "client_email",
    "client_phone",
    "client_address",
    "client_city",
    "seller_name",
    "seller_role",
    "seller_email",
    "seller_phone",
    "location",
    "currency",
    "iva_rate",
    "global_discount",
    "transport_included",
    "transport_amount",
    "transport_note",
    "notes",
    "terms",
    "payment_terms",
    "delivery_time",
    "subtotal",
    "item_discounts",
    "global_discount_amount",
    "taxable_base",
    "iva_total",
    "total",
    "status",
)

ITEM_FIELDS = (
    "position",
    "product_id",
    "image_path",
    "name",
    "description",
    "target_type",
    "target_name",
    "unit_price",
    "quantity",
    "discount_pct",
    "iva_mode",
    "iva_rate",
    "line_gross",
    "line_discount",
    "line_subtotal",
    "line_iva",
    "line_total",
)


def _items_for(quote_id: int) -> list[dict[str, Any]]:
    rows = get_db().execute(
        "SELECT * FROM quote_items WHERE quote_id = ? ORDER BY position, id",
        (quote_id,),
    ).fetchall()
    return dict_rows(rows)


def get_quote(quote_id: int) -> dict[str, Any] | None:
    row = get_db().execute(
        "SELECT * FROM quotes WHERE id = ?", (quote_id,)
    ).fetchone()
    if row is None:
        return None
    quote = dict(row)
    quote["items"] = _items_for(quote_id)
    return quote


def get_quote_by_number(number: str) -> dict[str, Any] | None:
    row = get_db().execute(
        "SELECT * FROM quotes WHERE number = ?", (number,)
    ).fetchone()
    return dict(row) if row else None


def list_quotes(
    query: str | None = None,
    status: str | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    sql = (
        "SELECT q.*, c.name AS company_name FROM quotes q "
        "LEFT JOIN companies c ON c.id = q.company_id WHERE 1 = 1"
    )
    params: list[Any] = []
    if query:
        like = f"%{query.strip()}%"
        sql += (
            " AND (q.number LIKE ? OR q.client_name LIKE ? OR q.location LIKE ?"
            " OR q.seller_name LIKE ?)"
        )
        params.extend([like, like, like, like])
    if status and status in STATUSES:
        sql += " AND q.status = ?"
        params.append(status)
    sql += " ORDER BY q.issue_date DESC, q.id DESC"
    if limit:
        sql += " LIMIT ?"
        params.append(limit)
    rows = get_db().execute(sql, params).fetchall()
    return dict_rows(rows)


def generate_number(
    prefix: str | None = None, company_id: int | None = None
) -> tuple[str, int]:
    """Genera el siguiente número consecutivo y el contador a persistir."""
    db = get_db()
    if company_id:
        company = db.execute(
            "SELECT quote_prefix, quote_counter FROM companies WHERE id = ?",
            (company_id,),
        ).fetchone()
    else:
        company = db.execute(
            "SELECT quote_prefix, quote_counter FROM companies "
            "WHERE is_default = 1 ORDER BY id LIMIT 1"
        ).fetchone()
    prefix = (prefix or (company["quote_prefix"] if company else "COT") or "COT").strip()
    counter = int(company["quote_counter"] if company else 1)
    year = date.today().year
    while True:
        number = f"{prefix}-{year}-{counter:04d}"
        exists = db.execute(
            "SELECT 1 FROM quotes WHERE number = ?", (number,)
        ).fetchone()
        if not exists:
            return number, counter
        counter += 1


def bump_counter(next_value: int, company_id: int | None = None) -> None:
    db = get_db()
    if company_id:
        db.execute(
            "UPDATE companies SET quote_counter = ? WHERE id = ?",
            (next_value, company_id),
        )
    else:
        db.execute(
            "UPDATE companies SET quote_counter = ? WHERE id = ("
            "SELECT id FROM companies WHERE is_default = 1 ORDER BY id LIMIT 1)",
            (next_value,),
        )
    db.commit()


def create_quote(data: dict[str, Any], items: list[dict[str, Any]]) -> int:
    db = get_db()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    payload = {key: data.get(key) for key in QUOTE_FIELDS if key in data}
    payload["created_at"] = now
    payload["updated_at"] = now
    quote_id = insert_row(db, "quotes", payload)
    for position, item in enumerate(items, start=1):
        item_payload = {key: item.get(key) for key in ITEM_FIELDS}
        item_payload["quote_id"] = quote_id
        item_payload["position"] = position
        insert_row(db, "quote_items", item_payload)
    db.commit()
    return quote_id


def update_quote(
    quote_id: int, data: dict[str, Any], items: list[dict[str, Any]]
) -> None:
    db = get_db()
    payload = {key: data.get(key) for key in QUOTE_FIELDS if key in data}
    payload["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    update_row(db, "quotes", quote_id, payload)
    db.execute("DELETE FROM quote_items WHERE quote_id = ?", (quote_id,))
    for position, item in enumerate(items, start=1):
        item_payload = {key: item.get(key) for key in ITEM_FIELDS}
        item_payload["quote_id"] = quote_id
        item_payload["position"] = position
        insert_row(db, "quote_items", item_payload)
    db.commit()


def delete_quote(quote_id: int) -> None:
    db = get_db()
    db.execute("DELETE FROM quote_items WHERE quote_id = ?", (quote_id,))
    db.execute("DELETE FROM quotes WHERE id = ?", (quote_id,))
    db.commit()


def count_image_references(image_path: str) -> int:
    """Cuenta cuántos ítems usan una imagen (las cotizaciones duplicadas la comparten)."""
    row = get_db().execute(
        "SELECT COUNT(*) AS n FROM quote_items WHERE image_path = ?",
        (image_path,),
    ).fetchone()
    return int(row["n"]) if row else 0


def set_status(quote_id: int, status: str) -> None:
    if status not in STATUSES:
        return
    db = get_db()
    db.execute(
        "UPDATE quotes SET status = ?, updated_at = ? WHERE id = ?",
        (status, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), quote_id),
    )
    db.commit()


def duplicate_quote(quote_id: int) -> int | None:
    source = get_quote(quote_id)
    if source is None:
        return None
    company_id = source.get("company_id")
    number, counter = generate_number(company_id=company_id)
    company = get_db().execute(
        "SELECT default_validity_days FROM companies WHERE id = ?",
        (company_id,),
    ).fetchone() if company_id else get_db().execute(
        "SELECT default_validity_days FROM companies "
        "WHERE is_default = 1 ORDER BY id LIMIT 1"
    ).fetchone()
    validity_days = int(company["default_validity_days"] or 15) if company else 15
    data = {key: source.get(key) for key in QUOTE_FIELDS}
    data.update(
        {
            "number": number,
            "issue_date": date.today().isoformat(),
            "valid_until": (date.today() + timedelta(days=validity_days)).isoformat(),
            "status": "borrador",
        }
    )
    items = []
    for item in source["items"]:
        items.append({key: item.get(key) for key in ITEM_FIELDS})
    new_id = create_quote(data, items)
    bump_counter(counter + 1, company_id)
    return new_id


def dashboard_stats() -> dict[str, Any]:
    db = get_db()
    today = date.today()
    month_start = today.replace(day=1).isoformat()

    total_quotes = db.execute("SELECT COUNT(*) AS n FROM quotes").fetchone()["n"]
    total_clients = db.execute("SELECT COUNT(*) AS n FROM clients").fetchone()["n"]
    pipeline = db.execute(
        "SELECT COALESCE(SUM(total), 0) AS s FROM quotes "
        "WHERE status IN ('borrador', 'enviada')"
    ).fetchone()["s"]
    month_total = db.execute(
        "SELECT COALESCE(SUM(total), 0) AS s FROM quotes WHERE issue_date >= ?",
        (month_start,),
    ).fetchone()["s"]
    approved = db.execute(
        "SELECT COUNT(*) AS n FROM quotes WHERE status = 'aprobada'"
    ).fetchone()["n"]
    return {
        "total_quotes": total_quotes,
        "total_clients": total_clients,
        "pipeline": pipeline,
        "month_total": month_total,
        "approved": approved,
    }
