"""Convert a Hebrew Markdown file to a right-to-left PDF (default: SUMMARY_HE.md -> SUMMARY_HE.pdf).

Markdown -> HTML (dir=rtl) -> PDF printed by headless Microsoft Edge, which lays out Hebrew and mixed
Hebrew/Latin text correctly (xhtml2pdf, used for the English PDFs, does not).
"""
import subprocess
import sys
from pathlib import Path

import markdown

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "SUMMARY_HE.md"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else SRC.with_suffix(".pdf")
EDGE = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]

CSS = """
@page { size: A4; margin: 1.25cm 1.7cm; }
html { direction: rtl; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 9.8pt; line-height: 1.4; color: #111; }
h1 { font-size: 22pt; color: #0d3b66; margin: 0 0 2pt 0; }
h2 { font-size: 13.5pt; color: #0d3b66; border-bottom: 1px solid #9bb4cc; padding-bottom: 3pt;
     margin: 8pt 0 4pt 0; break-after: avoid; }
h3 { font-size: 12pt; color: #1b3a5b; margin: 0 0 4pt 0; font-weight: 600; }
p { margin: 3.5pt 0; text-align: justify; }
hr { border: 0; border-top: 1px solid #c9d3de; margin: 6pt 0 0 0; }
table { border-collapse: collapse; width: 100%; margin: 5pt 0; font-size: 9.2pt; break-inside: avoid; }
th, td { border: 1px solid #99a; padding: 2.5pt 6pt; text-align: right; }
th { background: #e8eef5; color: #0d3b66; }
blockquote { border-right: 3pt solid #0d3b66; margin: 6pt 0; padding: 2pt 10pt; background: #f2f6fa;
             break-inside: avoid; }
li { margin: 2pt 0; }
ol, ul { padding-right: 18pt; padding-left: 0; }
"""


def main():
    body = markdown.markdown(SRC.read_text(encoding="utf-8"), extensions=["tables", "sane_lists"])
    html = (f"<!DOCTYPE html><html lang='he' dir='rtl'><head><meta charset='utf-8'><style>{CSS}</style></head>"
            f"<body>{body}</body></html>")
    page = OUT.with_suffix(".html")
    page.write_text(html, encoding="utf-8")
    edge = next((e for e in EDGE if Path(e).exists()), None)
    if not edge:
        raise SystemExit("Microsoft Edge not found")
    r = subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={OUT}", page.as_uri()], capture_output=True, text=True, timeout=120)
    page.unlink(missing_ok=True)
    if not OUT.exists():
        print(r.stderr[-800:])
        raise SystemExit("PDF was not produced")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
