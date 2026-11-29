"""Headless CLI for the EcoFriends QR Code Generator (no GUI imports)."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import List, Optional

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from src.config import BadgeStyle, DEFAULT_LOGO_PATH, QRItem, SheetLayout
    from src.pdf_sheet import build_a4_pdf
    from src.qr_engine import normalize_qr_url, render_circular_qr_badge, sanitize_filename, save_badge_png
    from src.scraper import fetch_ecofriends_animals
else:
    from .config import BadgeStyle, DEFAULT_LOGO_PATH, QRItem, SheetLayout
    from .pdf_sheet import build_a4_pdf
    from .qr_engine import normalize_qr_url, render_circular_qr_badge, sanitize_filename, save_badge_png
    from .scraper import fetch_ecofriends_animals


def load_items_from_file(path: Path) -> List[QRItem]:
    """Load QRItem records from a JSON or CSV file."""
    if not path.is_file():
        raise FileNotFoundError(f"Input file not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".json":
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            raise ValueError("JSON input must be a list of objects with 'name' and 'url'.")
        return [
            QRItem(
                name=str(entry.get("name", "")).strip(),
                url=normalize_qr_url(str(entry["url"])),
                copies=int(entry.get("copies", 1)),
                logo_path=entry.get("logo_path"),
            )
            for entry in raw
        ]

    if suffix == ".csv":
        items: List[QRItem] = []
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                url = (row.get("url") or "").strip()
                if not url:
                    continue
                name = (row.get("name") or "").strip()
                copies_raw = (row.get("copies") or "").strip()
                copies = int(copies_raw) if copies_raw else 1
                logo_path = (row.get("logo_path") or "").strip() or None
                items.append(QRItem(name=name, url=normalize_qr_url(url), copies=copies, logo_path=logo_path))
        return items

    raise ValueError(f"Unsupported input format '{suffix}'. Use .json or .csv.")


def _parse_inline_item(spec: str) -> QRItem:
    """Parse 'Name=URL' or 'Name=URL=Copies' inline item spec."""
    if "=" not in spec:
        raise ValueError(f"Invalid --item '{spec}'. Expected 'Name=URL'.")
    name, rest = spec.split("=", 1)
    copies = 1
    url = rest.strip()
    if "::" in url:
        url_part, copies_part = url.rsplit("::", 1)
        if copies_part.isdigit():
            url = url_part.strip()
            copies = int(copies_part)
    return QRItem(name=name.strip(), url=normalize_qr_url(url), copies=copies)


def _add_style_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--diameter-mm", type=float, default=35.0, help="Circular frame diameter in mm (default: 35.0)")
    parser.add_argument("--dpi", type=int, default=600, help="PNG render DPI (default: 600)")
    parser.add_argument("--logo", type=Path, default=None, help="Path to custom center logo image")
    parser.add_argument("--no-logo", action="store_true", help="Disable center logo")
    parser.add_argument("--logo-scale", type=float, default=0.22, help="Logo width ratio relative to QR (default: 0.22)")
    parser.add_argument(
        "--logo-shape",
        choices=["rounded", "circle", "square"],
        default="rounded",
        help="Shape mask for center logo (default: rounded)",
    )
    parser.add_argument("--no-ring", action="store_true", help="Do not draw the outer circular frame ring")
    parser.add_argument("--no-label", action="store_true", help="Do not draw the label at the bottom")
    parser.add_argument("--json", action="store_true", help="Output structured JSON summary")


def _build_style(args: argparse.Namespace) -> BadgeStyle:
    logo_path = None if args.no_logo else str(args.logo or DEFAULT_LOGO_PATH)
    return BadgeStyle(
        diameter_mm=args.diameter_mm,
        dpi=args.dpi,
        use_logo=not args.no_logo,
        logo_path=logo_path,
        logo_scale=args.logo_scale,
        logo_shape=args.logo_shape,
        draw_outer_ring=not args.no_ring,
        show_label=not args.no_label,
    )


def _run_single(args: argparse.Namespace) -> dict:
    style = _build_style(args)
    item = QRItem(name=args.name, url=normalize_qr_url(args.url), copies=args.copies)
    png_paths: List[str] = []

    if args.out_png:
        badge = render_circular_qr_badge(url=item.url, label=item.name, style=style)
        saved = save_badge_png(badge, args.out_png, dpi=style.dpi)
        png_paths.append(str(saved.resolve()))

    pdf_info: Optional[dict] = None
    if args.out_pdf:
        pdf_info = build_a4_pdf([item], args.out_pdf, style=style)

    if not args.out_png and not args.out_pdf:
        default_png = Path("output") / "pngs" / f"{sanitize_filename(item.name or 'qr_code')}.png"
        badge = render_circular_qr_badge(url=item.url, label=item.name, style=style)
        saved = save_badge_png(badge, default_png, dpi=style.dpi)
        png_paths.append(str(saved.resolve()))

    return {
        "mode": "single",
        "item": {"name": item.name, "url": item.url, "copies": item.normalized_copies()},
        "pngs": png_paths,
        "pdf": pdf_info,
    }


def _run_batch(args: argparse.Namespace) -> dict:
    items: List[QRItem] = []

    if args.input:
        items.extend(load_items_from_file(args.input))
    if args.item:
        items.extend(_parse_inline_item(spec) for spec in args.item)
    if args.fetch_site:
        species = None if args.species == "all" else args.species
        items.extend(fetch_ecofriends_animals(species_filter=species))

    if not items:
        raise ValueError("No items supplied. Pass --input, --item, or --fetch-site.")

    if args.copies is not None:
        for item in items:
            item.copies = max(1, int(args.copies))

    style = _build_style(args)
    png_paths: List[str] = []

    if args.png_dir:
        args.png_dir.mkdir(parents=True, exist_ok=True)
        used_stems = set()
        for idx, item in enumerate(items, start=1):
            stem = sanitize_filename(item.name) if item.name else f"qr_{idx}"
            if stem in used_stems:
                stem = f"{stem}_{idx}"
            used_stems.add(stem)
            badge = render_circular_qr_badge(
                url=item.url,
                label=item.name,
                style=style,
                logo_override=item.logo_path,
            )
            saved = save_badge_png(badge, args.png_dir / f"{stem}.png", dpi=style.dpi)
            png_paths.append(str(saved.resolve()))

    pdf_info: Optional[dict] = None
    if args.out_pdf:
        layout = SheetLayout(
            gap_mm=args.gap_mm,
            draw_cut_guide=not args.no_cut_guide,
            show_header=not args.no_header,
        )
        pdf_info = build_a4_pdf(items, args.out_pdf, style=style, layout=layout)

    if not args.png_dir and not args.out_pdf:
        default_pdf = Path("output") / "pdfs" / "ecofriends_batch_a4.pdf"
        layout = SheetLayout(
            gap_mm=args.gap_mm,
            draw_cut_guide=not args.no_cut_guide,
            show_header=not args.no_header,
        )
        pdf_info = build_a4_pdf(items, default_pdf, style=style, layout=layout)

    return {
        "mode": "batch",
        "count": len(items),
        "items": [{"name": i.name, "url": i.url, "copies": i.normalized_copies()} for i in items],
        "pngs": png_paths,
        "pdf": pdf_info,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ecofriends-qr",
        description="EcoFriends Circular QR Code Generator (Headless CLI)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_single = sub.add_parser("single", help="Generate a single QR PNG and/or A4 PDF")
    p_single.add_argument("--url", required=True, help="Target URL to encode")
    p_single.add_argument("--name", default="", help="Cat/label name displayed at bottom")
    p_single.add_argument("--out-png", type=Path, default=None, help="Output PNG path")
    p_single.add_argument("--out-pdf", type=Path, default=None, help="Optional A4 PDF output path")
    p_single.add_argument("--copies", type=int, default=1, help="Number of copies on PDF (default: 1)")
    _add_style_args(p_single)

    p_batch = sub.add_parser("batch", help="Generate multiple QR PNGs and/or A4 PDF")
    p_batch.add_argument("--input", type=Path, default=None, help="Path to JSON or CSV list of items")
    p_batch.add_argument("--item", action="append", default=[], help="Inline item as 'Name=URL' (repeatable)")
    p_batch.add_argument("--fetch-site", action="store_true", help="Fetch animal links from bracu-ecofriends.vercel.app")
    p_batch.add_argument("--species", choices=["cat", "dog", "all"], default="cat", help="Filter fetched animals")
    p_batch.add_argument("--copies", type=int, default=None, help="Override copies count for every item")
    p_batch.add_argument("--png-dir", type=Path, default=None, help="Directory to export individual PNGs")
    p_batch.add_argument("--out-pdf", type=Path, default=None, help="Output A4 PDF path")
    p_batch.add_argument("--gap-mm", type=float, default=8.0, help="Gap between circular tags in mm (default: 8.0)")
    p_batch.add_argument("--no-cut-guide", action="store_true", help="Disable thin cut guide circles on PDF")
    p_batch.add_argument("--no-header", action="store_true", help="Disable PDF header & scale check bar")
    _add_style_args(p_batch)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        result = _run_single(args) if args.command == "single" else _run_batch(args)
    except Exception as exc:
        if getattr(args, "json", False):
            print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({"ok": True, **result}, indent=2))
    else:
        if result["pngs"]:
            print(f"Generated {len(result['pngs'])} PNG(s):")
            for p in result["pngs"]:
                print(f"  - {p}")
        if result["pdf"]:
            pdf = result["pdf"]
            print(
                f"Generated A4 PDF: {pdf['pdf_path']} "
                f"({pdf['total_tags']} tag(s), {pdf['pages']} page(s), "
                f"{pdf['cols']}x{pdf['rows']} grid @ {pdf['diameter_mm']} mm)"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
