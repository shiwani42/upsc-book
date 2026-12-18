#!/usr/bin/env bash
# Rebuild site/ and push it to Vercel (https://upsc-2027-desk.vercel.app).
# index.html is built as a fragment for the Claude artifact; Vercel needs a full document.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
find deploy -mindepth 1 -maxdepth 1 ! -name .vercel ! -name .vercelignore ! -name .gitignore -exec rm -rf {} +
cp -r site/. deploy/
python3 - <<'PY'
p = "deploy/index.html"
s = open(p, encoding="utf-8").read()
if not s.lstrip().lower().startswith("<!doctype"):
    s = s.replace('<a id="top"></a>', '</head><body><a id="top"></a>', 1)
    s = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
         '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">' + s + '</body></html>')
    open(p, "w", encoding="utf-8").write(s)
PY
cd deploy && vercel deploy --prod --yes
