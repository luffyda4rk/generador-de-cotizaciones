"""Capa de acceso a datos: conexión SQLite y esquema.

Se usa sqlite3 directamente para mantener la aplicación ligera y sin
dependencias de ORM. Todo el acceso pasa por esta capa (Modelo).
"""
from __future__ import annotations

import sqlite3
from typing import Any, Iterable

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL,
    doc_type     TEXT DEFAULT '',
    doc_number   TEXT DEFAULT '',
    client_type  TEXT DEFAULT 'juridica',
    contact      TEXT DEFAULT '',
    email        TEXT DEFAULT '',
    phone        TEXT DEFAULT '',
    address      TEXT DEFAULT '',
    city         TEXT DEFAULT '',
    created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at   TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sellers (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL,
    role         TEXT DEFAULT '',
    email        TEXT DEFAULT '',
    phone        TEXT DEFAULT '',
    created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at   TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS quotes (
    id                     INTEGER PRIMARY KEY AUTOINCREMENT,
    number                 TEXT NOT NULL UNIQUE,
    issue_date             TEXT NOT NULL,
    valid_until            TEXT,
    client_id              INTEGER REFERENCES clients(id) ON DELETE SET NULL,
    seller_id              INTEGER REFERENCES sellers(id) ON DELETE SET NULL,
    client_type            TEXT DEFAULT 'juridica',
    client_name            TEXT NOT NULL DEFAULT '',
    client_doc             TEXT DEFAULT '',
    client_contact         TEXT DEFAULT '',
    client_email           TEXT DEFAULT '',
    client_phone           TEXT DEFAULT '',
    client_address         TEXT DEFAULT '',
    client_city            TEXT DEFAULT '',
    seller_name            TEXT DEFAULT '',
    seller_role            TEXT DEFAULT '',
    seller_email           TEXT DEFAULT '',
    seller_phone           TEXT DEFAULT '',
    location               TEXT DEFAULT '',
    currency               TEXT DEFAULT 'COP',
    iva_rate               REAL DEFAULT 19,
    global_discount        REAL DEFAULT 0,
    notes                  TEXT DEFAULT '',
    terms                  TEXT DEFAULT '',
    payment_terms          TEXT DEFAULT '',
    delivery_time          TEXT DEFAULT '',
    subtotal               REAL DEFAULT 0,
    item_discounts         REAL DEFAULT 0,
    global_discount_amount REAL DEFAULT 0,
    taxable_base           REAL DEFAULT 0,
    iva_total              REAL DEFAULT 0,
    total                  REAL DEFAULT 0,
    status                 TEXT DEFAULT 'borrador',
    created_at             TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at             TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS quote_items (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    quote_id       INTEGER NOT NULL REFERENCES quotes(id) ON DELETE CASCADE,
    position       INTEGER DEFAULT 0,
    image_path     TEXT,
    name           TEXT NOT NULL,
    description    TEXT DEFAULT '',
    target_type    TEXT DEFAULT 'cliente',
    target_name    TEXT DEFAULT '',
    unit_price     REAL DEFAULT 0,
    quantity       REAL DEFAULT 1,
    discount_pct   REAL DEFAULT 0,
    iva_mode       TEXT DEFAULT 'auto',
    iva_rate       REAL,
    line_gross     REAL DEFAULT 0,
    line_discount  REAL DEFAULT 0,
    line_subtotal  REAL DEFAULT 0,
    line_iva       REAL DEFAULT 0,
    line_total     REAL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS company (
    id                    INTEGER PRIMARY KEY CHECK (id = 1),
    name                  TEXT NOT NULL DEFAULT 'MI EMPRESA S.A.S.',
    nit                   TEXT DEFAULT '',
    address               TEXT DEFAULT '',
    city                  TEXT DEFAULT '',
    phone                 TEXT DEFAULT '',
    email                 TEXT DEFAULT '',
    website               TEXT DEFAULT '',
    logo_path             TEXT,
    logo_width_mm         REAL DEFAULT 38,
    watermark_path        TEXT,
    watermark_width_mm    REAL DEFAULT 120,
    watermark_opacity     REAL DEFAULT 0.07,
    watermark_rotation    INTEGER DEFAULT 30,
    primary_color         TEXT DEFAULT '#0F3D5E',
    accent_color          TEXT DEFAULT '#C8A24A',
    default_iva           REAL DEFAULT 19,
    currency              TEXT DEFAULT 'COP',
    quote_prefix          TEXT DEFAULT 'COT',
    quote_counter         INTEGER DEFAULT 1,
    default_validity_days INTEGER DEFAULT 15,
    welcome_text          TEXT DEFAULT '',
    default_terms         TEXT DEFAULT '',
    default_payment_terms TEXT DEFAULT '',
    default_delivery_time TEXT DEFAULT '',
    footer_note           TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_quotes_issue_date ON quotes(issue_date);
CREATE INDEX IF NOT EXISTS idx_quotes_client ON quotes(client_id);
CREATE INDEX IF NOT EXISTS idx_items_quote ON quote_items(quote_id);
"""

DEFAULT_TERMS = (
    "1. Los precios indicados están expresados en la moneda señalada y pueden "
    "estar sujetos a cambios sin previo aviso.\n"
    "2. Esta cotización es un documento informativo y no constituye una orden "
    "de compra ni un compromiso contractual hasta su aprobación formal por "
    "escrito de ambas partes.\n"
    "3. Los tiempos de entrega se confirman al momento de la emisión de la "
    "orden de compra.\n"
    "4. La garantía de los productos y servicios está sujeta a las condiciones "
    "del fabricante o proveedor.\n"
    "5. La vigencia de la oferta corresponde a la fecha de validez indicada en "
    "este documento."
)

DEFAULT_WELCOME = (
    "Es un gusto presentarle nuestra propuesta comercial. Hemos preparado esta "
    "cotización de acuerdo con los requerimientos acordados, procurando una "
    "solución clara y ajustada a sus necesidades. Quedamos atentos a sus "
    "comentarios y a la revisión de los detalles aquí descritos."
)
DEFAULT_PAYMENT_TERMS = ""
DEFAULT_DELIVERY_TIME = "5 a 10 días hábiles después de la aprobación."
DEFAULT_FOOTER = (
    "Documento informativo. Esta cotización no genera obligación contractual "
    "hasta la emisión de la orden de compra."
)

DEFAULT_COMPANY = {
    "name": "MI EMPRESA S.A.S.",
    "nit": "NIT 000.000.000-0",
    "address": "Calle 00 # 00-00, Oficina 000",
    "city": "Bogotá D.C., Colombia",
    "phone": "+57 300 000 0000",
    "email": "comercial@miempresa.com",
    "website": "www.miempresa.com",
    "logo_path": None,
    "logo_width_mm": 38,
    "watermark_path": None,
    "watermark_width_mm": 120,
    "watermark_opacity": 0.07,
    "watermark_rotation": 0,
    "primary_color": "#0F3D5E",
    "accent_color": "#C8A24A",
    "default_iva": 19,
    "currency": "COP",
    "quote_prefix": "COT",
    "quote_counter": 1,
    "default_validity_days": 15,
    "welcome_text": DEFAULT_WELCOME,
    "default_terms": DEFAULT_TERMS,
    "default_payment_terms": DEFAULT_PAYMENT_TERMS,
    "default_delivery_time": DEFAULT_DELIVERY_TIME,
    "footer_note": DEFAULT_FOOTER,
}


def get_db() -> sqlite3.Connection:
    """Devuelve la conexión SQLite asociada al contexto de la petición."""
    if "db" not in g:
        conn = sqlite3.connect(current_app.config["DATABASE"])
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        g.db = conn
    return g.db


def close_db(_error: BaseException | None = None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def _add_column(db: sqlite3.Connection, table: str, column: str, declaration: str) -> bool:
    """Agrega una columna si la base viene de una versión anterior."""
    columns = {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}
    if column in columns:
        return False
    db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")
    return True


def _migrate(db: sqlite3.Connection) -> None:
    _add_column(db, "quotes", "seller_id", "INTEGER")
    _add_column(db, "quotes", "client_type", "TEXT DEFAULT 'juridica'")
    _add_column(db, "clients", "client_type", "TEXT DEFAULT 'juridica'")
    if _add_column(db, "company", "welcome_text", "TEXT DEFAULT ''"):
        db.execute(
            "UPDATE company SET welcome_text = ? WHERE id = 1 AND COALESCE(welcome_text, '') = ''",
            (DEFAULT_WELCOME,),
        )


def init_db() -> None:
    """Crea el esquema y los valores iniciales de la empresa si no existen."""
    db = get_db()
    db.executescript(SCHEMA)
    _migrate(db)
    existing = db.execute("SELECT id FROM company WHERE id = 1").fetchone()
    if existing is None:
        columns = ", ".join(DEFAULT_COMPANY.keys())
        placeholders = ", ".join("?" for _ in DEFAULT_COMPANY)
        db.execute(
            f"INSERT INTO company (id, {columns}) VALUES (1, {placeholders})",
            tuple(DEFAULT_COMPANY.values()),
        )
    db.commit()


def init_app(app) -> None:
    app.teardown_appcontext(close_db)


# ---------------------------------------------------------------------------
# Utilidades genéricas de escritura
# ---------------------------------------------------------------------------
def insert_row(db: sqlite3.Connection, table: str, data: dict[str, Any]) -> int:
    columns = ", ".join(data.keys())
    placeholders = ", ".join("?" for _ in data)
    cursor = db.execute(
        f"INSERT INTO {table} ({columns}) VALUES ({placeholders})",
        tuple(data.values()),
    )
    return int(cursor.lastrowid)


def update_row(
    db: sqlite3.Connection, table: str, row_id: int, data: dict[str, Any]
) -> None:
    if not data:
        return
    assignments = ", ".join(f"{column} = ?" for column in data)
    db.execute(
        f"UPDATE {table} SET {assignments} WHERE id = ?",
        (*data.values(), row_id),
    )


def dict_rows(rows: Iterable[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]
