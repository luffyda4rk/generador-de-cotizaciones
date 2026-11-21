"""Utilidades para guardar y procesar imágenes subidas."""
from __future__ import annotations

import uuid
from pathlib import Path

from flask import current_app
from PIL import Image, ImageOps
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def upload_root() -> Path:
    root = Path(current_app.config["UPLOAD_ROOT"])
    for sub in current_app.config.get("UPLOAD_SUBDIRS", ()):
        (root / sub).mkdir(parents=True, exist_ok=True)
    return root


def abs_upload_path(relative: str | None) -> Path | None:
    if not relative:
        return None
    candidate = (upload_root() / relative).resolve()
    try:
        candidate.relative_to(upload_root().resolve())
    except ValueError:
        return None
    return candidate if candidate.exists() else None


def _safe_extension(filename: str) -> str:
    extension = Path(secure_filename(filename or "")).suffix.lower().lstrip(".")
    return extension if extension in ALLOWED_EXTENSIONS else ""


def save_upload(file: FileStorage | None, kind: str = "items") -> str | None:
    """Procesa y guarda una imagen. Devuelve la ruta relativa o ``None``.

    Las imágenes se normalizan (orientación EXIF, tamaño máximo y formato)
    para que los documentos PDF/Word sean livianos y consistentes.
    """
    if file is None or not file.filename:
        return None
    extension = _safe_extension(file.filename)
    if not extension:
        return None

    try:
        image = Image.open(file.stream)
        image = ImageOps.exif_transpose(image)
        image.load()
    except Exception:  # noqa: BLE001 - archivo inválido
        return None

    kind = "branding" if kind in {"branding", "logo", "watermark"} else "items"
    folder = upload_root() / kind
    folder.mkdir(parents=True, exist_ok=True)
    token = uuid.uuid4().hex[:12]

    if kind == "branding":
        image = image.convert("RGBA")
        image.thumbnail((2000, 2000), Image.LANCZOS)
        filename = f"{secure_filename(Path(file.filename).stem)[:40] or 'imagen'}_{token}.png"
        destination = folder / filename
        image.save(destination, "PNG", optimize=True)
        return f"{kind}/{filename}"

    # Imágenes de producto: conservar transparencia cuando exista.
    has_alpha = image.mode in ("RGBA", "LA") or (
        image.mode == "P" and "transparency" in image.info
    )
    image.thumbnail((1400, 1400), Image.LANCZOS)
    if has_alpha:
        image = image.convert("RGBA")
        filename = f"producto_{token}.png"
        destination = folder / filename
        image.save(destination, "PNG", optimize=True)
    else:
        image = image.convert("RGB")
        filename = f"producto_{token}.jpg"
        destination = folder / filename
        image.save(destination, "JPEG", quality=88, optimize=True)
    return f"{kind}/{filename}"


def delete_upload(relative: str | None) -> None:
    path = abs_upload_path(relative)
    if path and path.is_file():
        try:
            path.unlink()
        except OSError:
            pass
