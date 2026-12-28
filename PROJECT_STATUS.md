# Project status

**Milestone.** All 11 units have complete text, maps and assessments. Two source-dependent parts remain. They are photographs for ten decks and reasoning notes for the 55 STAAR items.

| Unit | Deck text and PDF | Photographs | Concept map | Five STAAR items | Practice quiz | Secure test (private) | Canvas module |
|---|---|---|---|---|---|---|---|
| 8 | Approved, unchanged | Done | Done | Table and links | Done | Done | Built |
| 9, 10, 11 | Done | Pending | Done | Table and links | Done | Done | Built |
| 1 to 7 | Done | Pending | Done | Table and links | Done | Done | Built |
| Review, 8 sessions | n/a | n/a | n/a | n/a | Done | n/a | Built |

## Rebuild
Run from the repository root. Python needs python-pptx, lxml, beautifulsoup4, PyYAML and Pillow. LibreOffice and Playwright are also used.

1. `python3 build/deck.py units/01-* units/02-*` and so on, for every unit except 08
2. `python3 build/concept_map.py units/*/`
3. `python3 build/package.py`
4. `python3 build/validate.py`

Teachers edit `deck.txt`, `concept-map.txt`, `practice.txt`, `staar.txt` and `review/sessions.txt`. The format is explained at the top of `build/source.py` and `build/quiz.py`.

## Tests run
Local only. XML parses, every link and file resolves, images have alt text, headings are in order, every TEKS audit placement appears in a deck, and no secure item or private text is in the package.

**Not tested.** Canvas import, Student View, New Quizzes migration, Canva upload of the ten new decks and the official TEKS text.

## Secure tests
Source and QTI files live in `private/`, which Git ignores. They are delivered to the teacher directly and are not recoverable from this repository.

## Next action
Get access to TEA and Library of Congress or Wikimedia Commons, then add photographs and STAAR reasoning notes.
