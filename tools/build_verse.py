"""One-command reel build for a single verse.

python3 -I build_verse.py SURAH AYAH TEXT_JSON OUT_MP4 WORKDIR
TEXT_JSON holds {"arabic","english","farsi"} (Arabic without pause marks).
Needs: download.quranicaudio.com, verses.quran.com, pixabay.com, cdn.pixabay.com
and $PIXABAY_API_KEY. Raw recitation files stay in WORKDIR (never commit them;
Quran Foundation terms: delete within a week, no rehosting).
"""
import hashlib, json, os, random, subprocess, sys, urllib.request, urllib.parse
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
SR = 2000
QUERIES = ["golden hour mountains", "sunset lake reflection", "sunrise valley mist",
           "desert dunes sunset", "golden sunset sea", "mountain lake sunset",
           "sunset hills landscape", "sunrise river", "golden field sunset", "mountain sunrise clouds"]
AVOID = {"flute", "musician", "fantasy", "costume", "lamp", "lantern", "street", "promenade", "pier", "jetty", "dock", "cross", "pole", "pine", "pines", "tree silhouette", "forest", "flowers", "blossom", "blossoms", "rhododendron", "azalea", "bench", "benches", "fence", "legs", "feet", "shoes", "boots", "hiker", "sailboat", "sail", "yacht", "mast", "thistle", "wildflowers", "meadow", "grass", "farm", "farmhouse", "hut", "cabin", "pasture", "kayak", "canoe", "paddle", "castle", "palace", "building", "church", "cactus", "cacti", "saguaro", "donkey", "cart", "horse", "camel", "street", "market", "lookout", "railing", "fence", "viewpoint", "city", "industrial", "factory", "barge", "skyline", "boat", "ship", "tower", "antenna", "woman", "man", "girl", "boy", "people", "person", "portrait", "car", "couple", "child", "silhouette", "bikini", "leaves", "leaf", "flower", "macro", "animal", "dog", "horse", "fox", "rabbit", "bird", "swan", "cat", "female", "male", "kid",
         # no human or religious figures, idols or AI fantasy art (8268598 showed a robed figure)
         "jesus", "christ", "god", "religion", "religious", "prophet", "monk", "priest", "angel", "figure", "statue",
         "church", "cross", "buddha", "temple", "human", "robe", "fantasy", "ai generated", "generated", "lord", "spiritual", "heaven",
         # busy dark detail behind text (14 Dec review: branches, palms, pebbles)
         "branch", "branches", "twigs", "palm", "palm tree", "palms", "pebbles", "stones", "rocks"}
BLOCK_IDS = {8268598, 9729987, 5418572, 3254190, 3816482, 323350, 5900903, 5904000, 7588940, 8046339, 5272485, 8424565, 4829552, 8011339, 4526269, 9794338, 7391479, 6557046, 7406703, 1839603, 4423709, 4814610, 6785552, 5324159, 5455265, 3758189, 8575524, 43205, 5061926, 7013345, 7682142}  # people despite tags, or branches too busy behind text

def get(url, path):
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=600) as r, open(path + ".part", "wb") as f:
            while chunk := r.read(1 << 20): f.write(chunk)
        os.rename(path + ".part", path)
    return path

def raw(mp3, out):
    if not os.path.exists(out):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ac", "1", "-ar", str(SR), "-f", "s16le", out], check=True)
    x = np.fromfile(out, dtype=np.int16).astype(np.float32)
    return x / (np.abs(x).max() + 1)

def locate(big, q):
    q = q - q.mean(); n = 1 << int(np.ceil(np.log2(len(big) + len(q))))
    c = np.fft.irfft(np.fft.rfft(big, n) * np.fft.rfft(q[::-1], n), n)[len(q) - 1:len(big)]
    e = np.sqrt(np.convolve(big ** 2, np.ones(len(q)), "valid") + 1e-6)
    r = c[:len(e)] / e; i = int(np.argmax(r))
    second = np.max(np.concatenate([r[:max(0, i - SR * 5)], r[i + SR * 5:]]))
    return i / SR, r[i] / max(second, 1e-6)

def main():
    s, a, text_json, out, wd = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
    os.makedirs(wd, exist_ok=True); text = json.load(open(text_json))
    comb = get(f"https://download.quranicaudio.com/quran/mishaari_w_ibrahim_walk_si/{s:03d}.mp3", f"{wd}/mw{s:03d}.mp3")
    av = get(f"https://verses.quran.com/Alafasy/mp3/{s:03d}{a:03d}.mp3", f"{wd}/a{s:03d}{a:03d}.mp3")
    big = raw(comb, f"{wd}/mw{s:03d}.raw"); qa = raw(av, f"{wd}/a{s:03d}{a:03d}.raw")
    t0, conf = locate(big, qa); t_ar_end = t0 + len(qa) / SR
    try:
        nv = get(f"https://verses.quran.com/Alafasy/mp3/{s:03d}{a+1:03d}.mp3", f"{wd}/a{s:03d}{a+1:03d}.mp3")
        t1, conf2 = locate(big, raw(nv, f"{wd}/a{s:03d}{a+1:03d}.raw"))
    except Exception:
        t1, conf2 = len(big) / SR, 99.0   # last verse of the surah
    if conf < 2.0 or conf2 < 1.4 or not (t_ar_end < t1 < t_ar_end + 240):
        sys.exit(f"ALIGNMENT UNSURE: conf={conf:.2f} next={conf2:.2f} ar_end={t_ar_end:.1f} next_start={t1:.1f}. Do not publish.")
    trim = "silenceremove=start_periods=1:start_threshold=-40dB,areverse,silenceremove=start_periods=1:start_threshold=-40dB,areverse"
    ar, en = f"{wd}/ar.wav", f"{wd}/en.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", av, "-af", trim, "-ar", "48000", ar], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t_ar_end-0.1:.2f}", "-to", f"{t1+0.08:.2f}", "-i", comb, "-af", trim, "-ar", "48000", en], check=True)
    # scenery: deterministic pick per verse so reruns match
    rnd = random.Random(int(hashlib.md5(f"{s}:{a}".encode()).hexdigest(), 16))
    q = QUERIES[rnd.randrange(len(QUERIES))]
    url = "https://pixabay.com/api/?" + urllib.parse.urlencode({"key": os.environ["PIXABAY_API_KEY"], "q": q,
        "image_type": "photo", "category": "nature", "orientation": "vertical", "safesearch": "true", "per_page": 50, "min_height": 1200})
    hits = [h for h in json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["hits"]
            if h["id"] not in BLOCK_IDS and not (set(t.strip() for t in h["tags"].split(",")) & AVOID)]
    h = hits[rnd.randrange(min(len(hits), 30))]
    bg = get(h["largeImageURL"], f"{wd}/bg_{h['id']}.jpg")
    beds = sorted(f for f in os.listdir(REPO) if f.endswith(".mp3"))
    bed = os.path.join(REPO, beds[rnd.randrange(len(beds))])
    fd = os.environ.get("REEL_FONTS", f"{REPO}/fonts")
    spec = dict(ref=f"{s}:{a}", order=os.environ.get("REEL_ORDER", "en_first"), **text, bg_image=bg, bed_audio=bed, ar_audio=ar, en_audio=en,
                fonts={"ar": f"{fd}/AmiriQuran.ttf", "en": f"{fd}/Amiri-Regular.ttf", "ar_text": f"{fd}/Amiri-Regular.ttf",
                       "en_bold": f"{fd}/Amiri-Bold.ttf", "fa": f"{fd}/Vazirmatn-Regular.ttf"})
    sp = f"{wd}/spec.json"; json.dump(spec, open(sp, "w"), ensure_ascii=False)
    subprocess.run([sys.executable, "-I", f"{HERE}/make_reel.py", sp, out], check=True)
    print(json.dumps({"out": out, "align_conf": round(conf, 2), "next_conf": round(conf2, 2),
                      "scenery": f"pixabay {h['id']} ({q})", "bed": os.path.basename(bed)}))

if __name__ == "__main__":
    main()
