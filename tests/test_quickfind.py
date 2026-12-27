import tempfile
import unittest
from pathlib import Path

from quickfind.cli import main
from quickfind.core import build_index, search, stats


class QuickFindTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name) / "files"
        (root / "docs").mkdir(parents=True)
        (root / "docs" / "report-2026.md").write_text(
            "Quarterly report: revenue grew fast this year.", encoding="utf-8")
        (root / "notes.txt").write_text(
            "remember to buy milk and eggs", encoding="utf-8")
        (root / "photo.jpg").write_bytes(b"\xff\xd8\xff binary")
        (root / ".git").mkdir()
        (root / ".git" / "hidden.txt").write_text("secret", encoding="utf-8")
        self.root = root
        self.db = Path(self.tmp.name) / "index.db"
        self.info = build_index(root, self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def test_index_counts_and_skips_git(self):
        self.assertEqual(self.info["files"], 3)
        self.assertEqual(self.info["text_files"], 2)

    def test_name_search(self):
        r = search(self.db, "report")
        self.assertEqual(r["total"], 1)
        self.assertEqual(r["hits"][0]["matched"], "name")
        self.assertIn("elapsed_ms", r)

    def test_content_search_with_snippet(self):
        r = search(self.db, "revenue", content=True)
        self.assertEqual(r["total"], 1)
        self.assertIn("revenue", r["hits"][0]["snippet"])

    def test_content_not_searched_by_default(self):
        self.assertEqual(search(self.db, "revenue")["total"], 0)

    def test_regex_search(self):
        r = search(self.db, r"report-\d{4}", regex=True)
        self.assertEqual(r["total"], 1)
        r2 = search(self.db, r"buy (milk|bread)", regex=True, content=True)
        self.assertEqual(r2["total"], 1)

    def test_case_insensitive(self):
        self.assertEqual(search(self.db, "REPORT")["total"], 1)

    def test_stats(self):
        s = stats(self.db)
        self.assertEqual(s["files"], 3)
        self.assertGreater(s["total_bytes"], 0)

    def test_empty_text_file_and_extensionless_text_counted(self):
        (self.root / "empty.txt").write_text("", encoding="utf-8")
        (self.root / "Makefile").write_text("build: all", encoding="utf-8")
        info = build_index(self.root, self.db)
        self.assertEqual(info["text_files"], 4)
        self.assertEqual(stats(self.db)["text_files"], 4)
        self.assertEqual(search(self.db, "build", content=True)["total"], 1)

    def test_missing_db_is_an_error_and_not_created(self):
        missing = Path(self.tmp.name) / "nope.db"
        with self.assertRaises(FileNotFoundError):
            search(missing, "report")
        with self.assertRaises(FileNotFoundError):
            stats(missing)
        self.assertFalse(missing.exists())

    def test_negative_limit_rejected(self):
        with self.assertRaises(ValueError):
            search(self.db, "report", limit=-1)

    def test_cli_errors_return_1_without_traceback(self):
        db = str(self.db)
        self.assertEqual(main(["--db", db, "search", "[", "--regex"]), 1)
        self.assertEqual(main(["--db", db, "search", ""]), 1)
        self.assertEqual(
            main(["--db", db, "index", str(Path(self.tmp.name) / "missing")]), 1)
        missing = str(Path(self.tmp.name) / "nope.db")
        self.assertEqual(main(["--db", missing, "search", "report"]), 1)

    def test_cli_roundtrip(self):
        db = str(Path(self.tmp.name) / "cli.db")
        self.assertEqual(main(["--db", db, "index", str(self.root)]), 0)
        self.assertEqual(main(["--db", db, "search", "notes"]), 0)
        self.assertEqual(main(["--db", db, "stats"]), 0)


if __name__ == "__main__":
    unittest.main()
