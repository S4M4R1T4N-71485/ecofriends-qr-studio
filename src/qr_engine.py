"""Circular QR badge rendering engine."""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Optional
from urllib.parse import quote, urlsplit, urlunsplit

import qrcode
from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageOps
from qrcode.util import MODE_8BIT_BYTE, QRData

from .config import BadgeStyle, DEFAULT_LOGO_PATH


def mm_to_px(mm: float, dpi: int) -> int:
    """Convert millimeters to integer pixels at the given DPI."""
    return max(1, round((mm / 25.4) * dpi))


def clamp(value: float, low: float, high: float) -> float:
    """Clamp a numeric value to [low, high]."""
    return max(low, min(high, value))


def sanitize_filename(name: str) -> str:
    """Turn a display label into a safe filename stem."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "", name.strip())
    cleaned = re.sub(r"\s+", "_", cleaned)
    return cleaned or "qr_code"


def normalize_qr_url(raw_url: str) -> str:
    """Normalize a URL into a strict, clean https:// direct-link UTF-8 string."""
    cleaned = re.sub(r"[\x00-\x1f\x7f]+", "", raw_url).strip().strip("\"'")
    if not cleaned:
        raise ValueError("URL cannot be empty.")

    if "://" not in cleaned:
        cleaned = f"https://{cleaned.lstrip('/')}"

    parts = urlsplit(cleaned)
    scheme = (parts.scheme or "https").lower()
    if scheme not in ("https", "http"):
        raise ValueError(f"Unsupported URL scheme '{scheme}'. Expected https:// or http://.")

    netloc = parts.netloc.strip().lower()
    if not netloc:
        raise ValueError(f"Invalid URL (missing host): {raw_url!r}")

    safe_chars = "/:@!$&'()*+,;=-._~%"
    path = quote(parts.path.strip(), safe=safe_chars)
    query = quote(parts.query.strip(), safe=safe_chars + "=")
    fragment = quote(parts.fragment.strip(), safe=safe_chars)

    normalized = urlunsplit((scheme, netloc, path, query, fragment))
    if not normalized.startswith(("https://", "http://")):
        raise ValueError(f"Normalized URL must start with https:// or http://: {normalized!r}")
    if " " in normalized or "\n" in normalized or "\r" in normalized:
        raise ValueError(f"Normalized URL contains forbidden whitespace: {normalized!r}")
    return normalized


def build_qr_code(url: str) -> tuple[qrcode.QRCode, str]:
    """Encode a normalized direct-link URL strictly in UTF-8 8-bit Byte mode."""
    payload = normalize_qr_url(url)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=1,
        border=0,
    )
    qr.add_data(
        QRData(payload.encode("utf-8"), mode=MODE_8BIT_BYTE, check_data=False),
        optimize=0,
    )
    qr.make(fit=True)
    return qr, payload


def load_font(size_px: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a crisp TrueType sans-serif font, falling back to Pillow default."""
    size_px = max(8, int(size_px))
    candidates = (
        [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
            "DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\calibri.ttf",
            "DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size_px)
        except OSError:
            continue
    return ImageFont.load_default()


def _supersampled_circle_mask(size_px: int, inset_px: float = 0.0) -> Image.Image:
    """Build a smooth anti-aliased circular L-mode mask."""
    scale = 2
    hi = size_px * scale
    mask = Image.new("L", (hi, hi), 0)
    draw = ImageDraw.Draw(mask)
    inset = max(0.0, inset_px * scale)
    draw.ellipse((inset, inset, hi - 1 - inset, hi - 1 - inset), fill=255)
    return mask.resize((size_px, size_px), Image.Resampling.LANCZOS)


def _supersampled_shape_mask(size_px: int, shape: str) -> Image.Image:
    """Build an anti-aliased L-mode mask for 'rounded', 'circle', or 'square'."""
    if shape == "square":
        return Image.new("L", (size_px, size_px), 255)
    if shape == "circle":
        return _supersampled_circle_mask(size_px)

    scale = 2
    hi = size_px * scale
    mask = Image.new("L", (hi, hi), 0)
    draw = ImageDraw.Draw(mask)
    radius = max(4, int(hi * 0.22))
    draw.rounded_rectangle((0, 0, hi - 1, hi - 1), radius=radius, fill=255)
    return mask.resize((size_px, size_px), Image.Resampling.LANCZOS)


def _prepare_center_logo(logo_path: Path, box_px: int, shape: str) -> Image.Image:
    """Load, resize, and shape-mask the center logo image."""
    with Image.open(logo_path) as raw:
        logo = raw.convert("RGBA")

    w, h = logo.size
    ratio = (w / h) if h else 1.0
    if 0.8 <= ratio <= 1.25:
        fitted = ImageOps.fit(logo, (box_px, box_px), method=Image.Resampling.LANCZOS)
    else:
        contained = ImageOps.contain(logo, (box_px, box_px), method=Image.Resampling.LANCZOS)
        fitted = Image.new("RGBA", (box_px, box_px), (255, 255, 255, 0))
        ox = (box_px - contained.width) // 2
        oy = (box_px - contained.height) // 2
        fitted.paste(contained, (ox, oy), contained)

    mask = _supersampled_shape_mask(box_px, shape)
    r, g, b, alpha = fitted.split()
    combined_alpha = Image.composite(alpha, Image.new("L", (box_px, box_px), 0), mask)
    return Image.merge("RGBA", (r, g, b, combined_alpha))


def _render_qr_matrix(url: str, target_px: int, fg_color: str, bg_color: str) -> Image.Image:
    """Render a razor-sharp QR matrix with integer module pixel widths."""
    qr, _ = build_qr_code(url)

    matrix = qr.get_matrix()
    n_modules = len(matrix)
    module_px = max(1, target_px // n_modules)
    actual_px = n_modules * module_px

    fg_rgba = ImageColor.getrgb(fg_color) + (255,)
    bg_rgba = ImageColor.getrgb(bg_color) + (255,)

    tiny = Image.new("RGBA", (n_modules, n_modules), bg_rgba)
    tiny_pixels = tiny.load()
    for r_idx, row in enumerate(matrix):
        for c_idx, dark in enumerate(row):
            if dark:
                tiny_pixels[c_idx, r_idx] = fg_rgba

    return tiny.resize((actual_px, actual_px), Image.Resampling.NEAREST)


def _draw_bottom_label(
    canvas: Image.Image,
    label: str,
    diameter_mm: float,
    dpi: int,
    qr_bottom_y: int,
    label_color: str,
) -> None:
    """Draw the cat/item name cleanly inside the bottom circular arc."""
    text = label.strip()
    if not text:
        return

    draw = ImageDraw.Draw(canvas)
    size_px = canvas.width
    cx = size_px / 2.0
    cy = size_px / 2.0
    radius_px = size_px / 2.0

    # Target vertical center in the bottom band below the QR matrix.
    min_top_y = qr_bottom_y + mm_to_px(diameter_mm * (1.4 / 35.0), dpi)
    ring_margin = mm_to_px(diameter_mm * (1.9 / 35.0), dpi)
    max_bottom_y = size_px - ring_margin

    desired_cy = cy + mm_to_px(diameter_mm * (12.4 / 35.0), dpi)
    band_center_y = max(desired_cy, (min_top_y + max_bottom_y) / 2.0)

    # Chord width at the bottom edge of the text band determines safe horizontal fit.
    dy_from_center = abs((band_center_y + mm_to_px(diameter_mm * (1.5 / 35.0), dpi)) - cy)
    chord_half = math.sqrt(max(1.0, (radius_px - ring_margin) ** 2 - dy_from_center ** 2))
    max_text_width = max(20.0, chord_half * 1.85)
    max_text_height = max(10.0, max_bottom_y - min_top_y)

    font_px = mm_to_px(diameter_mm * (2.9 / 35.0), dpi)
    min_font_px = max(10, mm_to_px(diameter_mm * (1.5 / 35.0), dpi))
    font = load_font(font_px, bold=True)

    while font_px > min_font_px:
        font = load_font(font_px, bold=True)
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        if tw <= max_text_width and th <= max_text_height:
            break
        font_px -= 1

    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = cx - tw / 2.0 - bbox[0]
    ty = band_center_y - th / 2.0 - bbox[1]
    draw.text((tx, ty), text, font=font, fill=ImageColor.getrgb(label_color) + (255,))


def render_circular_qr_badge(
    url: str,
    label: str = "",
    style: Optional[BadgeStyle] = None,
    logo_override: Optional[str] = None,
) -> Image.Image:
    """Render a circular QR code badge sized for exact physical printing."""
    cfg = style or BadgeStyle()
    canvas_px = mm_to_px(cfg.diameter_mm, cfg.dpi)
    bg_rgba = ImageColor.getrgb(cfg.bg_color) + (255,)
    outer_fill = (0, 0, 0, 0) if cfg.transparent_outside else bg_rgba

    canvas = Image.new("RGBA", (canvas_px, canvas_px), outer_fill)
    circle_bg = Image.new("RGBA", (canvas_px, canvas_px), bg_rgba)
    circle_mask = _supersampled_circle_mask(canvas_px)
    canvas.paste(circle_bg, (0, 0), circle_mask)

    has_label = cfg.show_label and bool(label.strip())
    if has_label:
        qr_mm = cfg.diameter_mm * (20.0 / 35.0)
        shift_up_mm = cfg.diameter_mm * (1.9 / 35.0)
    else:
        qr_mm = cfg.diameter_mm * (21.6 / 35.0)
        shift_up_mm = 0.0

    qr_target_px = mm_to_px(qr_mm, cfg.dpi)
    qr_img = _render_qr_matrix(url, qr_target_px, cfg.qr_color, cfg.bg_color)

    cx = canvas_px // 2
    cy = canvas_px // 2
    shift_px = mm_to_px(shift_up_mm, cfg.dpi) if shift_up_mm > 0 else 0
    qr_cx = cx
    qr_cy = cy - shift_px
    qr_left = qr_cx - qr_img.width // 2
    qr_top = qr_cy - qr_img.height // 2
    canvas.alpha_composite(qr_img, (qr_left, qr_top))

    # Resolve center logo (centered on QR matrix center, not circle center).
    effective_logo = logo_override if logo_override is not None else cfg.logo_path
    if cfg.use_logo and effective_logo:
        logo_file = Path(effective_logo)
        if not logo_file.is_file() and DEFAULT_LOGO_PATH.is_file() and logo_override is None:
            logo_file = DEFAULT_LOGO_PATH
        if logo_file.is_file():
            scale = clamp(cfg.logo_scale, 0.12, 0.28)
            logo_box_px = max(16, int(qr_img.width * scale))
            halo_pad = max(3, int(logo_box_px * 0.12))
            halo_size = logo_box_px + 2 * halo_pad
            halo_img = Image.new("RGBA", (halo_size, halo_size), bg_rgba)
            halo_mask = _supersampled_shape_mask(halo_size, cfg.logo_shape)
            canvas.paste(
                halo_img,
                (qr_cx - halo_size // 2, qr_cy - halo_size // 2),
                halo_mask,
            )

            shaped_logo = _prepare_center_logo(logo_file, logo_box_px, cfg.logo_shape)
            canvas.alpha_composite(
                shaped_logo,
                (qr_cx - logo_box_px // 2, qr_cy - logo_box_px // 2),
            )

    if has_label:
        _draw_bottom_label(
            canvas=canvas,
            label=label,
            diameter_mm=cfg.diameter_mm,
            dpi=cfg.dpi,
            qr_bottom_y=qr_top + qr_img.height,
            label_color=cfg.label_color,
        )

    if cfg.draw_outer_ring:
        ring_draw = ImageDraw.Draw(canvas)
        ring_w = max(2, mm_to_px(cfg.diameter_mm * (0.35 / 35.0), cfg.dpi))
        inset = max(1, ring_w // 2 + 1)
        ring_draw.ellipse(
            (inset, inset, canvas_px - 1 - inset, canvas_px - 1 - inset),
            outline=ImageColor.getrgb(cfg.ring_color) + (255,),
            width=ring_w,
        )

    canvas.info["dpi"] = (cfg.dpi, cfg.dpi)
    return canvas


def save_badge_png(img: Image.Image, output_path: Path, dpi: int = 600) -> Path:
    """Save a rendered badge image as a DPI-tagged PNG."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="PNG", dpi=(dpi, dpi))
    return output_path
