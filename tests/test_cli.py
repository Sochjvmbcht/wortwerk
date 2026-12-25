import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wortwerk.cli import main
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


if __name__ == "__main__":
    unittest.main()


class ColourTests(unittest.TestCase):
    def _tty_run(self, argv, env=None):
        import os
        from unittest import mock
        class Tty(io.StringIO):
            def isatty(self):
                return True
        out = Tty()
        with mock.patch.dict(os.environ, env or {}, clear=False):
            if env is None:
                os.environ.pop("NO_COLOR", None)
            code = main(argv, out=out, input_fn=lambda prompt: "")
        return code, out.getvalue()

    def _quiz_argv(self, extra=()):
        return ["quiz", "--mode", "article", "--level", "A1", "--count", "1",
                "--seed", "7", "--answers", "der", *extra]

    def test_colour_on_tty_by_default(self):
        code, output = self._tty_run(self._quiz_argv())
        self.assertEqual(code, 0)
        self.assertIn("\033[", output)

    def test_no_color_flag_disables_colour(self):
        code, output = self._tty_run(self._quiz_argv(["--no-color"]))
        self.assertEqual(code, 0)
        self.assertNotIn("\033[", output)

    def test_no_color_env_disables_colour(self):
        code, output = self._tty_run(self._quiz_argv(), env={"NO_COLOR": "1"})
        self.assertEqual(code, 0)
        self.assertNotIn("\033[", output)

    def test_plain_output_when_not_a_tty(self):
        code, output = run(self._quiz_argv())
        self.assertEqual(code, 0)
        self.assertNotIn("\033[", output)

    def test_stats_shows_review_streak(self):
        with tempfile.TemporaryDirectory() as tmp:
            state_path = Path(tmp) / "state.json"
            run(["review", "--count", "1", "--state", str(state_path), "--answers", "der"])
            code, output = run(["stats", "--state", str(state_path)])
        self.assertEqual(code, 0)
        self.assertIn("Review streak: 1 day(s)", output)
