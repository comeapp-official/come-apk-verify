"""Official COME APK (Come.apk) checksum registry and zero-dependency CLI verifier."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

_PKG_MANIFEST = Path(__file__).resolve().parent / "releases.json"
_REPO_MANIFEST = Path(__file__).resolve().parent.parent / "releases.json"
DEFAULT_MANIFEST = _PKG_MANIFEST if _PKG_MANIFEST.is_file() else _REPO_MANIFEST
CHUNK_SIZE = 65536


def load_manifest(path: Path = DEFAULT_MANIFEST) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict) or not isinstance(data.get("releases"), list):
        raise ValueError(f"Invalid release manifest: {path}")
    return data


def compute_sha256(file_path: Path) -> str:
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        while True:
            chunk = handle.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def inspect_apk_structure(file_path: Path) -> tuple[bool, str | None]:
    """Check that the file is a readable ZIP archive containing AndroidManifest.xml."""
    try:
        with zipfile.ZipFile(file_path, "r") as archive:
            names = set(archive.namelist())
    except zipfile.BadZipFile:
        return False, "File is not a valid ZIP/APK archive"
    if "AndroidManifest.xml" not in names:
        return False, "Archive is missing AndroidManifest.xml"
    return True, None


def verify_file(
    file_path: Path,
    manifest: dict[str, Any],
    expected_version: str | None = None,
    check_structure: bool = True,
) -> dict[str, Any]:
    if not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")

    actual_size = file_path.stat().st_size
    actual_sha256 = compute_sha256(file_path)

    structure_ok = True
    structure_error = None
    if check_structure:
        structure_ok, structure_error = inspect_apk_structure(file_path)

    releases = manifest["releases"]
    if expected_version:
        candidates = [r for r in releases if r.get("version") == expected_version]
        if not candidates:
            raise ValueError(f"Version {expected_version!r} not found in manifest")
    else:
        candidates = releases

    matched = None
    for rel in candidates:
        if (
            rel.get("sha256", "").lower() == actual_sha256.lower()
            and int(rel.get("size_bytes", -1)) == actual_size
        ):
            matched = rel
            break

    verified = matched is not None and structure_ok
    reasons: list[str] = []
    if not structure_ok and structure_error:
        reasons.append(structure_error)
    if matched is None:
        if expected_version:
            target = candidates[0]
            if int(target["size_bytes"]) != actual_size:
                reasons.append(
                    f"Size mismatch for v{expected_version}: "
                    f"expected {target['size_bytes']} bytes, got {actual_size} bytes"
                )
            if target["sha256"].lower() != actual_sha256.lower():
                reasons.append(
                    f"SHA-256 mismatch for v{expected_version}: "
                    f"expected {target['sha256']}, got {actual_sha256}"
                )
        else:
            reasons.append("File size and SHA-256 do not match any official Come.apk release")

    return {
        "verified": verified,
        "file": str(file_path),
        "filename": file_path.name,
        "actual_size_bytes": actual_size,
        "actual_sha256": actual_sha256,
        "structure_ok": structure_ok,
        "matched_version": matched["version"] if matched else None,
        "official_page": (matched or manifest).get("official_page"),
        "reasons": reasons,
    }


def format_release_list(manifest: dict[str, Any]) -> str:
    lines = [
        f"Product: {manifest.get('product', 'COME APK')}",
        f"Official domain: {manifest.get('official_domain', 'come.app')}",
        f"Official page: {manifest.get('official_page', 'https://come.app/app/')}",
        f"Latest version: {manifest.get('latest_version', 'unknown')}",
        "",
        "Known official releases:",
    ]
    for rel in manifest["releases"]:
        lines.append(
            f"- v{rel['version']} | {rel['filename']} | {rel['size_display']} "
            f"({rel['size_bytes']} bytes) | checked {rel['checked_date']}"
        )
        lines.append(f"  SHA-256: {rel['sha256']}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Verify a local Come.apk installer against official come.app checksums."
    )
    parser.add_argument("apk_path", nargs="?", help="Path to the downloaded Come.apk file")
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST,
        help="Path to releases.json (default: bundled releases.json)",
    )
    parser.add_argument(
        "--version",
        dest="expected_version",
        help="Verify against a specific release version (e.g. 1.14)",
    )
    parser.add_argument(
        "--skip-structure",
        action="store_true",
        help="Skip ZIP/AndroidManifest.xml inspection and check byte size + SHA-256 only",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all official releases from the manifest and exit",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        manifest = load_manifest(args.manifest)
    except Exception as exc:
        print(f"Error loading manifest: {exc}", file=sys.stderr)
        return 2

    if args.list:
        if args.json:
            print(json.dumps(manifest, indent=2))
        else:
            print(format_release_list(manifest))
        return 0

    if not args.apk_path:
        parser.print_usage(sys.stderr)
        print("Error: provide a path to Come.apk or pass --list", file=sys.stderr)
        return 2

    try:
        result = verify_file(
            Path(args.apk_path),
            manifest,
            expected_version=args.expected_version,
            check_structure=not args.skip_structure,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    elif result["verified"]:
        print(
            f"VERIFIED: {result['filename']} matches official COME APK v{result['matched_version']}\n"
            f"  Size:    {result['actual_size_bytes']} bytes\n"
            f"  SHA-256: {result['actual_sha256']}\n"
            f"  Source:  {result['official_page']}"
        )
    else:
        print(
            f"FAILED: {result['filename']} could not be verified as an official COME APK\n"
            f"  Size:    {result['actual_size_bytes']} bytes\n"
            f"  SHA-256: {result['actual_sha256']}\n"
            f"  Reasons: {'; '.join(result['reasons'])}\n"
            f"  Verify official specs at: {result['official_page']}",
            file=sys.stderr,
        )
    return 0 if result["verified"] else 1


__all__ = [
    "DEFAULT_MANIFEST",
    "build_parser",
    "compute_sha256",
    "format_release_list",
    "inspect_apk_structure",
    "load_manifest",
    "main",
    "verify_file",
]
