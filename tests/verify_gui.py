"""Verification suite for the redesigned minimal dark GUI, zoom/pan, icon, and backup."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import APP_ICON_PATH
from src.gui import QRGeneratorApp


def verify_backup_and_icon() -> None:
    if (PROJECT_ROOT / "backups").is_dir():
        bak_gui = PROJECT_ROOT / "backups" / "v1_initial" / "src" / "gui.py"
        restore_bat = PROJECT_ROOT / "backups" / "restore_v1.bat"
        assert bak_gui.is_file(), f"Missing backup file: {bak_gui}"
        assert restore_bat.is_file(), f"Missing restore script: {restore_bat}"
        print("  [PASS] v1_initial backup & restore_v1.bat exist")
    else:
        print("  [SKIP] backups/ not present on fresh clone/CI")

    assert APP_ICON_PATH.is_file(), f"Missing app icon: {APP_ICON_PATH}"
    with Image.open(APP_ICON_PATH) as im:
        assert im.format == "ICO", f"Expected ICO format, got {im.format}"
        sizes = im.ico.sizes()
        assert len(sizes) >= 5, f"Expected multi-resolution ICO, got sizes: {sizes}"
    print(f"  [PASS] App icon verified ({len(sizes)} sizes: {sorted(sizes)})")


def verify_gui_behavior() -> None:
    root = tk.Tk()
    try:
        root.attributes("-alpha", 0.0)
    except tk.TclError:
        pass
    root.geometry("1160x760")
    app = QRGeneratorApp(root)
    root.update_idletasks()
    root.update()

    s0 = app.get_preview_state()
    cw, ch = s0["canvas_width"], s0["canvas_height"]
    cx, cy = s0["image_center"]
    w0, h0 = s0["image_size"]

    assert cw > 200 and ch > 200, f"Unexpected preview canvas size: {cw}x{ch}"
    assert abs(cx - cw / 2.0) <= 2.0 and abs(cy - ch / 2.0) <= 2.0, (
        f"Badge not centered on startup: center={(cx, cy)}, canvas={(cw, ch)}"
    )
    assert w0 > 150 and h0 > 150, f"Preview image too small: {w0}x{h0}"
    print(f"  [PASS] Initial centered preview: canvas={cw}x{ch}, badge={w0}x{h0} at {(cx, cy)}")

    # Zoom in by 1.5x
    new_zoom = app.zoom_by(1.5)
    root.update_idletasks()
    s1 = app.get_preview_state()
    w1, h1 = s1["image_size"]
    assert abs(new_zoom - 1.5) < 1e-4, f"Expected zoom 1.5, got {new_zoom}"
    assert w1 > w0 and h1 > h0, f"Zoomed image did not grow: {w0}x{h0} -> {w1}x{h1}"
    print(f"  [PASS] Zoom 1.5x verified: {w0}x{h0} -> {w1}x{h1}")

    # Pan by (+45, -30)
    app.pan_by(45.0, -30.0)
    root.update_idletasks()
    s2 = app.get_preview_state()
    assert abs(s2["image_center"][0] - (cw / 2.0 + 45.0)) <= 2.0
    assert abs(s2["image_center"][1] - (ch / 2.0 - 30.0)) <= 2.0
    print(f"  [PASS] Pan (+45, -30) verified: center={s2['image_center']}")

    # Reset view
    app.reset_view()
    root.update_idletasks()
    s3 = app.get_preview_state()
    assert abs(s3["zoom"] - 1.0) < 1e-6 and s3["pan_x"] == 0.0 and s3["pan_y"] == 0.0
    assert abs(s3["image_center"][0] - cw / 2.0) <= 2.0
    assert abs(s3["image_center"][1] - ch / 2.0) <= 2.0
    print("  [PASS] Reset view restores 100% zoom and exact centering")

    # Exercise style toggles & queue selection
    app.var_logo_shape.set("circle")
    app.var_use_logo.set(False)
    app.var_use_logo.set(True)
    app.tree.selection_set("2")
    app.on_select_row(tk.Event())
    root.update_idletasks()
    assert app.var_name.get() == "Bhombol"
    print("  [PASS] Style toggles and queue selection verified")

    root.destroy()


def main() -> None:
    print("1) Verifying v1 backup and EcoFriends .ico icon...")
    verify_backup_and_icon()
    print("2) Verifying minimal dark GUI, centered preview, zoom, and pan...")
    verify_gui_behavior()
    print("ALL GUI VERIFICATION CHECKS PASSED.")


if __name__ == "__main__":
    main()
