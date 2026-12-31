"""Faceless video maker. Usage: python3 make_video.py script.json out.mp4
script.json: {"format":"short"|"wide","footer":"...","scenes":[{"chapter":"","title":"","kind":"points|terminal","beats":[{"say":"","show":""}]}]}
In "say", {shown|spoken} shows one thing in the caption and speaks another. "show" is optional.
A beat with "audio": "file" plays that recording (m4a, ogg, mp3, wav) instead of the narrator; "say" must hold the words spoken in it.
In a terminal scene, a "show" that starts with "> " is a typed command; other lines are its output."""
import hashlib, json, os, re, subprocess, sys
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont

G = "/usr/share/fonts/truetype/google-fonts/"
SANS, MONO = G + "ofl/dmsans/DMSans[opsz,wght].ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
BG, PANEL, INK, SOFT, MINT = "#08151a", "#101f26", "#e8f1f0", "#93a8ac", "#7dd3b9"

def font(size, weight=500, mono=False):
    f = ImageFont.truetype(MONO if mono else SANS, size)
    if not mono:
        f.set_variation_by_axes([min(40, max(9, size)), weight])
    return f

def wrap(d, text, f, width):
    out = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            t = (line + " " + word) if line else word
            if d.textlength(t, font=f) <= width: line = t
            else: out.append(line); line = word
        out.append(line)
    return out

def shown(t): return re.sub(r"\{([^|}]*)\|[^}]*\}", r"\1", t)
def spoken(t): return re.sub(r"\{[^|}]*\|([^}]*)\}", r"\1", t)

def chunks(text, limit):
    out, cur = [], ""
    for w in text.split():
        if cur and len(cur) + len(w) + 1 > limit: out.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
        if cur and (cur[-1] in ".?!" and len(cur) > 5 or cur[-1] in ",:" and len(cur) > limit * .5): out.append(cur); cur = ""
    if cur: out.append(cur)
    return out

def draw(spec, scene, items, caption, progress):
    short = spec["format"] == "short"
    W, H = (1080, 1920) if short else (1920, 1080)
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    L, R = (80, W - 150) if short else (130, W - 130)
    y = 250 if short else 84
    d.text((L, y), scene.get("chapter", ""), font=font(38 if short else 30, 600), fill=MINT)
    y += 76 if short else 58
    tf = font(92 if short else 84, 700)
    for ln in wrap(d, scene["title"], tf, R - L):
        d.text((L, y), ln, font=tf, fill=INK); y += int(tf.size * 1.12)
    y += 46 if short else 34
    if scene.get("kind") == "terminal":
        size = 38 if short else 36
        mf, lh = font(size, mono=True), int(size * 1.5)
        lines = []
        for it in items:
            for ln in it.split("\n"):
                cmd = ln.startswith("> ")
                for i, w in enumerate(wrap(d, ln, mf, R - L - 80)): lines.append((w, cmd))
            lines.append(("", False))
        box = max(lh * max(1, len(lines) - 1) + 120, 360 if short else 420)
        d.rounded_rectangle((L, y, R, y + box), 26, fill=PANEL)
        d.text((L + 40, y + 24), "Command Prompt, example output", font=font(26 if short else 24), fill=SOFT)
        yy = y + 82
        for w, cmd in lines:
            d.text((L + 40, yy), w, font=mf, fill=MINT if cmd else INK); yy += lh
        end = y + box
    else:
        bf = font(56 if short else 54, 500)
        for n, it in enumerate(items):
            last = n == len(items) - 1
            for i, ln in enumerate(wrap(d, it, bf, R - L - 44)):
                if i == 0: d.rounded_rectangle((L, y + 12, L + 10, y + bf.size + 6), 5, fill=MINT if last else SOFT)
                d.text((L + 44, y), ln, font=bf, fill=INK if last else "#b9c8ca"); y += int(bf.size * 1.3)
            y += 26 if short else 20
        end = y
    st = scene.get("stage")                    # diagram: 0-3 = link being tested, 4 = all fine; "broken" marks the fault
    cy0, rad = (1160, 54) if short else (806, 40)
    if st is not None and end < cy0 - rad - 16:
        names, bad = ["Laptop", "Router", "Internet", "Names"], scene.get("broken")
        x0, x1 = (L + 70, R - 70) if short else (L + 260, R - 260)
        xs = [x0 + i * (x1 - x0) // 3 for i in range(4)]
        dim, red = "#2b4148", "#f0907f"
        for i in range(3):
            c = red if bad == i + 1 else MINT if i < st or st == 4 else dim
            d.line((xs[i] + rad + 4, cy0, xs[i + 1] - rad - 4, cy0), fill=c, width=10 if short else 8)
        for i, x in enumerate(xs):
            on = i <= st or st == 4
            c = red if bad == i else MINT if on else dim
            d.ellipse((x - rad, cy0 - rad, x + rad, cy0 + rad), fill=c if on else PANEL, outline=c, width=6)
            t = "\u2717" if bad == i else "?" if i == st and 0 < st < 4 else ("\u2713" if on else "")
            d.text((x, cy0), t, font=ImageFont.truetype(MONO, int(rad * 1.04)), fill=BG, anchor="mm")
            d.text((x, cy0 + rad + (40 if short else 28)), names[i], font=font(36 if short else 30, 600), fill=INK if on else SOFT, anchor="mm")
    cf = font(64 if short else 42, 600)
    cl = wrap(d, caption, cf, R - L)
    cy = 1400 if short else H - 118 - int(cf.size * 1.25) * (len(cl) - 1)
    assert end <= cy - 6, f"Too much on screen in '{scene['title']}': {end} > {cy}"
    for ln in cl:
        x = L if short else (W - d.textlength(ln, font=cf)) / 2
        d.text((x, cy), ln, font=cf, fill=INK if not short else "#ffffff"); cy += int(cf.size * 1.25)
    d.rectangle((0, H - 10, W, H), fill="#17292f"); d.rectangle((0, H - 10, int(W * progress), H), fill=MINT)
    if spec.get("footer"):
        ff = font(34 if short else 24)
        d.text((L, 1640 if short else H - 50), spec["footer"], font=ff, fill=SOFT)
    return im

def recording(path):                              # Kayle's own voice: trim silent ends, even out the volume
    trim = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.1"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-af", f"highpass=f=70,{trim},areverse,{trim},areverse,loudnorm=I=-20:TP=-2:LRA=11",
        "-ac", "1", "-ar", "24000", "-f", "f32le", "-"], check=True, capture_output=True).stdout
    a = np.frombuffer(raw, dtype="float32")
    assert len(a) > 24000, f"{path} is silent or under a second"
    return a

def main(src, out):
    spec = json.load(open(src)); globals().update(spec.get("colors", {})); work = out + ".work"; os.makedirs(work, exist_ok=True)
    os.makedirs("voice", exist_ok=True)
    tts, SR = None, 24000
    clips = []                                   # (scene, visible items, text, audio)
    for s in spec["scenes"]:
        items = []
        for b in s["beats"]:
            if b.get("show"): items = items + [b["show"]]
            if b.get("audio"):
                a, SR = recording(b["audio"]), 24000
                clips.append((s, items, b["say"], np.concatenate([a, np.zeros(int(b.get("pause", .4) * SR), "float32")])))
                continue
            key = "voice/" + hashlib.sha1((spoken(b["say"]) + "bm_george").encode()).hexdigest() + ".wav"
            if not os.path.exists(key):
                if tts is None:
                    from kokoro_onnx import Kokoro
                    tts = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
                a, SR = tts.create(spoken(b["say"]), voice="bm_george", speed=1.0, lang="en-gb")
                sf.write(key, a, SR)
            a, SR = sf.read(key, dtype="float32")
            gap = b.get("pause", .25 if spec["format"] == "short" else .55)
            clips.append((s, items, b["say"], np.concatenate([a, np.zeros(int(gap * SR), "float32")])))
        if clips and spec["format"] != "short":
            c = clips[-1]; clips[-1] = (c[0], c[1], c[2], np.concatenate([c[3], np.zeros(int(.6 * SR), "float32")]))
    total = sum(len(c[3]) for c in clips) / SR
    print(f"length {int(total//60)}m {int(total%60)}s")
    t, listing, srt, chapters, n, seen = 0.0, [], [], [], 0, None
    frames_done = 0
    def stamp(x): ms = int(x * 1000); return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"
    for s, items, say, audio in clips:
        if s.get("chapter") != seen:
            seen = s.get("chapter"); chapters.append(f"{int(t//60)}:{int(t%60):02} {seen}")
        cs = chunks(shown(say), 34 if spec["format"] == "short" else 78); size = sum(map(len, cs)); dur = len(audio) / SR
        for c in cs:
            start = t; t += dur * len(c) / size
            srt.append(f"{len(srt)+1}\n{stamp(start)} --> {stamp(t)}\n{c}\n")
            frames = round(t * 30) - frames_done; frames_done += frames
            p = f"{work}/{n:04}"; n += 1
            draw(spec, s, items, c, t / total).save(p + ".png")
            if "--frames" in sys.argv: continue
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", p + ".png", "-vf", "format=yuv420p,loop=-1:1",
                "-frames:v", str(frames), "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-tune", "stillimage", "-pix_fmt", "yuv420p", p + ".mp4"], check=True)
            listing.append(f"file '{os.path.abspath(p)}.mp4'")
    base = out[:-4]
    open(base + ".srt", "w").write("\n".join(srt)); open(base + "-chapters.txt", "w").write("\n".join(chapters))
    if "--frames" in sys.argv: return
    open(work + "/list.txt", "w").write("\n".join(listing))
    sf.write(work + "/a.wav", np.concatenate([c[3] for c in clips]), SR)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", work + "/list.txt", "-i", work + "/a.wav", "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", base + ".tmp.mp4"], check=True)
    os.rename(base + ".tmp.mp4", out)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
