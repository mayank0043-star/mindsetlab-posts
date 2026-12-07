"""Animated 'Sunrise' Reels for @themindsetlab2027 (1080x1920, H.264 + soft beat).

Look: drifting dusk-to-sunrise gradient, a sun that rises through the video, glowing particles
floating up, words that pop in one by one, and *starred* words highlighted on a yellow pill.

Usage: python3 build_reels_v2.py content.json [file ...]
Content format is the same as reels_content.json. Wrap words in *asterisks* to highlight them.
"""
import json, math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
MONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"
POP = "/usr/share/fonts/truetype/google-fonts/Poppins-{}.ttf"
YEL, INKD, WHITE = (255, 204, 77), (30, 22, 52), (255, 255, 255)
HANDLE = "@themindsetlab2027"


def mont(size, wght=800):
    f = ImageFont.truetype(MONT, size)
    f.set_variation_by_axes([wght])
    return f


def grad(top, mid, bot):
    y = np.linspace(0, 1, H)[:, None]
    def lerp(a, b, t):
        return np.array(a)[None, None, :] * (1 - t[..., None]) + np.array(b)[None, None, :] * t[..., None]
    t1 = np.clip(y / 0.6, 0, 1)
    t2 = np.clip((y - 0.6) / 0.4, 0, 1)
    g = np.where((y < 0.6)[..., None], lerp(top, mid, t1), lerp(mid, bot, t2))
    g = np.repeat(g, W, axis=1)
    return Image.fromarray(g.astype(np.uint8))


G_A = grad((24, 20, 58), (92, 44, 110), (232, 110, 80))     # dusk
G_B = grad((40, 38, 96), (168, 72, 104), (255, 168, 92))    # sunrise


def sun_layer(r):
    c = 4 * r
    s = Image.new("RGBA", (c * 2, c * 2), (255, 190, 110, 0))
    d = ImageDraw.Draw(s)
    for i, a in ((2.0, 40), (1.6, 60), (1.25, 90)):
        rr = int(r * i)
        d.ellipse((c - rr, c - rr, c + rr, c + rr), fill=(255, 190, 110, a))
    s = s.filter(ImageFilter.GaussianBlur(r * 0.35))
    d = ImageDraw.Draw(s)
    d.ellipse((c - r, c - r, c + r, c + r), fill=(255, 214, 140, 255))
    return s


SUN = sun_layer(170)
random.seed(7)
PARTS = [dict(x=random.uniform(0, W), y0=random.uniform(0, H), sp=random.uniform(40, 120),
              r=random.uniform(2, 6), ph=random.uniform(0, 6.28)) for _ in range(55)]


def background(t, total):
    k = 0.5 - 0.5 * math.cos(math.pi * min(t / total, 1))
    bg = Image.blend(G_A, G_B, k).convert("RGBA")
    sy = int(H * 1.05 - k * 400)  # sun rises
    bg.alpha_composite(SUN, (W // 2 - SUN.width // 2, sy - SUN.height // 2))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for p in PARTS:
        y = (p["y0"] - p["sp"] * t) % H
        x = p["x"] + 18 * math.sin(t * 0.8 + p["ph"])
        a = int(110 + 90 * math.sin(t * 2 + p["ph"]))
        r = p["r"]
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 230, 180, max(0, a)))
    bg.alpha_composite(lay)
    return bg


def tokens(text):
    """Split into lines of (word, highlighted). '\n' forces a break."""
    import re
    out = []
    for para in text.replace("'", "’").split("\n"):
        toks = []
        for seg in re.split(r"(\*[^*]+\*)", para):
            if seg.startswith("*") and seg.endswith("*") and len(seg) > 2:
                toks.append((seg[1:-1], True))
            else:
                toks += [(w, False) for w in seg.split(" ") if w]
        out.append(toks)
    return out


_d = ImageDraw.Draw(Image.new("RGB", (1, 1)))


def layout(text, font, maxw=900):
    space = _d.textlength(" ", font=font)
    lines = []
    for para in tokens(text):
        cur, wcur = [], 0
        for w, hl in para:
            ww = _d.textlength(w, font=font) + (28 if hl else 0)
            if cur and wcur + space + ww > maxw:
                lines.append((cur, wcur)); cur, wcur = [], 0
            wcur += (space if cur else 0) + ww
            cur.append((w, hl, ww))
        if cur:
            lines.append((cur, wcur))
    lh = int(font.size * 1.32)
    y0 = int(H * 0.42 - len(lines) * lh / 2)
    words = []
    for i, (ln, lw) in enumerate(lines):
        x = (W - lw) / 2
        for w, hl, ww in ln:
            words.append(dict(w=w, hl=hl, x=x, y=y0 + i * lh, ww=ww))
            x += ww + space
    return words, lh


def word_img(wd, font, color):
    pad = 14 if wd["hl"] else 0
    bb = _d.textbbox((0, 0), wd["w"], font=font)
    h = int(font.size * 1.25)
    im = Image.new("RGBA", (int(wd["ww"]) + 8, h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if wd["hl"]:
        d.rounded_rectangle((0, 4, wd["ww"], h + 2), radius=18, fill=YEL + (255,))
        d.text((pad, (h - (bb[3] - bb[1])) / 2 - bb[1] + 2), wd["w"], font=font, fill=INKD)
    else:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad + 3, (h - (bb[3] - bb[1])) / 2 - bb[1] + 6), wd["w"], font=font, fill=(0, 0, 0, 110))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)))
        ImageDraw.Draw(im).text((pad, (h - (bb[3] - bb[1])) / 2 - bb[1] + 2), wd["w"], font=font, fill=color)
    return im


def back_out(t):
    t = min(max(t, 0), 1)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def build_scene(sc, is_cta):
    if is_cta:
        parts = [("Save this.\nShare it with someone who needs it.", mont(64, 700), WHITE, 0.0),
                 ("Follow *@themindsetlab2027*", mont(58, 800), WHITE, 0.0)]
        items = []
        y_off = -130
        for txt, f, col, _ in parts:
            words, lh = layout(txt, f)
            for wd in words:
                wd["y"] += y_off
            y_off += 260
            items += [(wd, f, col) for wd in words]
    else:
        if sc.get("kind") == "hook":
            f = mont(104, 900)
        elif sc.get("small"):
            f = mont(52, 600)
        else:
            f = mont(84, 800)
        words, lh = layout(sc["text"], f)
        items = [(wd, f, WHITE) for wd in words]
    imgs = []
    for i, (wd, f, col) in enumerate(items):
        imgs.append((word_img(wd, f, col), wd["x"] - (14 if wd["hl"] else 0) + (14 if wd["hl"] else 0), wd["y"], 0.15 + i * 0.11))
    return imgs


def duration(sc, is_cta):
    if is_cta:
        return 3.8
    n = len(sc["text"].split())
    return round(min(max(1.6 + n * 0.32, 3.0), 5.4), 2)


def frame(t_abs, total, sc_imgs, t, dur, kicker, fade_out):
    bg = background(t_abs, total)
    d = ImageDraw.Draw(bg)
    # top chrome
    d.rounded_rectangle((96, 180, W - 96, 188), radius=4, fill=(255, 255, 255, 70))
    d.rounded_rectangle((96, 180, 96 + int((W - 192) * t_abs / total), 188), radius=4, fill=YEL)
    kf = mont(34, 700)
    kw = _d.textlength(kicker.upper(), font=kf)
    d.text(((W - kw) / 2, 230), kicker.upper(), font=kf, fill=(255, 235, 200))
    hf = ImageFont.truetype(POP.format("Medium"), 34)
    hw = _d.textlength(HANDLE, font=hf)
    d.text(((W - hw) / 2, 1290), HANDLE, font=hf, fill=(255, 245, 230))
    out_a = 1.0
    if fade_out and t > dur - 0.3:
        out_a = max(0.0, (dur - t) / 0.3)
    for im, x, y, delay in sc_imgs:
        p = (t - delay) / 0.35
        if p <= 0:
            continue
        s = max(0.01, back_out(p) * 0.5 + 0.5) if p < 1 else 1.0
        a = min(1.0, p * 1.6) * out_a
        if a <= 0:
            continue
        lay = im
        if s != 1.0:
            lay = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
        if a < 1:
            lay = lay.copy()
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
        cx, cy = x + im.width / 2, y + im.height / 2
        bg.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))
    return bg.convert("RGB")


def audio(path, seconds, root):
    sr = 44100
    t = np.arange(int(sr * seconds)) / sr
    pad = sum(np.sin(2 * np.pi * root * r * t + i) * a for i, (r, a) in
              enumerate(((1, .3), (1.26, .22), (1.5, .22), (2, .12), (0.5, .35))))
    pad *= 0.65 + 0.35 * np.sin(2 * np.pi * 0.1 * t)
    beat = np.zeros_like(t)
    bl = int(0.18 * sr)
    kt = np.arange(bl) / sr
    kick = np.sin(2 * np.pi * (55 + 90 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 16)
    for b in np.arange(2.0, seconds - 1.5, 0.6):  # ~100 bpm, starts after the hook lands
        i = int(b * sr)
        beat[i:i + bl] += kick[: len(beat[i:i + bl])]
    sig = pad / np.max(np.abs(pad)) * 0.14 + beat * 0.22
    env = np.minimum(1, t / 1.2) * np.minimum(1, (seconds - t) / 1.5)
    sig = np.convolve(sig * env, np.ones(12) / 12, mode="same")
    st = (np.stack([sig, np.roll(sig, 220)], axis=1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(st.tobytes())


def build(p):
    scenes = [(s, False) for s in p["scenes"]] + [({}, True)]
    durs = [duration(s, c) for s, c in scenes]
    total = sum(durs)
    out = os.path.join(HERE, p["file"] + ".mp4")
    wav = out[:-4] + ".wav"
    audio(wav, total, p.get("root_hz", 196.0))
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264",
                           "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac",
                           "-b:a", "128k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    el = 0.0
    hook_k = p["scenes"][0].get("kicker", "Mindset")
    for (sc, cta), dur in zip(scenes, durs):
        imgs = build_scene(sc, cta)
        k = "Before you go" if cta else (sc.get("kicker") or hook_k)
        for i in range(int(round(dur * FPS))):
            t = i / FPS
            ff.stdin.write(frame(el + t, total, imgs, t, dur, k, not cta).tobytes())
        el += dur
    ff.stdin.close(); ff.wait(); os.remove(wav)
    hook = p["scenes"][0]
    frame(total * 0.5, total, build_scene(hook, False), 9, 99, hook_k, False).save(
        out[:-4] + "_cover.jpg", quality=92)
    return out, total


if __name__ == "__main__":
    src = sys.argv[1]
    only = sys.argv[2:]
    for p in json.load(open(src)):
        if only and p["file"] not in only:
            continue
        o, tot = build(p)
        print(os.path.basename(o), f"{tot:.1f}s", f"{os.path.getsize(o)/1e6:.1f} MB")
