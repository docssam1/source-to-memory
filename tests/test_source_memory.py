import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skill" / "source-to-memory" / "scripts" / "source_memory.py"
SPEC = importlib.util.spec_from_file_location("source_memory", SCRIPT)
SOURCE_MEMORY = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(SOURCE_MEMORY)


class SourceMemoryTests(unittest.TestCase):
    def make_catalog(self, directory: Path):
        source = directory / "source.pdf"
        source.write_bytes(b"test source identity only")
        catalog_path = directory / "source-memory.json"
        item = {
            "id": "manual-v1",
            "title": "Manual",
            "path": "source.pdf",
            "kind": "pdf",
            "sensitivity": "private",
            **SOURCE_MEMORY.fingerprint(source),
        }
        catalog = {
            "version": 1,
            "name": "Test memory",
            "root": ".",
            "updated": "2026-08-15",
            "sources": [item],
            "records": [{
                "id": "manual.approval",
                "title": "Approval flow",
                "aliases": ["승인 절차"],
                "tags": ["operations"],
                "summary": "Current approval sequence",
                "status": "verified",
                "sensitivity": "private",
                "updated": "2026-08-15",
                "pointers": [{
                    "source_id": "manual-v1",
                    "role": "source",
                    "locator": "p. 18, table 2",
                    "note": "Checked against original",
                }],
            }],
        }
        SOURCE_MEMORY.save_catalog(catalog_path, catalog)
        return catalog_path, source

    def test_valid_catalog_and_korean_alias_query(self):
        with tempfile.TemporaryDirectory() as temp:
            catalog_path, _ = self.make_catalog(Path(temp))
            catalog = SOURCE_MEMORY.load_catalog(catalog_path)
            self.assertEqual([], SOURCE_MEMORY.validate(catalog_path, catalog, True, False))
            results = SOURCE_MEMORY.ranked_records(catalog, "승인 절차", 5)
            self.assertEqual("manual.approval", results[0]["id"])

    def test_changed_fingerprint_is_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            catalog_path, source = self.make_catalog(Path(temp))
            source.write_bytes(b"changed")
            errors = SOURCE_MEMORY.validate(
                catalog_path, SOURCE_MEMORY.load_catalog(catalog_path), True, False
            )
            self.assertTrue(any("fingerprint changed" in error for error in errors))

    def test_refresh_write_marks_dependent_records_stale(self):
        with tempfile.TemporaryDirectory() as temp:
            catalog_path, source = self.make_catalog(Path(temp))
            source.write_bytes(b"changed")
            subprocess.run(
                [sys.executable, str(SCRIPT), "refresh", str(catalog_path), "--write"],
                check=True,
                capture_output=True,
                text=True,
            )
            catalog = SOURCE_MEMORY.load_catalog(catalog_path)
            self.assertEqual("stale", catalog["records"][0]["status"])
            self.assertIn("manual-v1", catalog["records"][0]["stale_reason"])
            self.assertEqual([], SOURCE_MEMORY.validate(catalog_path, catalog, True, False))

    def test_refresh_write_marks_missing_source_records_stale(self):
        with tempfile.TemporaryDirectory() as temp:
            catalog_path, source = self.make_catalog(Path(temp))
            source.unlink()
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "refresh", str(catalog_path), "--write"],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(1, result.returncode)
            catalog = SOURCE_MEMORY.load_catalog(catalog_path)
            self.assertEqual("stale", catalog["records"][0]["status"])
            self.assertIn("source missing", catalog["records"][0]["stale_reason"])

    def test_replacing_source_marks_dependent_records_stale(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            catalog_path, source = self.make_catalog(directory)
            replacement = directory / "replacement.pdf"
            replacement.write_bytes(b"new source identity")
            result = subprocess.run(
                [
                    sys.executable, str(SCRIPT), "add-source", str(catalog_path),
                    str(replacement), "--id", "manual-v1", "--title", "Manual v2",
                    "--kind", "pdf", "--sensitivity", "private", "--replace",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertIn("LOCKED", result.stderr)
            catalog = SOURCE_MEMORY.load_catalog(catalog_path)
            self.assertEqual("stale", catalog["records"][0]["status"])
            self.assertIn("source replaced", catalog["records"][0]["stale_reason"])

    def test_public_check_is_cross_platform_and_rejects_identifiers(self):
        with tempfile.TemporaryDirectory() as temp:
            catalog_path, _ = self.make_catalog(Path(temp))
            catalog = SOURCE_MEMORY.load_catalog(catalog_path)
            catalog["sources"][0]["sensitivity"] = "public"
            catalog["records"][0]["sensitivity"] = "public"
            catalog["records"][0]["summary"] = "Owner: learner@example.com"
            errors = SOURCE_MEMORY.validate(catalog_path, catalog, False, True)
            self.assertTrue(any("email-like identifier" in error for error in errors))
            catalog["records"][0]["summary"] = "Public routing record"
            catalog["records"][0]["pointers"][0]["locator"] = (
                "Original at C:\\Users\\alice\\private\\answer.pdf"
            )
            errors = SOURCE_MEMORY.validate(catalog_path, catalog, False, True)
            self.assertTrue(any("private absolute path" in error for error in errors))
            catalog["records"][0]["pointers"][0]["locator"] = "public-page-1"
            catalog["records"][0]["summary"] = (
                "Authorization: GHP_1234567890abcdefghijklmnop"
            )
            errors = SOURCE_MEMORY.validate(catalog_path, catalog, False, True)
            self.assertTrue(any("token-like value" in error for error in errors))

    def test_public_check_does_not_treat_https_url_as_local_path(self):
        issues = SOURCE_MEMORY.public_metadata_issues({
            "url": "https://example.org/resources/lesson-1",
            "relative": "../public-metadata/catalog.json",
        })
        self.assertFalse(any("absolute path" in issue for issue in issues))

    def test_ocr_payload_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            catalog_path, _ = self.make_catalog(Path(temp))
            catalog = SOURCE_MEMORY.load_catalog(catalog_path)
            catalog["records"][0]["ocr_text"] = "must not be stored"
            errors = SOURCE_MEMORY.validate(catalog_path, catalog, False, False)
            self.assertTrue(any("forbidden payload field" in error for error in errors))

    def test_verified_record_needs_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            catalog_path, _ = self.make_catalog(Path(temp))
            catalog = SOURCE_MEMORY.load_catalog(catalog_path)
            catalog["records"][0]["pointers"][0]["role"] = "note"
            errors = SOURCE_MEMORY.validate(catalog_path, catalog, False, False)
            self.assertTrue(any("verified without an evidence pointer" in error for error in errors))

    def test_bundle_excludes_nonverified_records_by_default(self):
        with tempfile.TemporaryDirectory() as temp:
            catalog_path, _ = self.make_catalog(Path(temp))
            catalog = SOURCE_MEMORY.load_catalog(catalog_path)
            stale = dict(catalog["records"][0])
            stale["id"] = "manual.stale"
            stale["status"] = "stale"
            catalog["records"].append(stale)
            SOURCE_MEMORY.save_catalog(catalog_path, catalog)

            def run(*arguments):
                return subprocess.run(
                    [sys.executable, str(SCRIPT), *map(str, arguments)],
                    check=True,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    env={**os.environ, "PYTHONIOENCODING": "ascii"},
                )

            default = json.loads(run("bundle", catalog_path, "approval").stdout)
            self.assertEqual(["manual.approval"], [item["id"] for item in default["records"]])
            history = json.loads(
                run("bundle", catalog_path, "approval", "--include-nonverified").stdout
            )
            self.assertEqual(
                {"manual.approval", "manual.stale"},
                {item["id"] for item in history["records"]},
            )

    def test_bundle_locks_verified_record_when_source_disappears(self):
        with tempfile.TemporaryDirectory() as temp:
            catalog_path, source = self.make_catalog(Path(temp))
            source.unlink()
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "bundle", str(catalog_path), "approval"],
                check=True,
                capture_output=True,
                text=True,
            )
            bundle = json.loads(result.stdout)
            self.assertEqual([], bundle["records"])
            self.assertEqual("manual.approval", bundle["locked_records"][0]["id"])

    def test_bundle_fails_closed_for_invalid_verified_record(self):
        with tempfile.TemporaryDirectory() as temp:
            catalog_path, _ = self.make_catalog(Path(temp))
            catalog = SOURCE_MEMORY.load_catalog(catalog_path)
            catalog["records"][0]["pointers"][0]["role"] = "note"
            SOURCE_MEMORY.save_catalog(catalog_path, catalog)
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "bundle", str(catalog_path), "approval"],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(2, result.returncode)
            self.assertIn("verified without an evidence pointer", result.stderr)

    def test_cli_full_cycle_without_ocr(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            source = directory / "guide.pdf"
            source.write_bytes(b"binary identity; no extraction")
            catalog = directory / "source-memory.json"

            def run(*arguments):
                return subprocess.run(
                    [sys.executable, str(SCRIPT), *map(str, arguments)],
                    check=True,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    env={**os.environ, "PYTHONIOENCODING": "ascii"},
                )

            run("init", catalog, "--name", "CLI memory", "--root", directory)
            run(
                "add-source", catalog, source, "--id", "guide-v1",
                "--title", "Guide", "--kind", "pdf", "--sensitivity", "private",
            )
            run(
                "add-record", catalog, "--id", "guide.fold", "--title", "Paper fold",
                "--summary", "Verified fold sequence", "--alias", "색종이 접기",
                "--status", "verified", "--sensitivity", "private",
                "--pointer", "guide-v1|source|p. 3, figure 1|Visual check",
            )
            self.assertIn("OK:", run("check", catalog).stdout)
            query = json.loads(run("query", catalog, "색종이 접기").stdout)
            self.assertEqual("guide.fold", query[0]["id"])
            bundle = json.loads(run("bundle", catalog, "색종이 접기").stdout)
            self.assertEqual([], SOURCE_MEMORY.forbidden_paths(bundle))
            self.assertEqual("p. 3, figure 1", bundle["records"][0]["pointers"][0]["locator"])

    def test_locate_uses_nearest_repository_catalog(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            catalog_dir = root / ".source-memory"
            catalog_dir.mkdir()
            catalog = catalog_dir / "source-memory.json"
            catalog.write_text("{}", encoding="utf-8")
            nested = root / "packages" / "app"
            nested.mkdir(parents=True)
            args = type("Args", (), {"start": str(nested)})()
            self.assertEqual(0, SOURCE_MEMORY.command_locate(args))


if __name__ == "__main__":
    unittest.main()
