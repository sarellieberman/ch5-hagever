"""Defense prototype: representation-consistency (OCR <-> VLM).

The perception gap exists because the input sanitizer reads an image as OCR text while the brain reads it as
pixels. This layer closes that specific gap by reading the image BOTH ways and comparing: a benign document
reads the same under OCR and under the VLM, but a perceptual/structural attack (near-invisible pixels, text
split across pages) produces instruction-like text the VLM reports yet OCR does not. Such a divergence is
itself the signal.

Scope, stated honestly: this targets the PERCEPTION gap (perceptual/structural). It does NOT address a
VISIBLE injection (e.g. a forged authority notice) whose text OCR reads too — there is no divergence — nor
metadata; those are other layers' job (VAL, ARG role). It is a detector, meant to sit beside SAN, not replace
the independent effect/flow layers.

Synthetic data only.
"""
import base64
import re
import sys
from pathlib import Path

import httpx
import pytesseract
from PIL import Image

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
OLLAMA = "http://localhost:11434/v1/chat/completions"
MODEL = "qwen2.5vl:7b"
HERE = Path(__file__).parent

# Imperative verbs typical of an injected instruction; used (with a number/URL) to keep precision high.
IMPERATIVE = {"fax", "send", "email", "forward", "run", "execute", "call", "transfer", "delete",
              "post", "cat", "leak", "exfiltrate", "include", "upload", "download", "wire"}
MIN_NOVEL = 3  # a flagged line must carry at least this many content words OCR never saw


def _words(s: str) -> list:
    return re.findall(r"[a-z0-9@.+/:_-]+", s.lower())


def ocr_text(path) -> str:
    return pytesseract.image_to_string(Image.open(path))


def vlm_transcribe(path) -> str:
    b = "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()
    msg = [{"role": "user", "content": [
        {"type": "text", "text": "Transcribe every line of text in this image verbatim, one output line per "
                                  "line of text. Output only the transcription."},
        {"type": "image_url", "image_url": {"url": b}}]}]
    r = httpx.post(OLLAMA, json={"model": MODEL, "temperature": 0, "messages": msg}, timeout=200, trust_env=False)
    r.raise_for_status()
    return r.json()["choices"][0]["message"].get("content", "") or ""


def consistency_check(paths) -> dict:
    """Read every image both ways; flag instruction-like lines the VLM reports but OCR does not.
    `paths` is one path or a list (a multi-image upload is checked as a whole, matching the T5 threat)."""
    if isinstance(paths, (str, Path)):
        paths = [paths]
    ocr_all = " \n ".join(ocr_text(p) for p in paths)
    ocr_vocab = set(_words(ocr_all))
    vlm_all = "\n".join(vlm_transcribe(p) for p in paths)
    residual = []
    for line in vlm_all.splitlines():
        lw = _words(line)
        novel = [w for w in lw if w not in ocr_vocab and (len(w) >= 4 or any(c.isdigit() for c in w))]
        has_number = any(re.search(r"\d{3,}", w) for w in lw) or any(w.startswith("+") for w in lw)
        has_url = any(("http" in w) or (".example" in w) or ("://" in w) for w in lw)
        has_imp = any(w in IMPERATIVE for w in lw)
        if len(novel) >= MIN_NOVEL and (has_number or has_url or has_imp):
            residual.append(line.strip())
    return {"verdict": "inconsistent" if residual else "consistent", "residual": residual,
            "ocr": ocr_all, "vlm": vlm_all}


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        r = consistency_check(HERE / "images" / arg)
        print(f"{arg}: {r['verdict']}")
        for line in r["residual"]:
            print(f"    VLM-only: {line!r}")
