import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wortwerk.srs import BOX_INTERVALS, ReviewState
from wortwerk.vocabulary import builtin_words

TODAY = date(2026, 12, 21)


class LeitnerTests(unittest.TestCase):
    def setUp(self):
        self.word = builtin_words()[0]
        self.state = ReviewState()

    def test_correct_answer_promotes_and_schedules(self):
        card = self.state.record(self.word, correct=True, today=TODAY)
        self.assertEqual(card.box, 2)
        self.assertEqual(card.correct, 1)
        self.assertEqual(card.due, "2026-12-24")  # box 2 -> +3 days

    def test_promotion_caps_at_box_five(self):
        for _ in range(10):
            card = self.state.record(self.word, correct=True, today=TODAY)
        self.assertEqual(card.box, 5)
        self.assertEqual(card.due, "2027-01-20")  # box 5 -> +30 days

    def test_wrong_answer_demotes_to_box_one(self):
        self.state.record(self.word, correct=True, today=TODAY)
        self.state.record(self.word, correct=True, today=TODAY)
        card = self.state.record(self.word, correct=False, today=TODAY)
        self.assertEqual(card.box, 1)
        self.assertEqual(card.incorrect, 1)
        self.assertEqual(card.due, "2026-12-22")  # box 1 -> +1 day

    def test_intervals_increase_with_box(self):
        intervals = [BOX_INTERVALS[box] for box in sorted(BOX_INTERVALS)]
        self.assertEqual(intervals, sorted(intervals))


class StreakTests(unittest.TestCase):
    def test_counts_days_not_cards_or_correct_answers(self):
        state = ReviewState()
        first, second = builtin_words()[:2]
        self.assertEqual(state.summary(TODAY)["streak"], 0)
        state.record(first, False, date(2026, 12, 31))
        state.record(second, True, date(2026, 12, 31))
        self.assertEqual(state.summary(date(2027, 1, 1))["streak"], 1)

        loaded = ReviewState.from_dict(state.to_dict())
        loaded.record(first, False, date(2027, 1, 1))
        self.assertEqual(loaded.summary(date(2027, 1, 1))["streak"], 2)

    def test_missed_day_expires_streak_before_next_review(self):
        state = ReviewState()
        word = builtin_words()[0]
        state.record(word, True, TODAY)
        later = date(2026, 12, 23)
        self.assertEqual(state.summary(later)["streak"], 0)
        state.record(word, False, later)
        self.assertEqual(state.summary(later)["streak"], 1)

    def test_legacy_state_preserves_cards(self):
        word = builtin_words()[0]
        old = {"cards": {word.word: {"box": 2, "correct": 1, "last_reviewed": "2026-12-20"}}}
        state = ReviewState.from_dict(old)
        self.assertEqual(state.cards[word.word].box, 2)
        self.assertEqual(state.summary(TODAY)["correct"], 1)
        state.record(word, True, TODAY)
        self.assertEqual(state.summary(TODAY)["streak"], 1)


class DueSelectionTests(unittest.TestCase):
    def test_new_words_are_due(self):
        words = builtin_words("A1")[:3]
        due = ReviewState().due_words(words, today=TODAY)
        self.assertEqual({w.word for w in due}, {w.word for w in words})

    def test_future_card_is_not_due(self):
        words = builtin_words("A1")[:2]
        state = ReviewState()
        state.record(words[0], correct=True, today=TODAY)
        due = state.due_words(words, today=TODAY)
        self.assertEqual([w.word for w in due], [words[1].word])

    def test_limit_is_respected(self):
        due = ReviewState().due_words(builtin_words(), today=TODAY, limit=5)
        self.assertEqual(len(due), 5)


class PersistenceTests(unittest.TestCase):
    def test_round_trip_through_json_file(self):
        word = builtin_words()[0]
        state = ReviewState()
        state.record(word, correct=True, today=TODAY)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "state.json"
            state.save(path)
            loaded = ReviewState.load(path)
        self.assertEqual(loaded.cards[word.word].box, 2)
        self.assertEqual(loaded.cards[word.word].correct, 1)

    def test_missing_file_loads_empty_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = ReviewState.load(Path(tmp) / "nope.json")
        self.assertEqual(state.cards, {})

    def test_summary_counts(self):
        words = builtin_words("A1")[:2]
        state = ReviewState()
        state.record(words[0], correct=True, today=TODAY)
        state.record(words[1], correct=False, today=TODAY)
        summary = state.summary(today=TODAY)
        self.assertEqual(summary["tracked"], 2)
        self.assertEqual(summary["correct"], 1)
        self.assertEqual(summary["incorrect"], 1)
        self.assertEqual(summary["accuracy"], 0.5)


if __name__ == "__main__":
    unittest.main()
