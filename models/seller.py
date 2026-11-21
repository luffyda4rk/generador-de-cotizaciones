"""Modelo de vendedores / asesores comerciales guardados."""
from __future__ import annotations

from typing import Any

from models.database import get_db, insert_row, update_row

SELLER_FIELDS = ("name", "role", "email", "phone")


def list_sellers(query: str | None = None) -> list[dict[str, Any]]:
    db = get_db()
    if query:
        like = f"%{query.strip()}%"
        rows = db.execute(
            """
            SELECT * FROM sellers
            WHERE name LIKE ? OR role LIKE ? OR email LIKE ? OR phone LIKE ?
            ORDER BY name COLLATE NOCASE
            """,
            (like, like, like, like),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM sellers ORDER BY name COLLATE NOCASE"
        ).fetchall()
    return [dict(row) for row in rows]


def get_seller(seller_id: int) -> dict[str, Any] | None:
    row = get_db().execute(
        "SELECT * FROM sellers WHERE id = ?", (seller_id,)
    ).fetchone()
    return dict(row) if row else None


def create_seller(data: dict[str, Any]) -> int:
    db = get_db()
    clean = {key: (data.get(key) or "").strip() for key in SELLER_FIELDS}
    clean["name"] = clean["name"] or "Asesor comercial"
    seller_id = insert_row(db, "sellers", clean)
    db.commit()
    return seller_id


def update_seller(seller_id: int, data: dict[str, Any]) -> None:
    db = get_db()
    clean = {key: (data.get(key) or "").strip() for key in SELLER_FIELDS}
    clean["name"] = clean["name"] or "Asesor comercial"
    update_row(db, "sellers", seller_id, clean)
    db.commit()


def delete_seller(seller_id: int) -> None:
    db = get_db()
    db.execute("DELETE FROM sellers WHERE id = ?", (seller_id,))
    db.commit()


def count_sellers() -> int:
    row = get_db().execute("SELECT COUNT(*) AS n FROM sellers").fetchone()
    return int(row["n"]) if row else 0
