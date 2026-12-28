# Project status

**Milestone.** All 11 units and the review module are built, illustrated, packaged and checked locally. The next step belongs in a Canvas sandbox.

| Unit | Deck and PDF | Photographs | Concept map | Five STAAR items with reasoning | Practice quiz | Secure test (private) | Canvas module |
|---|---|---|---|---|---|---|---|
| 8 | Approved, unchanged | Done | Done | Done | Done | Done | Built |
| 9, 10, 11 | Done | Done | Done | Done | Done | Done | Built |
| 1 to 7 | Done | Done | Done | Done | Done | Done | Built |
| Review, 8 sessions | n/a | n/a | n/a | n/a | Done | n/a | Built |

## Rebuild
Run from the repository root. Python needs python-pptx, lxml, beautifulsoup4, PyYAML and Pillow. LibreOffice and Playwright are also used.

1. `python3 build/deck.py units/01-*` and so on, for every unit except 08
2. `python3 build/concept_map.py units/*/`
3. `python3 build/package.py`
4. `python3 build/validate.py`

Teachers edit `deck.txt`, `concept-map.txt`, `practice.txt`, `staar.txt` and `review/sessions.txt`. The format is explained at the top of `build/source.py` and `build/quiz.py`. If Verdana is not installed, map it to DejaVu Sans before building so the PDF keeps the same line breaks.

## Tests run
Local only, with `build/validate.py`. XML parses. Every link and file resolves. Images have alt text. Headings are in order. Every TEKS audit placement appears in a deck. Every slide photograph has a file, a source record and reuse terms. No secure item or private text is in the package. Every slide was viewed as an image. All 54 Canvas pages fit a 390-pixel phone screen without sideways scrolling.

**Not tested.** Canvas import, Student View, New Quizzes migration, Canva upload of the ten new decks and the official TEKS text.

## Notes for the teacher
- Four short constructed response items have no public rationale. Their pages say that the sample answer is ours.
- Reasoning notes were written from the TEA rationales, not from the full released questions.
- New Quizzes has no exact match for some STAAR formats. The teacher guide lists what to set up by hand.
- Canva's connected upload tool does not accept PowerPoint files. Upload each deck in Canva by hand.

## Secure tests
Source and QTI files live in `private/`, which Git ignores. They are delivered to the teacher directly and cannot be recovered from this repository.

## Next action
Import `dist/America_in_Motion_Canvas_Course.imscc` into an empty Canvas sandbox course. Record what changes, starting with the practice quizzes in New Quizzes. Update this file with the results.
