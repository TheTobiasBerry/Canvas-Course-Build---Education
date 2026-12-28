"""Check question files for signs of weak items.

Reports choices that give themselves away by length or absolute wording, how many questions use evidence, missing
misconception notes and the spread of correct positions. Usage: python3 build/question_audit.py FILE ...
"""
import collections, re, sys
from quiz import parse
ABS = re.compile(r"\b(all|always|never|every|none|no one|completely|entirely)\b", re.I)


def audit(path, items=None):
    items = items or parse(path); bad, pos, longest, mcs = [], collections.Counter(), 0, 0
    for n, q in enumerate(items, 1):
        if q["kind"] not in ("mc", "ms"): continue
        right = [o for o, c in q["opts"] if c]; wrong = [o for o, c in q["opts"] if not c]
        w = lambda o: len(o)
        if q["kind"] == "mc":
            mcs += 1; pos["ABCD"[[c for _, c in q["opts"]].index(True)]] += 1; longest += w(right[0]) > max(map(w, wrong))
        if min(map(w, right)) > 1.35 * max(map(w, wrong)) and min(map(w, right)) > 25: bad.append(f"Q{n} correct choice is much longer")
        if max(map(w, right)) * 1.6 < min(map(w, wrong)): bad.append(f"Q{n} correct choice is much shorter")
        for o in wrong:
            if ABS.search(o) and not any(ABS.search(r) for r in right): bad.append(f"Q{n} absolute word in a wrong choice: {o}")
            if o not in q["notes"]: bad.append(f"Q{n} no note: {o}")
    ev = sum(bool(q["ev"]) for q in items)
    print(f"{path}: {len(items)} questions, {ev} with evidence, correct positions {dict(sorted(pos.items()))}, correct is longest in {longest} of {mcs}")
    for b in bad: print("   ", b)
    return bad


if __name__ == "__main__":
    sys.exit(bool(sum((audit(f) for f in sys.argv[1:]), [])))
