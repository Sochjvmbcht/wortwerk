"""Leitner spaced-repetition logic, persisted as JSON."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable, Optional

from .vocabulary import Word

# Days to wait before a card in each box is due again.
BOX_INTERVALS: dict[int, int] = {1: 1, 2: 3, 3: 7, 4: 14, 5: 30}
MIN_BOX = 1
MAX_BOX = 5


@dataclass
class CardState:
    box: int = 1
    due: str = ""  # ISO date; empty means due immediately
    correct: int = 0
    incorrect: int = 0
    last_reviewed: Optional[str] = None

    def is_due(self, today: date) -> bool:
        if not self.due:
            return True
        return date.fromisoformat(self.due) <= today


@dataclass
class ReviewState:
    cards: dict[str, CardState] = field(default_factory=dict)
    last_review_day: Optional[date] = None
    streak: int = 0

    def current_streak(self, today: date) -> int:
        """A review yesterday still counts until today is over."""
        if self.last_review_day is None or (today - self.last_review_day).days not in (0, 1):
            return 0
        return self.streak

    def card_for(self, word: Word) -> CardState:
        return self.cards.setdefault(word.word, CardState())

    def record(self, word: Word, correct: bool, today: Optional[date] = None) -> CardState:
        """Promote on a correct answer, demote to box 1 on a wrong one."""

        today = today or date.today()
        card = self.card_for(word)
        if correct:
            card.box = min(MAX_BOX, card.box + 1)
            card.correct += 1
        else:
            card.box = MIN_BOX
            card.incorrect += 1
        card.due = (today + timedelta(days=BOX_INTERVALS[card.box])).isoformat()
        card.last_reviewed = today.isoformat()
        if self.last_review_day != today:
            self.streak = self.current_streak(today) + 1
            self.last_review_day = today
        return card

    def due_words(
        self,
        words: Iterable[Word],
        today: Optional[date] = None,
        limit: Optional[int] = None,
    ) -> list[Word]:
        """Words due today (including never-reviewed words), oldest first."""

        today = today or date.today()
        due: list[tuple[str, str, Word]] = []
        for word in words:
            card = self.cards.get(word.word)
            if card is None:
                due.append(("", word.word.lower(), word))
            elif card.is_due(today):
                due.append((card.due, word.word.lower(), word))
        due.sort(key=lambda item: (item[0], item[1]))
        selected = [word for _, _, word in due]
        return selected[:limit] if limit is not None else selected

    def summary(self, today: Optional[date] = None) -> dict[str, object]:
        today = today or date.today()
        boxes = {box: 0 for box in range(MIN_BOX, MAX_BOX + 1)}
        correct = incorrect = due = 0
        for card in self.cards.values():
            boxes[card.box] = boxes.get(card.box, 0) + 1
            correct += card.correct
            incorrect += card.incorrect
            if card.is_due(today):
                due += 1
        total = correct + incorrect
        return {
            "tracked": len(self.cards),
            "streak": self.current_streak(today),
            "due": due,
            "boxes": boxes,
            "correct": correct,
            "incorrect": incorrect,
            "accuracy": (correct / total) if total else None,
        }

    def to_dict(self) -> dict[str, object]:
        return {
            "cards": {name: asdict(card) for name, card in sorted(self.cards.items())},
            "last_review_day": self.last_review_day.isoformat() if self.last_review_day else None,
            "streak": self.streak,
        }

    @classmethod
    def from_dict(cls, data: object) -> "ReviewState":
        if not isinstance(data, dict) or not isinstance(data.get("cards", {}), dict):
            raise ValueError("state file must be a JSON object with a 'cards' object")
        cards: dict[str, CardState] = {}
        for name, raw in data.get("cards", {}).items():
            if not isinstance(raw, dict):
                raise ValueError(f"state for {name!r} must be an object")
            box = int(raw.get("box", 1))
            if not MIN_BOX <= box <= MAX_BOX:
                raise ValueError(f"state for {name!r} has invalid box {box}")
            cards[str(name)] = CardState(
                box=box,
                due=str(raw.get("due", "")),
                correct=int(raw.get("correct", 0)),
                incorrect=int(raw.get("incorrect", 0)),
                last_reviewed=raw.get("last_reviewed"),
            )
        last_day = data.get("last_review_day")
        return cls(
            cards=cards,
            last_review_day=date.fromisoformat(last_day) if last_day else None,
            streak=int(data.get("streak", 0)),
        )

    @classmethod
    def load(cls, path: Path) -> "ReviewState":
        if not path.exists():
            return cls()
        return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
