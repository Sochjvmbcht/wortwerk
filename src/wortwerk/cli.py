"""Command-line interface for WortWerk."""

from __future__ import annotations

import argparse
import os
import random
import sys
from collections import Counter
from pathlib import Path
from typing import Callable, Optional, Sequence, TextIO

from . import __version__
from .answers import check_article, check_translation
from .srs import ReviewState
from .vocabulary import (
    LEVELS,
    Word,
    anki_tsv,
    builtin_words,
    filter_words,
    load_deck_file,
    merge_decks,
    parse_csv_text,
    save_deck_file,
)

DEFAULT_STATE = Path.home() / ".wortwerk" / "state.json"
DEFAULT_DECK = Path("wortwerk-deck.json")

GREEN = "\033[32m"
RED = "\033[31m"
RESET = "\033[0m"


def _use_color(out: TextIO, no_color: bool = False) -> bool:
    """Colour only on a real terminal, unless --no-color or NO_COLOR says no.

    Follows https://no-color.org: the mere presence of NO_COLOR disables it.
    """
    if no_color or "NO_COLOR" in os.environ:
        return False
    isatty = getattr(out, "isatty", None)
    return bool(isatty and isatty())


def _colorize(text: str, code: str, enabled: bool) -> str:
    return f"{code}{text}{RESET}" if enabled else text


def _load_words(deck_path: Optional[str]) -> list[Word]:
    words = builtin_words()
    if deck_path:
        words = merge_decks(words, load_deck_file(Path(deck_path)))
    return words


def _scripted_answers(raw: Optional[str]) -> Optional[list[str]]:
    if raw is None:
        return None
    if raw == "":
        return []
    # Semicolons separate answers so translations may contain spaces.
    return [part.strip() for part in raw.split(";")]


def _ask(prompt: str, answers: Optional[list[str]], index: int, input_fn: Callable[[str], str]) -> Optional[str]:
    if answers is not None:
        return answers[index] if index < len(answers) else None
    try:
        return input_fn(prompt)
    except (EOFError, KeyboardInterrupt):
        return None


def _select(words: list[Word], count: int, seed: Optional[int]) -> list[Word]:
    pool = list(words)
    rng = random.Random(seed)
    rng.shuffle(pool)
    return pool[: max(0, count)]


def _run_questions(
    questions: list[tuple[Word, str]],
    answers: Optional[list[str]],
    out: TextIO,
    input_fn: Callable[[str], str],
    color: bool = False,
) -> list[tuple[Word, bool]]:
    """Ask (word, mode) questions; mode is 'article' or 'translation'."""

    results: list[tuple[Word, bool]] = []
    for index, (word, mode) in enumerate(questions, start=1):
        if mode == "article":
            prompt = f"{index}. ___ {word.word} ({word.meaning}) — der, die or das? "
        else:
            prompt = f"{index}. {word.with_article} — what does it mean in English? "
        answer = _ask(prompt, answers, index - 1, input_fn)
        if answer is None:
            print("Session stopped.", file=out)
            break
        if answers is not None:
            print(f"{prompt}{answer}", file=out)
        if mode == "article":
            correct = check_article(answer, word.article)
            expected = word.with_article
        else:
            correct = check_translation(answer, word.meaning)
            expected = word.meaning
        if correct:
            print(_colorize("   ✓ Correct!", GREEN, color), file=out)
        else:
            print(_colorize(f"   ✗ Not quite — correct answer: {expected}", RED, color), file=out)
        if word.example:
            print(f"   Example: {word.example}", file=out)
        results.append((word, correct))
    return results


def _score_line(results: list[tuple[Word, bool]], out: TextIO) -> None:
    if not results:
        print("No questions answered.", file=out)
        return
    correct = sum(1 for _, ok in results if ok)
    print(f"Score: {correct}/{len(results)}", file=out)


def cmd_quiz(args: argparse.Namespace, out: TextIO, input_fn: Callable[[str], str]) -> int:
    words = filter_words(_load_words(args.deck), level=args.level)
    if not words:
        print("No words match that level.", file=out)
        return 1
    selected = _select(words, args.count, args.seed)
    questions: list[tuple[Word, str]] = []
    for index, word in enumerate(selected):
        if args.mode == "mixed":
            mode = "article" if index % 2 == 0 else "translation"
        else:
            mode = args.mode
        questions.append((word, mode))
    results = _run_questions(
        questions, _scripted_answers(args.answers), out, input_fn,
        color=_use_color(out, args.no_color),
    )
    _score_line(results, out)
    return 0


def cmd_review(args: argparse.Namespace, out: TextIO, input_fn: Callable[[str], str]) -> int:
    words = filter_words(_load_words(args.deck), level=args.level)
    state_path = Path(args.state)
    state = ReviewState.load(state_path)
    due = state.due_words(words, limit=args.count)
    if not due:
        print("Nothing due for review today. Gut gemacht!", file=out)
        return 0
    print(f"{len(due)} card(s) due for review.", file=out)
    questions = [(word, "translation" if i % 2 else "article") for i, word in enumerate(due)]
    results = _run_questions(
        questions, _scripted_answers(args.answers), out, input_fn,
        color=_use_color(out, args.no_color),
    )
    for word, correct in results:
        card = state.record(word, correct)
        print(f"   {word.with_article}: box {card.box}, next due {card.due}", file=out)
    if results:
        state.save(state_path)
    _score_line(results, out)
    return 0


def cmd_stats(args: argparse.Namespace, out: TextIO, input_fn: Callable[[str], str]) -> int:
    words = _load_words(args.deck)
    by_level = Counter(word.level for word in words)
    by_article = Counter(word.article for word in words)
    print(f"Vocabulary: {len(words)} words", file=out)
    for level in LEVELS:
        print(f"  {level}: {by_level.get(level, 0)}", file=out)
    print(
        "  Articles: " + ", ".join(f"{a} {by_article.get(a, 0)}" for a in ("der", "die", "das")),
        file=out,
    )
    state = ReviewState.load(Path(args.state))
    summary = state.summary()
    if summary["tracked"]:
        accuracy = summary["accuracy"]
        accuracy_text = f"{accuracy:.0%}" if accuracy is not None else "n/a"
        boxes = summary["boxes"]
        print(f"Review state: {summary['tracked']} tracked, {summary['due']} due today", file=out)
        print(
            "  Boxes: " + ", ".join(f"box {box}: {count}" for box, count in boxes.items()),
            file=out,
        )
        print(
            f"  Answered: {summary['correct']} correct, {summary['incorrect']} incorrect "
            f"(accuracy {accuracy_text})",
            file=out,
        )
        streak = summary["streak"]
        print(f"  Review streak: {streak} day(s)", file=out)
    else:
        print("Review state: no reviews yet — run `wortwerk review` to start.", file=out)
    return 0


def cmd_export_anki(args: argparse.Namespace, out: TextIO, input_fn: Callable[[str], str]) -> int:
    words = filter_words(_load_words(args.deck), level=args.level)
    text = anki_tsv(words)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"Wrote {len(words)} cards to {args.output}", file=out)
    else:
        out.write(text)
    return 0


def cmd_import_csv(args: argparse.Namespace, out: TextIO, input_fn: Callable[[str], str]) -> int:
    source = Path(args.csv_file)
    imported = parse_csv_text(source.read_text(encoding="utf-8-sig"))
    deck_path = Path(args.deck)
    existing = load_deck_file(deck_path)
    known = {word.word.lower() for word in existing}
    added = [word for word in imported if word.word.lower() not in known]
    skipped = len(imported) - len(added)
    save_deck_file(deck_path, [*existing, *added])
    print(f"Imported {len(added)} new word(s) into {deck_path} ({skipped} duplicate(s) skipped).", file=out)
    return 0


def cmd_words(args: argparse.Namespace, out: TextIO, input_fn: Callable[[str], str]) -> int:
    words = filter_words(
        _load_words(args.deck), level=args.level, article=args.article, search=args.search
    )
    words.sort(key=lambda w: (w.level, w.word.lower()))
    for word in words:
        print(
            f"{word.with_article} (die {word.plural}) — {word.meaning} [{word.level}]",
            file=out,
        )
    print(f"{len(words)} word(s).", file=out)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wortwerk",
        description="Learn German nouns: articles, meanings, and spaced repetition.",
    )
    parser.add_argument("--version", action="version", version=f"wortwerk {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_deck(p: argparse.ArgumentParser) -> None:
        p.add_argument("--deck", help="custom deck JSON file to merge with the built-in words")

    def add_no_color(p: argparse.ArgumentParser) -> None:
        p.add_argument(
            "--no-color",
            action="store_true",
            help="disable coloured feedback (also disabled by the NO_COLOR env var)",
        )

    def add_level(p: argparse.ArgumentParser) -> None:
        p.add_argument("--level", choices=LEVELS, help="only use words at this CEFR level")

    quiz = sub.add_parser("quiz", help="quiz yourself on articles and meanings")
    quiz.add_argument("--mode", choices=("article", "translation", "mixed"), default="mixed")
    add_level(quiz)
    quiz.add_argument("--count", type=int, default=10, help="number of questions (default: 10)")
    quiz.add_argument("--seed", type=int, help="random seed for a reproducible question order")
    quiz.add_argument(
        "--answers",
        help="semicolon-separated answers for a non-interactive, scripted session",
    )
    add_deck(quiz)
    add_no_color(quiz)
    quiz.set_defaults(func=cmd_quiz)

    review = sub.add_parser("review", help="review due cards with Leitner spaced repetition")
    add_level(review)
    review.add_argument("--count", type=int, default=20, help="maximum cards to review (default: 20)")
    review.add_argument("--state", default=str(DEFAULT_STATE), help="review state JSON file")
    review.add_argument(
        "--answers",
        help="semicolon-separated answers for a non-interactive, scripted session",
    )
    add_deck(review)
    add_no_color(review)
    review.set_defaults(func=cmd_review)

    stats = sub.add_parser("stats", help="show vocabulary and review statistics")
    stats.add_argument("--state", default=str(DEFAULT_STATE), help="review state JSON file")
    add_deck(stats)
    stats.set_defaults(func=cmd_stats)

    export = sub.add_parser("export-anki", help="export vocabulary as Anki TSV")
    add_level(export)
    export.add_argument("--output", "-o", help="write to this file instead of stdout")
    add_deck(export)
    export.set_defaults(func=cmd_export_anki)

    importer = sub.add_parser("import-csv", help="add custom words from a CSV file to a deck")
    importer.add_argument("csv_file", help="CSV with header word,article,plural,meaning,level,example")
    importer.add_argument(
        "--deck",
        default=str(DEFAULT_DECK),
        help=f"deck JSON file to add to (default: {DEFAULT_DECK})",
    )
    importer.set_defaults(func=cmd_import_csv)

    words = sub.add_parser("words", help="list or search vocabulary")
    add_level(words)
    words.add_argument("--article", choices=("der", "die", "das"), help="only words with this article")
    words.add_argument("--search", help="search German word, meaning, and example")
    add_deck(words)
    words.set_defaults(func=cmd_words)

    return parser


def main(
    argv: Optional[Sequence[str]] = None,
    out: Optional[TextIO] = None,
    input_fn: Callable[[str], str] = input,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    stream = out if out is not None else sys.stdout
    try:
        return int(args.func(args, stream, input_fn))
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
