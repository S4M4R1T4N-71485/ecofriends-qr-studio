# EcoFriends QR Studio

Generate circular 3.5 cm (35 mm) QR code collar/profile tags with optional center logos (EcoFriends logo by default), bottom name labels, individual 600 DPI PNGs, and print-ready A4 PDF sheets.

Available as a **Windows Desktop App** (portable `.exe`, Python GUI, and headless CLI) and a **Native Android App** (signed `.apk`, Kotlin + Jetpack Compose).

---

## Pre-Built Releases

Download ready-to-run builds from **GitHub Releases** (no Python or Android Studio required):
- **Windows (`windows-v1.0.1`)**: `EcoFriends-QR-Studio-Windows-v1.0.1-portable.zip` — extract and run `EcoFriends-QR-Studio.exe` (`--onedir --noupx` with embedded version metadata; exports save into `output/` next to the `.exe`).
- **Android (`android-v1.0.1`)**: `EcoFriends-QR-Studio-Android-v1.0.1.apk` (Android 8.0+) — signed, R8-minified release build; exports save to `Downloads/EcoFriendsQR/` and `Pictures/EcoFriendsQR/` with one-tap Share.

### Verify Download Integrity
Check SHA-256 against `SHA256SUMS.txt` attached to each release (see [SECURITY.md](SECURITY.md) for details):
```powershell
Get-FileHash .\EcoFriends-QR-Studio-Windows-v1.0.1-portable.zip -Algorithm SHA256
```

---

## Repository Structure

```text
EcoFriends QR Generator/
├── .github/workflows/ci.yml  # GitHub Actions CI for Windows & Android builds
├── SECURITY.md               # SHA-256 verification, permissions & AV false-positive info
├── app_entry.py              # Standalone entrypoint for Windows packaging
├── build_scripts/            # PyInstaller Windows PE version metadata
├── launch_gui.bat            # Launch Windows Python GUI
├── run_cli.bat               # Headless CLI wrapper
├── requirements.txt          # Python dependencies
├── assets/                   # EcoFriends logo (.png, .svg, .ico)
├── data/cats.json            # Pre-loaded EcoFriends campus cats catalog
├── src/                      # Windows Python app (GUI, CLI, QR & PDF engines, scraper)
├── tests/                    # Automated Windows QR, PDF & GUI verification suites
└── android-app/              # Native Kotlin + Jetpack Compose Android fork
```

---

## Windows Usage (From Source)

Install Python dependencies (`pip install -r requirements.txt`):

### Desktop GUI
Double-click **`launch_gui.bat`** or run:
```powershell
python -m src.gui
```
- **Interactive Preview**: Scroll mouse wheel to zoom (`25%`–`400%`), click and drag to pan, double-click (or click **Fit**) to reset.
- **Logo & Frame**: Toggle or swap the center logo (`Rounded` / `Circle` / `Square`), adjust diameter (`35.0 mm` default), copies per tag, and export A4 PDFs or 600 DPI PNGs.

### Headless CLI
```powershell
# Batch from data/cats.json into 600 DPI PNGs + A4 PDF
python -m src.cli batch --input "data\cats.json" --png-dir "output\pngs" --out-pdf "output\pdfs\ecofriends_cats_a4.pdf" --json

# Single QR tag with custom logo
python -m src.cli single --url "https://bracu-ecofriends.vercel.app/animals/Bagha" --name "Bagha" --logo "path\to\logo.png" --out-png "output\pngs\Bagha.png"

# Fetch live cat profiles from bracu-ecofriends.vercel.app
python -m src.cli batch --fetch-site --species cat --copies 2 --out-pdf "output\pdfs\live_cats_a4.pdf"
```

### Rebuild Hardened Windows Portable Build
```powershell
pip install pyinstaller
python -m PyInstaller --noconfirm --clean --onedir --windowed --noupx --name "EcoFriends-QR-Studio" --icon "assets\ecofriends_app.ico" --version-file "build_scripts\windows_version_info.txt" --add-data "assets;assets" --add-data "data;data" --hidden-import "PIL._tkinter_finder" app_entry.py
```

---

## Android App (From Source)

See [android-app/README.md](android-app/README.md) for mobile features and Gradle build instructions:
```powershell
cd android-app
.\gradlew.bat testDebugUnitTest assembleRelease
```

---

## Printing Tips (Exact 3.5 cm Diameter)

1. Open the exported A4 PDF in your PDF viewer.
2. In Print settings, select **Actual Size / 100%** (do **not** use "Fit to Page" or "Shrink to Printable Area").
3. Measure the **3.50 cm scale check** bar at the top right with a ruler to verify 1:1 physical print scale.
4. Cut along the thin gray circular cut guides.
