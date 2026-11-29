# Security Policy & Download Verification

## Verify Your Download (SHA-256)

Every official release on GitHub includes a `SHA256SUMS.txt` file and SHA-256 hashes in the release notes. Verify your downloaded file before running or installing it:

**Windows (PowerShell):**
```powershell
Get-FileHash .\EcoFriends-QR-Studio-Windows-v1.0.1-portable.zip -Algorithm SHA256
```

**macOS / Linux:**
```bash
sha256sum EcoFriends-QR-Studio-Android-v1.0.1.apk
```

---

## Why SmartScreen or Play Protect May Show a Warning

- **Windows**: Open-source student software that is not signed with a paid Authenticode certificate may trigger *"Windows protected your PC (Unknown publisher)"* on first launch. Since `v1.0.1`, the Windows release uses a `--onedir --noupx` portable build with embedded PE version metadata (`BRACU EcoFriends`) to avoid runtime `%TEMP%` unpacking heuristics.
- **Android**: Sideloaded APKs installed outside Google Play may show an *"Install unknown apps"* or Play Protect prompt. Since `v1.0.1`, Android releases are R8-minified, non-debuggable (`debuggable=false`), HTTPS-only (`usesCleartextTraffic=false`), and signed with our dedicated release keystore.

---

## Minimal Permissions & Privacy

- **Zero tracking, zero analytics, zero telemetry.**
- **Android permissions**: Requests only `INTERNET` (used solely when you tap **Fetch Cats / Fetch All** to read public animal profiles from `https://bracu-ecofriends.vercel.app/`). Exports use Android's scoped `MediaStore` and `FileProvider` without requesting broad storage permissions.
- **Network security**: All website fetches enforce `https://` (`usesCleartextTraffic="false"`).
- **QR payload safety**: All generated QR codes normalize URLs to strict UTF-8 `https://` links with zero spaces or control characters.

---

## Reporting Antivirus False Positives or Security Issues

- If Windows Defender flags a release binary as a false positive, please open an issue in this repository or submit the file as a false positive to [Microsoft Security Intelligence](https://www.microsoft.com/en-us/wdsi/filesubmission).
- For any vulnerability or security concern, please open a GitHub Security Advisory on this repository or contact the maintainers via GitHub.
