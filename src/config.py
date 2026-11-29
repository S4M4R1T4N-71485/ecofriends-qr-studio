"""Shared configuration, brand constants, and data models."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

IS_FROZEN = getattr(sys, "frozen", False)
_SOURCE_ROOT = Path(__file__).resolve().parent.parent
BUNDLE_ROOT = Path(getattr(sys, "_MEIPASS", _SOURCE_ROOT)) if IS_FROZEN else _SOURCE_ROOT
PROJECT_ROOT = Path(sys.executable).resolve().parent if IS_FROZEN else _SOURCE_ROOT

ASSETS_DIR = BUNDLE_ROOT / "assets"
DATA_DIR = BUNDLE_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output"
PNG_OUTPUT_DIR = OUTPUT_DIR / "pngs"
PDF_OUTPUT_DIR = OUTPUT_DIR / "pdfs"

DEFAULT_LOGO_PATH = ASSETS_DIR / "ecofriends_logo.png"
APP_ICON_PATH = ASSETS_DIR / "ecofriends_app.ico"
DEFAULT_CATS_DATA = DATA_DIR / "cats.json"
ECOFRIENDS_URL = "https://bracu-ecofriends.vercel.app/"

NAVY = "#091A35"
CREAM = "#E8E6E3"
BORDER_GRAY = "#94A3B8"


@dataclass
class QRItem:
    """Single QR tag entry."""

    name: str
    url: str
    copies: int = 1
    logo_path: Optional[str] = None

    def normalized_copies(self) -> int:
        return max(1, int(self.copies))


@dataclass
class BadgeStyle:
    """Visual styling and physical sizing for a circular QR badge."""

    diameter_mm: float = 35.0
    dpi: int = 600
    use_logo: bool = True
    logo_path: Optional[str] = str(DEFAULT_LOGO_PATH)
    logo_scale: float = 0.22
    logo_shape: str = "rounded"  # "rounded" | "circle" | "square"
    qr_color: str = "#000000"
    bg_color: str = "#FFFFFF"
    label_color: str = NAVY
    ring_color: str = NAVY
    draw_outer_ring: bool = True
    transparent_outside: bool = True
    show_label: bool = True


@dataclass
class SheetLayout:
    """A4 PDF grid and print-guide settings."""

    page_width_mm: float = 210.0
    page_height_mm: float = 297.0
    margin_x_mm: float = 15.0
    margin_top_mm: float = 20.0
    margin_bottom_mm: float = 15.0
    gap_mm: float = 8.0
    draw_cut_guide: bool = True
    show_header: bool = True
    header_text: str = "EcoFriends QR Tags"
