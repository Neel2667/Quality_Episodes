#!/usr/bin/env python3
"""Composite razor-sharp 2-4 word typography onto AI-generated hero artwork.

Strictly obeys Phase C & Phase G rules:
- Hero artwork is 100% AI-generated (never Canvas/SVG/HTML drawings)
- Long thumbnails: exact 1280x720 JPG (< 1.8 MB), max 2-4 punchy words, bottom-right clear, zero title word overlap
- Short covers: exact 1080x1920 JPG (< 1.8 MB), max 2-4 punchy words, strictly inside y=12-78% (clear of top UI icons)
- Generates 200px mobile glance verification sheet
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path("/home/user/Quality_Episodes")
THUMBS = ROOT / "lessplained/episodes/ep01/thumbs"
FONTS = ROOT / "lessplained/brand/fonts"
FONT_BLACK = str(FONTS / "Outfit-Black.ttf")
FONT_XBOLD = str(FONTS / "Outfit-ExtraBold.ttf")


def add_dark_scrim(img: Image.Image, box: tuple, max_alpha: int = 165):
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    d.rounded_rectangle(box, radius=28, fill=(7, 11, 24, max_alpha))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=32))
    return Image.alpha_composite(img.convert("RGBA"), overlay)


def draw_bold_line(draw: ImageDraw.ImageDraw, pos: tuple, text: str, font: ImageFont.FreeTypeFont,
                   fill: tuple, stroke_fill=(8, 12, 28, 245), stroke_width: int = 8, anchor="la"):
    x, y = pos
    # Crisp subtle drop shadow
    draw.text((x + 4, y + 6), text, font=font, fill=(4, 7, 15, 215), stroke_fill=(4, 7, 15, 215), stroke_width=stroke_width, anchor=anchor)
    draw.text((x, y), text, font=font, fill=fill, stroke_fill=stroke_fill, stroke_width=stroke_width, anchor=anchor)


def compose_long(raw_path: Path, out_path: Path, lines: list, x_pos: int, y_start: int, font_size: int):
    im = Image.open(raw_path).convert("RGB")
    # Fit & center-crop cleanly to exact 1280x720
    tw, th = 1280, 720
    ratio = max(tw / im.width, th / im.height)
    nw, nh = int(round(im.width * ratio)), int(round(im.height * ratio))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - tw) // 2
    top = (nh - th) // 2
    im = im.crop((left, top, left + tw, top + th)).convert("RGBA")

    # Subtle dark scrim ONLY behind text (never covering bottom-right duration zone!)
    im = add_dark_scrim(im, (x_pos - 24, y_start - 28, x_pos + 490, y_start + len(lines) * (font_size + 8) + 20), max_alpha=145)

    draw = ImageDraw.Draw(im)
    font = ImageFont.truetype(FONT_BLACK, font_size)
    y = y_start
    for text, color in lines:
        draw_bold_line(draw, (x_pos, y), text, font, fill=color, stroke_width=9)
        y += int(font_size * 0.96)

    # Keep bottom-right 280x110 strictly untouched & clean for YouTube duration badge
    final = im.convert("RGB")
    final.save(out_path, "JPEG", quality=91, optimize=True)
    return out_path.stat().st_size


def compose_short_cover(raw_path: Path, out_path: Path, lines: list, y_center: int, font_size: int, scrim_alpha: int = 175):
    im = Image.open(raw_path).convert("RGB")
    tw, th = 1080, 1920
    ratio = max(tw / im.width, th / im.height)
    nw, nh = int(round(im.width * ratio)), int(round(im.height * ratio))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - tw) // 2
    top = (nh - th) // 2
    im = im.crop((left, top, left + tw, top + th)).convert("RGBA")

    font = ImageFont.truetype(FONT_BLACK, font_size)
    line_h = int(font_size * 1.04)
    total_h = line_h * len(lines)
    y_start = y_center - total_h // 2
    # Enforce STRICT y = 12%..78% (230..1497 px of 1920)
    assert y_start >= 240 and (y_start + total_h) <= 1450, f"Cover text out of safe band: {y_start}..{y_start+total_h}"

    im = add_dark_scrim(im, (70, y_start - 34, 960, y_start + total_h + 30), max_alpha=scrim_alpha)
    draw = ImageDraw.Draw(im)
    y = y_start
    for text, color in lines:
        draw_bold_line(draw, (540, y), text, font, fill=color, stroke_width=11, anchor="ma")
        y += line_h

    final = im.convert("RGB")
    final.save(out_path, "JPEG", quality=91, optimize=True)
    return out_path.stat().st_size


def main():
    WHITE = (248, 250, 252, 255)
    AMBER = (251, 191, 36, 255)
    CYAN = (56, 189, 248, 255)
    CORAL = (251, 113, 133, 255)

    specs = []
    # 3 Long Thumbnails (1280x720, zero overlap with "Why Your Body Clock Isn't 24 Hours")
    s1 = compose_long(
        THUMBS / "raw_long_1.jpg",
        THUMBS / "long_thumb_1_1280x720.jpg",
        [("25 DAYS", WHITE), ("LOST", AMBER)],
        x_pos=56, y_start=150, font_size=122,
    )
    specs.append({"file": "long_thumb_1_1280x720.jpg", "dims": "1280x720", "text": "25 DAYS LOST", "bytes": s1})

    s2 = compose_long(
        THUMBS / "raw_long_2.jpg",
        THUMBS / "long_thumb_2_1280x720.jpg",
        [("BROKEN", WHITE), ("SINCE 1962", AMBER)],
        x_pos=42, y_start=196, font_size=94,
    )
    specs.append({"file": "long_thumb_2_1280x720.jpg", "dims": "1280x720", "text": "BROKEN SINCE 1962", "bytes": s2})

    s3 = compose_long(
        THUMBS / "raw_long_3.jpg",
        THUMBS / "long_thumb_3_1280x720.jpg",
        [("DRIFTING", WHITE), ("+11 MIN", CYAN)],
        x_pos=54, y_start=430, font_size=108,
    )
    specs.append({"file": "long_thumb_3_1280x720.jpg", "dims": "1280x720", "text": "DRIFTING +11 MIN", "bytes": s3})

    # 3 Short Covers (1080x1920, text strictly y=12-78%, zero title word overlap)
    c1 = compose_short_cover(
        THUMBS / "raw_short_1.jpg",
        THUMBS / "short_1_cover_1080x1920.jpg",
        [("WRONG", WHITE), ("MONTH", AMBER), ("ALONE", CYAN)],
        y_center=495, font_size=140, scrim_alpha=165,
    )
    specs.append({"file": "short_1_cover_1080x1920.jpg", "dims": "1080x1920", "text": "WRONG MONTH ALONE", "bytes": c1})

    c2 = compose_short_cover(
        THUMBS / "raw_short_2.jpg",
        THUMBS / "short_2_cover_1080x1920.jpg",
        [("BLIND TO", WHITE), ("IMAGES", CYAN)],
        y_center=410, font_size=132, scrim_alpha=195,
    )
    specs.append({"file": "short_2_cover_1080x1920.jpg", "dims": "1080x1920", "text": "BLIND TO IMAGES", "bytes": c2})

    c3 = compose_short_cover(
        THUMBS / "raw_short_3.jpg",
        THUMBS / "short_3_cover_1080x1920.jpg",
        [("NASA", WHITE), ("CAVE TRAP", AMBER)],
        y_center=440, font_size=142, scrim_alpha=205,
    )
    specs.append({"file": "short_3_cover_1080x1920.jpg", "dims": "1080x1920", "text": "NASA CAVE TRAP", "bytes": c3})

    # Build 200px mobile glance verification strip
    card_w, card_h = 200, 112
    strip = Image.new("RGB", (660, 150), (15, 23, 42))
    for idx, fname in enumerate(["long_thumb_1_1280x720.jpg", "long_thumb_2_1280x720.jpg", "long_thumb_3_1280x720.jpg"]):
        im = Image.open(THUMBS / fname).resize((200, 112), Image.Resampling.LANCZOS)
        strip.paste(im, (20 + idx * 215, 19))
    strip.save(THUMBS / "mobile_glance_200px.jpg", "JPEG", quality=92)

    # Build 160px Short cover mobile glance strip
    cstrip = Image.new("RGB", (640, 310), (15, 23, 42))
    for idx, fname in enumerate(["short_1_cover_1080x1920.jpg", "short_2_cover_1080x1920.jpg", "short_3_cover_1080x1920.jpg"]):
        im = Image.open(THUMBS / fname).resize((155, 276), Image.Resampling.LANCZOS)
        cstrip.paste(im, (70 + idx * 185, 17))
    cstrip.save(THUMBS / "mobile_glance_shorts_160px.jpg", "JPEG", quality=92)

    # Clean raw intermediates from final delivery directory? Keep them in thumbs/raw_sources/ for provenance!
    raw_dir = THUMBS / "raw_ai_artwork"
    raw_dir.mkdir(exist_ok=True)
    for p in THUMBS.glob("raw_*.jpg"):
        p.rename(raw_dir / p.name)

    print(json.dumps(specs, indent=2))
    assert all(s["bytes"] < 1_800_000 for s in specs), "One or more thumbs exceed 1.8 MB!"


if __name__ == "__main__":
    main()
