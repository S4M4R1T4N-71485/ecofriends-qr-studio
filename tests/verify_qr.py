"""Verification suite for EcoFriends Circular QR Generator."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from PIL import Image
from qrcode.util import MODE_8BIT_BYTE

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import BadgeStyle, DEFAULT_CATS_DATA, PDF_OUTPUT_DIR, PNG_OUTPUT_DIR, QRItem, SheetLayout
from src.pdf_sheet import build_a4_pdf, compute_grid_capacity
from src.qr_engine import (
    build_qr_code,
    mm_to_px,
    normalize_qr_url,
    render_circular_qr_badge,
    sanitize_filename,
    save_badge_png,
)

SCRATCH_PREVIEW = Path(tempfile.gettempdir()) / "ecofriends_pdf_preview_p1.png"


def decode_qr_image(pil_rgb: Image.Image) -> str:
    """Decode a QR image using OpenCV QRCodeDetector (with white quiet-zone padding)."""
    # Add a white border around the circular crop so OpenCV detects cleanly.
    pad = 40
    padded = Image.new("RGB", (pil_rgb.width + 2 * pad, pil_rgb.height + 2 * pad), (255, 255, 255))
    padded.paste(pil_rgb, (pad, pad))
    arr = cv2.cvtColor(np.array(padded), cv2.COLOR_RGB2BGR)
    detector = cv2.QRCodeDetector()
    data, _, _ = detector.detectAndDecode(arr)
    return data


def verify_pngs(cats: list[dict]) -> None:
    expected_px = mm_to_px(35.0, 600)
    assert expected_px == 827, f"Expected 827 px at 600 DPI, got {expected_px}"

    for entry in cats:
        name = entry["name"]
        expected_url = entry["url"]
        png_path = PNG_OUTPUT_DIR / f"{sanitize_filename(name)}.png"
        assert png_path.is_file(), f"Missing PNG: {png_path}"

        with Image.open(png_path) as im:
            assert im.size == (expected_px, expected_px), f"{png_path.name} size {im.size} != {(expected_px, expected_px)}"
            dpi = im.info.get("dpi")
            assert dpi is not None and round(dpi[0]) == 600 and round(dpi[1]) == 600, f"{png_path.name} DPI {dpi} != (600, 600)"

            # Flatten transparency onto white before decoding.
            flat = Image.new("RGB", im.size, (255, 255, 255))
            if im.mode == "RGBA":
                flat.paste(im, mask=im.split()[3])
            else:
                flat.paste(im.convert("RGB"))

        decoded = decode_qr_image(flat)
        assert decoded == expected_url, f"PNG decode mismatch for {name}: got '{decoded}', expected '{expected_url}'"
        assert decoded.startswith("https://"), f"Decoded payload must start with https://: {decoded!r}"
        assert not any(c in decoded for c in (" ", "\n", "\r", "\t")), f"Decoded payload has whitespace: {decoded!r}"
        print(f"  [PASS] PNG {png_path.name}: {im.size} @ 600 DPI -> {decoded}")


def verify_pdf_and_crops(cats: list[dict]) -> None:
    pdf_path = PDF_OUTPUT_DIR / "ecofriends_cats_a4.pdf"
    assert pdf_path.is_file(), f"Missing PDF: {pdf_path}"

    doc = pymupdf.open(pdf_path)
    assert len(doc) == 1, f"Expected 1 page for 5 cats, got {len(doc)}"
    page = doc[0]
    rect = page.rect
    assert abs(rect.width - 595.28) <= 0.5 and abs(rect.height - 841.89) <= 0.5, (
        f"Page size {rect.width}x{rect.height} pt is not A4"
    )
    print(f"  [PASS] PDF page 1 size: {rect.width:.2f} x {rect.height:.2f} pt (A4)")

    render_dpi = 300
    pix = page.get_pixmap(dpi=render_dpi, alpha=False)
    SCRATCH_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    pix.save(str(SCRATCH_PREVIEW))
    rendered = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

    layout = SheetLayout()
    cols, rows, start_x_mm, start_y_mm = compute_grid_capacity(35.0, layout)
    assert (cols, rows) == (4, 6), f"Unexpected grid {cols}x{rows}"

    for idx, entry in enumerate(cats):
        row = idx // cols
        col = idx % cols
        x_mm = start_x_mm + col * (35.0 + layout.gap_mm)
        y_mm = start_y_mm + row * (35.0 + layout.gap_mm)

        x0 = mm_to_px(x_mm, render_dpi)
        y0 = mm_to_px(y_mm, render_dpi)
        side = mm_to_px(35.0, render_dpi)
        crop = rendered.crop((x0, y0, x0 + side, y0 + side))
        decoded = decode_qr_image(crop)
        assert decoded == entry["url"], (
            f"PDF crop decode mismatch for {entry['name']}: got '{decoded}', expected '{entry['url']}'"
        )
        assert decoded.startswith("https://") and not any(c in decoded for c in (" ", "\n", "\r", "\t"))
        print(f"  [PASS] PDF slot {idx + 1} ({entry['name']}): decoded -> {decoded}")

    doc.close()


def verify_variants_and_multipage() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        # 1. No-logo variant via CLI
        no_logo_png = tmp_dir / "bagha_nologo.png"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "src.cli",
                "single",
                "--url",
                "https://bracu-ecofriends.vercel.app/animals/Bagha",
                "--name",
                "Bagha",
                "--no-logo",
                "--out-png",
                str(no_logo_png),
            ],
            cwd=str(PROJECT_ROOT),
            check=True,
            capture_output=True,
            text=True,
        )
        with Image.open(no_logo_png) as im:
            flat = Image.new("RGB", im.size, (255, 255, 255))
            flat.paste(im, mask=im.split()[3])
        assert decode_qr_image(flat) == "https://bracu-ecofriends.vercel.app/animals/Bagha"
        print("  [PASS] CLI --no-logo variant decoded cleanly")

        # 2. Custom logo replacement variant
        custom_logo = tmp_dir / "custom_logo.png"
        Image.new("RGBA", (120, 120), (220, 38, 38, 255)).save(custom_logo)
        custom_badge = render_circular_qr_badge(
            url="https://bracu-ecofriends.vercel.app/animals/Belle",
            label="Belle",
            style=BadgeStyle(logo_path=str(custom_logo), logo_shape="circle"),
        )
        custom_png = tmp_dir / "belle_custom.png"
        save_badge_png(custom_badge, custom_png, dpi=600)
        with Image.open(custom_png) as im:
            flat = Image.new("RGB", im.size, (255, 255, 255))
            flat.paste(im, mask=im.split()[3])
        assert decode_qr_image(flat) == "https://bracu-ecofriends.vercel.app/animals/Belle"
        print("  [PASS] Custom center logo replacement decoded cleanly")

        # 3. Multi-page A4 layout (25 tags -> 2 pages on 4x6 grid)
        multi_pdf = tmp_dir / "multi_25.pdf"
        info = build_a4_pdf(
            items=[QRItem(name="Bagha", url="https://bracu-ecofriends.vercel.app/animals/Bagha", copies=25)],
            output_pdf=multi_pdf,
        )
        assert info["total_tags"] == 25 and info["pages"] == 2, f"Unexpected multi-page info: {info}"
        doc = pymupdf.open(multi_pdf)
        assert len(doc) == 2
        doc.close()
        print("  [PASS] Multi-copy pagination (25 tags -> 2 A4 pages) verified")


def verify_url_normalization_and_byte_mode(cats: list[dict]) -> None:
    assert normalize_qr_url("vercel.app") == "https://vercel.app"
    assert normalize_qr_url("  HTTPS://Vercel.App/animals/Macho Man\n\t ") == "https://vercel.app/animals/Macho%20Man"
    assert (
        normalize_qr_url("https://bracu-ecofriends.vercel.app/animals/Macho%20Man\r\n")
        == "https://bracu-ecofriends.vercel.app/animals/Macho%20Man"
    )
    for entry in cats:
        qr, payload = build_qr_code(entry["url"])
        assert payload.startswith("https://"), f"Payload missing https://: {payload!r}"
        assert " " not in payload and "\n" not in payload and "\r" not in payload
        assert len(qr.data_list) == 1, f"Expected single Byte segment, got {len(qr.data_list)}"
        seg = qr.data_list[0]
        assert seg.mode == MODE_8BIT_BYTE, f"Expected MODE_8BIT_BYTE ({MODE_8BIT_BYTE}), got {seg.mode}"
        assert seg.data == payload.encode("utf-8"), f"UTF-8 bytes mismatch: {seg.data!r}"
    print("  [PASS] URL normalization & pure UTF-8 8-bit Byte-mode encoding verified")


def ensure_generated_outputs() -> None:
    sample_png = PNG_OUTPUT_DIR / "Bagha.png"
    sample_pdf = PDF_OUTPUT_DIR / "ecofriends_cats_a4.pdf"
    if not sample_png.is_file() or not sample_pdf.is_file():
        subprocess.run(
            [
                sys.executable,
                "-m",
                "src.cli",
                "batch",
                "--input",
                str(DEFAULT_CATS_DATA),
                "--png-dir",
                str(PNG_OUTPUT_DIR),
                "--out-pdf",
                str(sample_pdf),
            ],
            cwd=str(PROJECT_ROOT),
            check=True,
        )


def main() -> None:
    ensure_generated_outputs()
    cats = json.loads(DEFAULT_CATS_DATA.read_text(encoding="utf-8"))
    print("0) Verifying strict URL normalization & pure UTF-8 Byte mode...")
    verify_url_normalization_and_byte_mode(cats)
    print("1) Verifying 5 generated cat PNGs...")
    verify_pngs(cats)
    print("2) Verifying A4 PDF dimensions & decoding all 5 rendered PDF slots...")
    verify_pdf_and_crops(cats)
    print("3) Verifying --no-logo, custom logo replacement, and multi-page PDF...")
    verify_variants_and_multipage()
    print("ALL VERIFICATION CHECKS PASSED.")


if __name__ == "__main__":
    main()
