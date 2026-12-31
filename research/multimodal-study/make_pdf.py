"""Convert PAPER.md to a clean, paper-style PDF (PAPER.pdf, in this folder).

Markdown -> HTML (tables, fenced code) -> styled HTML -> PDF via xhtml2pdf. A Unicode TTF is registered so
symbols used in the paper (delta, arrows, >=, checks) render instead of boxes.
"""
import re
import sys
from pathlib import Path

import markdown
from xhtml2pdf import pisa

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "PAPER.md"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else SRC.with_suffix(".pdf")

# Map a few symbols to safe equivalents in case the font lacks them (keeps the PDF clean regardless).
SUBS = {"✓": "yes", "✗": "no", "≈": "~", "≥": ">=", "≤": "<=", "−": "-", "–": "-", "—": "--",
        "’": "'", "“": '"', "”": '"', "×": "x", "≠": "!="}

CSS = """
@page { size: a4; margin: 1.8cm 1.9cm; }
@font-face { font-family: 'Body'; src: url('C:/Windows/Fonts/arial.ttf'); }
@font-face { font-family: 'Body'; src: url('C:/Windows/Fonts/arialbd.ttf'); font-weight: bold; }
@font-face { font-family: 'Body'; src: url('C:/Windows/Fonts/ariali.ttf'); font-style: italic; }
@font-face { font-family: 'Mono'; src: url('C:/Windows/Fonts/consola.ttf'); }
/* xhtml2pdf forces built-in 'Courier' for code/pre; redefine it as Consolas (full glyph coverage). */
@font-face { font-family: 'Courier'; src: url('C:/Windows/Fonts/consola.ttf'); }
body { font-family: 'Body'; font-size: 9.3pt; line-height: 1.38; color: #111; }
h1 { font-size: 17pt; color: #0d3b66; margin: 0 0 2pt 0; }
h2 { font-size: 12.5pt; color: #0d3b66; border-bottom: 1px solid #9bb4cc; padding-bottom: 2pt;
     margin: 14pt 0 5pt 0; }
h3 { font-size: 10.5pt; color: #1b3a5b; margin: 10pt 0 3pt 0; }
p { margin: 4pt 0; text-align: justify; }
em { font-style: italic; }
code, pre { font-family: 'Mono', 'Body'; font-size: 8.4pt; background: #f2f4f7; }
pre { padding: 5pt; border: 1px solid #dde3ea; }
table { width: 100%; margin: 6pt 0; font-size: 8.4pt; }
th, td { border: 0.6pt solid #99a; padding: 2.4pt 4pt; text-align: left; }
th { background: #e8eef5; color: #0d3b66; }
blockquote { border-left: 2.5pt solid #0d3b66; margin: 6pt 0; padding: 2pt 8pt; background: #f5f8fb; }
li { margin: 1.5pt 0; }
a { color: #0d3b66; }
"""


def main():
    md = SRC.read_text(encoding="utf-8")
    for k, v in SUBS.items():
        md = md.replace(k, v)
    html_body = markdown.markdown(md, extensions=["tables", "fenced_code", "sane_lists"])
    # xhtml2pdf forces the built-in Courier for <code>/<pre>, which lacks the Greek delta; body text (Arial)
    # renders it fine. Swap the delta to 'd' only inside code spans so no glyph box appears.
    html_body = re.sub(r"(<code>|<pre[^>]*>)(.*?)(</code>|</pre>)",
                       lambda m: m.group(1) + m.group(2).replace("\u0394", "d") + m.group(3),
                       html_body, flags=re.DOTALL)
    # xhtml2pdf draws <ul> bullets in a built-in font that lacks U+2022, printing a box. Render each
    # unordered-list item as a dash-prefixed line in the body font instead (ordered lists keep their numbers).
    def _bullets(m):
        items = re.findall(r"<li>(.*?)</li>", m.group(1), flags=re.DOTALL)
        return "".join(f'<p style="margin:2pt 0 2pt 12pt;">\u2013\u00a0\u00a0{it.strip()}</p>' for it in items)
    html_body = re.sub(r"<ul>(.*?)</ul>", _bullets, html_body, flags=re.DOTALL)
    html = f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{html_body}</body></html>"
    with open(OUT, "wb") as f:
        result = pisa.CreatePDF(html, dest=f, encoding="utf-8")
    if result.err:
        print(f"PDF generation reported {result.err} error(s)", file=sys.stderr)
        sys.exit(1)
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
