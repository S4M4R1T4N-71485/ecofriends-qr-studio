"""A4 PDF sheet generator for circular QR code tags."""

from __future__ import annotations

import io
import math
from dataclasses import replace
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from fpdf import FPDF

from .config import BadgeStyle, QRItem, SheetLayout
from .qr_engine import render_circular_qr_badge


def compute_grid_capacity(diameter_mm: float, layout: SheetLayout) -> Tuple[int, int, float, float]:
    """Compute (cols, rows, start_x_mm, start_y_mm) for an A4 sheet."""
    usable_w = layout.page_width_mm - 2.0 * layout.margin_x_mm
    usable_h = layout.page_height_mm - layout.margin_top_mm - layout.margin_bottom_mm

    cols = max(1, int((usable_w + layout.gap_mm) // (diameter_mm + layout.gap_mm)))
    rows = max(1, int((usable_h + layout.gap_mm) // (diameter_mm + layout.gap_mm)))

    grid_w = cols * diameter_mm + (cols - 1) * layout.gap_mm
    start_x = max(layout.margin_x_mm, (layout.page_width_mm - grid_w) / 2.0)
    start_y = layout.margin_top_mm
    return cols, rows, start_x, start_y


def estimate_pages(items: List[QRItem], diameter_mm: float, layout: SheetLayout) -> Tuple[int, int, int, int]:
    """Return (total_tags, total_pages, cols, rows)."""
    total_tags = sum(item.normalized_copies() for item in items)
    cols, rows, _, _ = compute_grid_capacity(diameter_mm, layout)
    per_page = cols * rows
    total_pages = max(1, math.ceil(total_tags / per_page)) if total_tags > 0 else 0
    return total_tags, total_pages, cols, rows


def _draw_page_header(pdf: FPDF, layout: SheetLayout, diameter_mm: float, page_num: int, total_pages: int) -> None:
    """Draw a subtle print header and a 3.5 cm (or badge diameter) ruler check bar."""
    pdf.set_text_color(71, 85, 105)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_xy(layout.margin_x_mm, 7.5)
    diameter_cm = diameter_mm / 10.0
    pdf.cell(
        110,
        5,
        f"{layout.header_text}  |  Frame: {diameter_cm:.2f} cm  |  Page {page_num}/{total_pages}",
    )

    pdf.set_font("Helvetica", "", 7.5)
    pdf.set_xy(layout.margin_x_mm, 12.2)
    pdf.cell(120, 4, "Print at 100% (Actual Size) - do not select Fit to Page.")

    # Draw exact physical scale verification bar on top right.
    bar_x2 = layout.page_width_mm - layout.margin_x_mm
    bar_x1 = bar_x2 - diameter_mm
    bar_y = 11.0
    pdf.set_draw_color(9, 26, 53)
    pdf.set_line_width(0.35)
    pdf.line(bar_x1, bar_y, bar_x2, bar_y)
    pdf.line(bar_x1, bar_y - 1.4, bar_x1, bar_y + 1.4)
    pdf.line(bar_x2, bar_y - 1.4, bar_x2, bar_y + 1.4)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_xy(bar_x1, 6.8)
    pdf.cell(diameter_mm, 3.5, f"{diameter_cm:.2f} cm scale check", align="C")


def build_a4_pdf(
    items: List[QRItem],
    output_pdf: Path,
    style: Optional[BadgeStyle] = None,
    layout: Optional[SheetLayout] = None,
) -> dict:
    """Arrange circular QR tags on an A4 PDF and save to output_pdf."""
    if not items:
        raise ValueError("Cannot generate A4 PDF from an empty item list.")

    cfg_style = replace(style or BadgeStyle(), transparent_outside=False)
    cfg_layout = layout or SheetLayout()
    diameter = cfg_style.diameter_mm

    expanded: List[QRItem] = []
    for item in items:
        for _ in range(item.normalized_copies()):
            expanded.append(item)

    cols, rows, start_x, start_y = compute_grid_capacity(diameter, cfg_layout)
    per_page = cols * rows
    total_tags = len(expanded)
    total_pages = math.ceil(total_tags / per_page)

    # Cache rendered badge PNG bytes per unique (name, url, logo_path).
    image_cache: Dict[Tuple[str, str, Optional[str]], bytes] = {}
    for item in items:
        key = (item.name, item.url, item.logo_path)
        if key not in image_cache:
            badge_img = render_circular_qr_badge(
                url=item.url,
                label=item.name,
                style=cfg_style,
                logo_override=item.logo_path,
            ).convert("RGB")
            buf = io.BytesIO()
            badge_img.save(buf, format="PNG", dpi=(cfg_style.dpi, cfg_style.dpi))
            image_cache[key] = buf.getvalue()

    pdf = FPDF(
        orientation="P",
        unit="mm",
        format=(cfg_layout.page_width_mm, cfg_layout.page_height_mm),
    )
    pdf.set_auto_page_break(False)

    for idx, item in enumerate(expanded):
        slot_on_page = idx % per_page
        if slot_on_page == 0:
            pdf.add_page()
            page_num = (idx // per_page) + 1
            if cfg_layout.show_header:
                _draw_page_header(pdf, cfg_layout, diameter, page_num, total_pages)

        row = slot_on_page // cols
        col = slot_on_page % cols
        x = start_x + col * (diameter + cfg_layout.gap_mm)
        y = start_y + row * (diameter + cfg_layout.gap_mm)

        key = (item.name, item.url, item.logo_path)
        pdf.image(io.BytesIO(image_cache[key]), x=x, y=y, w=diameter, h=diameter)

        if cfg_layout.draw_cut_guide:
            pdf.set_draw_color(148, 163, 184)
            pdf.set_line_width(0.2)
            pdf.ellipse(x, y, diameter, diameter, style="D")

    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(output_pdf))

    return {
        "pdf_path": str(output_pdf.resolve()),
        "pages": total_pages,
        "total_tags": total_tags,
        "cols": cols,
        "rows": rows,
        "per_page": per_page,
        "diameter_mm": diameter,
    }
