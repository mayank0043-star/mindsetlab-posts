"""Render mindset Reels (1080x1920, H.264 + soft ambient pad) for @themindsetlab2027.

Usage: python3 build_reels.py [content.json]
Writes <file>.mp4 and <file>_cover.jpg next to this script.
"""
import json, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FD = "/usr/share/fonts/truetype/google-fonts/"
W, H, FPS = 1080, 1920, 30
M, TW = 96, 860
NAVY, CREAM, GOLD = (27, 31, 46), (247, 244, 238), (196, 156, 82)
SOFT = (160, 163, 175)
HANDLE = "@themindsetlab2027"


def lora(size, wght=500):
    f = ImageFont.truetype(FD + "Lora-Variable.ttf", size)
    f.set_variation_by_axes([wght])
    return f


def pop(size, style="Regular"):
    return ImageFont.truetype(FD + f"Poppins-{style}.ttf", size)


_d = ImageDraw.Draw(Image.new("RGB", (1, 1)))


def wrap(text, font, width):
    text = text.replace("'", "\u2019")
    out = []
    for para in text.split("\n"):
        line = ""
        for w in para.split(" "):
            t = (line + " " + w).strip()
            if _d.textlength(t, font=font) <= width:
                line = t
            else:
                if line:
                    out.append(line)
                line = w
        out.append(line)
    return out


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def scene_layers(sc, is_cta=False):
    """Return list of (rgba_image, x, y, appear_delay) for a scene."""
    layers = []
    kind = sc.get("kind", "beat")
    if is_cta:
        lines = [("Found this useful?", lora(92, 600), CREAM),
                 ("Save it. Share it with someone who needs it.", pop(44, "Light"), SOFT),
                 ("Follow " + HANDLE, pop(50, "Medium"), GOLD),
                 ("One idea a day.", pop(42, "Light"), SOFT)]
        blocks = []
        for txt, f, col in lines:
            for ln in wrap(txt, f, TW):
                blocks.append((ln, f, col))
    else:
        if kind == "hook":
            f, col, lh = lora(118, 600), CREAM, 140
        elif sc.get("small"):
            f, col, lh = pop(56, "Light"), SOFT, 80
        else:
            f, col, lh = lora(96, 500), (GOLD if sc.get("accent") else CREAM), 112
        blocks = [(ln, f, col) for ln in wrap(sc["text"], f, TW)]
    # vertical layout
    heights = [int(f.size * (1.3 if f.path.endswith("Variable.ttf") else 1.5)) for _, f, _ in blocks]
    if is_cta:
        heights = [h + (30 if i in (len(blocks) - 3, len(blocks) - 2) else 0) for i, h in enumerate(heights)]
    total = sum(heights)
    y = int(H * 0.45 - total / 2)
    for i, ((ln, f, col), h) in enumerate(zip(blocks, heights)):
        im = Image.new("RGBA", (W, h + 40), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((M, 10), ln, font=f, fill=col)
        layers.append((im, y - 10, 0.25 + i * 0.22))
        y += h
    return layers


def duration(sc, is_cta=False):
    if is_cta:
        return 3.6
    words = len(sc["text"].split())
    return round(min(max(1.4 + words * 0.30, 3.0), 5.2), 2)


def chrome(base, kicker, progress):
    d = ImageDraw.Draw(base)
    d.text((M, 250), kicker.upper(), font=pop(34, "Medium"), fill=GOLD)
    d.line((M, 302, M + 80, 302), fill=GOLD, width=4)
    d.rectangle((M, 190, W - M, 196), fill=(52, 57, 74))
    d.rectangle((M, 190, M + int((W - 2 * M) * progress), 196), fill=GOLD)
    f = pop(32, "Light")
    d.text((M, 1480), HANDLE, font=f, fill=SOFT)


def render_frame(layers, t, dur, kicker, progress, fade_out=True):
    base = Image.new("RGB", (W, H), NAVY)
    chrome(base, kicker, progress)
    out_a = 1.0
    if fade_out and t > dur - 0.35:
        out_a = max(0.0, (dur - t) / 0.35)
    for im, y, delay in layers:
        p = ease((t - delay) / 0.55)
        a = p * out_a
        if a <= 0:
            continue
        dy = int((1 - p) * 40)
        lay = im
        if a < 1:
            lay = im.copy()
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
        base.paste(lay, (0, y + dy), lay)
    return base


def pad_audio(path, seconds, root):
    sr = 44100
    t = np.arange(int(sr * seconds)) / sr
    ratios = [1.0, 1.189, 1.498, 2.0, 0.5]  # minor-ish chord + octave + sub
    sig = np.zeros_like(t)
    for i, r in enumerate(ratios):
        lfo = 0.6 + 0.4 * np.sin(2 * np.pi * (0.07 + 0.03 * i) * t + i)
        sig += lfo * np.sin(2 * np.pi * root * r * t + i * 0.7) * (0.5 if r == 0.5 else 0.3)
    # gentle smoothing (cheap low-pass)
    k = 40
    sig = np.convolve(sig, np.ones(k) / k, mode="same")
    env = np.minimum(1, t / 2.0) * np.minimum(1, (seconds - t) / 2.0)
    sig = sig * env
    sig = sig / np.max(np.abs(sig)) * 0.18
    st = np.stack([sig, np.roll(sig, 300)], axis=1)
    data = (st * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(data.tobytes())


def build(p):
    scenes = [(s, False) for s in p["scenes"]] + [({}, True)]
    durs = [duration(s, c) for s, c in scenes]
    total = sum(durs)
    out = os.path.join(HERE, p["file"] + ".mp4")
    wav = os.path.join(HERE, p["file"] + ".wav")
    pad_audio(wav, total, p["root_hz"])
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-c:a", "aac", "-b:a", "128k", "-shortest",
           "-movflags", "+faststart", out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    elapsed = 0.0
    hook_kicker = p["scenes"][0].get("kicker", "Mindset")
    for (sc, is_cta), dur in zip(scenes, durs):
        layers = scene_layers(sc, is_cta)
        kicker = "Before you go" if is_cta else (sc.get("kicker") or hook_kicker)
        n = int(round(dur * FPS))
        for i in range(n):
            t = i / FPS
            prog = (elapsed + t) / total
            fr = render_frame(layers, t, dur, kicker, prog, fade_out=not is_cta)
            ff.stdin.write(fr.tobytes())
        elapsed += dur
    ff.stdin.close(); ff.wait()
    os.remove(wav)
    # cover: hook fully shown
    hook = p["scenes"][0]
    cov = render_frame(scene_layers(hook), 10, 99, hook.get("kicker", "Mindset"), 0.0, fade_out=False)
    cov.save(os.path.join(HERE, p["file"] + "_cover.jpg"), quality=92)
    return out, total


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "reels_content.json")
    only = sys.argv[2:]  # optional file names to build
    for p in json.load(open(src)):
        if only and p["file"] not in only:
            continue
        out, total = build(p)
        print(os.path.basename(out), f"{total:.1f}s", f"{os.path.getsize(out)/1e6:.1f} MB")
