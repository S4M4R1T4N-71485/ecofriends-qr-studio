"""Minimal dark desktop GUI for the EcoFriends Circular QR Code Generator."""

from __future__ import annotations

import ctypes
import json
import os
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageOps, ImageTk

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from src.cli import load_items_from_file
    from src.config import (
        APP_ICON_PATH,
        BadgeStyle,
        DEFAULT_CATS_DATA,
        DEFAULT_LOGO_PATH,
        OUTPUT_DIR,
        PDF_OUTPUT_DIR,
        PNG_OUTPUT_DIR,
        QRItem,
        SheetLayout,
    )
    from src.pdf_sheet import build_a4_pdf, estimate_pages
    from src.qr_engine import clamp, normalize_qr_url, render_circular_qr_badge, sanitize_filename, save_badge_png
    from src.scraper import fetch_ecofriends_animals
else:
    from .cli import load_items_from_file
    from .config import (
        APP_ICON_PATH,
        BadgeStyle,
        DEFAULT_CATS_DATA,
        DEFAULT_LOGO_PATH,
        OUTPUT_DIR,
        PDF_OUTPUT_DIR,
        PNG_OUTPUT_DIR,
        QRItem,
        SheetLayout,
    )
    from .pdf_sheet import build_a4_pdf, estimate_pages
    from .qr_engine import clamp, normalize_qr_url, render_circular_qr_badge, sanitize_filename, save_badge_png
    from .scraper import fetch_ecofriends_animals


# Minimal dark slate palette anchored to EcoFriends' navy identity.
BG_APP = "#141824"
BG_SIDEBAR = "#0F131D"
BG_TOPBAR = "#181D2C"
BG_CARD = "#1B2030"
BG_INPUT = "#121622"
BG_CANVAS = "#10141F"
BG_STATUS = "#0D1019"
GRID_DOT = "#1D2437"
BORDER = "#262D42"
BORDER_LIGHT = "#323C57"
TEXT_PRIMARY = "#EEF2F7"
TEXT_MUTED = "#8B97AD"
ACCENT = "#5E8BFF"
ACCENT_HOVER = "#749CFF"
ACCENT_PRESSED = "#4B78EC"
BTN_SEC = "#232A3E"
BTN_SEC_HOVER = "#2C354E"
ROW_SELECT = "#222B45"
DANGER_HOVER = "#E05A6D"

FONT_FAMILY = "Segoe UI"
FONT_BODY = (FONT_FAMILY, 9)
FONT_SEMIBOLD = (FONT_FAMILY, 9, "bold")
FONT_TITLE = (FONT_FAMILY, 10, "bold")
FONT_MICRO = (FONT_FAMILY, 8)
FONT_MICRO_BOLD = (FONT_FAMILY, 8, "bold")


def _enable_windows_app_identity_and_dark_titlebar(root: tk.Tk) -> None:
    """Set Windows AppUserModelID and dark titlebar attribute safely."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("EcoFriends.QRGenerator.2")
    except Exception:
        pass
    try:
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id()) or root.winfo_id()
        val = ctypes.c_int(1)
        for attr in (20, 19):
            res = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, attr, ctypes.byref(val), ctypes.sizeof(val)
            )
            if res == 0:
                break
    except Exception:
        pass


class _FlatButton(tk.Label):
    """Crisp flat button with hover and pressed states."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command: Callable[[], None],
        variant: str = "secondary",
        padx: int = 12,
        pady: int = 5,
        font: Tuple = FONT_BODY,
        width: Optional[int] = None,
    ) -> None:
        self._cmd = command
        self._variant = variant
        parent_bg = parent.cget("bg")

        if variant == "primary":
            self._bg, self._bg_hover, self._bg_down = ACCENT, ACCENT_HOVER, ACCENT_PRESSED
            self._fg, self._fg_hover = "#FFFFFF", "#FFFFFF"
        elif variant == "ghost":
            self._bg, self._bg_hover, self._bg_down = parent_bg, "#1F2639", "#262E45"
            self._fg, self._fg_hover = TEXT_MUTED, TEXT_PRIMARY
        elif variant == "danger_ghost":
            self._bg, self._bg_hover, self._bg_down = parent_bg, DANGER_HOVER, "#C84658"
            self._fg, self._fg_hover = TEXT_MUTED, "#FFFFFF"
        else:
            self._bg, self._bg_hover, self._bg_down = BTN_SEC, BTN_SEC_HOVER, "#35405E"
            self._fg, self._fg_hover = TEXT_PRIMARY, "#FFFFFF"

        kwargs = {
            "text": text,
            "bg": self._bg,
            "fg": self._fg,
            "font": font,
            "padx": padx,
            "pady": pady,
            "cursor": "hand2",
        }
        if width is not None:
            kwargs["width"] = width
        super().__init__(parent, **kwargs)

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _on_enter(self, _e: tk.Event) -> None:
        self.configure(bg=self._bg_hover, fg=self._fg_hover)

    def _on_leave(self, _e: tk.Event) -> None:
        self.configure(bg=self._bg, fg=self._fg)

    def _on_press(self, _e: tk.Event) -> None:
        self.configure(bg=self._bg_down, fg=self._fg_hover)

    def _on_release(self, e: tk.Event) -> None:
        inside = 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height()
        self.configure(bg=self._bg_hover if inside else self._bg, fg=self._fg_hover if inside else self._fg)
        if inside:
            self._cmd()


class _DarkEntry(tk.Frame):
    """Minimal dark text entry with 1px focus highlight border."""

    def __init__(self, parent: tk.Widget, textvariable: tk.StringVar, width: Optional[int] = None) -> None:
        super().__init__(parent, bg=BORDER, padx=1, pady=1)
        kwargs = {
            "textvariable": textvariable,
            "bg": BG_INPUT,
            "fg": TEXT_PRIMARY,
            "insertbackground": TEXT_PRIMARY,
            "selectbackground": ACCENT,
            "selectforeground": "#FFFFFF",
            "relief": tk.FLAT,
            "bd": 0,
            "font": FONT_BODY,
        }
        if width is not None:
            kwargs["width"] = width
        self.entry = tk.Entry(self, **kwargs)
        self.entry.pack(fill=tk.BOTH, expand=True, ipady=4, ipadx=6)
        self.entry.bind("<FocusIn>", lambda _e: self.configure(bg=ACCENT))
        self.entry.bind("<FocusOut>", lambda _e: self.configure(bg=BORDER))


class _DarkStepper(tk.Frame):
    """Minimal dark numeric stepper without bright native spinbox chrome."""

    def __init__(
        self,
        parent: tk.Widget,
        variable: tk.Variable,
        from_: float,
        to: float,
        step: float = 1.0,
        is_float: bool = False,
        entry_width: int = 5,
    ) -> None:
        super().__init__(parent, bg=BORDER, padx=1, pady=1)
        self._var = variable
        self._min = from_
        self._max = to
        self._step = step
        self._is_float = is_float

        inner = tk.Frame(self, bg=BG_INPUT)
        inner.pack(fill=tk.BOTH, expand=True)

        self._minus = tk.Label(
            inner, text="−", bg=BG_INPUT, fg=TEXT_MUTED, font=FONT_SEMIBOLD, padx=6, pady=2, cursor="hand2"
        )
        self._minus.pack(side=tk.LEFT)
        self._minus.bind("<Button-1>", lambda _e: self._nudge(-self._step))
        self._minus.bind("<Enter>", lambda _e: self._minus.configure(fg=TEXT_PRIMARY, bg="#1C2234"))
        self._minus.bind("<Leave>", lambda _e: self._minus.configure(fg=TEXT_MUTED, bg=BG_INPUT))

        self.entry = tk.Entry(
            inner,
            textvariable=variable,
            width=entry_width,
            justify=tk.CENTER,
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            selectbackground=ACCENT,
            relief=tk.FLAT,
            bd=0,
            font=FONT_BODY,
        )
        self.entry.pack(side=tk.LEFT, ipady=3)
        self.entry.bind("<FocusIn>", lambda _e: self.configure(bg=ACCENT))
        self.entry.bind("<FocusOut>", lambda _e: self.configure(bg=BORDER))

        self._plus = tk.Label(
            inner, text="+", bg=BG_INPUT, fg=TEXT_MUTED, font=FONT_SEMIBOLD, padx=6, pady=2, cursor="hand2"
        )
        self._plus.pack(side=tk.LEFT)
        self._plus.bind("<Button-1>", lambda _e: self._nudge(self._step))
        self._plus.bind("<Enter>", lambda _e: self._plus.configure(fg=TEXT_PRIMARY, bg="#1C2234"))
        self._plus.bind("<Leave>", lambda _e: self._plus.configure(fg=TEXT_MUTED, bg=BG_INPUT))

    def _nudge(self, delta: float) -> None:
        try:
            current = float(self._var.get())
        except (tk.TclError, ValueError):
            current = float(self._min)
        nxt = max(self._min, min(self._max, current + delta))
        if self._is_float:
            self._var.set(round(nxt, 2))
        else:
            self._var.set(int(round(nxt)))


class _MinimalSlider(tk.Frame):
    """Sleek Canvas-based horizontal slider matching the dark palette."""

    def __init__(
        self,
        parent: tk.Widget,
        variable: tk.DoubleVar,
        from_: float = 0.14,
        to: float = 0.28,
        width: int = 150,
    ) -> None:
        super().__init__(parent, bg=parent.cget("bg"))
        self._var = variable
        self._min = from_
        self._max = to
        self._track_w = width
        self._track_h = 22

        self._canvas = tk.Canvas(
            self, width=self._track_w, height=self._track_h, bg=parent.cget("bg"), highlightthickness=0, cursor="hand2"
        )
        self._canvas.pack(side=tk.LEFT)
        self._pct_label = tk.Label(self, text="", bg=parent.cget("bg"), fg=TEXT_MUTED, font=FONT_MICRO, width=4, anchor="e")
        self._pct_label.pack(side=tk.LEFT, padx=(6, 0))

        self._canvas.bind("<Button-1>", self._on_drag)
        self._canvas.bind("<B1-Motion>", self._on_drag)
        self._var.trace_add("write", lambda *_: self._draw())
        self._draw()

    def _on_drag(self, event: tk.Event) -> None:
        pad = 8
        ratio = clamp((event.x - pad) / max(1, self._track_w - 2 * pad), 0.0, 1.0)
        val = round(self._min + ratio * (self._max - self._min), 3)
        self._var.set(val)

    def _draw(self) -> None:
        try:
            val = clamp(float(self._var.get()), self._min, self._max)
        except (tk.TclError, ValueError):
            val = self._min
        ratio = (val - self._min) / max(1e-6, self._max - self._min)
        pad = 8
        cy = self._track_h // 2
        x_end = pad + ratio * (self._track_w - 2 * pad)

        self._canvas.delete("all")
        self._canvas.create_line(pad, cy, self._track_w - pad, cy, fill=BORDER_LIGHT, width=3, capstyle=tk.ROUND)
        self._canvas.create_line(pad, cy, x_end, cy, fill=ACCENT, width=3, capstyle=tk.ROUND)
        r = 6
        self._canvas.create_oval(x_end - r, cy - r, x_end + r, cy + r, fill=TEXT_PRIMARY, outline=ACCENT, width=2)
        self._pct_label.configure(text=f"{int(round(val * 100))}%")


class _SegmentedControl(tk.Frame):
    """Minimal pill-style segmented control for small discrete options."""

    def __init__(self, parent: tk.Widget, variable: tk.StringVar, options: List[Tuple[str, str]]) -> None:
        super().__init__(parent, bg=BORDER, padx=1, pady=1)
        self._var = variable
        self._buttons: dict[str, tk.Label] = {}
        inner = tk.Frame(self, bg=BG_INPUT)
        inner.pack(fill=tk.BOTH, expand=True)

        for value, label in options:
            lbl = tk.Label(inner, text=label, font=FONT_MICRO, padx=8, pady=3, cursor="hand2")
            lbl.pack(side=tk.LEFT)
            lbl.bind("<Button-1>", lambda _e, v=value: self._var.set(v))
            self._buttons[value] = lbl

        self._var.trace_add("write", lambda *_: self._refresh())
        self._refresh()

    def _refresh(self) -> None:
        active = self._var.get()
        for value, lbl in self._buttons.items():
            if value == active:
                lbl.configure(bg="#27314D", fg=TEXT_PRIMARY, font=FONT_MICRO_BOLD)
            else:
                lbl.configure(bg=BG_INPUT, fg=TEXT_MUTED, font=FONT_MICRO)


class _ToggleCheck(tk.Frame):
    """Minimal dark checkbox without bright native theme chrome."""

    def __init__(self, parent: tk.Widget, text: str, variable: tk.BooleanVar) -> None:
        pbg = parent.cget("bg")
        super().__init__(parent, bg=pbg, cursor="hand2")
        self._var = variable

        self._box = tk.Canvas(self, width=16, height=16, bg=pbg, highlightthickness=0, cursor="hand2")
        self._box.pack(side=tk.LEFT, padx=(0, 6))
        self._lbl = tk.Label(self, text=text, bg=pbg, fg=TEXT_PRIMARY, font=FONT_BODY, cursor="hand2")
        self._lbl.pack(side=tk.LEFT)

        for w in (self, self._box, self._lbl):
            w.bind("<Button-1>", self._toggle)
        self._var.trace_add("write", lambda *_: self._draw())
        self._draw()

    def _toggle(self, _e: tk.Event) -> None:
        self._var.set(not self._var.get())

    def _draw(self) -> None:
        self._box.delete("all")
        checked = bool(self._var.get())
        if checked:
            self._box.create_rectangle(1, 1, 15, 15, fill=ACCENT, outline=ACCENT)
            self._box.create_line(4, 8, 7, 11, 12, 5, fill="#FFFFFF", width=2, capstyle=tk.ROUND, joinstyle=tk.ROUND)
        else:
            self._box.create_rectangle(1, 1, 15, 15, fill=BG_INPUT, outline=BORDER_LIGHT)


class QRGeneratorApp:
    """Interactive dark-mode desktop studio for EcoFriends circular QR badges."""

    MIN_ZOOM = 0.25
    MAX_ZOOM = 4.0

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("EcoFriends QR Studio")
        self.root.geometry("1160x760")
        self.root.minsize(1020, 660)
        self.root.configure(bg=BG_APP)

        _enable_windows_app_identity_and_dark_titlebar(self.root)
        self._apply_app_icon()

        self.items: List[QRItem] = []
        self.logo_path: Optional[str] = str(DEFAULT_LOGO_PATH) if DEFAULT_LOGO_PATH.is_file() else None

        # Cached PIL badge & interactive viewport state.
        self._cached_badge_img: Optional[Image.Image] = None
        self._preview_photo: Optional[ImageTk.PhotoImage] = None
        self._preview_item_id: Optional[int] = None
        self._brand_photo: Optional[ImageTk.PhotoImage] = None
        self._logo_thumb_photo: Optional[ImageTk.PhotoImage] = None
        self._icon_photo: Optional[ImageTk.PhotoImage] = None
        self._zoom: float = 1.0
        self._base_fit_scale: float = 0.5
        self._pan_x: float = 0.0
        self._pan_y: float = 0.0
        self._drag_origin: Optional[Tuple[int, int, float, float]] = None
        self._last_grid_size: Tuple[int, int] = (0, 0)

        # Tk variables.
        self.var_name = tk.StringVar()
        self.var_url = tk.StringVar()
        self.var_copies = tk.IntVar(value=1)

        self.var_diameter = tk.DoubleVar(value=35.0)
        self.var_gap = tk.DoubleVar(value=8.0)
        self.var_use_logo = tk.BooleanVar(value=True)
        self.var_logo_scale = tk.DoubleVar(value=0.22)
        self.var_logo_shape = tk.StringVar(value="rounded")
        self.var_show_label = tk.BooleanVar(value=True)
        self.var_draw_ring = tk.BooleanVar(value=True)
        self.var_cut_guides = tk.BooleanVar(value=True)
        self.var_logo_label = tk.StringVar(value=self._format_logo_name(self.logo_path))
        self.var_zoom_pct = tk.StringVar(value="100%")
        self.var_status = tk.StringVar(value="Ready.")
        self.var_summary = tk.StringVar(value="")
        self.var_queue_pill = tk.StringVar(value="0 tags")

        self._configure_ttk_styles()
        self._build_ui()
        self._bind_preview_updates()
        self._update_logo_thumbnail()

        if DEFAULT_CATS_DATA.is_file():
            self.load_default_cats()
        else:
            self.refresh_preview()

    def _apply_app_icon(self) -> None:
        if APP_ICON_PATH.is_file():
            try:
                self.root.iconbitmap(str(APP_ICON_PATH))
            except tk.TclError:
                pass
        icon_src = DEFAULT_LOGO_PATH if DEFAULT_LOGO_PATH.is_file() else None
        if icon_src:
            try:
                with Image.open(icon_src) as raw:
                    im = ImageOps.fit(raw.convert("RGBA"), (64, 64), method=Image.Resampling.LANCZOS)
                self._icon_photo = ImageTk.PhotoImage(im)
                self.root.iconphoto(True, self._icon_photo)
            except Exception:
                pass

    def _configure_ttk_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "Dark.Treeview",
            background=BG_SIDEBAR,
            fieldbackground=BG_SIDEBAR,
            foreground=TEXT_PRIMARY,
            borderwidth=0,
            relief="flat",
            rowheight=30,
            font=FONT_BODY,
        )
        style.configure(
            "Dark.Treeview.Heading",
            background=BG_APP,
            foreground=TEXT_MUTED,
            borderwidth=0,
            relief="flat",
            font=FONT_MICRO_BOLD,
            padding=(8, 6),
        )
        style.map(
            "Dark.Treeview",
            background=[("selected", ROW_SELECT)],
            foreground=[("selected", "#FFFFFF")],
        )
        style.map("Dark.Treeview.Heading", background=[("active", BG_CARD)])
        style.configure(
            "Dark.Vertical.TScrollbar",
            background="#252D43",
            troughcolor=BG_SIDEBAR,
            borderwidth=0,
            arrowcolor=TEXT_MUTED,
            darkcolor=BG_SIDEBAR,
            lightcolor=BG_SIDEBAR,
        )
        style.map("Dark.Vertical.TScrollbar", background=[("active", "#364262")])

    def _build_ui(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        self._build_topbar()

        # Body split: left sidebar + right main workspace.
        body = tk.Frame(self.root, bg=BG_APP)
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=0, minsize=345)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        self._build_sidebar(body)
        self._build_workspace(body)
        self._build_status_bar()

    def _build_topbar(self) -> None:
        bar = tk.Frame(self.root, bg=BG_TOPBAR, height=52)
        bar.grid(row=0, column=0, sticky="ew")
        bar.pack_propagate(False)

        # Bottom hairline border.
        tk.Frame(self.root, bg=BORDER, height=1).place(in_=bar, relx=0, rely=1.0, relwidth=1.0, anchor="sw")

        # Left brand mark.
        brand = tk.Frame(bar, bg=BG_TOPBAR)
        brand.pack(side=tk.LEFT, padx=(14, 18))
        if DEFAULT_LOGO_PATH.is_file():
            with Image.open(DEFAULT_LOGO_PATH) as raw:
                mark = ImageOps.fit(raw.convert("RGBA"), (26, 26), method=Image.Resampling.LANCZOS)
                mask = Image.new("L", (52, 52), 0)
                ImageDraw.Draw(mask).rounded_rectangle((0, 0, 51, 51), radius=14, fill=255)
                mask = mask.resize((26, 26), Image.Resampling.LANCZOS)
                r, g, b, a = mark.split()
                mark = Image.merge("RGBA", (r, g, b, Image.composite(a, Image.new("L", (26, 26), 0), mask)))
            self._brand_photo = ImageTk.PhotoImage(mark)
            tk.Label(brand, image=self._brand_photo, bg=BG_TOPBAR).pack(side=tk.LEFT, padx=(0, 8))

        tk.Label(brand, text="EcoFriends", bg=BG_TOPBAR, fg=TEXT_PRIMARY, font=FONT_TITLE).pack(side=tk.LEFT)
        tk.Label(brand, text="QR Studio", bg=BG_TOPBAR, fg=TEXT_MUTED, font=FONT_BODY).pack(side=tk.LEFT, padx=(6, 0))

        # Middle subtle utility actions.
        nav = tk.Frame(bar, bg=BG_TOPBAR)
        nav.pack(side=tk.LEFT, padx=8)
        for text, cmd in (
            ("Load Cats", self.load_default_cats),
            ("Import", self.import_file),
            ("Save", self.save_list_json),
            ("Fetch Cats", lambda: self.fetch_from_site("cat")),
            ("Fetch All", lambda: self.fetch_from_site("all")),
        ):
            _FlatButton(nav, text=text, command=cmd, variant="ghost", padx=10, pady=5).pack(side=tk.LEFT, padx=2)

        # Right primary export actions.
        actions = tk.Frame(bar, bg=BG_TOPBAR)
        actions.pack(side=tk.RIGHT, padx=14)
        _FlatButton(actions, text="Export PNGs", command=self.export_all_pngs, variant="secondary", padx=12, pady=6).pack(
            side=tk.LEFT, padx=(0, 8)
        )
        _FlatButton(
            actions, text="Export A4 PDF", command=self.export_pdf, variant="primary", padx=14, pady=6, font=FONT_SEMIBOLD
        ).pack(side=tk.LEFT)

    def _build_sidebar(self, parent: tk.Frame) -> None:
        side = tk.Frame(parent, bg=BG_SIDEBAR, width=345)
        side.grid(row=0, column=0, sticky="nsew")
        side.grid_propagate(False)
        side.columnconfigure(0, weight=1)
        side.rowconfigure(1, weight=1)

        # Hairline right divider.
        tk.Frame(parent, bg=BORDER, width=1).place(in_=side, relx=1.0, rely=0, relheight=1.0, anchor="ne")

        # Queue header.
        q_hdr = tk.Frame(side, bg=BG_SIDEBAR, padx=14, pady=10)
        q_hdr.grid(row=0, column=0, sticky="ew")
        tk.Label(q_hdr, text="QUEUE", bg=BG_SIDEBAR, fg=TEXT_MUTED, font=FONT_MICRO_BOLD).pack(side=tk.LEFT)
        tk.Label(q_hdr, textvariable=self.var_queue_pill, bg="#1C2336", fg=TEXT_MUTED, font=FONT_MICRO, padx=7, pady=2).pack(
            side=tk.LEFT, padx=(8, 0)
        )
        _FlatButton(q_hdr, text="Clear", command=self.clear_items, variant="danger_ghost", padx=7, pady=2, font=FONT_MICRO).pack(
            side=tk.RIGHT
        )

        # Queue list.
        tree_wrap = tk.Frame(side, bg=BG_SIDEBAR, padx=10)
        tree_wrap.grid(row=1, column=0, sticky="nsew")
        tree_wrap.columnconfigure(0, weight=1)
        tree_wrap.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            tree_wrap,
            columns=("name", "copies", "url"),
            show="headings",
            selectmode="browse",
            style="Dark.Treeview",
        )
        self.tree.heading("name", text="NAME", anchor=tk.W)
        self.tree.heading("copies", text="QTY", anchor=tk.CENTER)
        self.tree.heading("url", text="URL", anchor=tk.W)
        self.tree.column("name", width=110, anchor=tk.W)
        self.tree.column("copies", width=42, anchor=tk.CENTER)
        self.tree.column("url", width=155, anchor=tk.W)
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self.on_select_row)

        scroll = ttk.Scrollbar(tree_wrap, orient=tk.VERTICAL, command=self.tree.yview, style="Dark.Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.grid(row=0, column=1, sticky="ns")

        # Pinned Tag Editor at bottom of sidebar.
        tk.Frame(side, bg=BORDER, height=1).grid(row=2, column=0, sticky="ew", pady=(6, 0))
        editor = tk.Frame(side, bg=BG_SIDEBAR, padx=14, pady=12)
        editor.grid(row=3, column=0, sticky="ew")
        editor.columnconfigure(0, weight=1)

        tk.Label(editor, text="TAG EDITOR", bg=BG_SIDEBAR, fg=TEXT_MUTED, font=FONT_MICRO_BOLD).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )

        row_nc = tk.Frame(editor, bg=BG_SIDEBAR)
        row_nc.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        row_nc.columnconfigure(0, weight=1)

        tk.Label(row_nc, text="Label Name", bg=BG_SIDEBAR, fg=TEXT_MUTED, font=FONT_MICRO).grid(row=0, column=0, sticky="w", pady=(0, 3))
        tk.Label(row_nc, text="Copies", bg=BG_SIDEBAR, fg=TEXT_MUTED, font=FONT_MICRO).grid(row=0, column=1, sticky="w", padx=(8, 0), pady=(0, 3))
        _DarkEntry(row_nc, self.var_name).grid(row=1, column=0, sticky="ew")
        _DarkStepper(row_nc, self.var_copies, from_=1, to=100, step=1, entry_width=4).grid(row=1, column=1, padx=(8, 0))

        tk.Label(editor, text="Target URL", bg=BG_SIDEBAR, fg=TEXT_MUTED, font=FONT_MICRO).grid(row=2, column=0, sticky="w", pady=(0, 3))
        _DarkEntry(editor, self.var_url).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        btns = tk.Frame(editor, bg=BG_SIDEBAR)
        btns.grid(row=4, column=0, columnspan=2, sticky="ew")
        _FlatButton(btns, text="Add", command=self.add_item, variant="primary", padx=12, pady=5).pack(side=tk.LEFT, padx=(0, 6))
        _FlatButton(btns, text="Update", command=self.update_selected, variant="secondary", padx=11, pady=5).pack(side=tk.LEFT, padx=(0, 6))
        _FlatButton(btns, text="Remove", command=self.remove_selected, variant="danger_ghost", padx=10, pady=5).pack(side=tk.RIGHT)

    def _build_workspace(self, parent: tk.Frame) -> None:
        main = tk.Frame(parent, bg=BG_APP, padx=16, pady=14)
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        # Preview toolbar row.
        ptool = tk.Frame(main, bg=BG_APP)
        ptool.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        tk.Label(ptool, text="LIVE PREVIEW", bg=BG_APP, fg=TEXT_MUTED, font=FONT_MICRO_BOLD).pack(side=tk.LEFT)
        tk.Label(
            ptool,
            text="Scroll to zoom · Drag to pan · Double-click to reset",
            bg=BG_APP,
            fg=TEXT_MUTED,
            font=FONT_MICRO,
        ).pack(side=tk.LEFT, padx=(12, 0))

        zoom_ctrl = tk.Frame(ptool, bg=BG_APP)
        zoom_ctrl.pack(side=tk.RIGHT)
        _FlatButton(zoom_ctrl, text="−", command=lambda: self.zoom_by(1 / 1.15), variant="secondary", padx=8, pady=2).pack(
            side=tk.LEFT, padx=(0, 3)
        )
        self._zoom_btn = _FlatButton(
            zoom_ctrl, text="100%", command=self.reset_view, variant="ghost", padx=8, pady=2, font=FONT_MICRO_BOLD, width=5
        )
        self._zoom_btn.pack(side=tk.LEFT, padx=(0, 3))
        _FlatButton(zoom_ctrl, text="+", command=lambda: self.zoom_by(1.15), variant="secondary", padx=8, pady=2).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        _FlatButton(zoom_ctrl, text="Fit", command=self.reset_view, variant="secondary", padx=9, pady=2, font=FONT_MICRO).pack(
            side=tk.LEFT
        )

        # Interactive Preview Viewport.
        vp_frame = tk.Frame(main, bg=BORDER, padx=1, pady=1)
        vp_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 12))
        vp_frame.columnconfigure(0, weight=1)
        vp_frame.rowconfigure(0, weight=1)

        self.preview_canvas = tk.Canvas(
            vp_frame, bg=BG_CANVAS, highlightthickness=0, cursor="hand2"
        )
        self.preview_canvas.grid(row=0, column=0, sticky="nsew")
        self.preview_canvas.bind("<Configure>", self._on_canvas_configure)
        self.preview_canvas.bind("<MouseWheel>", self._on_mouse_wheel)
        self.preview_canvas.bind("<Button-4>", self._on_mouse_wheel)
        self.preview_canvas.bind("<Button-5>", self._on_mouse_wheel)
        self.preview_canvas.bind("<ButtonPress-1>", self._on_drag_start)
        self.preview_canvas.bind("<B1-Motion>", self._on_drag_move)
        self.preview_canvas.bind("<ButtonRelease-1>", self._on_drag_end)
        self.preview_canvas.bind("<Double-Button-1>", lambda _e: self.reset_view())

        # Bottom Controls Row: two minimal cards side by side.
        cards = tk.Frame(main, bg=BG_APP)
        cards.grid(row=2, column=0, sticky="ew")
        cards.columnconfigure(0, weight=1)
        cards.columnconfigure(1, weight=1)

        self._build_logo_card(cards)
        self._build_frame_card(cards)

    def _build_logo_card(self, parent: tk.Frame) -> None:
        wrap = tk.Frame(parent, bg=BORDER, padx=1, pady=1)
        wrap.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        card = tk.Frame(wrap, bg=BG_CARD, padx=14, pady=12)
        card.pack(fill=tk.BOTH, expand=True)

        top = tk.Frame(card, bg=BG_CARD)
        top.pack(fill=tk.X, pady=(0, 10))
        tk.Label(top, text="CENTER LOGO", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_MICRO_BOLD).pack(side=tk.LEFT)
        _ToggleCheck(top, text="Enabled", variable=self.var_use_logo).pack(side=tk.RIGHT)

        mid = tk.Frame(card, bg=BG_CARD)
        mid.pack(fill=tk.X, pady=(0, 10))
        self._logo_thumb_lbl = tk.Label(mid, bg=BG_INPUT, width=28, height=28)
        self._logo_thumb_lbl.pack(side=tk.LEFT, padx=(0, 8))
        tk.Label(mid, textvariable=self.var_logo_label, bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_BODY, anchor="w").pack(
            side=tk.LEFT, fill=tk.X, expand=True
        )
        _FlatButton(mid, text="Change...", command=self.choose_logo, variant="secondary", padx=9, pady=4, font=FONT_MICRO).pack(
            side=tk.LEFT, padx=(6, 4)
        )
        _FlatButton(mid, text="Reset", command=self.reset_logo, variant="ghost", padx=8, pady=4, font=FONT_MICRO).pack(
            side=tk.LEFT
        )

        bot = tk.Frame(card, bg=BG_CARD)
        bot.pack(fill=tk.X)
        tk.Label(bot, text="Size", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_MICRO).pack(side=tk.LEFT, padx=(0, 6))
        _MinimalSlider(bot, variable=self.var_logo_scale, from_=0.14, to=0.28, width=115).pack(side=tk.LEFT)
        _SegmentedControl(
            bot,
            variable=self.var_logo_shape,
            options=[("rounded", "Rounded"), ("circle", "Circle"), ("square", "Square")],
        ).pack(side=tk.RIGHT)

    def _build_frame_card(self, parent: tk.Frame) -> None:
        wrap = tk.Frame(parent, bg=BORDER, padx=1, pady=1)
        wrap.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        card = tk.Frame(wrap, bg=BG_CARD, padx=14, pady=12)
        card.pack(fill=tk.BOTH, expand=True)

        top = tk.Frame(card, bg=BG_CARD)
        top.pack(fill=tk.X, pady=(0, 10))
        tk.Label(top, text="FRAME & PRINT", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_MICRO_BOLD).pack(side=tk.LEFT)
        tk.Label(top, textvariable=self.var_summary, bg=BG_CARD, fg=TEXT_MUTED, font=FONT_MICRO).pack(side=tk.RIGHT)

        dims = tk.Frame(card, bg=BG_CARD)
        dims.pack(fill=tk.X, pady=(0, 10))
        tk.Label(dims, text="Diameter (mm)", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_MICRO).pack(side=tk.LEFT, padx=(0, 6))
        _DarkStepper(dims, self.var_diameter, from_=20.0, to=90.0, step=0.5, is_float=True, entry_width=5).pack(
            side=tk.LEFT, padx=(0, 14)
        )
        tk.Label(dims, text="Gap (mm)", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_MICRO).pack(side=tk.LEFT, padx=(0, 6))
        _DarkStepper(dims, self.var_gap, from_=2.0, to=25.0, step=1.0, is_float=True, entry_width=4).pack(side=tk.LEFT)

        togs = tk.Frame(card, bg=BG_CARD)
        togs.pack(fill=tk.X, pady=(0, 10))
        _ToggleCheck(togs, text="Bottom Name", variable=self.var_show_label).pack(side=tk.LEFT, padx=(0, 12))
        _ToggleCheck(togs, text="Outer Ring", variable=self.var_draw_ring).pack(side=tk.LEFT, padx=(0, 12))
        _ToggleCheck(togs, text="Cut Guides", variable=self.var_cut_guides).pack(side=tk.LEFT)

        quick = tk.Frame(card, bg=BG_CARD)
        quick.pack(fill=tk.X)
        _FlatButton(quick, text="Save Preview PNG", command=self.export_single_png, variant="secondary", padx=10, pady=4, font=FONT_MICRO).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        _FlatButton(quick, text="Open Output", command=self.open_output_folder, variant="ghost", padx=9, pady=4, font=FONT_MICRO).pack(
            side=tk.LEFT
        )

    def _build_status_bar(self) -> None:
        bar = tk.Frame(self.root, bg=BG_STATUS, height=26)
        bar.grid(row=2, column=0, sticky="ew")
        bar.pack_propagate(False)
        tk.Frame(self.root, bg=BORDER, height=1).place(in_=bar, relx=0, rely=0, relwidth=1.0, anchor="nw")
        tk.Label(bar, textvariable=self.var_status, bg=BG_STATUS, fg=TEXT_MUTED, font=FONT_MICRO, anchor="w", padx=14).pack(
            fill=tk.BOTH, expand=True
        )

    def _bind_preview_updates(self) -> None:
        for var in (
            self.var_name,
            self.var_url,
            self.var_diameter,
            self.var_gap,
            self.var_use_logo,
            self.var_logo_scale,
            self.var_logo_shape,
            self.var_show_label,
            self.var_draw_ring,
            self.var_cut_guides,
        ):
            var.trace_add("write", lambda *_: self.refresh_preview())

    @staticmethod
    def _format_logo_name(path: Optional[str]) -> str:
        return Path(path).name if path else "None"

    def _update_logo_thumbnail(self) -> None:
        if self.logo_path and Path(self.logo_path).is_file():
            try:
                with Image.open(self.logo_path) as raw:
                    thumb = ImageOps.fit(raw.convert("RGBA"), (28, 28), method=Image.Resampling.LANCZOS)
                self._logo_thumb_photo = ImageTk.PhotoImage(thumb)
                self._logo_thumb_lbl.configure(image=self._logo_thumb_photo, text="", width=28, height=28)
                return
            except Exception:
                pass
        self._logo_thumb_photo = None
        self._logo_thumb_lbl.configure(image="", text="—", fg=TEXT_MUTED, width=4, height=1)

    def _current_style(self, dpi: int = 600) -> BadgeStyle:
        try:
            diameter = clamp(float(self.var_diameter.get()), 15.0, 150.0)
        except (tk.TclError, ValueError):
            diameter = 35.0
        return BadgeStyle(
            diameter_mm=diameter,
            dpi=dpi,
            use_logo=self.var_use_logo.get(),
            logo_path=self.logo_path if self.var_use_logo.get() else None,
            logo_scale=float(self.var_logo_scale.get()),
            logo_shape=self.var_logo_shape.get(),
            draw_outer_ring=self.var_draw_ring.get(),
            show_label=self.var_show_label.get(),
        )

    def _current_layout(self) -> SheetLayout:
        try:
            gap = clamp(float(self.var_gap.get()), 1.0, 40.0)
        except (tk.TclError, ValueError):
            gap = 8.0
        show_guides = self.var_cut_guides.get()
        return SheetLayout(gap_mm=gap, draw_cut_guide=show_guides, show_header=show_guides)

    def _sync_tree(self, select_index: Optional[int] = None) -> None:
        self.tree.delete(*self.tree.get_children())
        for idx, item in enumerate(self.items):
            self.tree.insert("", tk.END, iid=str(idx), values=(item.name, item.normalized_copies(), item.url))
        if select_index is not None and 0 <= select_index < len(self.items):
            iid = str(select_index)
            self.tree.selection_set(iid)
            self.tree.focus(iid)
        self.refresh_summary()

    def refresh_summary(self) -> None:
        style = self._current_style(dpi=250)
        layout = self._current_layout()
        total_tags, pages, cols, rows = estimate_pages(self.items, style.diameter_mm, layout)
        cm = style.diameter_mm / 10.0
        self.var_queue_pill.set(f"{total_tags} tag{'s' if total_tags != 1 else ''}")
        self.var_summary.set(f"{cm:.2f} cm · {cols}×{rows} grid · {pages} A4 pg")

    def refresh_preview(self) -> None:
        """Regenerate cached high-res badge and redraw viewport."""
        self.refresh_summary()
        raw_url = self.var_url.get().strip() or "https://bracu-ecofriends.vercel.app/"
        try:
            url = normalize_qr_url(raw_url)
        except ValueError:
            url = "https://bracu-ecofriends.vercel.app/"
        name = self.var_name.get().strip()
        style = self._current_style(dpi=500)
        self._cached_badge_img = render_circular_qr_badge(url=url, label=name, style=style)
        self._redraw_preview_canvas()

    def _draw_background_grid(self, cw: int, ch: int) -> None:
        if self._last_grid_size == (cw, ch):
            return
        self._last_grid_size = (cw, ch)
        self.preview_canvas.delete("grid")
        step = 24
        for x in range(step // 2, cw, step):
            for y in range(step // 2, ch, step):
                self.preview_canvas.create_oval(x - 1, y - 1, x + 1, y + 1, fill=GRID_DOT, outline="", tags="grid")
        self.preview_canvas.tag_lower("grid")

    def _redraw_preview_canvas(self) -> None:
        if self._cached_badge_img is None:
            return
        cw = self.preview_canvas.winfo_width()
        ch = self.preview_canvas.winfo_height()
        if cw < 20 or ch < 20:
            return

        self._draw_background_grid(cw, ch)
        src_w, src_h = self._cached_badge_img.size
        self._base_fit_scale = (min(cw, ch) * 0.78) / max(1, max(src_w, src_h))
        target_w = max(24, int(round(src_w * self._base_fit_scale * self._zoom)))
        target_h = max(24, int(round(src_h * self._base_fit_scale * self._zoom)))

        resample = Image.Resampling.BILINEAR if target_w > 1200 else Image.Resampling.LANCZOS
        resized = self._cached_badge_img.resize((target_w, target_h), resample)
        self._preview_photo = ImageTk.PhotoImage(resized)

        cx = cw / 2.0 + self._pan_x
        cy = ch / 2.0 + self._pan_y
        self.preview_canvas.delete("badge")
        self._preview_item_id = self.preview_canvas.create_image(
            cx, cy, image=self._preview_photo, anchor=tk.CENTER, tags="badge"
        )
        self._zoom_btn.configure(text=f"{int(round(self._zoom * 100))}%")

    def _on_canvas_configure(self, _event: tk.Event) -> None:
        self._redraw_preview_canvas()

    def _on_mouse_wheel(self, event: tk.Event) -> None:
        if getattr(event, "num", None) == 5 or getattr(event, "delta", 0) < 0:
            factor = 1.0 / 1.12
        else:
            factor = 1.12
        self.zoom_by(factor, anchor=(event.x, event.y))

    def _on_drag_start(self, event: tk.Event) -> None:
        self._drag_origin = (event.x, event.y, self._pan_x, self._pan_y)
        self.preview_canvas.configure(cursor="fleur")

    def _on_drag_move(self, event: tk.Event) -> None:
        if self._drag_origin is None:
            return
        ox, oy, start_px, start_py = self._drag_origin
        self._pan_x = start_px + (event.x - ox)
        self._pan_y = start_py + (event.y - oy)
        if self._preview_item_id is not None:
            cw = self.preview_canvas.winfo_width()
            ch = self.preview_canvas.winfo_height()
            self.preview_canvas.coords(self._preview_item_id, cw / 2.0 + self._pan_x, ch / 2.0 + self._pan_y)

    def _on_drag_end(self, _event: tk.Event) -> None:
        self._drag_origin = None
        self.preview_canvas.configure(cursor="hand2")

    def zoom_by(self, factor: float, anchor: Optional[Tuple[float, float]] = None) -> float:
        """Zoom the preview by a multiplicative factor, optionally anchored at (x, y)."""
        new_zoom = clamp(self._zoom * factor, self.MIN_ZOOM, self.MAX_ZOOM)
        ratio = new_zoom / max(1e-6, self._zoom)

        if anchor is not None:
            cw = self.preview_canvas.winfo_width()
            ch = self.preview_canvas.winfo_height()
            if cw > 20 and ch > 20:
                ax, ay = anchor
                dx = ax - (cw / 2.0 + self._pan_x)
                dy = ay - (ch / 2.0 + self._pan_y)
                self._pan_x = ax - cw / 2.0 - dx * ratio
                self._pan_y = ay - ch / 2.0 - dy * ratio
        else:
            self._pan_x *= ratio
            self._pan_y *= ratio

        self._zoom = new_zoom
        self._redraw_preview_canvas()
        return self._zoom

    def pan_by(self, dx: float, dy: float) -> Tuple[float, float]:
        """Pan the preview image by (dx, dy) pixels."""
        self._pan_x += dx
        self._pan_y += dy
        if self._preview_item_id is not None:
            cw = self.preview_canvas.winfo_width()
            ch = self.preview_canvas.winfo_height()
            self.preview_canvas.coords(self._preview_item_id, cw / 2.0 + self._pan_x, ch / 2.0 + self._pan_y)
        return self._pan_x, self._pan_y

    def reset_view(self) -> None:
        """Reset preview zoom to 100% fit and center the badge."""
        self._zoom = 1.0
        self._pan_x = 0.0
        self._pan_y = 0.0
        self._redraw_preview_canvas()

    def get_preview_state(self) -> dict:
        """Return live preview viewport geometry for inspection and testing."""
        cw = self.preview_canvas.winfo_width()
        ch = self.preview_canvas.winfo_height()
        coords = self.preview_canvas.coords(self._preview_item_id) if self._preview_item_id else []
        img_size = (
            (self._preview_photo.width(), self._preview_photo.height()) if self._preview_photo else (0, 0)
        )
        return {
            "canvas_width": cw,
            "canvas_height": ch,
            "zoom": self._zoom,
            "pan_x": self._pan_x,
            "pan_y": self._pan_y,
            "image_center": tuple(coords),
            "image_size": img_size,
        }

    # Queue & file operations.
    def on_select_row(self, _event: tk.Event) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        item = self.items[int(sel[0])]
        self.var_name.set(item.name)
        self.var_url.set(item.url)
        self.var_copies.set(item.normalized_copies())

    def add_item(self) -> None:
        name = self.var_name.get().strip()
        raw_url = self.var_url.get().strip()
        if not raw_url:
            messagebox.showwarning("Missing URL", "Please enter a target URL.")
            return
        try:
            url = normalize_qr_url(raw_url)
        except ValueError as exc:
            messagebox.showwarning("Invalid URL", str(exc))
            return
        self.var_url.set(url)
        copies = max(1, int(self.var_copies.get() or 1))
        self.items.append(QRItem(name=name, url=url, copies=copies))
        self._sync_tree(select_index=len(self.items) - 1)
        self.var_status.set(f"Added '{name or url}' to queue.")

    def update_selected(self) -> None:
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("No Selection", "Select an item in the queue first.")
            return
        idx = int(sel[0])
        raw_url = self.var_url.get().strip()
        if not raw_url:
            messagebox.showwarning("Missing URL", "URL cannot be empty.")
            return
        try:
            url = normalize_qr_url(raw_url)
        except ValueError as exc:
            messagebox.showwarning("Invalid URL", str(exc))
            return
        self.var_url.set(url)
        self.items[idx] = QRItem(
            name=self.var_name.get().strip(),
            url=url,
            copies=max(1, int(self.var_copies.get() or 1)),
        )
        self._sync_tree(select_index=idx)
        self.var_status.set(f"Updated '{self.items[idx].name or url}'.")

    def remove_selected(self) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        removed = self.items.pop(idx)
        next_idx = min(idx, len(self.items) - 1) if self.items else None
        self._sync_tree(select_index=next_idx)
        self.var_status.set(f"Removed '{removed.name or removed.url}'.")

    def clear_items(self) -> None:
        self.items.clear()
        self._sync_tree()
        self.var_status.set("Queue cleared.")

    def load_default_cats(self) -> None:
        if not DEFAULT_CATS_DATA.is_file():
            messagebox.showwarning("Not Found", f"Default cats file not found:\n{DEFAULT_CATS_DATA}")
            return
        self.items = load_items_from_file(DEFAULT_CATS_DATA)
        self._sync_tree(select_index=0 if self.items else None)
        if self.items:
            self.var_name.set(self.items[0].name)
            self.var_url.set(self.items[0].url)
            self.var_copies.set(self.items[0].normalized_copies())
        self.var_status.set(f"Loaded {len(self.items)} cat(s) from data/cats.json.")

    def import_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Import QR Items (JSON or CSV)",
            filetypes=[("JSON or CSV", "*.json *.csv"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            loaded = load_items_from_file(Path(path))
            self.items = loaded
            self._sync_tree(select_index=0 if self.items else None)
            if self.items:
                self.var_name.set(self.items[0].name)
                self.var_url.set(self.items[0].url)
                self.var_copies.set(self.items[0].normalized_copies())
            self.var_status.set(f"Imported {len(loaded)} item(s) from {Path(path).name}.")
        except Exception as exc:
            messagebox.showerror("Import Failed", str(exc))

    def save_list_json(self) -> None:
        if not self.items:
            messagebox.showinfo("Empty Queue", "Add at least one item before saving.")
            return
        path = filedialog.asksaveasfilename(
            title="Save QR List as JSON",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")],
        )
        if not path:
            return
        payload = [{"name": i.name, "url": i.url, "copies": i.normalized_copies()} for i in self.items]
        Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")
        self.var_status.set(f"Saved {len(self.items)} item(s) to {Path(path).name}.")

    def fetch_from_site(self, species: str) -> None:
        self.var_status.set("Fetching animal profiles from bracu-ecofriends.vercel.app...")

        def _worker() -> None:
            try:
                fetched = fetch_ecofriends_animals(species_filter=species)
                self.root.after(0, lambda: self._on_fetch_success(fetched, species))
            except Exception as exc:
                self.root.after(0, lambda err=str(exc): self._on_fetch_error(err))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_fetch_success(self, fetched: List[QRItem], species: str) -> None:
        if not fetched:
            messagebox.showinfo("No Animals Found", "No matching animal links were found on the site.")
            self.var_status.set("Site fetch returned 0 items.")
            return
        self.items = fetched
        self._sync_tree(select_index=0)
        self.var_name.set(self.items[0].name)
        self.var_url.set(self.items[0].url)
        self.var_copies.set(1)
        self.var_status.set(f"Fetched {len(fetched)} {species} profile(s) from EcoFriends.")

    def _on_fetch_error(self, err: str) -> None:
        messagebox.showerror("Fetch Failed", f"Could not reach EcoFriends website:\n{err}")
        self.var_status.set("Site fetch failed.")

    def choose_logo(self) -> None:
        path = filedialog.askopenfilename(
            title="Select Center Logo Image",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.webp *.bmp"), ("All files", "*.*")],
        )
        if not path:
            return
        self.logo_path = path
        self.var_use_logo.set(True)
        self.var_logo_label.set(self._format_logo_name(path))
        self._update_logo_thumbnail()
        self.refresh_preview()
        self.var_status.set(f"Logo changed to {Path(path).name}.")

    def reset_logo(self) -> None:
        if DEFAULT_LOGO_PATH.is_file():
            self.logo_path = str(DEFAULT_LOGO_PATH)
            self.var_use_logo.set(True)
            self.var_logo_label.set(self._format_logo_name(self.logo_path))
            self._update_logo_thumbnail()
            self.refresh_preview()
            self.var_status.set("Reset to default EcoFriends logo.")
        else:
            messagebox.showwarning("Default Logo Missing", f"Could not find {DEFAULT_LOGO_PATH}")

    def export_pdf(self) -> None:
        if not self.items:
            messagebox.showwarning("Queue Empty", "Please add at least one QR item to the queue.")
            return
        PDF_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        out_path = filedialog.asksaveasfilename(
            title="Save A4 PDF Sheet",
            initialdir=str(PDF_OUTPUT_DIR),
            initialfile="ecofriends_qr_sheet_a4.pdf",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
        )
        if not out_path:
            return
        try:
            info = build_a4_pdf(
                items=self.items,
                output_pdf=Path(out_path),
                style=self._current_style(dpi=600),
                layout=self._current_layout(),
            )
            self.var_status.set(f"Exported PDF: {info['pdf_path']} ({info['pages']} page(s))")
            if messagebox.askyesno(
                "PDF Exported",
                f"Saved A4 PDF with {info['total_tags']} tag(s) across {info['pages']} page(s).\n\nOpen the PDF now?",
            ):
                os.startfile(info["pdf_path"])
        except Exception as exc:
            messagebox.showerror("PDF Export Failed", str(exc))

    def export_all_pngs(self) -> None:
        if not self.items:
            messagebox.showwarning("Queue Empty", "Please add at least one QR item to the queue.")
            return
        PNG_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        out_dir = filedialog.askdirectory(title="Select Folder for Individual PNGs", initialdir=str(PNG_OUTPUT_DIR))
        if not out_dir:
            return
        style = self._current_style(dpi=600)
        folder = Path(out_dir)
        used = set()
        for idx, item in enumerate(self.items, start=1):
            stem = sanitize_filename(item.name) if item.name else f"qr_{idx}"
            if stem in used:
                stem = f"{stem}_{idx}"
            used.add(stem)
            badge = render_circular_qr_badge(item.url, item.name, style=style, logo_override=item.logo_path)
            save_badge_png(badge, folder / f"{stem}.png", dpi=style.dpi)
        self.var_status.set(f"Exported {len(self.items)} PNG(s) to {folder}.")
        messagebox.showinfo("PNGs Exported", f"Saved {len(self.items)} 600 DPI circular PNG(s) to:\n{folder}")

    def export_single_png(self) -> None:
        raw_url = self.var_url.get().strip()
        if not raw_url:
            messagebox.showwarning("Missing URL", "Please enter a URL to export.")
            return
        try:
            url = normalize_qr_url(raw_url)
        except ValueError as exc:
            messagebox.showwarning("Invalid URL", str(exc))
            return
        name = self.var_name.get().strip()
        PNG_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        out_path = filedialog.asksaveasfilename(
            title="Save Circular QR PNG",
            initialdir=str(PNG_OUTPUT_DIR),
            initialfile=f"{sanitize_filename(name or 'qr_code')}.png",
            defaultextension=".png",
            filetypes=[("PNG images", "*.png")],
        )
        if not out_path:
            return
        style = self._current_style(dpi=600)
        badge = render_circular_qr_badge(url=url, label=name, style=style)
        save_badge_png(badge, Path(out_path), dpi=style.dpi)
        self.var_status.set(f"Saved PNG: {out_path}")

    def open_output_folder(self) -> None:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(str(OUTPUT_DIR))


def main() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("EcoFriends.QRGenerator.2")
        except Exception:
            pass
    root = tk.Tk()
    QRGeneratorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
