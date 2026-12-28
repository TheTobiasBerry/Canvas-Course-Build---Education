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

**Not tested.** Canvas import, Student View, and New Quizzes migration.

**Canva.** On December 28, 2026, the ten new decks were imported into the teacher's Canva account as editable presentations. All ten slide counts match the PowerPoint files (265 slides). A visual check of 25 slides, at least two per deck, found the layout, fonts and photographs intact. The other 240 were not viewed in Canva. The existing Unit 8 Canva deck was not changed.

**Item bank test.** `build/item_bank.py` writes two files to `dist/item-bank-test/`. Both hold the same five Unit 9 practice questions. Test A (QTI 2.1) carries a TEKS tag on each question and has no explanations. Test B (QTI 1.2) keeps explanations and shows TEKS codes in titles only. Instructure's public QTI reader (`qti` gem 2.33.0) read both files, the 120 course questions and the 110 secure questions without errors. That is not a Canvas import. It is unknown whether Canvas turns the TEKS data into item bank tags. Next step for this work: import both files, check the Tags and Metadata field, then build the full banks in the format that works.

**STAAR item banks (private).** All obtainable released questions are in 11 unit banks: 880 questions from 2013, 2015 to 2019, 2021 to 2026, the practice test and the item sampler. The 2014 form was not found and no 2020 test was given. TEA questions and images stay in `private/` and go to the teacher directly. Set A (QTI 2.1) carries a TEKS tag on each question. Set B (QTI 1.2) carries explanations. Local checks: all XML parses, every picture resolves, no duplicate questions, and both sets were read by the `qti` gem with 880 items each. All 256 TEKS codes for 2023 to 2026 match TEA's answer keys. No bank has been imported into Canvas.

## Content gaps found on December 28, 2026
A check of the slide PDFs against the names in the official TEKS found these missing from every deck. The official codes themselves all have a lesson.
- 11.D multinational corporations (required wording)
- 23.A Billy Graham, Sandra Day O'Connor and Hillary Clinton (examples in the standard)
- 24.B Tin Pan Alley and the Beat Generation (examples)
- 14.B National Park System (example), 26.A computers (example), 31.A caucuses (example)
- 3.B entrepreneurship (example)

Adding these means editing the decks and importing the changed decks into Canva again.

## Notes for the teacher
- Four short constructed response items have no public rationale. Their pages say that the sample answer is ours.
- Reasoning notes were written from the TEA rationales, not from the full released questions.
- New Quizzes has no exact match for some STAAR formats. The teacher guide lists what to set up by hand.
- The Canva decks are copies. Later edits in Canva do not change the PowerPoint files or PDFs here, and rebuilt files do not update Canva. Keep Canva links out of this repository.

## Secure tests
Source and QTI files live in `private/`, which Git ignores. They are delivered to the teacher directly and cannot be recovered from this repository.

## Next action
Import `dist/America_in_Motion_Canvas_Course.imscc` into an empty Canvas sandbox course. Record what changes, starting with the practice quizzes in New Quizzes. Update this file with the results.
