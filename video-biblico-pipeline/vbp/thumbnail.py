"""Thumbnail composition and choice. Measures legibility; never predicts CTR."""
from __future__ import annotations

from itertools import combinations
from pathlib import Path

SIZE = (1280, 720)
MARGIN = 60
TEXT_BOTTOM = 630            # keeps clear of the player's duration badge
TEXT_HEIGHT = 330
FONTS = ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf",
         "/System/Library/Fonts/Supplemental/Arial Bold.ttf")
PREFERRED = ("low_angle", "close_up")
GOLD = (255, 215, 0)


def _font(size: int):
    from PIL import ImageFont
    for candidate in FONTS:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def fit_text(draw, text: str, width: int, height: int):
    """Largest font, over every line break, whose real ink fits the box."""
    words = text.split()
    layouts = []
    for lines in range(1, min(3, len(words)) + 1):
        for cuts in combinations(range(1, len(words)), lines - 1):
            edges = (0, *cuts, len(words))
            layouts.append("\n".join(" ".join(words[a:b]) for a, b in zip(edges, edges[1:])))
    for size in range(190, 15, -6):
        font, stroke = _font(size), max(2, size // 20)
        for layout in layouts:
            box = draw.multiline_textbbox((0, 0), layout, font=font, stroke_width=stroke, spacing=size // 8)
            if box[2] - box[0] <= width and box[3] - box[1] <= height:
                return layout, font, stroke, size, box
    raise ValueError("texto da thumbnail não cabe na área segura")


def _luminance(rgb) -> float:
    parts = [(c / 255) / 12.92 if c / 255 <= .03928 else ((c / 255 + .055) / 1.055) ** 2.4 for c in rgb]
    return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]


def compose(image, text: str):
    """Return the finished picture and measured layout facts."""
    from PIL import Image, ImageDraw, ImageOps, ImageStat

    picture = ImageOps.fit(image.convert("RGB"), SIZE, Image.Resampling.LANCZOS, centering=(.5, .4))
    text = " ".join(str(text or "").upper().split())
    if not text:
        return picture, {"text_box": None, "font_size": None, "contrast_ratio": None}
    shade = Image.new("L", (1, SIZE[1]))
    shade.putdata([round(190 * max(0, (y - 250) / (SIZE[1] - 250))) for y in range(SIZE[1])])
    picture = Image.composite(Image.new("RGB", SIZE), picture, shade.resize(SIZE))
    draw = ImageDraw.Draw(picture)
    layout, font, stroke, size, box = fit_text(draw, text, SIZE[0] - 2 * MARGIN, TEXT_HEIGHT)
    x, y = MARGIN - box[0], TEXT_BOTTOM - box[3]
    area = (MARGIN, y + box[1], MARGIN + box[2] - box[0], TEXT_BOTTOM)
    back = ImageStat.Stat(picture.crop(tuple(map(round, area)))).mean
    a, b = sorted((_luminance(GOLD), _luminance(back)), reverse=True)
    draw.multiline_text((x, y), layout, font=font, fill=GOLD, stroke_width=stroke,
                        stroke_fill=(0, 0, 0), spacing=size // 8)
    return picture, {"text_box": [round(v) for v in area], "font_size": size,
                     "contrast_ratio": round((a + .05) / (b + .05), 2)}


def fingerprint(image) -> int:
    """64-bit difference hash, for spotting repeated pictures."""
    small = image.convert("L").resize((9, 8))
    data = small.tobytes()
    return sum(1 << (y * 8 + x) for y in range(8) for x in range(8)
               if data[y * 9 + x] > data[y * 9 + x + 1])


def similar(a: int, b: int, limit: int = 5) -> bool:
    return (a ^ b).bit_count() <= limit


def strength(image, shot: str) -> dict:
    """Simple image facts at phone size; higher total is easier to read small."""
    from PIL import ImageFilter, ImageOps, ImageStat

    small = ImageOps.fit(image.convert("L"), (320, 180))
    contrast = min(1.0, ImageStat.Stat(small).stddev[0] / 64)
    mean = ImageStat.Stat(small).mean[0] / 255
    exposure = max(0.0, 1 - abs(mean - .45) / .45)
    edges = small.filter(ImageFilter.FIND_EDGES)
    top = ImageStat.Stat(edges.crop((4, 4, 316, 110))).mean[0]
    bottom = ImageStat.Stat(edges.crop((4, 110, 316, 176))).mean[0]
    detail = min(1.0, top / 30)
    calm = max(0.0, 1 - bottom / 60)
    total = .35 * contrast + .25 * exposure + .2 * detail + .1 * calm + .1 * (shot in PREFERRED)
    return {"contrast": round(contrast, 3), "exposure": round(exposure, 3), "detail": round(detail, 3),
            "calm_text_area": round(calm, 3), "preferred_shot": shot in PREFERRED, "total": round(total, 4)}


def rank(frames: list[dict], limit: int = 3) -> list[dict]:
    """frames: {scene_id, shot, image}. Keeps visually distinct candidates only."""
    rows = sorted(({**f, "facts": strength(f["image"], f["shot"]), "hash": fingerprint(f["image"])}
                   for f in frames), key=lambda r: (-r["facts"]["total"], r["scene_id"]))
    chosen: list[dict] = []
    for row in rows:
        if len(chosen) < limit and not any(similar(row["hash"], c["hash"]) for c in chosen):
            chosen.append(row)
    return chosen
