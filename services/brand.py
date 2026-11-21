"""Generación de la marca de agua (compartida por PDF y Word).

La marca de agua se prepara como un PNG con transparencia, ya rotado y
atenuado, de modo que se vea exactamente igual en la vista previa, el PDF y
el documento de Word.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from services import files, presentation

FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
)


def _font_path() -> str | None:
    for candidate in FONT_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    return None


def _text_image(text: str, color: tuple[int, int, int]) -> Image.Image:
    """Dibuja el nombre de la empresa en un lienzo transparente."""
    font_path = _font_path()
    font_size = 200
    if font_path:
        font = ImageFont.truetype(font_path, font_size)
    else:  # pragma: no cover - respaldo si no hay fuentes TrueType
        font = ImageFont.load_default(size=font_size)

    measure = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bbox = measure.textbbox((0, 0), text, font=font)
    width = bbox[2] - bbox[0]
    height = bbox[3] - bbox[1]
    padding = 90
    canvas = Image.new("RGBA", (width + padding * 2, height + padding * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.text(
        (padding - bbox[0], padding - bbox[1]),
        text,
        font=font,
        fill=(color[0], color[1], color[2], 255),
    )
    return canvas


def _target_pixels(width_mm: float) -> int:
    # ~220 ppp para impresión nítida sin archivos demasiado pesados.
    return max(280, int(width_mm / 25.4 * 220))


def watermark_asset(company: dict) -> tuple[str, int, int] | None:
    """Devuelve (ruta_png, ancho_px, alto_px) de la marca de agua lista."""
    name = (company.get("name") or "COTIZACIÓN").strip()
    primary = presentation.hex_to_rgb(company.get("primary_color") or "#0F3D5E")
    opacity = min(max(float(company.get("watermark_opacity") or 0.07), 0.02), 0.5)
    source_rel = company.get("watermark_path")
    source_path = files.abs_upload_path(source_rel)
    rotation = 0 if source_path else int(company.get("watermark_rotation") or 0)
    width_mm = min(max(float(company.get("watermark_width_mm") or 120), 25), 200)

    stamp = int(source_path.stat().st_mtime) if source_path else 0
    key = hashlib.md5(
        f"{source_rel}|{stamp}|{name}|{primary}|{opacity}|{rotation}|{width_mm}".encode()
    ).hexdigest()[:14]

    cache_dir = files.upload_root() / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / f"wm_{key}.png"
    if cache_file.exists():
        with Image.open(cache_file) as cached:
            return str(cache_file), cached.width, cached.height

    try:
        if source_path is not None:
            base = Image.open(source_path).convert("RGBA")
            alpha_bbox = base.getchannel("A").getbbox()
            if alpha_bbox:
                base = base.crop(alpha_bbox)
            if base.width > 2200:
                ratio = 2200 / base.width
                base = base.resize((2200, max(1, int(base.height * ratio))), Image.LANCZOS)
        else:
            base = _text_image(name, primary)

        alpha = base.getchannel("A").point(lambda value: int(value * opacity))
        base.putalpha(alpha)

        if rotation:
            base = base.rotate(rotation, resample=Image.BICUBIC, expand=True)

        base = ImageOps.expand(base, border=36, fill=(0, 0, 0, 0))
        target = _target_pixels(width_mm)
        if base.width:
            ratio = target / base.width
            base = base.resize(
                (target, max(1, int(base.height * ratio))), Image.LANCZOS
            )

        base.save(cache_file, "PNG", optimize=True)
        return str(cache_file), base.width, base.height
    except Exception:  # noqa: BLE001 - una marca de agua no debe romper la app
        return None
