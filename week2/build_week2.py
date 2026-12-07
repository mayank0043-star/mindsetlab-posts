"""Render week 2 carousels for @themindsetlab2027 (14-20 Dec 2026)."""
import json, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FD = "/usr/share/fonts/truetype/google-fonts/"
W, H = 1080, 1350
M = 96  # side margin
CREAM, NAVY = (245, 240, 232), (27, 31, 46)
GOLD = (184, 146, 74)
INK, INK_SOFT = (34, 38, 52), (110, 110, 118)
WHITE, WHITE_SOFT = (247, 244, 238), (170, 172, 182)
HANDLE = "@themindsetlab2027"


def lora(size, wght=500):
    f = ImageFont.truetype(FD + "Lora-Variable.ttf", size)
    try:
        f.set_variation_by_axes([wght])
    except Exception:
        pass
    return f


def pop(size, style="Regular"):
    return ImageFont.truetype(FD + f"Poppins-{style}.ttf", size)


def wrap(draw, text, font, width):
    out = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            t = (line + " " + word).strip()
            if draw.textlength(t, font=font) <= width:
                line = t
            else:
                if line:
                    out.append(line)
                line = word
        out.append(line)
    return out


def block(draw, x, y, text, font, fill, width, lh):
    for ln in wrap(draw, text, font, width):
        draw.text((x, y), ln, font=font, fill=fill)
        y += lh
    return y


def kicker(draw, text, color):
    f = pop(26, "Medium")
    draw.text((M, 110), text.upper(), font=f, fill=GOLD)
    draw.line((M, 152, M + 64, 152), fill=GOLD, width=3)


def footer(draw, soft, page=None):
    f = pop(24, "Light")
    tw = draw.textlength(HANDLE, font=f)
    draw.text((W - M - tw, H - 110), HANDLE, font=f, fill=soft)
    if page:
        draw.text((M, H - 110), page, font=f, fill=soft)


def slide(spec, dark, page):
    bg, fg, soft = (NAVY, WHITE, WHITE_SOFT) if dark else (CREAM, INK, INK_SOFT)
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    kicker(d, spec["kicker"], fg)
    kind = spec.get("kind", "point")
    tw = W - 2 * M
    if kind == "cover":
        y = 400
        y = block(d, M, y, spec["title"], lora(84, 600), fg, tw, 104)
        y += 40
        if spec.get("sub"):
            y = block(d, M, y, spec["sub"], pop(34, "Light"), soft, tw, 52)
        d.text((M, H - 230), "Swipe", font=pop(32, "Medium"), fill=GOLD)
        ax = M + d.textlength("Swipe", font=pop(32, "Medium")) + 18
        d.line((ax, H - 208, ax + 44, H - 208), fill=GOLD, width=3)
        d.polygon([(ax + 44, H - 217), (ax + 58, H - 208), (ax + 44, H - 199)], fill=GOLD)
    elif kind == "quote":
        d.text((M - 6, 330), "“", font=lora(200, 700), fill=GOLD)
        y = 520
        y = block(d, M, y, spec["title"], lora(76, 500), fg, tw, 98)
        y += 30
        d.line((M, y, M + 48, y), fill=GOLD, width=3)
        y += 30
        d.text((M, y), spec["author"], font=pop(34, "Medium"), fill=fg)
        if spec.get("source"):
            d.text((M, y + 50), spec["source"], font=pop(26, "Light"), fill=soft)
    elif kind == "cta":
        y = 420
        y = block(d, M, y, spec["title"], lora(80, 600), fg, tw, 100)
        y += 40
        y = block(d, M, y, spec["sub"], pop(34, "Light"), soft, tw, 52)
        y += 70
        d.text((M, y), "Follow " + HANDLE, font=pop(36, "Medium"), fill=GOLD)
        d.text((M, y + 56), "One idea a day.", font=pop(30, "Light"), fill=soft)
    else:  # point, vertically centred
        tf, bf = lora(70, 600), pop(40, "Light")
        tl = wrap(d, spec["title"], tf, tw)
        bl = wrap(d, spec.get("body", ""), bf, tw) if spec.get("body") else []
        total = (190 if spec.get("num") else 0) + len(tl) * 90 + (44 + len(bl) * 62 if bl else 0)
        y = max(230, (H - total) // 2 - 20)
        if spec.get("num"):
            d.text((M, y), spec["num"], font=lora(120, 600), fill=GOLD)
            y += 190
        y = block(d, M, y, spec["title"], tf, fg, tw, 90)
        if bl:
            y += 44
            block(d, M, y, spec["body"], bf, fg, tw, 62)
    footer(d, soft, page)
    return im


CTA = {"kind": "cta", "kicker": "Before you go", "title": "Found this useful?",
       "sub": "Save it for later. Share it with someone who needs it today."}

POSTS = json.load(open(os.path.join(HERE, "week2_content.json")))

if __name__ == "__main__":
    for p in POSTS:
        slides = p["slides"] + [CTA]
        n = len(slides)
        for i, s in enumerate(slides):
            dark = (i % 2 == 1) if p.get("start_light", True) else (i % 2 == 0)
            if s.get("kind") == "cta":
                dark = True
            page = f"{i + 1} / {n}"
            im = slide(s, dark, page)
            fn = os.path.join(HERE, f"{p['file']}_slide{i + 1}.jpg")
            im.save(fn, quality=92)
        print(p["file"], n, "slides")
