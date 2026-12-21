# WortWerk

[English](README.md) · **Deutsch**

[![CI](https://github.com/Sochjvmbcht/wortwerk/actions/workflows/ci.yml/badge.svg)](https://github.com/Sochjvmbcht/wortwerk/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

Ein kleiner Kommandozeilen-Trainer für deutsche Nomen, ganz ohne
Abhängigkeiten — gemacht für Lernende auf den Stufen A1–B1, die den Teil
des Deutschen üben wollen, der fast alle ins Stolpern bringt:
**der, die oder das?**

WortWerk enthält 101 Nomen aus dem Alltag (Artikel, Plural, englische
Bedeutung, GER-Stufe und ein Beispielsatz), fragt Artikel und
Übersetzungen ab und plant Wiederholungen mit einem
Leitner-Lernsystem (Spaced Repetition). Das Programm eignet sich für
allgemeines Üben auf den Stufen A1–B1 und für die Vorbereitung auf einen
Einstufungstest. WortWerk ist ein unabhängiges Lernprogramm und steht in
keiner Verbindung zu onSET oder einem anderen Prüfungsanbieter.

## Funktionen

- **Quizmodi** — Artikel (`der/die/das`), Übersetzung oder gemischt, mit
  Filter für die Stufen A1/A2/B1 und reproduzierbarem `--seed`
- **Leitner-Lernsystem** — fünf Fächer mit wachsenden
  Wiederholungsabständen, gespeichert in einer einfachen JSON-Datei, die
  du ansehen oder sichern kannst
- **Nachsichtige Antwortprüfung** — Groß- und Kleinschreibung,
  Leerzeichen und Umlaut-Umschreibungen (`Strasse` für `Straße`,
  `schoen` für `schön`) werden akzeptiert
- **Eigene Wörter** — eigene Vokabeln per CSV in eine Kartendatei
  importieren
- **Anki-Export** — ein Befehl erzeugt eine importierbare TSV-Datei
- **Keine Laufzeit-Abhängigkeiten** — nur die Standardbibliothek von
  Python 3.10+

## Installation

Direkt von GitHub installieren:

```bash
pip install git+https://github.com/Sochjvmbcht/wortwerk.git
```

Oder für die Entwicklung klonen und im bearbeitbaren Modus installieren:

```bash
git clone https://github.com/Sochjvmbcht/wortwerk.git
cd wortwerk
pip install -e .
```

## Verwendung

### Quiz spielen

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

Die Modi sind `article`, `translation` und `mixed`. Mit `--seed 7` wird
die Reihenfolge der Fragen reproduzierbar, und mit
`--answers "das;friend;der"` läuft eine nicht-interaktive Sitzung
(Antworten durch Semikolons getrennt).

### Mit Spaced Repetition wiederholen

```bash
wortwerk review --count 20
```

Karten, die du richtig beantwortest, wandern ins nächste Leitner-Fach
und kommen später zurück (nach 1, 3, 7, 14 und dann 30 Tagen); eine
falsche Antwort schickt die Karte zurück in Fach 1. Der Fortschritt wird
standardmäßig in `~/.wortwerk/state.json` gespeichert — mit
`--state path/to/state.json` kannst du einen anderen Ort wählen.

### Vokabeln durchsuchen

```bash
wortwerk words --level A2 --article die
wortwerk words --search bahn
```

```text
der Bahnhof (die Bahnhöfe) — train station [A1]
1 word(s).
```

### Statistik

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

Nach der ersten Wiederholung zeigt `stats` auch an, an wie vielen Tagen
in Folge du geübt hast. Sobald du in `review` eine Karte beantwortest,
zählt der Tag – auch bei einer falschen Antwort. Ein ganzer Tag ohne
Wiederholung unterbricht die Serie. Bei älteren Speicherständen bleiben
die Karten erhalten und die Serie beginnt mit der nächsten Wiederholung.

### Eigene Wörter hinzufügen

Erstelle eine CSV-Datei mit der Kopfzeile
`word,article,plural,meaning,level,example`:

```csv
word,article,plural,meaning,level,example
Prüfung,die,Prüfungen,exam,B1,Die Prüfung ist im Januar.
```

Importiere sie dann in eine Kartendatei und verwende diese überall:

```bash
wortwerk import-csv my-words.csv --deck my-deck.json
wortwerk quiz --deck my-deck.json
wortwerk words --deck my-deck.json --search Prüfung
```

Eigene Wörter ersetzen eingebaute Wörter mit derselben Schreibweise,
sodass du auch Einträge überschreiben kannst, mit denen du nicht
einverstanden bist.

### Nach Anki exportieren

```bash
wortwerk export-anki --level B1 --output wortwerk-b1.tsv
```

Importiere die TSV-Datei in Anki mit Tabulator als Feldtrennzeichen.
Jede Karte hat auf der Vorderseite das Nomen mit Artikel und Plural, auf
der Rückseite die Bedeutung und den Beispielsatz sowie die Tags
`wortwerk`, Stufe und Artikel.

## Entwicklung

```bash
pip install -e .
python -m unittest discover -s tests -v
```

Die Kernlogik (Antwortprüfung, Leitner-Planung, Laden der Karten) liegt
in `src/wortwerk/`, getrennt von der Kommandozeile, sodass sie leicht zu
testen und wiederzuverwenden ist.

## Roadmap

- Mehr Vokabeln, darunter Verben mit Konjugationen und trennbaren
  Präfixen
- Adjektivendungen und Kasus-Übungen (Nominativ / Akkusativ / Dativ)
- Beispiel-Audio zum Zuhören über Text-to-Speech-Anbindungen
- Import aus Anki-Kartensätzen, nicht nur Export
- Eine kleine Weboberfläche auf derselben Kernlogik

## Mitmachen

Fehlermeldungen, Vokabelvorschläge und Pull Requests sind willkommen —
siehe [CONTRIBUTING.md](CONTRIBUTING.md). Wenn du einen falschen Artikel
oder Plural findest, öffne bitte ein Vokabelvorschlag-Issue; Richtigkeit
ist wichtiger als Größe.

## Lizenz

[MIT](LICENSE) © 2026 Mohammad Sohail Shaik
