"""Modelo de clientes."""
from __future__ import annotations

from typing import Any

from models.database import get_db, insert_row, update_row

CLIENT_FIELDS = (
    "name",
    "doc_type",
    "doc_number",
    "client_type",
    "contact",
    "email",
    "phone",
    "address",
    "city",
)


def list_clients(query: str | None = None) -> list[dict[str, Any]]:
    db = get_db()
    if query:
        like = f"%{query.strip()}%"
        rows = db.execute(
            """
            SELECT * FROM clients
            WHERE name LIKE ? OR doc_number LIKE ? OR email LIKE ?
            ORDER BY name COLLATE NOCASE
            """,
            (like, like, like),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM clients ORDER BY name COLLATE NOCASE"
        ).fetchall()
    return [dict(row) for row in rows]


def get_client(client_id: int) -> dict[str, Any] | None:
    row = get_db().execute(
        "SELECT * FROM clients WHERE id = ?", (client_id,)
    ).fetchone()
    return dict(row) if row else None


def create_client(data: dict[str, Any]) -> int:
    db = get_db()
    clean = {key: (data.get(key) or "").strip() for key in CLIENT_FIELDS}
    clean["name"] = clean["name"] or "Cliente sin nombre"
    if (clean.get("client_type") or "juridica") == "natural":
        clean["contact"] = clean["contact"] or clean["name"]
    client_id = insert_row(db, "clients", clean)
    db.commit()
    return client_id


def update_client(client_id: int, data: dict[str, Any]) -> None:
    db = get_db()
    clean = {key: (data.get(key) or "").strip() for key in CLIENT_FIELDS}
    clean["name"] = clean["name"] or "Cliente sin nombre"
    if (clean.get("client_type") or "juridica") == "natural":
        clean["contact"] = clean["contact"] or clean["name"]
    update_row(db, "clients", client_id, clean)
    db.commit()


def delete_client(client_id: int) -> None:
    db = get_db()
    db.execute("DELETE FROM clients WHERE id = ?", (client_id,))
    db.commit()


def client_document(client: dict[str, Any]) -> str:
    doc_type = (client.get("doc_type") or "").strip()
    doc_number = (client.get("doc_number") or "").strip()
    if doc_type and doc_number:
        return f"{doc_type} {doc_number}"
    return doc_number or doc_type
