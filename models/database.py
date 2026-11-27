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
    company_id             INTEGER REFERENCES companies(id) ON DELETE SET NULL,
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
    transport_included     INTEGER DEFAULT 0,
    transport_amount       REAL DEFAULT 0,
    transport_note         TEXT DEFAULT '',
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
    product_id     INTEGER REFERENCES products(id) ON DELETE SET NULL,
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

CREATE TABLE IF NOT EXISTS companies (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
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
    footer_note           TEXT DEFAULT '',
    is_default            INTEGER DEFAULT 0,
    created_at            TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at            TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    sku          TEXT DEFAULT '',
    name         TEXT NOT NULL,
    description  TEXT DEFAULT '',
    category     TEXT DEFAULT '',
    unit_price   REAL DEFAULT 0,
    iva_mode     TEXT DEFAULT 'auto',
    iva_rate     REAL,
    is_active    INTEGER DEFAULT 1,
    created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at   TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_quotes_issue_date ON quotes(issue_date);
CREATE INDEX IF NOT EXISTS idx_quotes_client ON quotes(client_id);
CREATE INDEX IF NOT EXISTS idx_items_quote ON quote_items(quote_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_products_sku
    ON products(sku) WHERE sku IS NOT NULL AND sku <> '';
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


def _table_exists(db: sqlite3.Connection, name: str) -> bool:
    row = db.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone()
    return row is not None


def _migrate_legacy_company(db: sqlite3.Connection) -> None:
    """Convierte la antigua tabla de una sola empresa en ``companies``.

    Las versiones previas guardaban la empresa emisora en una tabla llamada
    ``company`` con un único registro (id = 1). Ahora se permiten varias
    empresas emisoras, por lo que el registro existente se conserva como la
    empresa predeterminada.
    """
    if not _table_exists(db, "company"):
        return

    added_welcome = _add_column(db, "company", "welcome_text", "TEXT DEFAULT ''")
    total = db.execute("SELECT COUNT(*) AS n FROM companies").fetchone()["n"]
    if int(total) == 0:
        legacy_columns = {
            row["name"] for row in db.execute("PRAGMA table_info(company)")
        }
        columns = [
            column
            for column in ("id", *DEFAULT_COMPANY.keys())
            if column in legacy_columns
        ]
        if columns:
            column_sql = ", ".join(columns)
            db.execute(
                f"INSERT INTO companies ({column_sql}, is_default) "
                f"SELECT {column_sql}, 1 FROM company ORDER BY id LIMIT 1"
            )
    if added_welcome:
        db.execute(
            "UPDATE companies SET welcome_text = ? "
            "WHERE COALESCE(welcome_text, '') = ''",
            (DEFAULT_WELCOME,),
        )
    db.execute("DROP TABLE company")
    db.commit()


def _migrate(db: sqlite3.Connection) -> None:
    _add_column(db, "quotes", "seller_id", "INTEGER")
    _add_column(db, "quotes", "client_type", "TEXT DEFAULT 'juridica'")
    _add_column(db, "quotes", "company_id", "INTEGER")
    _add_column(db, "quotes", "transport_included", "INTEGER DEFAULT 0")
    _add_column(db, "quotes", "transport_amount", "REAL DEFAULT 0")
    _add_column(db, "quotes", "transport_note", "TEXT DEFAULT ''")
    _add_column(db, "clients", "client_type", "TEXT DEFAULT 'juridica'")
    _add_column(db, "quote_items", "product_id", "INTEGER")
    _add_column(db, "companies", "is_default", "INTEGER DEFAULT 0")
    _add_column(db, "companies", "welcome_text", "TEXT DEFAULT ''")


def _seed_default_company(db: sqlite3.Connection) -> None:
    total = db.execute("SELECT COUNT(*) AS n FROM companies").fetchone()["n"]
    if int(total) > 0:
        return
    payload = dict(DEFAULT_COMPANY)
    payload["is_default"] = 1
    columns = ", ".join(payload.keys())
    placeholders = ", ".join("?" for _ in payload)
    db.execute(
        f"INSERT INTO companies ({columns}) VALUES ({placeholders})",
        tuple(payload.values()),
    )


def _ensure_default_company(db: sqlite3.Connection) -> None:
    """Garantiza exactamente una empresa predeterminada."""
    row = db.execute(
        "SELECT id FROM companies WHERE is_default = 1 ORDER BY id LIMIT 1"
    ).fetchone()
    if row is None:
        row = db.execute("SELECT id FROM companies ORDER BY id LIMIT 1").fetchone()
        if row is not None:
            db.execute(
                "UPDATE companies SET is_default = 1 WHERE id = ?", (row["id"],)
            )
        return
    db.execute(
        "UPDATE companies SET is_default = 0 WHERE id <> ?", (row["id"],)
    )


def init_db() -> None:
    """Crea el esquema, migra datos anteriores y siembra la empresa base."""
    db = get_db()
    db.executescript(SCHEMA)
    _migrate_legacy_company(db)
    _migrate(db)
    db.execute(
        "CREATE INDEX IF NOT EXISTS idx_quotes_company ON quotes(company_id)"
    )
    _seed_default_company(db)
    _ensure_default_company(db)

    default_company = db.execute(
        "SELECT id FROM companies WHERE is_default = 1 ORDER BY id LIMIT 1"
    ).fetchone()
    if default_company is not None:
        db.execute(
            "UPDATE quotes SET company_id = ? WHERE company_id IS NULL",
            (default_company["id"],),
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
