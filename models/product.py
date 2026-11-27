"""Catálogo de productos reutilizables para las cotizaciones.

Este catálogo es local al Cotizador. El campo ``sku`` permite relacionarlo más
adelante con el inventario de ``Proyecto_Productos`` sin acoplar las dos bases
de datos.
"""
from __future__ import annotations

import sqlite3
from typing import Any

from models.database import get_db, insert_row, update_row

PRODUCT_FIELDS = (
    "sku",
    "name",
    "description",
    "category",
    "unit_price",
    "iva_mode",
    "iva_rate",
    "is_active",
)

DEFAULT_CATEGORIES = (
    "Sillas",
    "Mesas",
    "Escritorios",
    "Almacenamiento",
    "Accesorios",
    "Servicios",
)


def _clean(data: dict[str, Any]) -> dict[str, Any]:
    clean: dict[str, Any] = {}
    for key in PRODUCT_FIELDS:
        if key not in data:
            continue
        value = data.get(key)
        if key in {"sku", "name", "description", "category"}:
            clean[key] = (value or "").strip()
        elif key == "unit_price":
            try:
                clean[key] = max(float(value or 0), 0.0)
            except (TypeError, ValueError):
                clean[key] = 0.0
        elif key == "iva_mode":
            clean[key] = "manual" if value == "manual" else "auto"
        elif key == "iva_rate":
            if value in (None, ""):
                clean[key] = None
            else:
                try:
                    clean[key] = max(0.0, min(100.0, float(value)))
                except (TypeError, ValueError):
                    clean[key] = None
        elif key == "is_active":
            clean[key] = 1 if value in (1, "1", "on", "true", True) else 0
    clean["name"] = clean.get("name") or "Producto sin nombre"
    if clean.get("iva_mode") == "auto":
        clean["iva_rate"] = None
    return clean


def list_products(
    query: str | None = None, active_only: bool = False
) -> list[dict[str, Any]]:
    sql = "SELECT * FROM products WHERE 1 = 1"
    params: list[Any] = []
    if active_only:
        sql += " AND is_active = 1"
    if query:
        like = f"%{query.strip()}%"
        sql += " AND (name LIKE ? OR sku LIKE ? OR description LIKE ? OR category LIKE ?)"
        params.extend([like, like, like, like])
    sql += " ORDER BY is_active DESC, name COLLATE NOCASE"
    return [dict(row) for row in get_db().execute(sql, params).fetchall()]


def get_product(product_id: int | None) -> dict[str, Any] | None:
    if product_id is None:
        return None
    row = get_db().execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    return dict(row) if row else None


def list_categories() -> list[str]:
    """Sugerencias para el campo de categoría (existentes + iniciales)."""
    rows = get_db().execute(
        "SELECT DISTINCT category FROM products "
        "WHERE category IS NOT NULL AND TRIM(category) <> '' "
        "ORDER BY category COLLATE NOCASE"
    ).fetchall()
    existing = [row["category"].strip() for row in rows]
    seen = {name.lower() for name in existing}
    suggestions = [name for name in DEFAULT_CATEGORIES if name.lower() not in seen]
    return existing + suggestions


def create_product(data: dict[str, Any]) -> int:
    db = get_db()
    clean = _clean(data)
    try:
        product_id = insert_row(db, "products", clean)
    except sqlite3.IntegrityError as error:
        raise ValueError("El SKU ya está en uso por otro producto.") from error
    db.commit()
    return product_id


def update_product(product_id: int, data: dict[str, Any]) -> None:
    db = get_db()
    clean = _clean(data)
    try:
        update_row(db, "products", product_id, clean)
        db.execute(
            "UPDATE products SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (product_id,),
        )
    except sqlite3.IntegrityError as error:
        raise ValueError("El SKU ya está en uso por otro producto.") from error
    db.commit()


def delete_product(product_id: int) -> None:
    db = get_db()
    db.execute("UPDATE quote_items SET product_id = NULL WHERE product_id = ?", (product_id,))
    db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    db.commit()


def to_public_dict(product: dict[str, Any]) -> dict[str, Any]:
    """Datos usados por el formulario de cotización (el IVA se define allí)."""
    return {
        "id": product["id"],
        "sku": product.get("sku") or "",
        "name": product.get("name") or "",
        "description": product.get("description") or "",
        "unit_price": float(product.get("unit_price") or 0),
        "category": product.get("category") or "",
    }
