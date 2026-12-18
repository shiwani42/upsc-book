#!/usr/bin/env python3
"""Merge subject writers' parts into the two predicted Prelims GS1 papers.

Usage: python3 -I tools/assemble_prelims_gs1.py <project_root>
Reads  work/analysis/prelims_GS1_blueprint.json and work/qb_parts/prelims_gs1_*.jsonl
Writes work/qb/prelims-gs1-set-a.json and -set-b.json
"""
import collections
import glob
import json
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
W = os.path.join(ROOT, "work")

INSTRUCTIONS = [
    "IMMEDIATELY AFTER THE COMMENCEMENT OF THE EXAMINATION, YOU SHOULD CHECK THAT THIS TEST BOOKLET DOES *NOT* HAVE ANY UNPRINTED OR TORN OR MISSING PAGES OR ITEMS, ETC. IF SO, GET IT REPLACED BY A COMPLETE TEST BOOKLET.",
    "**Please note that it is the candidate's responsibility to encode and fill in the Roll Number and Test Booklet Series A, B, C or D carefully and without any omission or discrepancy at the appropriate places in the OMR Answer Sheet. Any omission/discrepancy will render the Answer Sheet liable for rejection.**",
    "You have to enter your Roll Number on the Test Booklet in the Box provided alongside. *DO NOT* write *anything else* on the Test Booklet.",
    "This Test Booklet contains **100** items (questions). Each item is printed both in **Hindi** and **English**. Each item comprises four responses (answers). You will select the response which you want to mark on the Answer Sheet. In case you feel that there is more than one correct response, mark the response which you consider the best. In any case, choose *ONLY ONE* response for each item.",
    "You have to mark all your responses *ONLY* on the separate Answer Sheet provided. See directions in the Answer Sheet.",
    "***All*** items carry equal marks.",
    "Before you proceed to mark in the Answer Sheet the response to various items in the Test Booklet, you have to fill in some particulars in the Answer Sheet as per instructions sent to you with your Admission Certificate.",
    "After you have completed filling in all your responses on the Answer Sheet and the examination has concluded, you should hand over to the Invigilator *only the Answer Sheet*. You are permitted to take away with you the Test Booklet.",
    "Sheets for rough work are appended in the Test Booklet at the end.",
    "**Penalty for wrong answers :** THERE WILL BE PENALTY FOR WRONG ANSWERS MARKED BY A CANDIDATE. (i) There are four alternatives for the answer to every question. For each question for which a wrong answer has been given by the candidate, **one-third** of the marks assigned to that question will be deducted as penalty. (ii) If a candidate gives more than one answer, it will be treated as a **wrong answer** even if one of the given answers happens to be correct and there will be same penalty as above to that question. (iii) If a question is left blank, i.e., no answer is given by the candidate, there will be **no penalty** for that question.",
]

DESC = {
    "A": "100 predicted MCQs following the 2026 format (coded statements return), with answer key, explanations and the reason each was predicted.",
    "B": "100 predicted MCQs hedged toward the 2023–25 format (more how-many and Statement-I/II), with answer key, explanations and rationale.",
}


def main():
    bp = json.load(open(os.path.join(W, "analysis", "prelims_GS1_blueprint.json"), encoding="utf-8"))
    slots = {(s["set"], int(s["qno"])): s for s in bp}
    got = {}
    for f in sorted(glob.glob(os.path.join(W, "qb_parts", "prelims_gs1_*.jsonl"))):
        for ln in open(f, encoding="utf-8"):
            ln = ln.strip()
            if not ln:
                continue
            q = json.loads(ln)
            got[(q["set"], int(q["no"]))] = q
    os.makedirs(os.path.join(W, "qb"), exist_ok=True)
    for st in ("A", "B"):
        qs, missing = [], []
        for n in range(1, 101):
            q = got.get((st, n))
            if q is None:
                missing.append(n)
                continue
            q = dict(q)
            q.pop("set", None)
            q["no"] = n
            qs.append(q)
        letters = collections.Counter(q.get("answer") for q in qs)
        conf = collections.Counter(q.get("confidence") for q in qs)
        notes = (
            f"**How this set was built.** Subject counts and question formats follow an 11-year analysis of every GS Paper I question from 2016 to 2026 "
            f"(see *Prelims GS Paper I: Patterns & Trends*). Topics combine the concepts UPSC keeps returning to with the strongest Prelims angles from news between Nov 2025 and Nov 2026. "
            f"Each question shows why it was chosen and how likely the idea is to appear ({conf.get('high', 0)} high, {conf.get('medium', 0)} medium, {conf.get('low', 0)} low).\n\n"
            f"**How to use it.** Sit it as a real paper: 2 hours, OMR-style, no notes. Score +2 for a right answer and −0.66 for a wrong one. Then open the explanations, "
            f"and for every miss note whether it was a knowledge gap, a misread statement, or a guess that should have been skipped.\n\n"
            f"Answer key spread: " + ", ".join(f"({k}) {letters.get(k, 0)}" for k in "abcd") + "."
        )
        doc = {
            "exam": "prelims", "paper": "GS1", "set": st, "order": 10 if st == "A" else 11,
            "title": f"Prelims 2027 · GS Paper I · Set {st}",
            "description": DESC[st],
            "code": f"PREDICTED SET {st} · CSE (P) 2027 · Test Booklet Series [A]",
            "paper_title": "General Studies Paper - I",
            "subtitle": "Civil Services (Preliminary) Examination, 2027 · Predicted paper",
            "time": "Two Hours", "max_marks": 200,
            "instructions": INSTRUCTIONS,
            "sections": [{"name": "", "questions": qs}],
            "notes": notes,
        }
        out = os.path.join(W, "qb", f"prelims-gs1-set-{st.lower()}.json")
        json.dump(doc, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"Set {st}: {len(qs)} questions, missing {missing if missing else 'none'}; answers {dict(letters)}")
    extra = sorted(set(got) - set(slots))
    if extra:
        print("parts not in blueprint:", extra)


if __name__ == "__main__":
    main()
