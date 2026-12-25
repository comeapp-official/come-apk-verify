# come-apk-verify

[![CI](https://github.com/comeapp-official/come-apk-verify/actions/workflows/ci.yml/badge.svg)](https://github.com/comeapp-official/come-apk-verify/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/comeapp-official/come-apk-verify?display_name=tag)](https://github.com/comeapp-official/come-apk-verify/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Official checksum registry and zero-dependency verification tools for **COME APK** (`Come.apk`, [come.app/app/](https://come.app/app/)).

Prefer a browser check without running commands? Use the zero-upload **[Online Local SHA-256 Verifier](https://comeapp-official.github.io/#apk-verify)** (computes the digest locally via Web Crypto API).

When installing an Android package directly outside an app store, verifying the file size, archive structure, and `SHA-256` digest helps ensure the package has not been modified or repackaged by an unofficial host.

## Current Official Package

| Field | Value |
| --- | --- |
| File | `Come.apk` |
| Version | `1.14` |
| Platform | Android |
| Exact Size | `3,341,020` bytes (`3.19 MB`) |
| SHA-256 | `ab4200ba081f53a1f2db32cf59dc6bc5045626a1b25264283dc8023b4122178c` |
| Official Page | [https://come.app/app/](https://come.app/app/) |

> **Note:** This repository publishes verification metadata and scripts only; it does not redistribute `.apk` binaries. Always download `Come.apk` directly from [come.app](https://come.app/).

## Quick Usage

### Python (macOS / Linux / Windows — Python 3.9+, zero dependencies)

```bash
# List known official releases
python3 verify_apk.py --list

# Verify a downloaded Come.apk file
python3 verify_apk.py /path/to/Come.apk

# Verify against a specific version with JSON output
python3 verify_apk.py /path/to/Come.apk --version 1.14 --json
```

Exit codes:
- `0`: File size, ZIP/`AndroidManifest.xml` structure, and `SHA-256` match an official release.
- `1`: Verification failed (file modified, wrong version, or invalid APK archive).
- `2`: Usage error or file not found.

### Bash (macOS / Linux)

```bash
bash scripts/verify.sh /path/to/Come.apk
```

### PowerShell (Windows)

```powershell
.\scripts\verify.ps1 -ApkPath C:\Users\You\Downloads\Come.apk
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## Security & Official Support

If you encounter a counterfeit package or mismatched checksum claiming to be Come, see [SECURITY.md](SECURITY.md) or check the official installation notes at [https://come.app/app/](https://come.app/app/).

## License

MIT — see [LICENSE](LICENSE).
