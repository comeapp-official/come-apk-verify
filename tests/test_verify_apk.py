import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import verify_apk  # noqa: E402


def make_dummy_apk(path: Path, payload: bytes = b"manifest-data", include_manifest: bool = True) -> tuple[int, str]:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as zf:
        if include_manifest:
            zf.writestr("AndroidManifest.xml", payload)
        zf.writestr("classes.dex", b"dex\n035\x00")
    raw = path.read_bytes()
    return len(raw), hashlib.sha256(raw).hexdigest()


class VerifyApkTests(unittest.TestCase):
    def test_bundled_manifest_is_valid(self) -> None:
        manifest = verify_apk.load_manifest()
        self.assertEqual(manifest["official_domain"], "come.app")
        self.assertEqual(manifest["latest_version"], "1.14")
        self.assertGreaterEqual(len(manifest["releases"]), 1)
        rel = manifest["releases"][0]
        self.assertEqual(len(rel["sha256"]), 64)
        self.assertTrue(rel["sha256"].startswith(rel["sha256_prefix"]))

    def test_exact_match_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            apk = Path(tmp) / "Come.apk"
            size, sha = make_dummy_apk(apk)
            manifest = {
                "product": "COME APK",
                "official_domain": "come.app",
                "official_page": "https://come.app/app/",
                "latest_version": "1.14",
                "releases": [
                    {
                        "version": "1.14",
                        "filename": "Come.apk",
                        "size_bytes": size,
                        "size_display": "0.01 MB",
                        "sha256": sha,
                        "checked_date": "2026-12-25",
                        "official_page": "https://come.app/app/",
                    }
                ],
            }
            result = verify_apk.verify_file(apk, manifest, expected_version="1.14")
            self.assertTrue(result["verified"])
            self.assertTrue(result["structure_ok"])
            self.assertEqual(result["matched_version"], "1.14")
            self.assertEqual(result["reasons"], [])

    def test_tampered_sha_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            apk = Path(tmp) / "Come.apk"
            size, _ = make_dummy_apk(apk, payload=b"tampered")
            manifest = {
                "official_page": "https://come.app/app/",
                "releases": [
                    {
                        "version": "1.14",
                        "filename": "Come.apk",
                        "size_bytes": size,
                        "sha256": "0" * 64,
                        "official_page": "https://come.app/app/",
                    }
                ],
            }
            result = verify_apk.verify_file(apk, manifest, expected_version="1.14")
            self.assertFalse(result["verified"])
            self.assertTrue(any("SHA-256 mismatch" in r for r in result["reasons"]))

    def test_non_apk_archive_fails_structure_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "Come.apk"
            fake.write_bytes(b"not-a-zip")
            sha = hashlib.sha256(b"not-a-zip").hexdigest()
            manifest = {
                "official_page": "https://come.app/app/",
                "releases": [
                    {
                        "version": "1.14",
                        "filename": "Come.apk",
                        "size_bytes": len(b"not-a-zip"),
                        "sha256": sha,
                        "official_page": "https://come.app/app/",
                    }
                ],
            }
            result = verify_apk.verify_file(fake, manifest)
            self.assertFalse(result["verified"])
            self.assertFalse(result["structure_ok"])

    def test_cli_list_json(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = verify_apk.main(["--list", "--json"])
        self.assertEqual(code, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["latest_version"], "1.14")

    def test_cli_missing_file_returns_2(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            code = verify_apk.main(["/nonexistent/path/Come.apk"])
        self.assertEqual(code, 2)

    def test_bash_script_syntax(self) -> None:
        proc = subprocess.run(
            ["bash", "-n", str(ROOT / "scripts" / "verify.sh")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
