#!/usr/bin/env python3
"""Split OCR'd Prelims pages into question records.

Usage: python3 -I tools/parse_prelims.py <page_txt_dir> <year> <paper GS1|CSAT> <out.jsonl>
  <page_txt_dir> holds one tesseract .txt per page image (psm 3), named p-<page>-<n>.*.txt

Keeps English pages only (Hindi pages OCR as junk with eng-only tesseract).
Output records: exam, paper, year, qno, text, options{a..d}, pages, after (text following option d,
  e.g. the next CSAT passage or footer junk), parse_ok.
Anything it can't split cleanly is kept with parse_ok=false so a human/agent can fix it.
"""
import json
import os
import re
import sys

STOP = {"the", "of", "which", "following", "statements", "correct", "and", "is", "are",
        "given", "above", "select", "answer", "with", "reference", "consider", "in", "to",
        "only", "both", "neither", "nor", "india", "a", "an", "on", "for", "by", "that", "from"}


def is_english(text):
    words = re.findall(r"[A-Za-z]+", text)
    if len(words) < 30:
        return False
    hits = sum(1 for w in words if w.lower() in STOP)
    return hits / len(words) > 0.12


OPT = re.compile(r"^\s*[\(\[{]\s*([a-dA-D©eo])\s*[\)\]}]\s*(.*)$")
QST = re.compile(r"^\s*[*•]?\s*(\d{1,3})\s*[.,]\s*(.*)$")


def norm_opt(k):
    k = k.lower()
    return {"©": "c", "e": "c", "o": "a"}.get(k, k)


def main():
    pdir, year, paper, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
    maxq = 100 if paper == "GS1" else 80
    files = sorted((f for f in os.listdir(pdir) if f.endswith(".txt")),
                   key=lambda f: [int(x) for x in re.findall(r"\d+", f)[:2]])
    lines = []  # (page, line)
    for f in files:
        t = open(os.path.join(pdir, f), encoding="utf-8", errors="ignore").read()
        if not is_english(t):
            continue
        page = int(re.findall(r"\d+", f)[0])
        for ln in t.splitlines():
            lines.append((page, ln.rstrip()))

    qs = []
    cur = None
    expect = 1
    for page, ln in lines:
        m = QST.match(ln)
        if m and expect <= maxq:
            n = int(m.group(1))
            ready = cur is None or len(cur["opts"]) >= 3
            # a new question starts only after the current one has its options;
            # allow skipping up to 2 numbers OCR missed, but never for low numbers
            # that could be statement labels.
            if ((ready and n == expect)
                    or (n >= 10 and expect <= n <= expect + 10)
                    or (ready and 5 <= n < 10 and expect < n <= expect + 2)):
                cur = {"qno": n, "lines": [m.group(2)], "pages": {page}, "opts": {}, "optkey": None}
                qs.append(cur)
                expect = n + 1
                continue
        if cur is None:
            continue
        cur["pages"].add(page)
        om = OPT.match(ln)
        if om:
            k = norm_opt(om.group(1))
            if k in "abcd" and k not in cur["opts"]:
                cur["opts"][k] = om.group(2).strip()
                cur["optkey"] = k
                continue
        if cur["optkey"] and ln.strip() and len(cur["opts"]) < 4:
            cur["opts"][cur["optkey"]] += " " + ln.strip()
        elif cur["optkey"] and len(cur["opts"]) == 4:
            # trailing junk after option (d): footer codes, page marks; keep in raw only
            cur.setdefault("tail", []).append(ln)
        else:
            cur["lines"].append(ln)

    with open(out, "w", encoding="utf-8") as fh:
        for q in qs:
            text = re.sub(r"\n{3,}", "\n\n", "\n".join(q["lines"])).strip()
            rec = {"exam": "prelims", "paper": paper, "year": year, "qno": q["qno"],
                   "text": text, "options": q["opts"],
                   "pages": sorted(q["pages"]),
                   "after": "\n".join(q.get("tail", [])).strip()[:4000],
                   "parse_ok": len(q["opts"]) == 4 and len(text) > 15}
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    ok = sum(1 for q in qs if len(q["opts"]) == 4)
    missing = sorted(set(range(1, maxq + 1)) - {q["qno"] for q in qs})
    if missing:
        print(f"  missing qnos: {missing}")
    print(f"{year} {paper}: {len(qs)}/{maxq} questions found, {ok} with 4 options")


if __name__ == "__main__":
    main()
