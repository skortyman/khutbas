#!/usr/bin/env python3
"""khutba_lint.py - check that every Qur'an verse and hadith in a delivery view
gets the full design treatment.

Rules (Omar, 2026-12-18):
A. Every Qur'an and hadith citation is a block with
  1. the Arabic text   (p.ar, real Arabic letters, no placeholder)
  2. the English       (p.quote-en or p.en)
  3. a citation link   (a.cite, not a.cite.inline, opening in a new tab)
inside one container: div.passage, or a card in ol.nafs.
B. Five dashed ritual dividers; the opening ayah first (warning).
C. The Sections menu has no Jalsa entry, no 'Opening' label, a dashed Concluding duas entry
(a.duas-link) and the tight spacing from _template/.

Usage:
  python3 tools/khutba_lint.py 53/index.html          # one khutba
  python3 tools/khutba_lint.py                         # every NN/index.html in the repo

Exit code 1 if any ERROR, so it can gate a publish. WARN lines don't fail.
Stdlib only, so it runs on the Mac and in the cloud.
"""
import re
import sys
from glob import glob
from html.parser import HTMLParser
from pathlib import Path

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "source", "track", "wbr"}
SCRIPTURE_HOST = re.compile(r"https?://(www\.)?(quran\.com|sunnah\.com)/", re.I)
ARABIC = re.compile(r"[\u0600-\u06FF]")
PLACEHOLDER = re.compile(r"VERIFIED ARABIC|Translation of the meaning\.|Surah S:A", re.I)
# a scripture reference typed in running text instead of a cited block
LOOSE_REF = re.compile(
    r"\b(Bukhari|Muslim|Tirmidhi|Nasa'?i|Abu Dawud|Ibn Majah|Ahmad)\s+\d+"
    r"|\b(Al|An|Ar|As|At|Az|Ad|Adh)-[A-Z][a-z']+\s+\d{1,3}:\d{1,3}"
)


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.parent = tag, parent
        self.attrs = dict(attrs)
        self.cls = set((self.attrs.get("class") or "").split())
        self.children, self.text = [], []
        self.line = 0

    def all_text(self):
        out = list(self.text)
        for c in self.children:
            out.append(c.all_text())
        return "".join(out)

    def walk(self):
        yield self
        for c in self.children:
            yield from c.walk()

    def ancestors(self):
        p = self.parent
        while p is not None:
            yield p
            p = p.parent


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root", [], None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        n.line = self.getpos()[0]
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        n.line = self.getpos()[0]
        self.cur.children.append(n)

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.text.append(data)


def container_of(node):
    for a in node.ancestors():
        if a.tag == "div" and "passage" in a.cls:
            return a
        if a.tag == "li" and a.parent is not None and "nafs" in a.parent.cls:
            return a
    return None


def lint(path):
    src = Path(path).read_text(encoding="utf-8")
    t = Tree()
    t.feed(src)
    main = next((n for n in t.root.walk() if n.tag == "main"), t.root)
    errors, warns = [], []

    def label(n):
        return f"{path}:{n.line}"

    # 1. every scripture link is a full block
    for a in main.walk():
        if a.tag != "a" or not SCRIPTURE_HOST.match(a.attrs.get("href", "")):
            continue
        if any("parking" in x.cls for x in a.ancestors()):
            continue
        ref = a.all_text().strip()[:60]
        if "cite" not in a.cls or "inline" in a.cls:
            errors.append(f"{label(a)}  inline citation, needs Arabic + English block: {ref}")
            continue
        if a.attrs.get("target") != "_blank":
            errors.append(f"{label(a)}  citation link must open in a new tab: {ref}")
        box = container_of(a)
        if box is None:
            errors.append(f"{label(a)}  citation outside a .passage block: {ref}")
            continue
        ar = [n for n in box.walk() if n.tag == "p" and "ar" in n.cls]
        en = [n for n in box.walk() if n.tag == "p" and ({"en", "quote-en", "what"} & n.cls)]
        if not ar or not any(ARABIC.search(n.all_text()) for n in ar):
            errors.append(f"{label(a)}  no Arabic text in the block: {ref}")
        if not en or not any(n.all_text().strip() for n in en):
            errors.append(f"{label(a)}  no English text in the block: {ref}")

    # 2. placeholders and empty Arabic
    for n in main.walk():
        if n.tag == "p" and "ar" in n.cls:
            txt = n.all_text()
            if PLACEHOLDER.search(txt) or not ARABIC.search(txt):
                errors.append(f"{label(n)}  Arabic placeholder or empty: {txt.strip()[:40]}")
        if n.tag == "a" and "cite" in n.cls and PLACEHOLDER.search(n.all_text()):
            errors.append(f"{label(n)}  citation placeholder: {n.all_text().strip()}")

    # 3. references typed in running text without a cited block (warn)
    for n in main.walk():
        if n.tag not in ("li", "p") or any(c.tag in ("li", "p") for c in n.children):
            continue
        if any(x.tag == "div" and "passage" in x.cls for x in n.ancestors()):
            continue
        if any("parking" in x.cls for x in n.ancestors()):
            continue
        own = "".join(n.text)
        m = LOOSE_REF.search(own)
        if m:
            warns.append(f"{label(n)}  reference in running text, make it a block if quoted: {m.group(0)}")

    # 4. passages with no citation (warn: fine for the standard dua blocks)
    for n in main.walk():
        if n.tag == "div" and "passage" in n.cls:
            if not any(c.tag == "a" and "cite" in c.cls for c in n.walk()):
                first = next((c.all_text().strip()[:30] for c in n.walk() if c.tag == "p"), "")
                warns.append(f"{label(n)}  passage without a citation link (ok for standard duas): {first}")

    # 5. Sections menu standard (Omar, 2026-12-18): no Jalsa entry, dashed Concluding duas entry
    nav = next((n for n in t.root.walk() if n.tag == "nav" and "jump" in n.cls), None)
    if nav is None:
        errors.append(f"{path}  no Sections menu (nav.jump)")
    else:
        for a in nav.walk():
            if a.tag == "a" and ("jalsa-link" in a.cls or a.attrs.get("href") == "#jalsa"):
                errors.append(f"{label(a)}  Sections menu must not list the Jalsa")
        if not any(a.tag == "a" and "duas-link" in a.cls for a in nav.walk()):
            errors.append(f"{path}  Sections menu: Concluding duas entry needs class duas-link")
    if 'content: "Opening' in src:
        errors.append(f"{path}  Sections menu: remove the 'Opening' label on the khutba group entries")
    if ".jump li { margin: 0; }" not in src:
        errors.append(f"{path}  Sections menu spacing: copy the jump-menu CSS block from _template/")

    # 6. look and feel (standard since khutba 15): five dashed ritual dividers
    markers = [n for n in main.walk() if n.tag == "div" and {"ritual", "marker"} <= n.cls]
    if len(markers) != 5:
        errors.append(f"{path}  expected 5 div.ritual.marker dividers (both openings, both conclusions, Concluding duas), found {len(markers)}")

    # 7. the thematic part opens with an ayah (Omar, 2026-11-27): warn, it's content
    first = next((n for n in main.walk() if n.tag == "section" and "arg" in n.cls), None)
    if first is not None:
        kids = [c for c in first.children if c.tag != "h2"]
        if not kids or not (kids[0].tag == "div" and "passage" in kids[0].cls
                            and any("quran.com" in (a.attrs.get("href") or "") for a in kids[0].walk() if a.tag == "a")):
            warns.append(f"{label(first)}  thematic part should open with an ayah block as its first line")

    return errors, warns


def main():
    repo = Path(__file__).resolve().parent.parent
    files = sys.argv[1:] or sorted(
        str(p.relative_to(repo)) for p in repo.glob("[0-9]*/index.html"))
    bad = 0
    for f in files:
        errs, warns = lint(f)
        status = "FAIL" if errs else "ok"
        print(f"{status:4}  {f}  ({len(errs)} errors, {len(warns)} warnings)")
        for e in errs:
            print("  ERROR", e)
        for w in warns:
            print("  WARN ", w)
        bad += bool(errs)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
