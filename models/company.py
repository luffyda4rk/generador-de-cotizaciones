"""Modelo de empresas emisoras y configuración de marca.

Cada cotización se emite a nombre de una empresa. La empresa marcada con
``is_default = 1`` se usa como valor inicial y como respaldo para documentos
antiguos o cuando se elimina una empresa.
"""
from __future__ import annotations

from typing import Any

from models.database import DEFAULT_COMPANY, get_db, insert_row, update_row

COMPANY_FIELDS = tuple(DEFAULT_COMPANY.keys())


def list_companies() -> list[dict[str, Any]]:
    rows = get_db().execute(
        "SELECT * FROM companies ORDER BY is_default DESC, name COLLATE NOCASE"
    ).fetchall()
    return [dict(row) for row in rows]


def get_default_company_id() -> int | None:
    row = get_db().execute(
        "SELECT id FROM companies WHERE is_default = 1 ORDER BY id LIMIT 1"
    ).fetchone()
    if row is None:
        row = get_db().execute(
            "SELECT id FROM companies ORDER BY id LIMIT 1"
        ).fetchone()
    return int(row["id"]) if row else None


def get_company(company_id: int | None = None) -> dict[str, Any]:
    """Devuelve una empresa emisora; sin id retorna la predeterminada."""
    db = get_db()
    row = None
    if company_id:
        row = db.execute(
            "SELECT * FROM companies WHERE id = ?", (company_id,)
        ).fetchone()
    if row is None:
        row = db.execute(
            "SELECT * FROM companies WHERE is_default = 1 ORDER BY id LIMIT 1"
        ).fetchone()
    if row is None:
        row = db.execute(
            "SELECT * FROM companies ORDER BY id LIMIT 1"
        ).fetchone()
    return dict(row) if row else {}


def create_company(data: dict[str, Any]) -> int:
    db = get_db()
    payload = dict(DEFAULT_COMPANY)
    payload.update(
        {
            key: value
            for key, value in data.items()
            if key in COMPANY_FIELDS and value is not None
        }
    )
    payload["name"] = (payload.get("name") or "").strip() or "Nueva empresa"
    total = db.execute("SELECT COUNT(*) AS n FROM companies").fetchone()["n"]
    payload["is_default"] = 1 if int(total) == 0 else 0
    company_id = insert_row(db, "companies", payload)
    db.commit()
    return company_id


def update_company(company_id: int, data: dict[str, Any]) -> None:
    db = get_db()
    clean = {
        key: value
        for key, value in data.items()
        if key in COMPANY_FIELDS and value is not None
    }
    update_row(db, "companies", company_id, clean)
    db.execute(
        "UPDATE companies SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (company_id,),
    )
    db.commit()


def set_default_company(company_id: int) -> bool:
    db = get_db()
    exists = db.execute(
        "SELECT 1 FROM companies WHERE id = ?", (company_id,)
    ).fetchone()
    if not exists:
        return False
    db.execute("UPDATE companies SET is_default = 0")
    db.execute(
        "UPDATE companies SET is_default = 1 WHERE id = ?", (company_id,)
    )
    db.commit()
    return True


def count_companies() -> int:
    row = get_db().execute("SELECT COUNT(*) AS n FROM companies").fetchone()
    return int(row["n"]) if row else 0


def delete_company(company_id: int) -> bool:
    """Elimina una empresa emisora sin dejar la aplicación sin empresas.

    Las cotizaciones que la usaban quedan sin empresa y se renderizan con la
    empresa predeterminada. No se permite borrar la última empresa.
    """
    db = get_db()
    if count_companies() <= 1:
        return False
    row = db.execute(
        "SELECT is_default FROM companies WHERE id = ?", (company_id,)
    ).fetchone()
    if row is None:
        return False
    was_default = bool(row["is_default"])
    db.execute("UPDATE quotes SET company_id = NULL WHERE company_id = ?", (company_id,))
    db.execute("DELETE FROM companies WHERE id = ?", (company_id,))
    if was_default:
        first = db.execute("SELECT id FROM companies ORDER BY id LIMIT 1").fetchone()
        if first is not None:
            db.execute(
                "UPDATE companies SET is_default = 1 WHERE id = ?", (first["id"],)
            )
    db.commit()
    return True


def company_initials(name: str) -> str:
    words = [word for word in (name or "").replace(".", " ").split() if word]
    if not words:
        return "EC"
    if len(words) == 1:
        return words[0][:2].upper()
    return (words[0][0] + words[1][0]).upper()
