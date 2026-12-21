#!/usr/bin/env python3
"""Prepare fallback 16:9 scenes (s05 blurred fill, s08<-s07, s12b<-s12a) and 1280x720 thumbnail."""
from collections import deque
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
REFS = ROOT / "references"
SCENES = ROOT / "assets" / "scenes"
SHORTS = ROOT / "assets" / "shorts"


def make_s05_16x9() -> None:
    src = Image.open(SHORTS / "s05_9x16.jpg").convert("RGB")
    w, h = 1920, 1080

    # Blurred background fill (no stretching of main subject)
    bg_scale = max(w / src.width, h / src.height)
    bg_w = int(round(src.width * bg_scale))
    bg_h = int(round(src.height * bg_scale))
    bg = src.resize((bg_w, bg_h), Image.Resampling.LANCZOS)
    left = (bg_w - w) // 2
    top = (bg_h - h) // 2
    bg = bg.crop((left, top, left + w, top + h))
    bg = bg.filter(ImageFilter.GaussianBlur(radius=34))
    bg = ImageEnhance.Brightness(bg).enhance(0.68)

    # Crisp centered 9:16 subject scaled to full 1080px height
    fg_h = h
    fg_w = int(round(src.width * (fg_h / src.height)))
    fg = src.resize((fg_w, fg_h), Image.Resampling.LANCZOS).convert("RGBA")

    # Soft feather on left/right edges of fg so it blends seamlessly into blurred stable glow
    mask = Image.new("L", (fg_w, fg_h), 255)
    m_draw = ImageDraw.Draw(mask)
    feather = 44
    for x in range(feather):
        alpha = int(255 * (x / feather))
        m_draw.line([(x, 0), (x, fg_h)], fill=alpha)
        m_draw.line([(fg_w - 1 - x, 0), (fg_w - 1 - x, fg_h)], fill=alpha)
    fg.putalpha(mask)

    canvas = bg.convert("RGBA")
    canvas.paste(fg, ((w - fg_w) // 2, 0), fg)
    canvas.convert("RGB").save(SCENES / "s05.png", quality=95)
    print("Saved s05.png (1920x1080 blurred fill)")


def copy_fallbacks() -> None:
    s07 = Image.open(SCENES / "s07.jpg").convert("RGB")
    s07.save(SCENES / "s08.png", quality=95)
    print("Saved s08.png (fallback from s07)")

    s12a = Image.open(SCENES / "s12a.jpg").convert("RGB")
    s12a.save(SCENES / "s12b.png", quality=95)
    print("Saved s12b.png (fallback from s12a)")


def extract_lili_closeup_rgba() -> Image.Image:
    """Flood-fill remove the light-blue sky background from ref_closeup.jpg keeping Lili intact."""
    im = Image.open(REFS / "ref_closeup.jpg").convert("RGBA")
    w, h = im.size
    px = im.load()

    # Sky background is light blue (R < G <= B, bright, not dark outline).
    # Flood-fill from all 4 borders to avoid touching Lili's interior white wool or eyes.
    visited = bytearray(w * h)
    q = deque()

    def is_sky(r: int, g: int, b: int) -> bool:
        # Sky/clouds in ref_closeup are cool light-blue/white outside the dark brown outline
        return (b >= r + 8 and b >= 195 and g >= 185) or (r >= 225 and g >= 232 and b >= 240)

    for x in range(w):
        q.append((x, 0))
        q.append((x, h - 1))
    for y in range(h):
        q.append((0, y))
        q.append((w - 1, y))

    while q:
        x, y = q.popleft()
        idx = y * w + x
        if visited[idx]:
            continue
        visited[idx] = 1
        r, g, b, _ = px[x, y]
        if is_sky(r, g, b):
            px[x, y] = (r, g, b, 0)
            if x > 0:
                q.append((x - 1, y))
            if x + 1 < w:
                q.append((x + 1, y))
            if y > 0:
                q.append((x, y - 1))
            if y + 1 < h:
                q.append((x, y + 1))

    # Smooth alpha edge slightly
    alpha = im.split()[3].filter(ImageFilter.GaussianBlur(radius=1.2))
    im.putalpha(alpha)
    return im


def make_thumbnail() -> None:
    w, h = 1280, 720

    # Clean deep dark-blue starry night gradient sky (no background characters!)
    sky = Image.new("RGB", (w, h), (10, 18, 48))
    sky_draw = ImageDraw.Draw(sky)
    for y in range(h):
        t = y / h
        r = int(8 + 14 * (1 - t))
        g = int(16 + 24 * (1 - t))
        b = int(46 + 44 * (1 - t))
        sky_draw.line([(0, y), (w, y)], fill=(r, g, b))

    # Add soft twinkling stars across the upper sky
    import random
    rng = random.Random(42)
    for _ in range(110):
        sx = rng.randint(10, w - 10)
        sy = rng.randint(10, int(h * 0.72))
        sr = rng.choice([1, 1, 2, 2, 3])
        col = rng.choice([(255, 250, 210), (255, 235, 150), (210, 230, 255)])
        sky_draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=col)

    # Paste ONLY the top Star of Bethlehem glow from s09a.jpg (top 310px, well above camels/characters)
    star_src = Image.open(SCENES / "s09a.jpg").convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
    star_crop = star_src.crop((180, 0, 880, 300)).convert("RGBA")
    star_mask = Image.new("L", star_crop.size, 0)
    sm_draw = ImageDraw.Draw(star_mask)
    sm_draw.ellipse((60, -40, star_crop.width - 60, star_crop.height - 15), fill=240)
    star_mask = star_mask.filter(ImageFilter.GaussianBlur(radius=38))
    star_crop.putalpha(star_mask)

    canvas = sky.convert("RGBA")
    canvas.paste(star_crop, (270, 0), star_crop)

    # Right side: Baby Jesus in the glowing manger cropped from s05_9x16.jpg
    manger_src = Image.open(SHORTS / "s05_9x16.jpg").convert("RGB")
    mw, mh = manger_src.size
    # Center-middle portion contains Mary, Joseph, and Baby Jesus in the glowing manger
    manger_crop = manger_src.crop((0, int(mh * 0.22), mw, int(mh * 0.72)))
    manger_crop = manger_crop.resize((680, 560), Image.Resampling.LANCZOS).convert("RGBA")
    manger_crop = ImageEnhance.Color(manger_crop).enhance(1.15)
    m_mask = Image.new("L", manger_crop.size, 0)
    mm_draw = ImageDraw.Draw(m_mask)
    mm_draw.ellipse((30, 20, 650, 540), fill=255)
    m_mask = m_mask.filter(ImageFilter.GaussianBlur(radius=36))
    manger_crop.putalpha(m_mask)
    canvas.paste(manger_crop, (620, 110), manger_crop)

    # Warm golden halo behind Lili & manger
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g_draw = ImageDraw.Draw(glow)
    g_draw.ellipse((740, 170, 1200, 610), fill=(255, 215, 95, 70))
    g_draw.ellipse((460, -80, 820, 280), fill=(255, 235, 130, 85))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=55))
    canvas = Image.alpha_composite(canvas, glow)

    # Left side: official close-up of Ovelhinha Lili
    lili = extract_lili_closeup_rgba()
    lili_h = 610
    lili_w = int(round(lili.width * (lili_h / lili.height)))
    lili = lili.resize((lili_w, lili_h), Image.Resampling.LANCZOS)
    canvas.paste(lili, (-35, 95), lili)

    # Bottom gradient scrim so yellow text pops with high contrast
    scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(scrim)
    for y in range(520, h):
        a = int(175 * ((y - 520) / (h - 520)))
        s_draw.line([(0, y), (w, y)], fill=(8, 12, 32, a))
    canvas = Image.alpha_composite(canvas, scrim)

    # Text at bottom: "JESUS NASCEU!" in large rounded yellow letters with dark outline
    draw = ImageDraw.Draw(canvas)
    font_path = "C:/Windows/Fonts/comicbd.ttf"
    font = ImageFont.truetype(font_path, 112)
    text = "JESUS NASCEU!"
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=14)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (w - tw) // 2
    ty = h - th - 36

    # Soft drop shadow
    draw.text((tx + 5, ty + 8), text, font=font, fill=(10, 8, 20, 200), stroke_width=14, stroke_fill=(10, 8, 20, 200))
    # Main yellow text with thick dark outline
    draw.text((tx, ty), text, font=font, fill=(255, 224, 48, 255), stroke_width=14, stroke_fill=(28, 16, 8, 255))

    canvas.convert("RGB").save(ROOT / "thumbnail_1280x720.png", quality=95)
    print("Saved thumbnail_1280x720.png (1280x720)")


if __name__ == "__main__":
    make_s05_16x9()
    copy_fallbacks()
    make_thumbnail()
