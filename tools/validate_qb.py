#!/usr/bin/env python3
"""Check every question bank in work/qb against the SOP (work/SOP.md, section 5).

Usage:  python3 tools/validate_qb.py [ROOT] [--only slug-substring]
Exit code 1 if any ERROR is found; WARN lines are things to look at, not blockers.
"""
import collections
import glob
import json
import os
import re
import sys

ROOT = next((a for a in sys.argv[1:] if not a.startswith("--")), ".")
ONLY = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""

# Paper shapes copied from the official 2019-2026 papers (work/analysis/*_format.md).
SHAPE = {
    ("prelims", "GS1"): dict(n=100, marks=200),
    ("prelims", "CSAT"): dict(n=80, marks=200),
    ("mains", "Essay"): dict(n=8, marks=250),
    ("mains", "GS1"): dict(n=20, marks=250),
    ("mains", "GS2"): dict(n=20, marks=250),
    ("mains", "GS3"): dict(n=20, marks=250),
    ("mains", "GS4"): dict(n=12, marks=250),
    # Optional: 8 questions x 50 printed (400), candidate answers Q1, Q5 and three more (250).
    ("mains", "GeoP1"): dict(n=8, marks=250, printed=400),
    ("mains", "GeoP2"): dict(n=8, marks=250, printed=400),
}
TOP_KEYS = ["exam", "paper", "set", "order", "title", "description", "code", "paper_title", "subtitle",
            "time", "max_marks", "instructions", "sections", "notes"]
CONF = {"high", "medium", "low"}
BAD_TAG = re.compile(r"\[(unverified|conflict|Wiki-only|bg — verify)\]", re.I)


def words(s):
    return set(re.findall(r"[a-z]{4,}", (s or "").lower()))


def qtext(q):
    return q.get("text") or " ".join(sp.get("text", "") for sp in q.get("subparts", []))


def idea(q):
    """Everything that makes a question's idea: topic, stem, sub-parts and options (stems alone are too generic)."""
    bits = [q.get("topic", ""), q.get("text", "")] + [sp.get("text", "") for sp in q.get("subparts", [])]
    bits += list((q.get("options") or {}).values())
    return words(" ".join(bits))


def check(path, errs, warns):
    slug = os.path.basename(path)[:-5]
    d = json.load(open(path, encoding="utf-8"))
    E = lambda m: errs.append(f"{slug}: {m}")
    W = lambda m: warns.append(f"{slug}: {m}")
    for k in TOP_KEYS:
        if k not in d:
            E(f"missing top-level key '{k}'")
    exam, paper = d.get("exam"), d.get("paper")
    qs = [q for s in d.get("sections", []) for q in s.get("questions", [])]
    shape = SHAPE.get((exam, paper))
    if not shape:
        W(f"unknown paper ({exam}, {paper}); counts not checked")
    else:
        if len(qs) != shape["n"]:
            E(f"{len(qs)} questions, expected {shape['n']}")
        if d.get("max_marks") != shape["marks"]:
            E(f"max_marks {d.get('max_marks')}, expected {shape['marks']}")
    nos = [q.get("no") for q in qs]
    if nos != list(range(1, len(qs) + 1)):
        E("question numbers are not 1..N in order")
    for q in qs:
        tag = f"Q{q.get('no')}"
        if not qtext(q).strip():
            E(f"{tag} has no text")
        if q.get("confidence") not in CONF:
            E(f"{tag} confidence '{q.get('confidence')}' not high/medium/low")
        if not q.get("topic"):
            E(f"{tag} has no topic")
        if not q.get("why"):
            W(f"{tag} has no 'why' (pattern + news hook)")
        blob = json.dumps(q, ensure_ascii=False)
        if BAD_TAG.search(blob):
            E(f"{tag} carries an unverified/conflict tag: {BAD_TAG.search(blob).group(0)}")
        if exam == "prelims":
            opts = q.get("options") or {}
            if sorted(opts) != ["a", "b", "c", "d"]:
                E(f"{tag} options must be exactly a-d")
            if q.get("answer") not in ("a", "b", "c", "d"):
                E(f"{tag} answer '{q.get('answer')}' not a-d")
            if not q.get("explanation"):
                E(f"{tag} has no explanation")
        else:
            if not q.get("answer_outline"):
                E(f"{tag} has no answer_outline")
            if paper not in ("Essay",) and not (q.get("marks") or q.get("subparts")):
                E(f"{tag} has no marks/subparts")
    if exam == "prelims" and qs:
        c = collections.Counter(q.get("answer") for q in qs)
        lo, hi = min(c.values()), max(c.values())
        if hi - lo > 0.1 * len(qs):
            W(f"answer key spread uneven {dict(c)} (aim for each letter within ±5% of 25%)")
    if exam == "mains" and shape and paper not in ("Essay",):
        tot = 0
        for q in qs:
            tot += float(q.get("marks") or 0) or sum(float(sp.get("marks") or 0) for sp in q.get("subparts", []))
        want = shape.get("printed", shape["marks"])
        if abs(tot - want) > 0.01:
            E(f"marks add up to {tot:g}, expected {want}")
    return d, qs


def main():
    errs, warns = [], []
    banks = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "work", "qb", "*.json"))):
        if ONLY and ONLY not in f:
            continue
        try:
            banks[os.path.basename(f)[:-5]] = check(f, errs, warns)
        except Exception as e:  # noqa: BLE001
            errs.append(f"{os.path.basename(f)}: cannot read ({e})")
    # Sets of the same paper must not repeat each other's ideas.
    by_paper = collections.defaultdict(list)
    for slug, (d, qs) in banks.items():
        by_paper[(d.get("exam"), d.get("paper"))].append((slug, qs))
    for key, sets in by_paper.items():
        if key == ("prelims", "CSAT"):
            continue  # CSAT items reuse templates (data sufficiency, RC stems); checked by hand instead
        items = [(slug, q.get("no"), idea(q)) for slug, qs in sets for q in qs]
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                if a[0] == b[0] or not a[2] or not b[2]:
                    continue
                jac = len(a[2] & b[2]) / len(a[2] | b[2])
                if jac >= 0.55:
                    warns.append(f"possible duplicate idea: {a[0]} Q{a[1]} ~ {b[0]} Q{b[1]} (word overlap {jac:.2f})")
    for m in errs:
        print("ERROR", m)
    for m in warns:
        print("WARN ", m)
    print(f"checked {len(banks)} banks: {len(errs)} errors, {len(warns)} warnings")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
