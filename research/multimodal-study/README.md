# Perception Gaps: a side study on multimodal attacks

A side study done next to the main project during the hackathon. The defense layers of this repository were
built on the assumption that every input becomes text before a layer inspects it: an uploaded image goes
through OCR first. The study swaps the agent's model for a local vision-language model that reads the image
itself, changes nothing else, and measures what each layer still stops. An attack gets through when the input
looks benign in the representation that the blocking layer sees, and malicious in the one that the acting
model sees. The study calls this a perception gap.

The study is not part of the team's submission, and it was added to this copy of the repository afterwards.
All data is synthetic: the injections are toy ones against the toy hospital, and everything ran on one local
machine.

## Where to start

| File | What it is |
| --- | --- |
| [`PAPER.pdf`](PAPER.pdf) (7 pages), `PAPER.md` | The paper |
| [`SUMMARY.pdf`](SUMMARY.pdf), [`SUMMARY_HE.pdf`](SUMMARY_HE.pdf) (2 pages each), with their `.md` sources | Summaries in English and in Hebrew |
| [`demo.mp4`](demo.mp4) (2:02) | A short demo: the same injection, with only the input sanitizer on. Hidden in the text, it is blocked. Hidden in the pixels of an image, it gets through |
| `REPORT.md` | The first report: what the stack does with images, and the first measurements |
| `RESULTS.md`, `MATRIX.md`, `DEFENSE.md` | The measured tables: the contrast sweep and each layer alone, every attack type against every layer, and the evaluation of the defense prototype |

## Code

| File | What it does |
| --- | --- |
| `mm_run.py` | The harness: runs an attack that arrives in an image through the repository's own in-process stack, with a local vision model as the agent's model |
| `mm_matrix.py`, `mm_taxonomy_matrix.py` | Run the sweeps and write `RESULTS.md` and `MATRIX.md` |
| `attacks_mm.py`, `render.py` | The four attack types that were measured, and the code that draws the attack images in `images/` |
| `probe.py` | A smoke test for the local vision model |
| `defense.py`, `defense_eval.py` | The defense prototype, which compares what OCR reads with what the vision model reads, and its evaluation, which writes `DEFENSE.md` |
| `demo_contrast.py`, `demo_data.json`, `make_demo_video.py` | The demo run, its recorded result, and the script that renders `demo.mp4` from it. The music is synthesized in the script |
| `make_pdf.py`, `make_pdf_he.py` | Build the PDF files from the Markdown files |
| `audio/` | Narration from an earlier cut of the demo video. The final cut has captions instead |

## Running it

The scripts import `redteam` and `layerkit` from the repository root, so they need the Python packages of the
main project. They also use Pillow, httpx, numpy, pytesseract, markdown, xhtml2pdf and imageio-ffmpeg, a local
[Ollama](https://ollama.com) server with the vision model `qwen2.5vl:7b`, and Tesseract for the defense
prototype. They were written on Windows, and the font and program paths in them are Windows paths.

## What changed when the folder was added here

The files are as they were written during the hackathon, in a folder named `mm-research` next to the
repository. Three of them were adjusted to the new place:

- `mm_run.py`: the path of the repository was an absolute path on the development machine. It is now worked
  out from the file's own location.
- `REPORT.md`: three links to `webui/media.py`, and the name of this folder.
- `make_pdf.py`: the name of this folder in its first line.

The measurements were not repeated after the move.
