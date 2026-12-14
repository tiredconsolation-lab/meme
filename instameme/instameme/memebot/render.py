"""Render classic top/bottom-text memes with Pillow and save them as JPEG."""
import io
import math
import os

import requests
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "C:/Windows/Fonts/impact.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]

# Instagram feed images must be between 4:5 and 1.91:1
MIN_RATIO, MAX_RATIO = 0.8, 1.91


def _font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def _wrap(draw, text, font, max_width):
    lines, line = [], ""
    for word in text.upper().split():
        trial = (line + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def _fit(draw, text, max_width, max_height, start_size):
    size = start_size
    while size > 14:
        font = _font(size)
        lines = _wrap(draw, text, font, max_width)
        line_h = font.getbbox("Ag")[3] + 4
        if len(lines) * line_h <= max_height and all(
            draw.textlength(l, font=font) <= max_width for l in lines
        ):
            return font, lines, line_h
        size -= 2
    font = _font(14)
    return font, _wrap(draw, text, font, max_width), font.getbbox("Ag")[3] + 4


def _draw_block(draw, lines, font, line_h, width, y, stroke):
    for line in lines:
        w = draw.textlength(line, font=font)
        draw.text(
            ((width - w) / 2, y),
            line,
            font=font,
            fill="white",
            stroke_width=stroke,
            stroke_fill="black",
        )
        y += line_h


def render_meme(image, top, bottom):
    """image: PIL.Image. Returns a PIL.Image (RGB) with captions burned in."""
    img = image.convert("RGB")
    # Normalise size so text looks consistent
    target_w = 1080
    scale = target_w / img.width
    img = img.resize((target_w, int(img.height * scale)), Image.LANCZOS)

    # Pad to an Instagram-legal aspect ratio if needed
    ratio = img.width / img.height
    if ratio < MIN_RATIO:
        new_w = math.ceil(img.height * MIN_RATIO) + 1
        canvas = Image.new("RGB", (new_w, img.height), "white")
        canvas.paste(img, ((new_w - img.width) // 2, 0))
        img = canvas
    elif ratio > MAX_RATIO:
        new_h = math.ceil(img.width / MAX_RATIO) + 1
        canvas = Image.new("RGB", (img.width, new_h), "white")
        canvas.paste(img, (0, (new_h - img.height) // 2))
        img = canvas

    # Instagram's maximum width is 1440px; keep files a sensible size
    if img.width > 1440:
        s = 1440 / img.width
        img = img.resize((1440, int(img.height * s)), Image.LANCZOS)

    draw = ImageDraw.Draw(img)
    w, h = img.size
    margin = int(w * 0.04)
    box_w = w - 2 * margin
    box_h = int(h * 0.28)
    start = max(28, int(w * 0.095))
    stroke = max(2, int(w * 0.006))

    if top:
        font, lines, lh = _fit(draw, top, box_w, box_h, start)
        _draw_block(draw, lines, font, lh, w, margin // 2, stroke)
    if bottom:
        font, lines, lh = _fit(draw, bottom, box_w, box_h, start)
        y = h - len(lines) * lh - margin
        _draw_block(draw, lines, font, lh, w, y, stroke)
    return img


def render_from_url(url, top, bottom, out_path):
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    img = render_meme(Image.open(io.BytesIO(r.content)), top, bottom)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, "JPEG", quality=92)
    return out_path
