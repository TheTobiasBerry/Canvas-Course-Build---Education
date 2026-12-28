"""Put the source slides from a text file into a deck, one before the last slide of each meeting.

Usage: python3 build/insert_sources.py units/NN-name sources.txt     The file uses '= N' lines, then deck.txt slide lines.
"""
import pathlib, re, sys
deck, new = pathlib.Path(sys.argv[1]) / "deck.txt", pathlib.Path(sys.argv[2]).read_text()
parts = re.split(r"(?m)^(?== \d)", deck.read_text())
add = {int(b.split("\n", 1)[0]): b.split("\n", 1)[1].strip() for b in re.split(r"(?m)^= ", new) if b.strip()}
out = [parts[0]]
for p in parts[1:]:
    n = int(re.match(r"= (\d+)", p)[1]); s = re.split(r"(?m)^(?=\* )", p)
    s = [x for x in s if not x.startswith("* source")]
    out.append("".join(s[:-1]) + add[n] + "\n" + s[-1])
deck.write_text("".join(out)); print(deck, len(add), "source slides")
