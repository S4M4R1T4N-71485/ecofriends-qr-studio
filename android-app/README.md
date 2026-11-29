# EcoFriends QR Studio — Android App

Native Kotlin + Jetpack Compose Android fork of **EcoFriends QR Studio**, built in portrait orientation with touch-friendly controls, EcoFriends adaptive launcher icon & animated opening splash, pinch-to-zoom/drag-to-pan preview, 600 DPI PNG export, and A4 PDF generation.

## Output APK

- Installable APK: `apk/EcoFriends-QR-Studio.apk`

## Features

- **Portrait Mobile UI**: Minimal dark navy-slate theme (`Studio`, `Queue`, `Export` bottom tabs).
- **EcoFriends Branding**: Adaptive Android launcher icon + Android 12 SplashScreen + smooth animated EcoFriends opening intro.
- **Interactive Touch Preview**: Pinch to zoom (`50%`–`400%`), 1-finger drag to pan, double-tap (or tap **Fit**) to reset.
- **Default Campus Cats Pre-Loaded**: Bagha, Belle, Bhombol, Macho Man, and Oranjee Boi, plus live **Fetch Cats / Fetch All** from `https://bracu-ecofriends.vercel.app/`.
- **Center Logo Customization**: EcoFriends logo by default, switchable to any image via Android Photo Picker (`Rounded` / `Circle` / `Square` clip + size slider).
- **Print-Ready A4 PDF & 600 DPI PNG Export**: Generates 3.5 cm circular QR badges with cut guides and a 3.50 cm scale-check bar, saved to `Downloads/EcoFriendsQR/` and `Pictures/EcoFriendsQR/` with one-tap Share/Print.

## Rebuild From Command Line

```powershell
$env:JAVA_HOME = "$env:USERPROFILE\.jdks\temurin-21"
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
cd "f:\Projects\EcoFriends QR Generator\android-app"
.\gradlew.bat testDebugUnitTest assembleDebug
```
