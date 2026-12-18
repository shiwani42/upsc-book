"""Render the pages of every topper answer that the site uses, as compact WebP images.

usage: python3 -I render_pages.py
reads  work/toppers/answers.json (+ work/toppers/notes/*.json, which may trim the page range)
writes work/toppers/img/<copy>/<page>.webp and work/toppers/pages.json {answer id: [[file, w, h], ...]}
"""
import glob, json, os, re, subprocess, tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PDF = f'{ROOT}/reference/topper_copies/pdf'
W = f'{ROOT}/work/toppers'
IMG = f'{W}/img'
WIDTH = 820

answers = json.load(open(f'{W}/answers.json'))
notes = {}
for f in glob.glob(f'{W}/notes/*.json'):
    for n in json.load(open(f)):
        notes[n['id']] = n


def short(pdf):
    m = re.match(r'(next|ins|forum)_(?:(\d{4})_)?(gs\d|essay)_(?:([\w-]+?)_)?(?:t(\d+)_)?air(\d+)_([a-z]+)', pdf)
    if not m:
        return re.sub(r'[^a-z0-9]+', '-', pdf.lower())[:40]
    src, yr, paper, pre, test, rank, name = m.groups()
    bits = [src, yr or '', paper, (pre or '') + (f't{test}' if test else ''), f'air{rank}', name]
    tail = pdf[:-4].rsplit('_', 1)[-1] if src == 'ins' else ''
    return '-'.join(b for b in bits + [re.sub(r'[^a-z0-9]', '', tail)[-6:]] if b)


pages_out = {}
todo = {}
for aid, a in answers.items():
    if not a.get('used_by'):
        continue
    n = notes.get(aid, {})
    if n.get('show') is False:
        continue
    pages = n.get('pages') or list(range(a['start'], a['end'] + 1))
    todo[aid] = (a['pdf'], pages)

for aid, (pdf, pages) in sorted(todo.items()):
    d = f'{IMG}/{short(pdf)}'
    os.makedirs(d, exist_ok=True)
    out = []
    for p in pages:
        f = f'{d}/{p}.webp'
        if not os.path.exists(f):
            with tempfile.TemporaryDirectory() as t:
                subprocess.run(['pdftoppm', '-r', '100', '-f', str(p), '-l', str(p), '-singlefile', '-jpeg',
                                '-jpegopt', 'quality=92', f'{PDF}/{pdf}', f'{t}/pg'], check=True,
                               stderr=subprocess.DEVNULL)
                im = Image.open(f'{t}/pg.jpg').convert('RGB')
                im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
                im.save(f, 'WEBP', quality=46, method=6)
        with Image.open(f) as im:
            out.append([os.path.relpath(f, IMG), im.width, im.height])
    pages_out[aid] = out

json.dump(pages_out, open(f'{W}/pages.json', 'w'), indent=0)
# drop page images that no answer uses any more (e.g. after notes trimmed a page range)
keep = {f for v in pages_out.values() for f, _, _ in v}
for f in glob.glob(f'{IMG}/*/*.webp'):
    if os.path.relpath(f, IMG) not in keep:
        os.remove(f)
for d in glob.glob(f'{IMG}/*/'):
    if not os.listdir(d):
        os.rmdir(d)
total = sum(os.path.getsize(f) for f in glob.glob(f'{IMG}/*/*.webp'))
print(f'{len(pages_out)} answers, {sum(len(v) for v in pages_out.values())} pages, {total / 1e6:.1f} MB')
