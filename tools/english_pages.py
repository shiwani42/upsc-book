#!/usr/bin/env python3
"""Join the English pages of one paper's per-page OCR into a single text file.
Usage: python3 -I tools/english_pages.py <page_txt_dir> <out.txt>"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_prelims import is_english
d, out = sys.argv[1], sys.argv[2]
files = sorted((f for f in os.listdir(d) if f.endswith(".txt")), key=lambda f: [int(x) for x in re.findall(r"\d+", f)[:2]])
n = 0
with open(out, "w", encoding="utf-8") as fh:
    for f in files:
        t = open(os.path.join(d, f), encoding="utf-8", errors="ignore").read()
        if is_english(t):
            n += 1
            fh.write(f"=== PAGE {int(re.findall(r'[0-9]+', f)[0])} (image: {os.path.join(d.replace('/p3/', '/img/'), f[:-4])}) ===\n{t}\n")
print(os.path.basename(out), n, "English pages")
