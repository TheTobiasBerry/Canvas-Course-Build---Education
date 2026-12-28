"""Build two small item bank test files from Unit 9 practice questions.

Test A is QTI 2.1. Each question carries its TEKS code as a standards tag (LOM taxonPath).
Test B is QTI 1.2, the format of the course quizzes. TEKS codes appear in question titles only.
Instructure's public reader (the qti gem) reads standards only from 2.1 and explanations only from 1.2.
"""
import pathlib, re, zipfile
from quiz import parse, qti_zip, gid, e, LABEL

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "dist/item-bank-test"
NS = "http://www.imsglobal.org/xsd/imsqti_v2p1"
RP = "http://www.imsglobal.org/question/qti_v2p1/rptemplates/"
XSI = 'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'


def item21(q, ident):
    pts = 2 if q["kind"] in ("scr", "ms", "drop") else 1
    body, right, card, base = f"<p>{e(q['stem'])}</p>", [], "multiple", "directedPair"
    if q["kind"] in ("mc", "ms"):
        base, card = "identifier", "single" if q["kind"] == "mc" else "multiple"
        right = [f"C{i}" for i, (_, c) in enumerate(q["opts"]) if c]
        body += (f'<choiceInteraction responseIdentifier="RESPONSE" shuffle="true" maxChoices="{len(right)}">'
                 + "".join(f'<simpleChoice identifier="C{i}">{e(o)}</simpleChoice>' for i, (o, _) in enumerate(q["opts"])) + "</choiceInteraction>")
    elif q["kind"] == "drop":
        words = [(f"W{k}{i}", o, k if c else None) for k, v in q["blanks"].items() for i, (o, c) in enumerate(v)]
        words.sort(key=lambda w: w[1])
        right = [f"{w} G{k}" for w, _, k in words if k]
        body = ("<p>Choose the words that complete each sentence.</p>"
                '<gapMatchInteraction responseIdentifier="RESPONSE" shuffle="true">'
                + "".join(f'<gapText identifier="{w}" matchMax="1">{e(o)}</gapText>' for w, o, _ in words)
                + "<p>" + re.sub(r"\[(\w+)\]", r'<gap identifier="G\1"/>', e(q["stem"])) + "</p></gapMatchInteraction>")
    elif q["kind"] == "match":
        rights = sorted([r for _, r in q["pairs"]] + q["extra"])
        right = [f"L{i} R{rights.index(r)}" for i, (_, r) in enumerate(q["pairs"])]
        c = lambda p, xs: "<simpleMatchSet>" + "".join(f'<simpleAssociableChoice identifier="{p}{i}" matchMax="1">{e(x)}</simpleAssociableChoice>' for i, x in enumerate(xs)) + "</simpleMatchSet>"
        body += (f'<matchInteraction responseIdentifier="RESPONSE" shuffle="true" maxAssociations="{len(right)}">'
                 + c("L", [l for l, _ in q["pairs"]]) + c("R", rights) + "</matchInteraction>")
    else:
        card, base = "single", "string"
        body += '<extendedTextInteraction responseIdentifier="RESPONSE" expectedLines="5"/>'
    correct = "<correctResponse>" + "".join(f"<value>{v}</value>" for v in right) + "</correctResponse>" if right else ""
    mapping = "" if q["kind"] in ("mc", "scr") else ('<mapping defaultValue="0" lowerBound="0">'
        + "".join(f'<mapEntry mapKey="{v}" mappedValue="{pts / len(right):.4g}"/>' for v in right) + "</mapping>")
    proc = "" if q["kind"] == "scr" else f'<responseProcessing template="{RP}{"match_correct" if q["kind"] == "mc" else "map_response"}"/>'
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<assessmentItem xmlns="{NS}" {XSI} xsi:schemaLocation="{NS} http://www.imsglobal.org/xsd/qti/qtiv2p1/imsqti_v2p1.xsd" '
            f'identifier="{ident}" title="TEKS {q["teks"]}. {LABEL[q["kind"]]}" adaptive="false" timeDependent="false">'
            f'<responseDeclaration identifier="RESPONSE" cardinality="{card}" baseType="{base}">{correct}{mapping}</responseDeclaration>'
            f'<outcomeDeclaration identifier="SCORE" cardinality="single" baseType="float" normalMaximum="{pts}"/>'
            f"<itemBody>{body}</itemBody>{proc}</assessmentItem>")


def zip21(path, title, items, seed):
    files, res = {}, []
    s = lambda t: f"<imsmd:string>{e(t)}</imsmd:string>"
    for n, q in enumerate(items, 1):
        i = gid(seed, n, q["stem"]); f = f"items/{i}.xml"; files[f] = item21(q, i)
        res.append(f'<resource identifier="{i}" type="imsqti_item_xmlv2p1" href="{f}"><metadata><imsmd:lom><imsmd:classification><imsmd:taxonPath>'
                   f'<imsmd:source>{s("TEKS")}</imsmd:source><imsmd:taxon><imsmd:entry>{s("TEKS " + q["teks"])}</imsmd:entry></imsmd:taxon>'
                   f'</imsmd:taxonPath></imsmd:classification></imsmd:lom></metadata><file href="{f}"/></resource>')
    man = (f'<?xml version="1.0" encoding="UTF-8"?>\n<manifest identifier="{gid(seed, "m")}" xmlns="http://www.imsglobal.org/xsd/imscp_v1p1" '
           f'xmlns:imsmd="http://ltsc.ieee.org/xsd/LOM"><metadata><schema>QTIv2.1 Package</schema><schemaversion>1.0.0</schemaversion>'
           f'<imsmd:lom><imsmd:general><imsmd:title>{s(title)}</imsmd:title></imsmd:general></imsmd:lom></metadata><organizations/>'
           f'<resources>{"".join(res)}</resources></manifest>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, c in {"imsmanifest.xml": man, **files}.items():
            z.writestr(zipfile.ZipInfo(n, (2027, 1, 1, 0, 0, 0)), c)


if __name__ == "__main__":
    first = {}
    for q in parse(ROOT / "units/09-civil-rights/practice.txt"): first.setdefault(q["kind"], q)
    items = [first[k] for k in ("mc", "ms", "drop", "match", "scr")]
    OUT.mkdir(parents=True, exist_ok=True)
    zip21(OUT / "Item_Bank_Test_A_Tags.zip", "Item Bank Test A. TEKS tags", items, "bank-a")
    qti_zip(OUT / "Item_Bank_Test_B_Titles.zip", "Item Bank Test B. TEKS in titles", "Five Unit 9 practice questions.", items, "bank-b", True)
    print(*(f"{q['teks']:5} {LABEL[q['kind']]}" for q in items), sep="\n")
