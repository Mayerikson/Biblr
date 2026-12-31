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


# --- MVP12: três ideias diferentes, em pé e deitada -------------------------------------------

SELO = (1130, 640, 1280, 720)      # canto onde o YouTube põe a duração; nenhum texto pode entrar

HORIZONTAL, VERTICAL = (1280, 720), (1080, 1920)
# Fonte OFL que o motor do MVP7 já usa e registra no dossiê.
CAPA_FONT = Path(__file__).with_name("motor") / "fontes" / "Montserrat-Black.ttf"
WHITE, YELLOW, INK = (255, 255, 255), (255, 214, 0), (14, 12, 24)


def _lines(text: str, limit: int) -> list[list[str]]:
    words = text.upper().split()
    options = []
    for count in range(1, min(limit, len(words)) + 1):
        for cuts in combinations(range(1, len(words)), count - 1):
            edges = (0, *cuts, len(words))
            options.append([" ".join(words[a:b]) for a, b in zip(edges, edges[1:])])
    return options


def lettering(picture, text: str, area: tuple[int, int, int, int], largest: int = 260) -> dict:
    """Largest capitals that fit the area, last line in yellow, black outline. Returns what was measured."""
    from PIL import ImageDraw, ImageFont, ImageStat

    draw, (left, top, right, bottom) = ImageDraw.Draw(picture), area
    for size in range(largest, 39, -4):
        font, stroke, pitch = ImageFont.truetype(str(CAPA_FONT), size), max(4, size // 14), round(size * .98)
        fits = []
        for lines in _lines(text, 4):
            width = max(draw.textbbox((0, 0), line, font=font, stroke_width=stroke, anchor="ls")[2] for line in lines)
            boxes = [draw.textbbox((left + stroke, i * pitch), line, font=font, stroke_width=stroke, anchor="ls")
                     for i, line in enumerate(lines)]
            height = boxes[-1][3] - boxes[0][1]
            if width + stroke <= right - left and height <= bottom - top:
                fits.append((max(b[2] for b in boxes) - left, lines, boxes, height))
        if not fits:
            continue
        _, lines, boxes, height = min(fits, key=lambda f: f[0])
        base = top + (bottom - top - height) // 2 - boxes[0][1]
        ink = (min(b[0] for b in boxes), base + boxes[0][1], max(b[2] for b in boxes), base + boxes[-1][3])
        back = ImageStat.Stat(picture.crop(tuple(round(v) for v in ink)).convert("RGB")).mean
        for i, line in enumerate(lines):
            draw.text((left + stroke, base + i * pitch), line, font=font, anchor="ls", stroke_width=stroke,
                      stroke_fill=INK, fill=YELLOW if i == len(lines) - 1 else WHITE)
        a, b = sorted((_luminance(YELLOW), _luminance(back)), reverse=True)
        return {"linhas": lines, "letra_px": size, "caixa": [round(v) for v in ink],
                "contraste": round((a + .05) / (b + .05), 2)}
    raise ValueError(f"o texto não cabe na capa: {text}")


def arrow(picture, points: list[tuple[float, float]], color=YELLOW, width: int = 18) -> None:
    """Curved arrow through three points (start, bend, tip)."""
    from math import atan2, cos, pi, sin

    from PIL import Image, ImageDraw

    layer = Image.new("RGBA", (picture.width * 2, picture.height * 2))
    draw = ImageDraw.Draw(layer)
    (x0, y0), (x1, y1), (x2, y2) = [(2 * x, 2 * y) for x, y in points]
    angle, head = atan2(y2 - y1, x2 - x1), width * 6
    stop = (x2 - cos(angle) * head * .7, y2 - sin(angle) * head * .7)
    path = [((1 - t) ** 2 * x0 + 2 * t * (1 - t) * x1 + t * t * stop[0],
             (1 - t) ** 2 * y0 + 2 * t * (1 - t) * y1 + t * t * stop[1]) for t in (i / 400 for i in range(401))]
    for fill, extra in ((INK, 16), (color, 0)):
        for x, y in path:
            r = width + extra
            draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)
        grow = head + extra * 2.2
        tip = (x2 + cos(angle) * extra * 1.4, y2 + sin(angle) * extra * 1.4)
        draw.polygon([tip, *((tip[0] - cos(angle + s) * grow, tip[1] - sin(angle + s) * grow)
                             for s in (pi / 5.5, -pi / 5.5))], fill=fill)
    small = layer.resize(picture.size, Image.Resampling.LANCZOS)
    picture.paste(small, (0, 0), small)


def sticker(subject, border: int = 9):
    """Cut-out with a white border, so that it separates from any background."""
    from PIL import Image, ImageChops, ImageFilter

    pad = border * 3
    canvas = Image.new("RGBA", (subject.width + 2 * pad, subject.height + 2 * pad))
    canvas.paste(subject, (pad, pad))
    alpha = canvas.getchannel("A")
    ring = alpha.filter(ImageFilter.GaussianBlur(border * .75)).point(lambda v: min(255, max(0, (v - 18) * 9)))
    out = Image.new("RGBA", canvas.size, (255, 255, 255, 0))
    out.putalpha(ImageChops.lighter(ring, alpha))
    return Image.alpha_composite(out, canvas)


def _place(picture, subject, center: tuple[float, float], width: float, border: int = 9) -> tuple:
    from PIL import Image, ImageFilter

    scale = width / subject.width
    item = sticker(subject.resize((round(width), max(1, round(subject.height * scale))), Image.Resampling.LANCZOS), border)
    x, y = round(center[0] - item.width / 2), round(center[1] - item.height / 2)
    shadow = Image.new("RGBA", picture.size)
    shadow.paste(Image.new("RGBA", item.size, (0, 0, 0, 150)), (x + 10, y + 18), item.getchannel("A"))
    shadow = shadow.filter(ImageFilter.GaussianBlur(16))
    picture.paste(shadow, (0, 0), shadow)
    picture.paste(item, (x, y), item)
    return x, y, x + item.width, y + item.height


def _vivid(image):
    from PIL import ImageEnhance

    return ImageEnhance.Contrast(ImageEnhance.Color(image).enhance(1.25)).enhance(1.08)


def _backdrop(image, size, glow: tuple[float, float], color=(236, 38, 46)):
    """The scene itself, blurred, in one strong color that glows behind the subject and darkens under the text."""
    from PIL import Image, ImageFilter, ImageOps

    w, h = size
    tone = ImageOps.fit(image, size).filter(ImageFilter.GaussianBlur(h / 24)).convert("L")
    light = ImageOps.invert(Image.radial_gradient("L")).resize((round(w * 1.7), round(h * 1.7)))
    halo = Image.new("L", size)
    halo.paste(light, (round(w * glow[0] - light.width / 2), round(h * glow[1] - light.height / 2)))
    halo = Image.blend(halo, tone, .18)
    return Image.composite(Image.new("RGB", size, color), Image.new("RGB", size, INK), halo)


def _fade(picture, side: str, reach: float):
    """Darkens one side so the lettering has a calm area behind it."""
    from PIL import Image

    w, h = picture.size
    if side == "esquerda":
        ramp = Image.new("L", (w, 1))
        ramp.putdata([round(225 * max(0, 1 - x / (w * reach))) for x in range(w)])
    else:
        ramp = Image.new("L", (1, h))
        ramp.putdata([round(225 * max(0, 1 - y / (h * reach))) for y in range(h)])
    return Image.composite(Image.new("RGB", picture.size, INK), picture, ramp.resize(picture.size))


def coverage(subject, width: float, size: tuple[int, int]) -> float:
    """Share of the cover, in percent, that the cut-out really fills at that width."""
    from PIL import ImageStat

    height = width * subject.height / subject.width
    return round(100 * ImageStat.Stat(subject.getchannel("A")).mean[0] / 255 * width * height / (size[0] * size[1]), 1)


def cover_action(image, subject, text: str, size: tuple[int, int]):
    """Idea 1: the subject in action, cut out over its own blurred scene."""
    w, h = size
    tall = h > w
    picture = _backdrop(image, size, (.5, .68) if tall else (.27, .5))
    if tall:
        wide = min(w * .98, h * .52 * subject.width / subject.height)
        _place(picture, _vivid_rgba(subject), (w * .5, h * .64), wide)
        facts = lettering(picture, text, (70, 170, w - 70, round(h * .38)), 300)
    else:
        wide = min(w * .58, h * 1.02 * subject.width / subject.height)
        box = _place(picture, _vivid_rgba(subject), (w * .27, h * .52), wide)
        facts = lettering(picture, text, (min(round(w * .58), box[2] - 12), 40, w - 30, h - 110))
    return picture, {**facts, "assunto_pct": coverage(subject, wide, size)}


def cover_focus(image, target: tuple[float, float] | None, text: str, size: tuple[int, int]):
    """Idea 2: one detail very close, with an arrow to the exact point the script talks about.

    Without a target there is no arrow: pointing at the wrong place is worse than not pointing.
    """
    from PIL import Image, ImageFilter, ImageOps

    w, h = size
    source, pointed, target = _vivid(image), target is not None, target or (.5, .5)
    if h > w:
        picture = ImageOps.fit(source, size, Image.Resampling.LANCZOS)
        # A cena é deitada: encosta embaixo e continua para cima com a própria cor.
        part = (w / source.width) / (h * .60 / source.height)      # quanto da largura cabe em pé
        left = min(max(0, .5 - part / 2), max(0, target[0] - part * .12))
        face = ImageOps.fit(source, (w, round(h * .60)), Image.Resampling.LANCZOS,
                            centering=(left / (1 - part) if part < 1 else .5, .5))
        picture = picture.filter(ImageFilter.GaussianBlur(60))
        mask = Image.new("L", (1, face.height))
        mask.putdata([min(255, round(255 * y / (face.height * .10))) for y in range(face.height)])
        top = h - face.height
        picture.paste(face, (0, top), mask.resize(face.size))
        picture = _fade(picture, "cima", .62)
        ratio = max(face.width / source.width, face.height / source.height)
        point = ((target[0] - left) * source.width * ratio, top + target[1] * source.height * ratio)
        facts = lettering(picture, text, (70, 170, w - 70, round(h * .39)), 300)
        if not pointed:
            return picture, facts
        start = (w * .5, max(facts["caixa"][3] + 20, point[1] - h * .22))
        arrow(picture, [start, (start[0] - 30, (start[1] + point[1]) / 2), point], width=20)
        return picture, facts
    zoom = 1.0
    face = ImageOps.fit(source, (round(w * zoom), round(h * zoom)), Image.Resampling.LANCZOS)
    shift = round(w * .17)
    picture = Image.new("RGB", size, INK)
    edge = face.crop((0, 0, 40, face.height)).resize((shift + 60, face.height)).filter(ImageFilter.GaussianBlur(30))
    picture.paste(edge, (0, 0))
    mask = Image.new("L", (face.width, 1))
    mask.putdata([min(255, x * 3) for x in range(face.width)])
    picture.paste(face, (shift, 0), mask.resize(face.size))
    picture = _fade(picture, "esquerda", .62)
    point = (shift + target[0] * face.width, target[1] * face.height)
    facts = lettering(picture, text, (44, 180, round(w * .47), h - 40))
    if not pointed:
        return picture, facts
    left, top, right, bottom = facts["caixa"]
    if point[1] < top:      # alvo acima do texto: a seta sai por cima; senão, sai pelo lado
        start = (w * .16, top - 14)
        arrow(picture, [start, (start[0] + 40, point[1] - 30), point], width=15)
    else:
        start = (right + 24, (top + bottom) / 2)
        arrow(picture, [start, ((start[0] + point[0]) / 2, min(start[1], point[1]) - 50), point], width=15)
    return picture, facts


def cover_steps(subject, text: str, size: tuple[int, int], turns=(180, -65, 0), colors=((92, 38, 214), (8, 84, 196))):
    """Idea 3: a small drawing that explains, repeating the cut-out along the movement.

    With a list of three cut-outs, each one is a step of a sequence and nothing is rotated.
    """
    from PIL import Image, ImageOps

    w, h = size
    ramp = Image.new("L", (1, h))
    ramp.putdata([round(255 * y / h) for y in range(h)])
    picture = Image.composite(Image.new("RGB", size, colors[1]), Image.new("RGB", size, colors[0]), ramp.resize(size))
    # Virado de cabeça para baixo sem trocar o lado para onde olha.
    figures = [_vivid_rgba(s) for s in (subject if isinstance(subject, list) else [subject])]
    figure = figures[0]
    if len(figures) > 1:      # cenas diferentes: todas com a mesma área, para nenhuma sumir
        area = figure.width * figure.height
        poses = [f.resize((round(f.width * k), round(f.height * k)), Image.Resampling.LANCZOS)
                 for f in figures for k in [(area / (f.width * f.height)) ** .5]]
    else:
        poses = [ImageOps.flip(figure) if t == 180 else figure.rotate(t, Image.Resampling.BICUBIC, expand=True) for t in turns]
    poses = [p.crop(p.getbbox()) for p in poses]
    area = figure.width * figure.height
    if h > w:
        centers, unit = ((w * .30, h * .415), (w * .68, h * .605), (w * .34, h * .82)), w * .48
        room = (70, 150, w - 70, round(h * .29))
    else:
        centers, unit = ((w * .17, h * .27), (w * .51, h * .33), (w * .82, h * .67)), w * .335
        room = (44, round(h * .55), round(w * .60), h - 36)
    shares = []
    for pose, center in zip(poses, centers):
        # mesma escala nas três posições
        scale = unit * unit * figure.height / figure.width / area
        scale = min(scale, (h * (.50 if w > h else .24) / max(p.height for p in poses)) ** 2)
        _place(picture, pose, center, pose.width * scale ** .5, 7)
        shares.append(coverage(pose, pose.width * scale ** .5, size))
    for a, b, bend in zip(centers, centers[1:], (-1, 1) if h > w else (1, 1)):
        dx, dy = b[0] - a[0], b[1] - a[1]
        start, tip = (a[0] + dx * .40, a[1] + dy * .40), (a[0] + dx * .66, a[1] + dy * .66)
        push = .22 * bend
        middle = ((start[0] + tip[0]) / 2 - dy * push, (start[1] + tip[1]) / 2 + dx * push)
        arrow(picture, [start, middle, tip], width=13 if h < w else 17)
    return picture, {**lettering(picture, text, room), "assunto_pct": max(shares)}      # só a maior figura conta


def _vivid_rgba(subject):
    out = _vivid(subject.convert("RGB")).convert("RGBA")
    out.putalpha(subject.getchannel("A"))
    return out
