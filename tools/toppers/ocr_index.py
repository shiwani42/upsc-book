"""OCR the printed question header on each page of topper answer-copy PDFs.

usage: python3 -I ocr_index.py PDF_DIR OUT_DIR [--only substr]
Writes OUT_DIR/<pdf stem>.json: {"pages": N, "heads": [{"page": p, "text": "..."}]}
Only the top 32% of each page is OCR'd (the QCA booklet prints the question there).
"""
import json, os, subprocess, sys, tempfile

from PIL import Image

pdf_dir, out_dir = sys.argv[1], sys.argv[2]
only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else ''
os.makedirs(out_dir, exist_ok=True)


def pages(pdf):
    out = subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if line.startswith('Pages:'):
            return int(line.split()[1])
    return 0


def ocr_top(pdf, p, tmp):
    base = os.path.join(tmp, 'pg')
    subprocess.run(['pdftoppm', '-r', '110', '-gray', '-f', str(p), '-l', str(p),
                    '-singlefile', '-png', pdf, base], check=True,
                   stderr=subprocess.DEVNULL)
    im = Image.open(base + '.png')
    w, h = im.size
    im.crop((0, 0, w, int(h * 0.32))).save(base + '_top.png')
    r = subprocess.run(['tesseract', base + '_top.png', '-', '--psm', '6', '-l', 'eng'],
                       capture_output=True, text=True)
    return r.stdout


for fn in sorted(os.listdir(pdf_dir)):
    if not fn.endswith('.pdf') or only not in fn:
        continue
    pdf = os.path.join(pdf_dir, fn)
    out = os.path.join(out_dir, fn[:-4] + '.json')
    if os.path.exists(out) or os.path.getsize(pdf) < 50000:
        continue
    n = pages(pdf)
    heads = []
    with tempfile.TemporaryDirectory() as tmp:
        for p in range(1, n + 1):
            try:
                heads.append({'page': p, 'text': ocr_top(pdf, p, tmp)})
            except Exception as e:  # noqa
                heads.append({'page': p, 'text': '', 'err': str(e)})
    json.dump({'pdf': fn, 'pages': n, 'heads': heads}, open(out, 'w'), ensure_ascii=False)
    print('ok', fn, n, flush=True)
