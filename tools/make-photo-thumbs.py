#!/usr/bin/env python3
"""Photo thumbnails for the blog cards (home page, /blog/ and "Keep reading" in every article).

    python3 tools/make-photo-thumbs.py            # build all thumbnails + update alt texts
    python3 tools/make-photo-thumbs.py --preview /tmp/preview-thumbnails.png

Requires Pillow only (pip3 install pillow).

NEW ARTICLE? Add ONE line to THUMBS below (key = the folder name in /blog/), then run the script.
It writes assets/img/thumb-<slug>.webp (800x500) and thumb-<slug>-400.webp (400x250),
updates the alt text of every <img src="/assets/img/thumb-<slug>.webp"> in all .html files,
and warns if the same photo would sit next to itself in any card grid.
"""
import glob
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# --------------------------------------------------------------------------------------------
# CONTENT: slug -> (photo, layout, badge, [line 1, line 2], alt text)
#   photo  : key of PHOTOS below
#   layout : "cut"     = transparent product PNG, centred on the right with a shadow
#            "photo"   = opaque photo covering the right 55%, fading into the dark side
#            "graphic" = no photo; a drawn graphic on the right (PHOTOS[...]['draw']: 'rating' or 'coupon').
#                        Use it for brands we have no licensed product photos of.
#   badge  : 2-3 words, shown in uppercase. Start with "⚠ " to get a warning icon.
# --------------------------------------------------------------------------------------------
THUMBS = {
    'natural-shilajit-review': ('nat-box', 'photo', 'Our review', ['Natural Shilajit', 'Review'],
        'Natural Shilajit resin jar in its open box with the title Natural Shilajit Review'),
    'natural-shilajit-coupon': ('nat-tabs', 'photo', 'Dec 2026 offers', ['Natural Shilajit', 'Coupon'],
        'Natural Shilajit tablets box with the title Natural Shilajit Coupon'),
    'shilajit-honey-sticks': ('soft', 'cut', 'Worth it?', ['Shilajit', 'Honey Sticks'],
        'Jar of soft shilajit resin with the title Shilajit Honey Sticks: Worth It'),
    'shilajit-coffee-and-tea': ('drops', 'photo', 'Easy recipes', ['Shilajit', 'Coffee & Tea'],
        'Shilajit drops on dark rock with the title Shilajit Coffee and Tea: Easy Recipes'),
    'where-to-buy-shilajit': ('resin', 'cut', 'Buyer guide', ['Where to Buy', 'Real Shilajit'],
        'Jar of shilajit resin with the title Where to Buy Real Shilajit'),
    'is-shilajit-worth-it': ('woman', 'photo', 'Honest answer', ['Is Shilajit', 'Worth It?'],
        'Smiling woman after a workout with the title Is Shilajit Worth It: An Honest Answer'),
    'best-shilajit-supplement': ('woman', 'photo', 'Top brands 2026', ['Best Shilajit', 'Supplement'],
        'Smiling woman after a workout with the title Best Shilajit Supplement: Top Brands 2026'),
    'best-shilajit-drops': ('drops', 'photo', 'Top picks 2026', ['Best Shilajit', 'Drops'],
        'Bottles of liquid shilajit drops on dark rock with the title Best Shilajit Drops'),
    'best-shilajit-capsules': ('resin', 'cut', 'Pills vs resin', ['Best Shilajit', 'Capsules'],
        'Jar of shilajit resin with the title Best Shilajit Capsules: Pills vs Resin'),
    'best-purified-shilajit': ('soft', 'cut', 'Lab-tested', ['Best Purified', 'Shilajit'],
        'Jar of soft shilajit resin with the title Best Purified Shilajit: Lab-Tested'),
    'best-gold-grade-shilajit': ('resin', 'cut', 'Label decoded', ['Gold Grade', 'Shilajit?'],
        'Jar of shilajit resin with the title Gold Grade Shilajit: Label Decoded'),
    'best-shilajit-for-men': ('drops', 'photo', 'Top picks 2026', ['Best Shilajit', 'for Men'],
        'Shilajit drops on dark rock with the title Best Shilajit for Men: Top Picks 2026'),
    'best-shilajit-for-women': ('woman', 'photo', 'Safe picks 2026', ['Best Shilajit', 'for Women'],
        'Smiling woman after a workout with the title Best Shilajit for Women: Safe Picks 2026'),
    'best-shilajit-for-energy': ('soft', 'cut', 'Daily energy', ['Shilajit for', 'Energy'],
        'Jar of soft shilajit resin with the title Best Shilajit for Energy'),
    'best-shilajit-for-testosterone': ('resin', 'cut', 'What works', ['Shilajit &', 'Testosterone'],
        'Jar of shilajit resin with the title Best Shilajit for Testosterone: What Works'),
    'shilajit-gummies': ('drops', 'photo', 'Do they work?', ['Shilajit', 'Gummies?'],
        'Shilajit liquid drops on dark rock with the title Shilajit Gummies: Do They Work'),
    'what-is-shilajit': ('resin', 'cut', "Beginner's guide", ['What Is', 'Shilajit?'],
        'Jar of purified shilajit resin with the title What Is Shilajit'),
    'shilajit-benefits': ('woman', 'photo', 'What research says', ['Real Benefits', 'or Hype?'],
        'Smiling woman after a workout with the title Shilajit Benefits: Real or Hype'),
    'how-to-take-shilajit-resin': ('soft', 'cut', 'Step by step', ['How to Take', 'Resin'],
        'Jar of soft shilajit resin with a spatula and the title How to Take Shilajit Resin'),
    'how-to-spot-fake-shilajit': ('drops', 'photo', 'Real vs fake', ['6 Simple', 'Tests'],
        'Shilajit drops on raw mountain rock with the title How to Spot Fake Shilajit: 6 Simple Tests'),
    'shilajit-resin-vs-capsules-vs-powder': ('resin', 'cut', 'Which is best?', ['Resin, Pills', 'or Powder?'],
        'Shilajit resin jar with the title Shilajit Resin vs Capsules vs Powder'),
    'shilajit-for-men': ('drops', 'photo', "Men's guide", ['Shilajit', 'for Men'],
        'Bottles of shilajit drops on dark rock with the title Shilajit for Men'),
    'shilajit-for-women': ('soft', 'cut', "Women's guide", ['Shilajit', 'for Women'],
        'Jar of soft shilajit resin with the title Shilajit for Women'),
    'shilajit-side-effects': ('woman', 'photo', '⚠ Safety first', ['Side Effects', '& Safety'],
        'Woman holding a water bottle with the title Shilajit Side Effects and Safety'),
    'best-time-to-take-shilajit': ('resin', 'cut', 'Best time', ['Morning', 'or Night?'],
        'Shilajit resin jar with the title Best Time to Take Shilajit: Morning or Night'),
    'altai-vs-himalayan-shilajit': ('drops', 'photo', 'Which source?', ['Altai vs', 'Himalayan'],
        'Shilajit on raw mountain rock with the title Altai vs Himalayan Shilajit'),
    'shilajit-and-fulvic-acid': ('resin', 'cut', "What's inside", ['Fulvic Acid', 'Explained'],
        'Jar of shilajit resin with the title Shilajit and Fulvic Acid Explained'),
    'shilajit-for-athletes': ('woman', 'photo', 'Train & recover', ['Shilajit for', 'Athletes'],
        'Athletic woman flexing after a workout with the title Shilajit for Athletes'),
}

# Source photos (never mirrored: several show text on the packaging).
# 'focus' = (x0, x1) part of the source image that must stay visible in "photo" layout.
PHOTOS = {
    'resin': {'file': 'product-shilajit-resin.png'},
    'soft': {'file': 'product-soft-resin.png'},
    'drops': {'file': 'product-sun-dried.png', 'focus': (600, 1392)},
    'woman': {'file': 'woman-workout-stone.png', 'focus': (140, 606)},
    'nat-box': {'file': 'natural-resin-box.png', 'focus': (60, 1020)},   # © Natural Shilajit (affiliate media)
    'nat-tabs': {'file': 'natural-tablets.png', 'focus': (60, 870)},     # © Natural Shilajit (affiliate media)
    'rating': {'draw': 'rating'},   # drawn editorial-score card (no product photo)
    'coupon': {'draw': 'coupon'},   # drawn coupon ticket (no product photo)
}

# --------------------------------------------------------------------------------------------
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHOTO_DIR = os.path.join(ROOT, 'assets', 'img', 'photos', 'original')
OUT_DIR = os.path.join(ROOT, 'assets', 'img')
FONT_HEAD = os.path.join(ROOT, 'assets', 'fonts', 'cormorant-garamond-latin-700-normal.woff2')
FONT_BADGE = os.path.join(ROOT, 'tools', 'fonts', 'inter-latin-700-normal.woff2')

W, H = 800, 500
INK, INK2 = (0x1C, 0x1A, 0x17), (0x2A, 0x26, 0x22)
GOLD, GOLD_LIGHT, CREAM = (0xB8, 0x89, 0x3B), (0xD4, 0xA4, 0x54), (0xFA, 0xF6, 0xEE)

TEXT_X = 34                 # left margin of the text column
TEXT_MAX_W = 335            # text column never wider than this (ends at x = 369)
PHOTO_X = int(W * 0.45)     # "photo" layout covers the right 55% (starts at x = 360)
FADE_W = 120                # width of the fade from dark into the photo
CUT_BOX = (330, 360)        # max size of a transparent product
CUT_CENTER = (603, 250)     # centre of the product on the right


def font(path, size):
    return ImageFont.truetype(path, size)


def text_w(draw, s, f, spacing=0, stroke=0):
    b = draw.textbbox((0, 0), s, font=f, stroke_width=stroke)
    return b[2] - b[0] + spacing * max(0, len(s) - 1)


def draw_spaced(draw, xy, s, f, fill, spacing):
    x, y = xy
    for ch in s:
        draw.text((x, y), ch, font=f, fill=fill)
        x += draw.textlength(ch, font=f) + spacing


def background():
    """Dark diagonal gradient ink -> ink-2."""
    img = Image.new('RGB', (W, H), INK)
    px = img.load()
    for y in range(H):
        for x in range(W):
            t = (x / W) * 0.65 + (y / H) * 0.35
            px[x, y] = tuple(round(INK[c] + (INK2[c] - INK[c]) * t) for c in range(3))
    return img


def glow(img, center, radius, strength):
    """Soft gold radial glow."""
    layer = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(layer)
    cx, cy = center
    d.ellipse((cx - radius, cy - radius * 0.8, cx + radius, cy + radius * 0.8), fill=int(255 * strength))
    layer = layer.filter(ImageFilter.GaussianBlur(radius * 0.45))
    gold = Image.new('RGB', (W, H), GOLD)
    return Image.composite(gold, img, layer)


def mountain_line(img, x0=0, x1=W):
    """Thin gold mountain ridge along the bottom (brand motif)."""
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    peaks = [(0, 488), (70, 462), (120, 478), (190, 444), (260, 474), (330, 452), (400, 480),
             (470, 456), (545, 476), (610, 440), (690, 472), (750, 458), (800, 474)]
    pts = [(x, y) for x, y in peaks if x0 <= x <= x1] or peaks
    d.line(pts, fill=GOLD + (190,), width=2, joint='curve')
    # tiny snow caps on the two tallest peaks
    for px, py in ((190, 444), (610, 440)):
        if x0 <= px <= x1:
            d.polygon([(px - 9, py + 7), (px, py), (px + 9, py + 7), (px, py + 4)], fill=CREAM + (200,))
    img.paste(layer, (0, 0), layer)


def place_cut(img, photo):
    """Transparent product PNG, trimmed, fitted into CUT_BOX, with a soft shadow. Returns its box."""
    src = Image.open(os.path.join(PHOTO_DIR, photo['file'])).convert('RGBA')
    src = src.crop(src.getchannel('A').getbbox())
    scale = min(CUT_BOX[0] / src.width, CUT_BOX[1] / src.height)
    prod = src.resize((round(src.width * scale), round(src.height * scale)), Image.LANCZOS)
    x = CUT_CENTER[0] - prod.width // 2
    y = CUT_CENTER[1] - prod.height // 2 + 10
    # shadow: blurred dark ellipse under the product
    sh = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh).ellipse((x + prod.width * 0.08, y + prod.height - 18,
                                x + prod.width * 0.92, y + prod.height + 18), fill=170)
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    img.paste(Image.new('RGB', (W, H), (8, 7, 6)), (0, 0), sh)
    img.paste(prod, (x, y), prod)
    return (x, y, x + prod.width, y + prod.height)


def place_photo(img, photo):
    """Opaque photo covering the right 55%, cropped around 'focus', fading into the dark left."""
    src = Image.open(os.path.join(PHOTO_DIR, photo['file'])).convert('RGB')
    tw, th = W - PHOTO_X, H
    scale = th / src.height
    fx0, fx1 = photo.get('focus', (0, src.width))
    crop_w = tw / scale
    cx = (fx0 + fx1) / 2
    left = max(0, min(src.width - crop_w, cx - crop_w / 2))
    part = src.crop((round(left), 0, round(left + crop_w), src.height)).resize((tw, th), Image.LANCZOS)
    mask = Image.new('L', (tw, th), 255)
    mp = mask.load()
    for x in range(FADE_W):
        a = round(255 * (x / FADE_W) ** 1.6)
        for y in range(th):
            mp[x, y] = a
    img.paste(part, (PHOTO_X, 0), mask)
    # subtle darkening at the bottom so the gold line stays visible
    shade = Image.new('L', (W, H), 0)
    sp = shade.load()
    for y in range(H - 90, H):
        v = round(120 * ((y - (H - 90)) / 90))
        for x in range(PHOTO_X, W):
            sp[x, y] = v
    img.paste(Image.new('RGB', (W, H), INK), (0, 0), shade)
    return (PHOTO_X, 0, W, H)


def star(img, d, cx, cy, r, fill, clip=1.0):
    """5-point star; clip < 1 draws only the left part (partial star)."""
    import math
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    if clip >= 1:
        d.polygon(pts, fill=fill)
        return
    layer = Image.new('L', (W, H), 0)
    ImageDraw.Draw(layer).polygon(pts, fill=255)
    ImageDraw.Draw(layer).rectangle((cx - r + 2 * r * clip, 0, W, H), fill=0)
    img.paste(Image.new('RGB', (W, H), fill), (0, 0), layer)


def place_graphic(img, kind, rating=None):
    """Drawn graphic on the right (no photo). Returns its box."""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 432, 96, 762, 404
    # soft shadow
    sh = Image.new('L', (W, H), 0)
    sy0, sy1 = (y0 + 40, y1 - 40) if kind == 'coupon' else (y0, y1)
    ImageDraw.Draw(sh).rounded_rectangle((x0 + 6, sy0 + 14, x1 + 6, sy1 + 18), radius=26, fill=150)
    img.paste(Image.new('RGB', (W, H), (8, 7, 6)), (0, 0), sh.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(img)
    if kind == 'rating':
        d.rounded_rectangle((x0, y0, x1, y1), radius=26, fill=CREAM)
        f_big = font(FONT_HEAD, 132)
        f_sm = font(FONT_HEAD, 46)
        f_lab = font(FONT_BADGE, 17)
        num = rating or '4.4'
        bw = d.textbbox((0, 0), num, font=f_big)
        sw = d.textbbox((0, 0), '/ 5', font=f_sm)
        total = (bw[2] - bw[0]) + 14 + (sw[2] - sw[0])
        tx = (x0 + x1 - total) / 2
        top = y0 + 52
        d.text((tx - bw[0], top - bw[1]), num, font=f_big, fill=INK)
        d.text((tx + (bw[2] - bw[0]) + 14 - sw[0], top + (bw[3] - bw[1]) - (sw[3] - sw[1]) - sw[1]), '/ 5', font=f_sm, fill=(110, 102, 91))
        val = float(num)
        cx0 = (x0 + x1) / 2 - 2 * 46
        for i in range(5):
            star(img, d, cx0 + i * 46, 300, 19, (226, 216, 200))
            part = max(0.0, min(1.0, val - i))
            if part > 0:
                star(img, d, cx0 + i * 46, 300, 19, GOLD, clip=part)
        lab = 'EDITORIAL SCORE'
        lw = text_w(d, lab, f_lab, spacing=2)
        draw_spaced(d, ((x0 + x1 - lw) / 2, 344), lab, f_lab, (110, 102, 91), 2)
    elif kind == 'coupon':
        notch = 26
        cut_x = x0 + 118
        m = Image.new('L', (W, H), 0)
        md = ImageDraw.Draw(m)
        md.rounded_rectangle((x0, y0 + 40, x1, y1 - 40), radius=22, fill=255)
        for cy in (y0 + 40, y1 - 40):   # real notches: cut out of the ticket shape
            md.ellipse((cut_x - notch, cy - notch, cut_x + notch, cy + notch), fill=0)
        img.paste(Image.new('RGB', (W, H), CREAM), (0, 0), m)
        d = ImageDraw.Draw(img)
        for yy in range(y0 + 74, y1 - 70, 16):
            d.line((cut_x, yy, cut_x, yy + 8), fill=(190, 178, 160), width=3)
        f_pct = font(FONT_HEAD, 112)
        b = d.textbbox((0, 0), '%', font=f_pct)
        d.text(((x0 + cut_x - (b[2] - b[0])) / 2 - b[0], (y0 + y1 - (b[3] - b[1])) / 2 - b[1]), '%', font=f_pct, fill=GOLD)
        f1 = font(FONT_HEAD, 54)
        f2 = font(FONT_BADGE, 16)
        mid = (cut_x + x1) / 2
        t1 = 'Save'
        b1 = d.textbbox((0, 0), t1, font=f1)
        d.text((mid - (b1[2] - b1[0]) / 2 - b1[0], 196 - b1[1]), t1, font=f1, fill=INK)
        for j, line in enumerate(('VERIFIED', 'OFFERS ONLY')):
            lw = text_w(d, line, f2, spacing=2)
            draw_spaced(d, (mid - lw / 2, 268 + j * 26), line, f2, (110, 102, 91), 2)
    else:
        raise SystemExit(f'unknown graphic {kind!r}')
    return (x0, y0, x1, y1)


def badge(img, label, y=46):
    d = ImageDraw.Draw(img)
    warn = label.startswith('⚠')
    text = label.lstrip('⚠ ').upper()
    size = 24
    while True:
        f = font(FONT_BADGE, size)
        tw = text_w(d, text, f, spacing=1.5)
        icon_w = 30 if warn else 0
        if 18 * 2 + icon_w + tw <= TEXT_MAX_W or size <= 16:
            break
        size -= 1
    h = 44
    w = 18 * 2 + icon_w + tw
    d.rounded_rectangle((TEXT_X, y, TEXT_X + w, y + h), radius=h // 2, fill=GOLD)
    x = TEXT_X + 18
    if warn:  # drawn warning triangle (the emoji glyph is not in the font)
        cx, cy = x + 11, y + h // 2
        d.polygon([(cx, cy - 11), (cx + 12, cy + 10), (cx - 12, cy + 10)], fill=INK)
        d.rectangle((cx - 1.5, cy - 4, cx + 1.5, cy + 3), fill=GOLD)
        d.rectangle((cx - 1.5, cy + 5, cx + 1.5, cy + 8), fill=GOLD)
        x += icon_w
    asc = f.getbbox('H')
    ty = y + (h - (asc[3] - asc[1])) / 2 - asc[1]
    draw_spaced(d, (x, ty), text, f, INK, 1.5)
    return y + h


def headline(img, lines, top, bottom):
    """Two lines, auto-shrink until both fit TEXT_MAX_W; vertically centred in [top, bottom]."""
    d = ImageDraw.Draw(img)
    stroke = 2
    for size in range(96, 30, -2):
        f = font(FONT_HEAD, size)
        widths = [text_w(d, s, f, stroke=stroke) for s in lines]
        lh = round(size * 0.98)
        if max(widths) <= TEXT_MAX_W and lh * len(lines) <= bottom - top:
            break
    else:
        raise SystemExit(f'headline does not fit: {lines}')
    block_h = lh * len(lines)
    y = top + (bottom - top - block_h) / 2
    right = 0
    for i, s in enumerate(lines):
        b = d.textbbox((0, 0), s, font=f, stroke_width=stroke)
        d.text((TEXT_X - b[0], y + i * lh), s, font=f, fill=CREAM if i == 0 else GOLD_LIGHT,
               stroke_width=stroke, stroke_fill=INK)
        right = max(right, TEXT_X + b[2] - b[0])
    return size, right


def footer_url(img):
    d = ImageDraw.Draw(img)
    f = font(FONT_BADGE, 15)
    draw_spaced(d, (TEXT_X, 418), 'FITSHILAJITPRO.COM', f, (200, 192, 180), 2.2)


def render(slug):
    photo_key, layout, badge_text, lines, _alt = THUMBS[slug]
    photo = PHOTOS[photo_key]
    img = background()
    if layout == 'cut':
        img = glow(img, CUT_CENTER, 210, 0.42)
        mountain_line(img)
        box = place_cut(img, photo)
    elif layout == 'graphic':
        img = glow(img, (597, 250), 220, 0.30)
        mountain_line(img)
        box = place_graphic(img, photo['draw'])
    elif layout == 'photo':
        img = glow(img, (PHOTO_X + 40, 250), 200, 0.30)
        box = place_photo(img, photo)
        mountain_line(img)
    else:
        raise SystemExit(f'{slug}: unknown layout {layout!r}')
    badge_bottom = badge(img, badge_text)
    size, text_right = headline(img, lines, badge_bottom + 16, 404)
    footer_url(img)
    # safety check: text column must never reach the photo
    photo_left = box[0] if layout in ('cut', 'graphic') else PHOTO_X + 10
    if text_right > photo_left or TEXT_X + TEXT_MAX_W > (box[0] if layout in ('cut', 'graphic') else PHOTO_X + 12):
        raise SystemExit(f'{slug}: text (right edge {text_right}) overlaps the photo (left edge {photo_left})')
    return img, size


def update_alts():
    """Set alt="..." on every <img src="/assets/img/thumb-<slug>.webp" ...> in all pages."""
    changed = 0
    for path in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        if '/tools/' in path or '/node_modules/' in path:
            continue
        with open(path, encoding='utf-8') as fh:
            html = fh.read()

        def fix(m):
            tag, slug = m.group(0), m.group(1)
            if slug not in THUMBS:
                return tag
            alt = THUMBS[slug][4].replace('&', '&amp;').replace('"', '&quot;')
            return re.sub(r'alt="[^"]*"', f'alt="{alt}"', tag, count=1)

        new = re.sub(r'<img src="/assets/img/thumb-([a-z0-9-]+)\.webp"[^>]*>', fix, html)
        if new != html:
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(new)
            changed += 1
    return changed


def check_neighbours():
    """Warn when the same photo sits next to itself in a card list (incl. vertically on 3-col grids)."""
    warnings = []
    for path in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        if '/tools/' in path:
            continue
        with open(path, encoding='utf-8') as fh:
            slugs = re.findall(r'<img src="/assets/img/thumb-([a-z0-9-]+)\.webp"', fh.read())
        photos = [THUMBS[s][0] if s in THUMBS else None for s in slugs]
        for i in range(1, len(photos)):
            for gap, kind in ((1, 'next to'), (3, 'under')):
                if i - gap >= 0 and photos[i] and photos[i] == photos[i - gap]:
                    warnings.append(f'{os.path.relpath(path, ROOT)}: {slugs[i]} is {kind} {slugs[i - gap]} (both "{photos[i]}")')
    return warnings


def preview(path, cols=3):
    tiles = [Image.open(os.path.join(OUT_DIR, f'thumb-{s}.webp')).convert('RGB') for s in THUMBS]
    tw, th, gap = 400, 250, 16
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tw + (cols + 1) * gap, rows * th + (rows + 1) * gap), (233, 228, 220))
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet.paste(t.resize((tw, th), Image.LANCZOS), (gap + c * (tw + gap), gap + r * (th + gap)))
    sheet.save(path)
    return path


def main():
    blog_slugs = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(ROOT, 'blog', '*', 'index.html')))
    missing = [s for s in blog_slugs if s not in THUMBS]
    if missing:
        raise SystemExit('Add these articles to THUMBS first: ' + ', '.join(missing))
    for slug in blog_slugs:
        img, size = render(slug)
        big = os.path.join(OUT_DIR, f'thumb-{slug}.webp')
        small = os.path.join(OUT_DIR, f'thumb-{slug}-400.webp')
        img.save(big, 'WEBP', quality=82, method=6)
        img.resize((400, 250), Image.LANCZOS).save(small, 'WEBP', quality=80, method=6)
        print(f'{slug:40s} headline {size}px  {os.path.getsize(big) // 1024} KB / {os.path.getsize(small) // 1024} KB')
    print(f'alt text updated in {update_alts()} page(s)')
    warnings = check_neighbours()
    for w in warnings:
        print('WARNING same photo:', w)
    if '--preview' in sys.argv:
        print('preview:', preview(sys.argv[sys.argv.index('--preview') + 1]))


if __name__ == '__main__':
    main()
