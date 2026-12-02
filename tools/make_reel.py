"""Build a 1080x1920 verse reel: Arabic recitation, then English reading,
with Farsi on screen throughout and a quiet background bed.

Usage: python3 make_reel.py spec.json out.mp4
spec keys: ref, arabic, english, farsi, bg_image, bed_audio,
           ar_audio, en_audio (paths to already-cut voice clips), fonts dir.
"""
import json, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H = 1080, 1920
GOLD, INK, CREAM = (176, 128, 40), (52, 40, 28), (252, 245, 230)

def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "csv=p=0", p]).strip())

def wrap(draw, text, font, maxw, **kw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font, **kw) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def fit(draw, text, path, start, minsize, maxw, maxh, spacing, **kw):
    s = start
    while s >= minsize:
        f = ImageFont.truetype(path, s)
        lines = wrap(draw, text, f, maxw, **kw)
        lh = int(s * spacing)
        if len(lines) * lh <= maxh: return f, lines, lh
        s -= 2
    return f, lines, lh

def block(draw, y, lines, font, lh, fill, **kw):
    for ln in lines:
        w = draw.textlength(ln, font=font, **kw)
        draw.text(((W - w) / 2, y), ln, font=font, fill=fill, **kw); y += lh
    return y

def card(spec, fonts, main, kind):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x0, x1 = 70, W - 70; inner = x1 - x0 - 100
    # main text (Arabic or English) in upper card
    if kind == "ar":
        f, ls, lh = fit(d, main, fonts["ar"], 70, 40, inner, 620, 1.75, direction="rtl", language="ar")
        kw = dict(direction="rtl", language="ar"); col = GOLD
    else:
        f, ls, lh = fit(d, main, fonts["en"], 50, 30, inner, 620, 1.35); kw = {}; col = INK
    top_h = len(ls) * lh + 120
    y0 = 260
    d.rounded_rectangle([x0, y0, x1, y0 + top_h], 36, fill=CREAM + (232,), outline=GOLD + (255,), width=5)
    block(d, y0 + 60, ls, f, lh, col, **kw)
    # Farsi card, always shown
    ff, fls, flh = fit(d, spec["farsi"], fonts["fa"], 40, 26, inner, 520, 1.6, direction="rtl", language="fa")
    fy0 = y0 + top_h + 40; fh = len(fls) * flh + 90
    d.rounded_rectangle([x0, fy0, x1, fy0 + fh], 36, fill=CREAM + (215,), outline=GOLD + (255,), width=3)
    block(d, fy0 + 45, fls, ff, flh, INK, direction="rtl", language="fa")
    # reference banner
    rf = ImageFont.truetype(fonts["en_bold"], 46)
    ref = f"Qur'an {spec['ref']}"; rw = d.textlength(ref, font=rf)
    d.rounded_rectangle([(W - rw) / 2 - 40, 150, (W + rw) / 2 + 40, 228], 39, fill=(30, 36, 64, 230), outline=GOLD + (255,), width=3)
    d.text(((W - rw) / 2, 160), ref, font=rf, fill=(240, 205, 120))
    hf = ImageFont.truetype(fonts["en"], 34)
    h = "@verses.of.wisdom"; hw = d.textlength(h, font=hf)
    d.text(((W - hw) / 2, H - 150), h, font=hf, fill=(255, 245, 225))
    return im

def main():
    spec = json.load(open(sys.argv[1])); out = sys.argv[2]
    wd = os.path.dirname(os.path.abspath(out)); fonts = spec["fonts"]
    bg = Image.open(spec["bg_image"]).convert("RGB")
    s = max(W * 1.12 / bg.width, H * 1.12 / bg.height)
    bg = bg.resize((int(bg.width * s), int(bg.height * s)), Image.LANCZOS)
    bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(1.2))).enhance(0.85)
    bgp = f"{wd}/_bg.png"; bg.save(bgp)
    cp = {k: f"{wd}/_card_{k}.png" for k in ("ar", "en")}
    card(spec, fonts, spec["arabic"], "ar").save(cp["ar"])
    card(spec, fonts, spec["english"], "en").save(cp["en"])
    lead, gap, tail = 1.0, 0.8, 2.0
    da, de = dur(spec["ar_audio"]), dur(spec["en_audio"])
    t_en = lead + da + gap / 2; total = lead + da + gap + de + tail
    bw, bh = bg.size
    fc = (f"[0:v]scale={bw}:{bh},zoompan=z='min(1+0.00025*on,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
          f":d={int(total*30)+30}:s={W}x{H}:fps=30[b];"
          f"[1:v]format=rgba,fade=in:st=0.3:d=0.8:alpha=1,fade=out:st={t_en-0.4:.2f}:d=0.4:alpha=1[ca];"
          f"[2:v]format=rgba,fade=in:st={t_en:.2f}:d=0.5:alpha=1[ce];"
          f"[b][ca]overlay=enable='lt(t,{t_en:.2f})'[v1];[v1][ce]overlay=enable='gte(t,{t_en:.2f})',format=yuv420p[v];"
          f"[3:a]adelay={int(lead*1000)}:all=1[a1];[4:a]adelay={int((lead+da+gap)*1000)}:all=1[a2];"
          f"[5:a]volume=0.12,afade=in:d=1.5,afade=out:st={total-2.5:.2f}:d=2.5[bed];"
          f"[a1][a2][bed]amix=inputs=3:normalize=0:duration=longest,atrim=0:{total:.2f},loudnorm=I=-14:TP=-1.5[a]")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-loop", "1", "-i", bgp, "-loop", "1", "-i", cp["ar"], "-loop", "1", "-i", cp["en"],
           "-i", spec["ar_audio"], "-i", spec["en_audio"], "-stream_loop", "-1", "-i", spec["bed_audio"],
           "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}",
           "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-profile:v", "high", "-level", "4.1",
           "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    for p in [bgp] + list(cp.values()): os.remove(p)
    print(out, round(total, 1), "s")

if __name__ == "__main__":
    main()
