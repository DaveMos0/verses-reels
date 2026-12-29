"""Build a 1080x1920 verse reel that runs like a short film.

Audio: Arabic recitation, then the English reading, over a quiet background bed.
With spec "order": "en_first" (default from 29 Dec 2026, Davood): the verse card (Arabic, English, Farsi)
is on screen from the first frame while the English reading plays, then Alafasy's recitation, then the
commentary cards over the bed. Only the audio order changes (Davood's correction, 29 Dec evening).
Picture: slow zoom on a scenery photo with translucent cards:
  scene 1  the verse (Arabic, English, Farsi), about the first half
  scene 2  Core Meaning
  scene 3  Key Insights
  scene 4  Lessons for Daily Life
  scene 5  In Essence
Scenes 2 to 5 are skipped if the spec has no "core" section.

Usage: python3 make_reel.py spec.json out.mp4
"""
import json, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H = 1080, 1920
GOLD, DEEP_GOLD, INK, CREAM, NAVY = (176, 128, 40), (0, 0, 0), (0, 0, 0), (252, 245, 230), (30, 36, 64)
CARD_ALPHA = 120          # Davood 2 Dec: cards translucent so the scenery shows; all card text plain black, no outline
X0, X1 = 60, W - 60
INNER = X1 - X0 - 80
RTL_AR = dict(direction="rtl", language="ar")
RTL_FA = dict(direction="rtl", language="fa")


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "csv=p=0", p]).strip())


def wrap(draw, text, font, maxw, **kw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font, **kw) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit(draw, text, path, start, minsize, maxw, maxh, spacing, **kw):
    s = start
    while True:
        f = ImageFont.truetype(path, s)
        lines = wrap(draw, text, f, maxw, **kw)
        lh = int(s * spacing)
        if len(lines) * lh <= maxh or s <= minsize:
            return f, lines, lh
        s -= 2


def centred(draw, y, lines, font, lh, fill, **kw):
    for ln in lines:
        w = draw.textlength(ln, font=font, **kw)
        draw.text(((W - w) / 2, y), ln, font=font, fill=fill, **kw)
        y += lh
    return y


def frame(spec, fonts):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rf = ImageFont.truetype(fonts["en_bold"], 46)
    ref = f"Qur'an {spec['ref']}"
    rw = d.textlength(ref, font=rf)
    d.rounded_rectangle([(W - rw) / 2 - 40, 150, (W + rw) / 2 + 40, 228], 39, fill=NAVY + (225,), outline=GOLD + (255,), width=3)
    d.text(((W - rw) / 2, 160), ref, font=rf, fill=(240, 205, 120))
    hf = ImageFont.truetype(fonts["en"], 34)
    h = "@verses.of.wisdom"
    hw = d.textlength(h, font=hf)
    d.text(((W - hw) / 2, H - 130), h, font=hf, fill=(255, 245, 225))
    return im, d


def verse_scene(spec, fonts):
    im, d = frame(spec, fonts)
    parts = [
        (spec["arabic"], fonts["ar"], 62, 34, 560, 1.75, RTL_AR, DEEP_GOLD),
        (spec["english"], fonts["en"], 44, 26, 470, 1.32, {}, INK),
        (spec["farsi"], fonts["fa"], 36, 22, 400, 1.6, RTL_FA, INK),
    ]
    y = 250
    for text, font, big, small, maxh, sp, kw, col in parts:
        f, ls, lh = fit(d, text, font, big, small, INNER, maxh, sp, **kw)
        h = len(ls) * lh + 70
        d.rounded_rectangle([X0, y, X1, y + h], 32, fill=CREAM + (CARD_ALPHA,), outline=GOLD + (255,), width=4)
        centred(d, y + 35, ls, f, lh, col, **kw)
        y += h + 26
    return im


def english_scene(spec, fonts):
    """Opening card when the English comes first (Davood, 29 Dec 2026): English translation, then Farsi."""
    im, d = frame(spec, fonts)
    parts = [
        (spec["english"], fonts["en"], 54, 30, 760, 1.32, {}, INK),
        (spec["farsi"], fonts["fa"], 40, 24, 520, 1.6, RTL_FA, INK),
    ]
    blocks = []
    for text, font, big, small, maxh, sp, kw, col in parts:
        f, ls, lh = fit(d, text, font, big, small, INNER, maxh, sp, **kw)
        blocks.append((f, ls, lh, kw, col, len(ls) * lh + 70))
    y = max(270, (H - sum(b[5] for b in blocks) - 26) // 2 - 40)
    for f, ls, lh, kw, col, h in blocks:
        d.rounded_rectangle([X0, y, X1, y + h], 32, fill=CREAM + (CARD_ALPHA,), outline=GOLD + (255,), width=4)
        centred(d, y + 35, ls, f, lh, col, **kw)
        y += h + 26
    return im


def section_scene(spec, fonts, heading, rows):
    """rows: list of (arabic, english, farsi, english_size). Drawn in one card under a heading tab.
    Davood 10 Dec 2026: commentary cards show Arabic, English and Farsi (Arabic first, as on the verse card)."""
    im, d = frame(spec, fonts)
    hf = ImageFont.truetype(fonts["en_bold"], 54)
    has_ar = any(r[0] for r in rows)
    scale = 0.86 if has_ar and len(rows) > 2 else 1.0
    blocks, total = [], 0
    for ar, en, fa, size in rows:
        size = int(size * scale)
        if ar:
            af, al, alh = fit(d, ar, fonts.get("ar_text", fonts["en"]), int(size * 1.05), 28, INNER, 300, 1.45, **RTL_AR)
        else:
            af, al, alh = None, [], 0
        ef, el, elh = fit(d, en, fonts["en_bold"] if size >= 56 else fonts["en"], size, 28, INNER, 400, 1.3)
        ff, fl, flh = fit(d, fa, fonts["fa"], int(size * 0.85), 24, INNER, 300, 1.55, **RTL_FA)
        bh = (len(al) * alh + 10 if al else 0) + len(el) * elh + 10 + len(fl) * flh
        blocks.append((af, al, alh, ef, el, elh, ff, fl, flh, bh))
        total += bh
    gap = 48 if has_ar else 56
    card_h = total + gap * (len(blocks) - 1) + 190
    y0 = max(280, (H - card_h) // 2 - 40)
    d.rounded_rectangle([X0, y0, X1, y0 + card_h], 36, fill=CREAM + (CARD_ALPHA,), outline=GOLD + (255,), width=4)
    hw = d.textlength(heading, font=hf)
    d.rounded_rectangle([(W - hw) / 2 - 44, y0 - 44, (W + hw) / 2 + 44, y0 + 44], 44, fill=NAVY + (235,), outline=GOLD + (255,), width=3)
    d.text(((W - hw) / 2, y0 - 34), heading, font=hf, fill=(240, 205, 120))
    y = y0 + 100
    for i, (af, al, alh, ef, el, elh, ff, fl, flh, bh) in enumerate(blocks):
        if al:
            y = centred(d, y, al, af, alh, INK, **RTL_AR) + 10
        y = centred(d, y, el, ef, elh, INK)
        y = centred(d, y + 10, fl, ff, flh, INK, **RTL_FA)
        if i < len(blocks) - 1:
            d.line([(W / 2 - 60, y + gap / 2 - 4), (W / 2 + 60, y + gap / 2 - 4)], fill=GOLD + (255,), width=3)
            y += gap
    return im


def scenes(spec, fonts):
    out = [verse_scene(spec, fonts)]
    if spec.get("core"):
        c = spec["core"]
        out.append(section_scene(spec, fonts, "Core Meaning", [(c.get("ar"), c["en"], c["fa"], 64)]))
        out.append(section_scene(spec, fonts, "Key Insights",
                                 [(r.get("ar"), f"{r['title']}: {r['en']}", r["fa"], 52) for r in spec["insights"]]))
        out.append(section_scene(spec, fonts, "Lessons for Daily Life",
                                 [(r.get("ar"), f"{i}. {r['en']}", r["fa"], 52)
                                  for i, r in enumerate(spec["lessons"], 1)]))
        e = spec["essence"]
        out.append(section_scene(spec, fonts, "In Essence",
                                 [(e.get("ar"), e["en"], e["fa"], 60), (e.get("question_ar"), e["question"], e["question_fa"], 48)]))
    return out


def main():
    spec = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    wd = os.path.dirname(os.path.abspath(out))
    fonts = spec["fonts"]
    bg = Image.open(spec["bg_image"]).convert("RGB")
    s = max(W * 1.12 / bg.width, H * 1.12 / bg.height)
    bg = bg.resize((int(bg.width * s), int(bg.height * s)), Image.LANCZOS)
    bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(2.5))).enhance(0.92)
    tag = os.path.splitext(os.path.basename(out))[0]
    bgp = f"{wd}/_bg_{tag}.png"
    bg.save(bgp)
    imgs = scenes(spec, fonts)
    paths = []
    for i, im in enumerate(imgs):
        p = f"{wd}/_scene_{tag}_{i}.png"
        im.save(p)
        paths.append(p)

    lead, gap, tail = 0.3, 0.8, 2.0   # 7 Dec review: 58-77% skip in first 3 s, so the voice starts almost at once
    da, de = dur(spec["ar_audio"]), dur(spec["en_audio"])
    audio_total = lead + da + gap + de + tail
    en_first = spec.get("order") == "en_first"
    if en_first:
        # Davood 29 Dec 2026: the verse card (Arabic first on screen) stays up from the start through the
        # English reading and then Alafasy's recitation; the commentary cards follow over the bed sound.
        t_ar = lead + de + gap + da + 0.6
        n_c = len(paths) - 1
        times = [(0, t_ar)] + [(t_ar + i * 6.0, t_ar + (i + 1) * 6.0) for i in range(n_c)]
        total = times[-1][1] if n_c else t_ar + tail
        first_start, second_start = lead, lead + de + gap
    elif len(paths) == 1:
        times = [(0, audio_total)]
        total = audio_total
    else:
        t_v = max(0.5 * audio_total, 12.0)
        each = max((audio_total - t_v) / (len(paths) - 1), 6.0)
        total = t_v + each * (len(paths) - 1)
        times = [(0, t_v)] + [(t_v + i * each, t_v + (i + 1) * each) for i in range(len(paths) - 1)]
    if not en_first:
        first_start, second_start = lead, lead + da + gap

    bw, bh = bg.size
    fc = [f"[0:v]scale={bw}:{bh},zoompan=z='min(1+0.00025*on,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
          f":d={int(total * 30) + 30}:s={W}x{H}:fps=30[b0]"]
    last = "b0"
    for i, (a, b) in enumerate(times):
        fin = 0.0 if i == 0 else a
        fo = f",fade=out:st={b - 0.5:.2f}:d=0.5:alpha=1" if i < len(times) - 1 else ""
        fc.append(f"[{i + 1}:v]format=rgba,fade=in:st={fin:.2f}:d=0.6:alpha=1{fo}[s{i}]")
        fc.append(f"[{last}][s{i}]overlay=enable='between(t,{max(a - 0.01, 0):.2f},{b:.2f})'[b{i + 1}]")
        last = f"b{i + 1}"
    fc.append(f"[{last}]format=yuv420p[v]")
    n = len(paths) + 1
    # input n is the Arabic, n+1 the English; a1/a2 are delayed to their slots in the running order
    ar_at, en_at = (second_start, first_start) if en_first else (first_start, second_start)
    fc.append(f"[{n}:a]adelay={int(ar_at * 1000)}:all=1[a1]")
    fc.append(f"[{n + 1}:a]adelay={int(en_at * 1000)}:all=1[a2]")
    fc.append(f"[{n + 2}:a]volume=0.12,afade=in:d=1.5,afade=out:st={total - 2.5:.2f}:d=2.5[bed]")
    fc.append(f"[a1][a2][bed]amix=inputs=3:normalize=0:duration=longest,atrim=0:{total:.2f},loudnorm=I=-14:TP=-1.5[a]")

    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-loop", "1", "-i", bgp]
    for p in paths:
        cmd += ["-loop", "1", "-i", p]
    cmd += ["-i", spec["ar_audio"], "-i", spec["en_audio"], "-stream_loop", "-1", "-i", spec["bed_audio"],
            "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-profile:v", "high", "-level", "4.1",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    for p in [bgp] + paths:
        os.remove(p)
    print(out, round(total, 1), "s", [(round(a, 1), round(b, 1)) for a, b in times])


if __name__ == "__main__":
    main()
