import io
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wortwerk.cli import main
from wortwerk.srs import ReviewState
from wortwerk.vocabulary import builtin_words


def run(argv):
    out = io.StringIO()
    code = main(argv, out=out, input_fn=lambda prompt: "")
    return code, out.getvalue()


class CliTests(unittest.TestCase):
    def test_words_lists_vocabulary(self):
        code, output = run(["words", "--level", "A1"])
        self.assertEqual(code, 0)
        self.assertIn("das Haus", output)
        self.assertIn("word(s).", output)

    def test_words_search(self):
        code, output = run(["words", "--search", "Bahnhof"])
        self.assertEqual(code, 0)
        self.assertIn("train station", output)

    def test_stats(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, output = run(["stats", "--state", str(Path(tmp) / "state.json")])
        self.assertEqual(code, 0)
        self.assertIn("Vocabulary:", output)
        self.assertIn("no reviews yet", output)

    def test_scripted_article_quiz(self):
        # Reproduce the CLI's deterministic selection to build correct answers.
        import random

        pool = builtin_words("A1")
        random.Random(7).shuffle(pool)
        selected = pool[:3]
        answers = ";".join(word.article for word in selected)
        code, output = run(
            ["quiz", "--mode", "article", "--level", "A1", "--count", "3",
             "--seed", "7", "--answers", answers]
        )
        self.assertEqual(code, 0)
        self.assertIn("Score: 3/3", output)

    def test_export_anki_to_stdout(self):
        code, output = run(["export-anki", "--level", "A1"])
        self.assertEqual(code, 0)
        self.assertIn("\t", output)
        self.assertIn("wortwerk", output)

    def test_import_csv_then_use_deck(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "words.csv"
            deck_path = Path(tmp) / "deck.json"
            csv_path.write_text(
                "word,article,plural,meaning,level,example\n"
                "Prüfung,die,Prüfungen,exam,B1,Die Prüfung ist im Januar.\n",
                encoding="utf-8",
            )
            code, output = run(["import-csv", str(csv_path), "--deck", str(deck_path)])
            self.assertEqual(code, 0)
            self.assertIn("Imported 1 new word(s)", output)
            # Re-importing the same file adds nothing.
            code, output = run(["import-csv", str(csv_path), "--deck", str(deck_path)])
            self.assertIn("Imported 0 new word(s)", output)
            code, output = run(["words", "--deck", str(deck_path), "--search", "Prüfung"])
            self.assertIn("die Prüfung", output)

    def test_review_crossing_midnight_counts_both_days(self):
        class Clock(date):
            today_value = date(2026, 12, 21)

            @classmethod
            def today(cls):
                return cls.today_value

        days = iter([date(2026, 12, 22), date(2026, 12, 23)])

        def answer(prompt):
            Clock.today_value = next(days)
            return "der"

        with tempfile.TemporaryDirectory() as tmp, patch("wortwerk.srs.date", Clock):
            state_path = Path(tmp) / "state.json"
            state = ReviewState()
            state.record(builtin_words()[0], True)
            state.save(state_path)
            code = main(
                ["review", "--count", "2", "--state", str(state_path)],
                out=io.StringIO(),
                input_fn=answer,
            )
            self.assertEqual(code, 0)
            loaded = ReviewState.load(state_path)
            self.assertEqual(loaded.summary()["streak"], 3)

    def test_review_persists_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            state_path = Path(tmp) / "state.json"
            code, output = run(
                ["review", "--count", "2", "--state", str(state_path),
                 "--answers", "der;house"]
            )
            self.assertEqual(code, 0)
            self.assertTrue(state_path.exists())
            self.assertIn("Score:", output)
            code, output = run(["stats", "--state", str(state_path)])
            self.assertEqual(code, 0)
            self.assertIn("Review streak: 1 day\n", output)


if __name__ == "__main__":
    unittest.main()
