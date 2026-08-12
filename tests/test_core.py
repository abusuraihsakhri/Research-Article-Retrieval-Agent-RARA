import tempfile
import unittest
import gc
from pathlib import Path

from app.database import Database
from app.doi import normalize_doi, safe_doi_filename
from app.learning import StrategyLearner
from app.service import AgentService


class CoreTests(unittest.TestCase):
    def test_doi_normalization(self):
        self.assertEqual(
            normalize_doi("https://doi.org/10.1234/ABC.1."),
            "10.1234/ABC.1",
        )
        self.assertEqual(safe_doi_filename("10.1234/a/b"), "10.1234_a_b")
        with self.assertRaises(ValueError):
            normalize_doi("not a doi")

    def test_database_and_strategy_learning(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Database(Path(folder) / "agent.db")
            db.update_strategy("example.org", "oa_direct", True)
            db.update_strategy("example.org", "oa_direct", False)
            ranked = StrategyLearner(db).rank("example.org", ["oa_direct"])
            self.assertEqual(ranked, ["oa_direct"])
            self.assertEqual(db.stats()["total"], 0)
            del db
            gc.collect()

    def test_input_loader_deduplicates_and_skips_comments(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "dois.txt"
            path.write_text(
                "# comment\n10.1234/test\nhttps://doi.org/10.1234/test\n",
                encoding="utf-8",
            )
            service = AgentService(reuse_browser=False)
            self.assertEqual(service.load_input_file(path), [
                "10.1234/test", "https://doi.org/10.1234/test"
            ])
            self.assertEqual(service.normalize_unique(service.load_input_file(path)), ["10.1234/test"])


if __name__ == "__main__":
    unittest.main()
