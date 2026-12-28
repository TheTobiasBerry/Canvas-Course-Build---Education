# Project status

**Milestone.** All 11 units and the review module are built, packaged and imported into a working copy of Canvas. The next step is an import into the school's Canvas, mainly to check New Quizzes.

## Revision, December 28, 2026
An outside review asked for harder questions, more sources, fuller lessons and a real Canvas test.

- **Questions.** All 120 practice and review questions and all 110 secure questions were rewritten. Each wrong choice in a multiple choice or multiselect question names a possible mix-up. Of the unit practice questions, 49 of 88 use an excerpt, cartoon, chart or table. Of the secure questions, 62 of 110 do. Some practice questions stay simple on purpose, because recall helps students learn.
- **Lessons.** Each meeting in ten units has a new source slide, 53 in all. Unit 8 keeps its approved 40 slides, so its eight source readings are on its lesson plan page. All 61 meetings have a 45-minute plan with activities and sample answers. The minutes are planned and have not been tried with a class.
- **Canvas.** See Tests run.

| Unit | Deck and PDF | Photographs | Concept map | Five STAAR items with reasoning | Practice quiz | Secure test (private) | Canvas module |
|---|---|---|---|---|---|---|---|
| 8 | Approved, unchanged | Done | Done | Done | Done | Done | Built |
| 9, 10, 11 | Done | Done | Done | Done | Done | Done | Built |
| 1 to 7 | Done | Done | Done | Done | Done | Done | Built |
| Review, 8 sessions | n/a | n/a | n/a | n/a | Done | n/a | Built |

## Rebuild
Run from the repository root. Python needs python-pptx, lxml, beautifulsoup4, PyYAML and Pillow. LibreOffice and Playwright are also used.

1. `python3 build/charts.py` draws the charts in `charts.yaml` files
2. `python3 build/deck.py units/01-*` and so on, for every unit except 08
3. `python3 build/concept_map.py units/*/`
4. `python3 build/package.py`
5. `python3 build/validate.py`
6. `python3 build/question_audit.py units/*/practice.txt` flags choices that give themselves away

Teachers edit `deck.txt`, `lesson-plans.txt`, `concept-map.txt`, `practice.txt`, `staar.txt` and `review/sessions.txt`. The format is explained at the top of `build/source.py` and `build/quiz.py`. If Verdana is not installed, map it to DejaVu Sans before building so the PDF keeps the same line breaks.

## Tests run
**Canvas import, December 28, 2026.** The package was imported into the open-source version of Canvas on a private test machine. This is not the school's Canvas.

- The import finished with no errors or warnings. It created 13 modules in the right order, 65 pages, 70 files and 19 practice quizzes. Only the homepage was published.
- Every page link, file link, module link and quiz image resolved.
- All 120 practice questions kept their answers, points and explanations.
- All 11 secure tests imported with 10 questions and 13 points each, one attempt, and unpublished.
- A test student opened the homepage, Modules, and three Unit 8 pages on a computer and at iPhone size. No page scrolled sideways. PDFs downloaded.
- The student took and submitted the Unit 2 practice quiz and the Unit 2 secure test. Canvas scored both. The practice quiz showed explanations. The secure test hid the correct answers.
- The student could not open the teacher pages.
- Canvas needs Instructure's QTI Migration Tool to import quizzes. The test machine first lacked it, and no quizzes appeared until it was added. If quizzes are missing after an import, ask the Canvas administrator about this tool.

**Local checks.** `build/validate.py` passes. XML parses. Every link and file resolves. Images have alt text. Headings are in order. Every TEKS audit placement appears in a deck. No secure item or private text is in the package. All new source slides and charts were viewed as images.

**Not tested.** The school's own Canvas, the Canvas phone app, a screen reader, and New Quizzes. New Quizzes is not part of open-source Canvas. These tests used Classic Quizzes.

**Canva.** On December 28, 2026, the ten updated decks were imported into the teacher's Canva account as editable presentations. All ten slide counts match the PowerPoint files (318 slides, including the 53 source slides). A visual check of 21 source slides, at least two per deck, found the layout, fonts and pictures intact. The other 297 were not viewed in this Canva import. The ten earlier copies were moved into one Canva folder for the teacher to delete. The existing Unit 8 Canva deck was not changed.

**Item bank test.** `build/item_bank.py` writes two files to `dist/item-bank-test/`. Both hold the same five Unit 9 practice questions. Test A (QTI 2.1) carries a TEKS tag on each question and has no explanations. Test B (QTI 1.2) keeps explanations and shows TEKS codes in titles only. Instructure's public QTI reader (`qti` gem 2.33.0) read both files, the 120 course questions and the 110 secure questions without errors. That is not a Canvas import. It is unknown whether Canvas turns the TEKS data into item bank tags. Next step for this work: import both files, check the Tags and Metadata field, then build the full banks in the format that works.

**STAAR item banks (private).** All obtainable released questions are in 11 unit banks: 880 questions from 2013, 2015 to 2019, 2021 to 2026, the practice test and the item sampler. The 2014 form was not found and no 2020 test was given. TEA questions and images stay in `private/` and go to the teacher directly. Set A (QTI 2.1) carries a TEKS tag on each question. Set B (QTI 1.2) carries explanations. Local checks: all XML parses, every picture resolves, no duplicate questions, and both sets were read by the `qti` gem with 880 items each. All 256 TEKS codes for 2023 to 2026 match TEA's answer keys. All 11 Set B banks were imported into the open-source Canvas test machine. All 880 questions and every picture arrived. Two Set A units were tested. Their pictures arrived, but a word bank question did not convert. New Quizzes item banks and TEKS tags remain untested.

## Content gaps found on December 28, 2026
A check of the slide PDFs against the names in the official TEKS found these missing from every deck. The official codes themselves all have a lesson.
- 11.D multinational corporations (required wording)
- 23.A Billy Graham, Sandra Day O'Connor and Hillary Clinton (examples in the standard)
- 24.B Tin Pan Alley and the Beat Generation (examples)
- 14.B National Park System (example), 26.A computers (example), 31.A caucuses (example)
- 3.B entrepreneurship (example)

The teacher decided not to add these.

## Notes for the teacher
- Four short constructed response items have no public rationale. Their pages say that the sample answer is ours.
- Reasoning notes were written from the TEA rationales, not from the full released questions.
- New Quizzes has no exact match for some STAAR formats. The teacher guide lists what to set up by hand.
- The Canva decks are copies. Later edits in Canva do not change the PowerPoint files or PDFs here, and rebuilt files do not update Canva. Keep Canva links out of this repository.

## Secure tests
Source and QTI files live in `private/`, which Git ignores. They are delivered to the teacher directly and cannot be recovered from this repository.

## Next action
Import `dist/America_in_Motion_Canvas_Course.imscc` into an empty sandbox course in the school’s Canvas. Migrate one practice quiz to New Quizzes and compare it with the original. Record the results here.
