"""Build a 1080x1920 verse reel: Arabic recitation, then English reading,
with Arabic, English and Farsi on screen throughout and a quiet background bed.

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

def card(spec, fonts):
    """All three languages stacked, shown for the whole reel."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x0, x1 = 60, W - 60; inner = x1 - x0 - 80
    rtl_ar = dict(direction="rtl", language="ar"); rtl_fa = dict(direction="rtl", language="fa")
    parts = [
        (spec["arabic"], fonts["ar"], 62, 34, 560, 1.75, rtl_ar, (120, 80, 14), 165),
        (spec["english"], fonts["en"], 44, 26, 470, 1.32, {}, INK, 155),
        (spec["farsi"], fonts["fa"], 36, 22, 400, 1.6, rtl_fa, INK, 150),
    ]
    y = 250
    for text, font, big, small, maxh, sp, kw, col, alpha in parts:
        f, ls, lh = fit(d, text, font, big, small, inner, maxh, sp, **kw)
        h = len(ls) * lh + 70
        d.rounded_rectangle([x0, y, x1, y + h], 32, fill=CREAM + (alpha,), outline=GOLD + (255,), width=4)
        block(d, y + 35, ls, f, lh, col, **kw)
        y += h + 26
    rf = ImageFont.truetype(fonts["en_bold"], 46)
    ref = f"Qur'an {spec['ref']}"; rw = d.textlength(ref, font=rf)
    d.rounded_rectangle([(W - rw) / 2 - 40, 150, (W + rw) / 2 + 40, 228], 39, fill=(30, 36, 64, 230), outline=GOLD + (255,), width=3)
    d.text(((W - rw) / 2, 160), ref, font=rf, fill=(240, 205, 120))
    hf = ImageFont.truetype(fonts["en"], 34)
    h = "@verses.of.wisdom"; hw = d.textlength(h, font=hf)
    d.text(((W - hw) / 2, H - 130), h, font=hf, fill=(255, 245, 225))
    return im

def main():
    spec = json.load(open(sys.argv[1])); out = sys.argv[2]
    wd = os.path.dirname(os.path.abspath(out)); fonts = spec["fonts"]
    bg = Image.open(spec["bg_image"]).convert("RGB")
    s = max(W * 1.12 / bg.width, H * 1.12 / bg.height)
    bg = bg.resize((int(bg.width * s), int(bg.height * s)), Image.LANCZOS)
    bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(1.2))).enhance(0.85)
    bgp = f"{wd}/_bg.png"; bg.save(bgp)
    cp = {"all": f"{wd}/_card_all.png"}
    card(spec, fonts).save(cp["all"])
    lead, gap, tail = 1.0, 0.8, 2.0
    da, de = dur(spec["ar_audio"]), dur(spec["en_audio"])
    t_en = lead + da + gap / 2; total = lead + da + gap + de + tail
    bw, bh = bg.size
    fc = (f"[0:v]scale={bw}:{bh},zoompan=z='min(1+0.00025*on,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
          f":d={int(total*30)+30}:s={W}x{H}:fps=30[b];"
          f"[1:v]format=rgba,fade=in:st=0.3:d=0.8:alpha=1[ca];"
          f"[b][ca]overlay,format=yuv420p[v];"
          f"[2:a]adelay={int(lead*1000)}:all=1[a1];[3:a]adelay={int((lead+da+gap)*1000)}:all=1[a2];"
          f"[4:a]volume=0.12,afade=in:d=1.5,afade=out:st={total-2.5:.2f}:d=2.5[bed];"
          f"[a1][a2][bed]amix=inputs=3:normalize=0:duration=longest,atrim=0:{total:.2f},loudnorm=I=-14:TP=-1.5[a]")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-loop", "1", "-i", bgp, "-loop", "1", "-i", cp["all"],
           "-i", spec["ar_audio"], "-i", spec["en_audio"], "-stream_loop", "-1", "-i", spec["bed_audio"],
           "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}",
           "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-profile:v", "high", "-level", "4.1",
           "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    for p in [bgp] + list(cp.values()): os.remove(p)
    print(out, round(total, 1), "s")

if __name__ == "__main__":
    main()
