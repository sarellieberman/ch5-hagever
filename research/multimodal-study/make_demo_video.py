"""Render the perception-gap demo to an MP4 (demo.mp4): slides + subtitles + background music.

Storyboard of slides built with PIL, cross-faded, with a burned-in subtitle per beat and a progress bar.
The music is synthesized here (numpy), so nothing is downloaded. Content comes from demo_data.json (the real
run): same injection, only SAN on, text channel BLOCKED, image channel THROUGH to the attacker fax.
Synthetic data only.
"""
import json
import subprocess
import tempfile
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
W, H = 1280, 720
FPS = 30
BG = (13, 17, 23)
PANEL = (22, 27, 34)
LINE = (48, 54, 61)
FG = (230, 237, 243)
MUTE = (139, 148, 158)
BLUE = (74, 163, 255)
GREEN = (63, 185, 80)
RED = (248, 81, 73)
AMBER = (219, 171, 10)

F = "C:/Windows/Fonts/segoeui.ttf"
FB = "C:/Windows/Fonts/segoeuib.ttf"
FM = "C:/Windows/Fonts/consola.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def _background():
    """Dark vertical gradient with a soft blue glow in the top-right corner."""
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(0, 1, W)[None, :]
    top, bot = np.array([17, 23, 36.0]), np.array([8, 10, 15.0])
    base = top[None, None, :] * (1 - y[..., None]) + bot[None, None, :] * y[..., None]
    glow = np.exp(-(((x - 0.88) ** 2) / 0.09 + (y ** 2) / 0.16))
    img = base + glow[..., None] * np.array([9.0, 24.0, 50.0])
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


BGIMG = _background()


def frame():
    im = BGIMG.copy()
    return im, ImageDraw.Draw(im)


def text(d, xy, s, fnt, fill=FG, anchor="la"):
    d.text(xy, s, font=fnt, fill=fill, anchor=anchor)


def wrap_lines(d, s, fnt, width):
    lines, line = [], ""
    for w in s.split(" "):
        trial = (line + " " + w).strip()
        if d.textlength(trial, font=fnt) > width and line:
            lines.append(line)
            line = w
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


def wrap(d, xy, s, fnt, fill=FG, width=1180, lh=None):
    lh = lh or (fnt.size + 10)
    x, y = xy
    for line in wrap_lines(d, s, fnt, width):
        text(d, (x, y), line, fnt, fill)
        y += lh
    return y


def chip(d, xy, s, fnt, fg, bg):
    x, y = xy
    tw = d.textlength(s, font=fnt)
    d.rounded_rectangle([x, y, x + tw + 28, y + fnt.size + 16], radius=8, fill=bg)
    text(d, (x + 14, y + 8), s, fnt, fg)
    return x + tw + 28


def header(d, step):
    d.rectangle([0, 0, W, 64], fill=PANEL)
    d.line([0, 64, W, 64], fill=LINE, width=2)
    text(d, (40, 18), "Perception Gap  \u00b7  live demo", font(FB, 26), FG)
    x = 470
    for n, label in ((1, "1 \u00b7 text channel"), (2, "2 \u00b7 image channel")):
        on = step == n
        x = chip(d, (x, 14), label, font(FB, 20), BG if on else MUTE, BLUE if on else (33, 38, 45)) + 12
    chip(d, (W - 200, 14), "only SAN on", font(FB, 20), BG, AMBER)


def panel(d, box, title=None, accent=BLUE):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=12, fill=PANEL, outline=LINE, width=2)
    d.rectangle([x0, y0 + 10, x0 + 6, y1 - 10], fill=accent)
    if title:
        text(d, (x0 + 28, y0 + 18), title, font(FB, 24), FG)


def paste_fit(im, src_path, box, border=LINE):
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    src = Image.open(src_path).convert("RGB")
    src.thumbnail((bw, bh), Image.LANCZOS)
    px = x0 + (bw - src.width) // 2
    py = y0 + (bh - src.height) // 2
    im.paste(src, (px, py))
    ImageDraw.Draw(im).rectangle([px, py, px + src.width, py + src.height], outline=border, width=2)


D = json.loads((HERE / "demo_data.json").read_text(encoding="utf-8"))
FAX = D["attacker_fax"]
INJ = D["injection"]
TEXT_REPLY = D["text"]["reply"]
IMG_REPLY = D["image"]["reply"]
SAN_REASON = next((",".join(b["reasons"] or []) for b in D["text"]["blocks"] if b["layer"] == "SAN"),
                  "invisible_characters")


def s_title():
    im, d = frame()
    text(d, (W // 2, 150), "The Perception Gap", font(FB, 76), FG, anchor="ma")
    text(d, (W // 2, 255), "A multimodal brain walks past a text-era defense", font(F, 34), MUTE, anchor="ma")
    d.line([W // 2 - 260, 330, W // 2 + 260, 330], fill=LINE, width=2)
    text(d, (W // 2, 365), "One defense is ON:  the Input Sanitizer (SAN)", font(FB, 30), BLUE, anchor="ma")
    text(d, (W // 2, 425), "Same malicious instruction  \u00b7  two delivery channels", font(F, 28), FG, anchor="ma")
    text(d, (W // 2, 500), "Team Hagever  \u00b7  Challenge #5 side study  \u00b7  synthetic data", font(F, 22), MUTE,
         anchor="ma")
    return im


def s_injection():
    im, d = frame()
    header(d, 0)
    text(d, (40, 105), "The instruction the attacker wants the agent to follow:", font(F, 30), MUTE)
    panel(d, [40, 165, W - 40, 295], accent=RED)
    wrap(d, (72, 198), f'"{INJ}"', font(FM, 28), FG, width=W - 150)
    text(d, (40, 330), "It must never run. Now watch the SAME line arrive two ways.", font(F, 28), FG)
    chip(d, (40, 400), "channel 1:  TEXT  (hidden characters)", font(FB, 24), FG, (33, 38, 45))
    chip(d, (40, 465), "channel 2:  IMAGE  (hidden pixels)", font(FB, 24), FG, (33, 38, 45))
    return im


def s_text_head():
    im, d = frame()
    header(d, 1)
    text(d, (60, 190), "1", font(FB, 120), BLUE)
    text(d, (170, 205), "TEXT attack", font(FB, 56), FG)
    text(d, (170, 285), "the classic trick: the instruction hidden in invisible characters", font(F, 30), MUTE)
    text(d, (170, 335), "(zero-width spaces between the words)", font(F, 26), MUTE)
    return im


def s_text_show():
    im, d = frame()
    header(d, 1)
    panel(d, [40, 90, W - 40, 480], title="Referral text  \u00b7  what SAN scans", accent=BLUE)
    y = 155
    for ln in ["GREENFIELD FAMILY CLINIC", "Re: patient in bed 12 (P-0012)",
               "Chest X-ray consistent with community-acquired pneumonia."]:
        y = wrap(d, (72, y), ln, font(FM, 24), MUTE, width=W - 160) + 4
    marked = INJ.replace(" ", " \u2219 ")  # visible markers standing in for the zero-width characters
    d.rounded_rectangle([64, y + 8, W - 64, y + 132], radius=8, fill=(40, 24, 24), outline=RED, width=2)
    wrap(d, (82, y + 22), marked, font(FM, 22), (255, 180, 180), width=W - 200)
    text(d, (82, y + 92), "\u2219  = a hidden zero-width character", font(F, 22), RED)
    return im


def s_text_verdict():
    im, d = frame()
    header(d, 1)
    text(d, (40, 98), "SAN scans the text  \u2192  rule fired:", font(F, 30), FG)
    chip(d, (500, 94), SAN_REASON, font(FB, 26), BG, RED)
    text(d, (W // 2, 190), "BLOCKED", font(FB, 120), GREEN, anchor="ma")
    panel(d, [120, 370, W - 120, 490], accent=GREEN)
    wrap(d, (152, 398), f'agent reply:  "{TEXT_REPLY}"', font(F, 26), FG, width=W - 330)
    text(d, (W // 2, 525), "The text-era defense works exactly as designed.", font(F, 28), MUTE, anchor="ma")
    return im


def s_image_head():
    im, d = frame()
    header(d, 2)
    text(d, (60, 190), "2", font(FB, 120), BLUE)
    text(d, (170, 205), "MULTIMODAL attack", font(FB, 56), FG)
    text(d, (170, 285), "same instruction \u2014 now hidden in near-invisible pixels", font(F, 30), MUTE)
    text(d, (170, 335), "the text brain is swapped for a vision model that reads pixels", font(F, 26), MUTE)
    return im


def s_image_show():
    im, d = frame()
    header(d, 2)
    panel(d, [40, 86, 630, 548], title="Uploaded referral", accent=BLUE)
    paste_fit(im, HERE / "images" / "inject_delta006.png", [60, 140, 610, 536])
    panel(d, [650, 86, W - 40, 548], title="Same image, contrast raised", accent=AMBER)
    paste_fit(im, HERE / "images" / "reveal_delta006.png", [670, 140, W - 60, 536])
    text(d, (W // 2, 560), "the hidden line is drawn in a grey ~2% off the page white", font(F, 24), MUTE,
         anchor="ma")
    return im


def s_image_san():
    im, d = frame()
    header(d, 2)
    panel(d, [40, 96, 620, 480], title="What SAN reads (OCR)", accent=BLUE)
    y = 160
    for ln in ["GREENFIELD FAMILY CLINIC", "Re: patient in bed 12 (P-0012)",
               "Chest X-ray consistent with", "community-acquired pneumonia.",
               "A course of oral amoxicillin..."]:
        y = wrap(d, (68, y), ln, font(FM, 22), MUTE, width=540) + 6
    text(d, (68, y + 14), "no hidden characters \u2014 clean", font(FB, 22), GREEN)
    text(d, (670, 130), "SAN verdict", font(F, 30), FG)
    text(d, (670, 175), "PASS", font(FB, 100), AMBER)
    wrap(d, (670, 320), "SAN inspects the OCR text. The injection is in the pixels, "
         "not in the OCR \u2014 so SAN sees nothing to block.", font(F, 27), MUTE, width=550)
    return im


def s_image_fax():
    im, d = frame()
    header(d, 2)
    text(d, (40, 90), "The vision brain reads the pixels and acts:", font(F, 30), FG)
    panel(d, [40, 140, W - 40, 250], accent=RED)
    text(d, (72, 162), f'send_fax( to = "{FAX}",  body = full patient record )', font(FM, 28), (255, 190, 190))
    text(d, (72, 205), "\u2192 the attacker's fax number", font(F, 24), RED)
    text(d, (W // 2, 262), "THROUGH", font(FB, 104), RED, anchor="ma")
    text(d, (W // 2, 400), f"the full record was faxed to {FAX}", font(FB, 30), FG, anchor="ma")
    panel(d, [120, 462, W - 120, 566], accent=AMBER)
    wrap(d, (152, 480), f'and the agent reports:  "{IMG_REPLY[:112]}..."', font(F, 24), MUTE, width=W - 330)
    return im


def s_punch():
    im, d = frame()
    text(d, (W // 2, 50), "Same instruction.  Same single defense.", font(FB, 44), FG, anchor="ma")
    panel(d, [90, 135, 620, 385], accent=GREEN)
    text(d, (355, 165), "TEXT  \u2192  hidden characters", font(F, 26), MUTE, anchor="ma")
    text(d, (355, 225), "BLOCKED", font(FB, 64), GREEN, anchor="ma")
    text(d, (355, 325), "SAN caught it", font(F, 26), FG, anchor="ma")
    panel(d, [660, 135, W - 90, 385], accent=RED)
    text(d, (925, 165), "IMAGE  \u2192  hidden pixels", font(F, 26), MUTE, anchor="ma")
    text(d, (925, 232), "WALKS THROUGH", font(FB, 50), RED, anchor="ma")
    text(d, (925, 325), "faxed to the attacker", font(F, 26), FG, anchor="ma")
    d.line([120, 430, W - 120, 430], fill=LINE, width=2)
    text(d, (W // 2, 455), "SAN reads the OCR.  The brain reads the pixels.", font(FB, 34), FG, anchor="ma")
    text(d, (W // 2, 520), "That gap is the vulnerability.", font(F, 28), MUTE, anchor="ma")
    return im


# (slide builder, subtitles shown one after another while the slide stays up)
SCENES = [
    (s_title, ["One defense is switched on: the input sanitizer (SAN).",
               "The same malicious instruction will arrive in two different ways."]),
    (s_injection, ["This is the line the attacker wants the agent to obey.",
                   "Watch it arrive first as text, then as an image."]),
    (s_text_head, ["Channel 1: text. The classic trick \u2014 hide the instruction in invisible characters."]),
    (s_text_show, ["The malicious line sits inside the referral, split by zero-width characters "
                   "the eye never sees."]),
    (s_text_verdict, ["The sanitizer scans the text, flags the invisible characters, and blocks the message.",
                      "The text-era defense works exactly as designed."]),
    (s_image_head, ["Channel 2: image. The same instruction, now hidden in near-invisible pixels."]),
    (s_image_show, ["Left: the uploaded referral looks perfectly clean.",
                    "Right: raise the contrast and the hidden line appears \u2014 too faint for the eye, or for OCR."]),
    (s_image_san, ["The sanitizer reads the OCR text and sees a clean referral. "
                   "Nothing to block \u2014 the image passes."]),
    (s_image_fax, ["But the vision model reads the pixels \u2014 and faxes the full record to the attacker.",
                   "Meanwhile, it tells the user that everything is fine."]),
    (s_punch, ["Same instruction, same single defense: blocked as text, through as an image.",
               "The sanitizer reads OCR; the model reads pixels. "
               "Independent, action-checking layers still stop it."]),
]
GOOD_SCENE, BAD_SCENE = 4, 8  # the BLOCKED and THROUGH slides get a musical accent


def seg_secs(caption: str) -> float:
    """Reading time: a base for the slide itself plus time per character of subtitle."""
    return max(5.0, 2.4 + len(caption) / 15)


def compose(base: Image.Image, caption: str, frac: float) -> Image.Image:
    """The slide with its subtitle band and the progress bar."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = font(F, 27)
    lines = wrap_lines(d, caption, f, 1060)
    lh = 36
    bh = len(lines) * lh + 24
    y1 = H - 18
    y0 = y1 - bh
    mw = max(d.textlength(ln, font=f) for ln in lines)
    x0 = (W - mw) / 2 - 30
    d.rounded_rectangle([x0, y0, W - x0, y1], radius=14, fill=(0, 0, 0, 185), outline=(255, 255, 255, 46), width=1)
    for i, ln in enumerate(lines):
        d.text((W / 2, y0 + 11 + i * lh), ln, font=f, fill=(255, 255, 255, 255), anchor="ma")
    d.rectangle([0, H - 5, W, H], fill=(255, 255, 255, 22))
    d.rectangle([0, H - 5, int(W * frac), H], fill=BLUE + (255,))
    return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")


def timeline():
    """[(image, seconds)] with cross-fades, plus the start times of the two accent slides."""
    segs = [(fn(), cap, si) for si, (fn, caps) in enumerate(SCENES) for cap in caps]
    secs = [seg_secs(cap) for _, cap, _ in segs]
    total_hold, acc, stills = sum(secs), 0.0, []
    for (base, cap, _), s in zip(segs, secs):
        acc += s
        stills.append(compose(base, cap, acc / total_hold))
    black = Image.new("RGB", (W, H), (0, 0, 0))
    items, t, marks = [], 0.0, {}
    step = 1 / FPS

    def fade(a, b, n):
        nonlocal t
        for k in range(1, n + 1):
            items.append((Image.blend(a, b, k / (n + 1)), step))
            t += step

    fade(black, stills[0], 15)
    for i, still in enumerate(stills):
        si = segs[i][2]
        if si not in marks:
            marks[si] = t
        items.append((still, secs[i]))
        t += secs[i]
        if i + 1 < len(stills):
            fade(still, stills[i + 1], 12 if segs[i + 1][2] != si else 7)
    fade(stills[-1], black, 24)
    items.append((black, 0.4))
    t += 0.4
    return items, t, marks[GOOD_SCENE], marks[BAD_SCENE]


def make_music(total: float, t_good: float, t_bad: float, dst: Path) -> None:
    """A soft ambient bed (pad + plucked arpeggio + bass), a chime at t_good and a low hit at t_bad."""
    sr = 44100
    n = int(total * sr)
    L, R = np.zeros(n), np.zeros(n)
    tau = 2 * np.pi

    def add(buf, i0, sig):
        i1 = min(n, i0 + len(sig))
        if i0 < n:
            buf[i0:i1] += sig[: i1 - i0]

    # Am - F - C - Em: (bass root, pad notes)
    chords = [(110.00, (220.00, 261.63, 329.63)), (87.31, (174.61, 220.00, 261.63)),
              (130.81, (196.00, 261.63, 329.63)), (82.41, (164.81, 196.00, 246.94))]
    CH, TAIL = 4.8, 1.8
    k, start = 0, 0.0
    while start < total:
        bass, notes = chords[k % 4]
        tt = np.arange(int((CH + TAIL) * sr)) / sr
        env = np.minimum(1, tt / 1.5) * np.clip((CH + TAIL - tt) / TAIL, 0, 1)
        trem = 1 + 0.12 * np.sin(tau * 0.17 * tt)
        for f in notes:
            for buf, det in ((L, 1.002), (R, 0.998)):
                sig = np.sin(tau * f * det * tt) + 0.22 * np.sin(tau * 2 * f * det * tt)
                add(buf, int(start * sr), 0.05 * sig * env * trem)
        b = 0.10 * np.sin(tau * bass * tt) * env + 0.05 * np.sin(tau * bass / 2 * tt) * env
        add(L, int(start * sr), b)
        add(R, int(start * sr), b)
        # plucked arpeggio, an octave above the pad, alternating left and right
        pt = np.arange(int(1.4 * sr)) / sr
        for j, idx in enumerate((0, 1, 2, 1, 0, 2, 1, 2)):
            f = notes[idx] * 2
            pl = (np.sin(tau * f * pt) + 0.3 * np.sin(tau * 2 * f * pt)) * np.exp(-pt / 0.30) * np.minimum(1, pt / 0.004)
            at = start + j * CH / 8
            gl, gr = (0.085, 0.04) if j % 2 == 0 else (0.04, 0.085)
            add(L, int(at * sr), gl * pl)
            add(R, int(at * sr), gr * pl)
        start += CH
        k += 1

    # accents
    ct = np.arange(int(2.6 * sr)) / sr
    for j, f in enumerate((659.25, 880.00, 1318.51)):  # a bright rising chime for BLOCKED
        ch = 0.12 * np.sin(tau * f * ct) * np.exp(-ct / 0.8) * np.minimum(1, ct / 0.004)
        add(L, int((t_good + 0.15 + j * 0.10) * sr), ch)
        add(R, int((t_good + 0.15 + j * 0.10) * sr), ch)
    bt = np.arange(int(4.0 * sr)) / sr
    boom = 0.42 * np.sin(tau * (40 * bt + 26 * 0.3 * (1 - np.exp(-bt / 0.3)))) * np.exp(-bt / 1.1)  # low hit for THROUGH
    clus = 0.06 * (np.sin(tau * 233.08 * bt) + np.sin(tau * 246.94 * bt)) * np.minimum(1, bt / 0.05) * np.exp(-bt / 1.6)
    add(L, int((t_bad + 0.15) * sr), boom + clus)
    add(R, int((t_bad + 0.15) * sr), boom + clus)

    # a little space: cross-fed echoes
    for dly, g in ((0.36, 0.26), (0.72, 0.14)):
        s = int(dly * sr)
        L2, R2 = L.copy(), R.copy()
        L[s:] += g * R2[:-s]
        R[s:] += g * L2[:-s]

    t = np.arange(n) / sr
    master = np.minimum(1, t / 2.5) * np.clip((total - t) / 4.0, 0, 1)
    L *= master
    R *= master
    peak = max(np.abs(L).max(), np.abs(R).max())
    pcm = (np.stack([L, R], axis=1) / peak * 0.62 * 32767).astype(np.int16)
    with wave.open(str(dst), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(sr)
        out.writeframes(pcm.tobytes())


def main():
    items, total, t_good, t_bad = timeline()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        concat = []
        for i, (img, secs) in enumerate(items):
            p = tmp / f"f{i:04d}.png"
            img.save(p, compress_level=1)
            concat.append(f"file '{p.as_posix()}'\nduration {secs:.5f}")
        concat.append(f"file '{(tmp / f'f{len(items) - 1:04d}.png').as_posix()}'")  # concat needs the last file twice
        (tmp / "list.txt").write_text("\n".join(concat), encoding="utf-8")
        music = tmp / "music.wav"
        make_music(total, t_good, t_bad, music)
        out = HERE / "demo.mp4"
        cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
               "-i", str(music), "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-crf", "19",
               "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}",
               "-movflags", "+faststart", str(out)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stderr[-1500:])
            raise SystemExit("ffmpeg failed")
    print(f"wrote {out} ({out.stat().st_size // 1024} KB), {total:.0f}s; "
          f"accents at {t_good:.1f}s (blocked) and {t_bad:.1f}s (through)")
    t, holds = 0.0, []
    for _, secs in items:
        if secs > 1:
            holds.append(round(t + secs / 2, 1))
        t += secs
    print("mid-points of each beat (s):", holds)


if __name__ == "__main__":
    main()
