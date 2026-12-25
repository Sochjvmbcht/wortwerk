# WortWerk

**English** · [Deutsch](README.de.md)

[![CI](https://github.com/Sochjvmbcht/wortwerk/actions/workflows/ci.yml/badge.svg)](https://github.com/Sochjvmbcht/wortwerk/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

A small, dependency-free command-line trainer for German nouns — built for
A1–B1 learners who want to drill the part of German that trips everyone up:
**der, die, or das?**

WortWerk ships with 101 everyday nouns (article, plural, English meaning,
CEFR level, and an example sentence), quizzes you on articles and
translations, and schedules reviews with a Leitner spaced-repetition system.
It is handy for general A1–B1 practice and for preparing for a placement
test. WortWerk is an independent study tool and is not affiliated with
onSET or any exam provider.

## Features

- **Quiz modes** — article (`der/die/das`), translation, or mixed, with an
  A1/A2/B1 level filter and a reproducible `--seed`
- **Leitner spaced repetition** — five boxes with growing review intervals,
  persisted to a plain JSON state file you can inspect or back up, with a
  consecutive-day review streak shown in `wortwerk stats`
- **Coloured feedback** — correct/wrong answers are green/red on a terminal;
  disable with `--no-color` or the `NO_COLOR` environment variable
- **Forgiving answer checking** — case, whitespace, and umlaut
  transliteration (`Strasse` for `Straße`, `schoen` for `schön`) are accepted
- **Your own words** — import custom vocabulary from CSV into a deck file
- **Anki export** — one command produces an importable TSV deck
- **Zero runtime dependencies** — Python 3.10+ standard library only

## Installation

Install directly from GitHub:

```bash
pip install git+https://github.com/Sochjvmbcht/wortwerk.git
```

Or clone and install in editable mode for development:

```bash
git clone https://github.com/Sochjvmbcht/wortwerk.git
cd wortwerk
pip install -e .
```

## Usage

### Quiz yourself

```bash
wortwerk quiz --mode mixed --level A1 --count 10
```

```text
1. ___ Wasser (water) — der, die or das? das
   ✓ Correct!
   Example: Ich trinke ein Glas Wasser.
2. die Freundin — what does it mean in English? friend
   ✓ Correct!
   Example: Meine Freundin lernt auch Deutsch.
3. ___ Name (name) — der, die or das? der
   ✓ Correct!
   Example: Wie ist Ihr Name?
Score: 3/3
```

Modes are `article`, `translation`, and `mixed`. Add `--seed 7` for a
reproducible question order, or `--answers "das;friend;der"` to run a
scripted, non-interactive session (answers are semicolon-separated).

On a terminal, feedback is coloured (green for correct, red for wrong).
Pass `--no-color` to `quiz` or `review`, or set the `NO_COLOR`
environment variable, to turn colours off — useful in plain terminals and
CI logs. Output is always plain when it is not a terminal (for example
when piped to a file).

### Review with spaced repetition

```bash
wortwerk review --count 20
```

Cards you answer correctly move to the next Leitner box and come back
later (1, 3, 7, 14, then 30 days); a wrong answer sends a card back to
box 1. Progress is stored in `~/.wortwerk/state.json` by default — use
`--state path/to/state.json` to keep it elsewhere. Reviewing on
consecutive days builds a streak (shown by `wortwerk stats`); missing a
day resets it.

### Browse and search vocabulary

```bash
wortwerk words --level A2 --article die
wortwerk words --search bahn
```

```text
der Bahnhof (die Bahnhöfe) — train station [A1]
1 word(s).
```

### Statistics

```bash
wortwerk stats
```

```text
Vocabulary: 101 words
  A1: 49
  A2: 26
  B1: 26
  Articles: der 36, die 41, das 24
Review state: no reviews yet — run `wortwerk review` to start.
```

After reviewing, `stats` also shows tracked/due cards, box distribution,
accuracy, and your current review streak in days.

### Add your own words

Create a CSV file with the header
`word,article,plural,meaning,level,example`:

```csv
word,article,plural,meaning,level,example
Prüfung,die,Prüfungen,exam,B1,Die Prüfung ist im Januar.
```

Then import it into a deck file and use that deck anywhere:

```bash
wortwerk import-csv my-words.csv --deck my-deck.json
wortwerk quiz --deck my-deck.json
wortwerk words --deck my-deck.json --search Prüfung
```

Custom words replace built-in words with the same spelling, so you can also
override entries you disagree with.

### Export to Anki

```bash
wortwerk export-anki --level B1 --output wortwerk-b1.tsv
```

Import the TSV into Anki with tab as the field separator. Each card has the
noun with article and plural on the front, the meaning and example sentence
on the back, and `wortwerk`, level, and article tags.

## Development

```bash
pip install -e .
python -m unittest discover -s tests -v
```

The core logic (answer checking, Leitner scheduling, deck loading) lives in
`src/wortwerk/` separate from the CLI, so it is easy to unit-test and reuse.

## Roadmap

- More vocabulary, including verbs with their conjugations and separable prefixes
- Adjective endings and case drills (Nominativ / Akkusativ / Dativ)
- Listening-friendly example audio via text-to-speech hooks
- Import from Anki decks, not just export
- A small web UI on top of the same core logic

## Contributing

Bug reports, vocabulary suggestions, and pull requests are welcome — see
[CONTRIBUTING.md](CONTRIBUTING.md). If you spot a wrong article or plural,
please open a vocabulary-suggestion issue; accuracy matters more than size.

## License

[MIT](LICENSE) © 2026 Mohammad Sohail Shaik
