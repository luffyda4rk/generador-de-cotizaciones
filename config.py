"""Configuración central de la aplicación Cotizador."""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Configuración usada por la fábrica de la aplicación Flask."""

    SECRET_KEY = os.environ.get("COTIZADOR_SECRET_KEY", "cotizador-local-dev-key")

    DATABASE = os.environ.get(
        "COTIZADOR_DB", str(BASE_DIR / "data" / "cotizador.db")
    )

    UPLOAD_ROOT = os.environ.get(
        "COTIZADOR_UPLOADS", str(BASE_DIR / "static" / "uploads")
    )
    UPLOAD_SUBDIRS = ("branding", "items", "cache")

    MAX_CONTENT_LENGTH = 12 * 1024 * 1024  # 12 MB por formulario
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    # Zona horaria / locale para las fechas mostradas
    DATE_FORMAT = "%d/%m/%Y"


class DevConfig(Config):
    DEBUG = True
