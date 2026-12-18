# UPSC Book

A static study site for UPSC Civil Services preparation. It combines past-question analysis, concept guides, current-affairs material, predicted question banks, and selected topper-answer examples.

## Stack

- Plain HTML, CSS, and browser JavaScript for the site; no frontend framework or Node build is needed.
- Python 3 and Python-Markdown build pages from the authored Markdown and JSON data.
- Vercel CLI is used for manual production deployment.

This content-heavy site benefits from remaining static: it has no server-side runtime or client-side framework to maintain.

## Build

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python tools/build_site.py .
```

The generated site is written to `site/` and is intentionally ignored by Git. The deployment helper copies it into `deploy/`, wraps the home page as a full HTML document, and invokes Vercel:

```bash
cd deploy && vercel link
cd .. && bash tools/deploy_vercel.sh
```

Run `python tools/validate_qb.py` to check the question-bank JSON before rebuilding.

## Project layout

| Path | Purpose |
|---|---|
| `work/docs/` | Authored guides and analysis pages |
| `work/qb/` | Question-bank source data |
| `work/qb_parts/` | Source parts used to assemble selected question banks |
| `work/questions/` | Structured past-question records |
| `work/toppers/` | Match, notes, and optimized page-image data used by the site |
| `tools/` | Site builder, content utilities, and deployment helper |
| `site/` | Generated output; create it with the build command |
| `deploy/` | Generated Vercel staging directory; link it locally before deploying |
| `prelims/`, `mains/` | Source manifests with official paper URLs |

Source PDFs, raw OCR intermediates, and raw video are not stored in Git. The manifests and source catalog retain URLs for the original material. The selected WebP answer-page images used by the site are retained under `work/toppers/img/` so the static build remains complete.

## Dependencies

Python-Markdown is the only dependency required to build the site. The optional OCR and topper-image workflows also rely on local command-line tools such as Poppler and Tesseract, and Python packages noted by those scripts.
