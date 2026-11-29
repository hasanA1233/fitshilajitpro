"""Generate FitShilajitPro's own illustrations (SVG sources) in the Himalayan Premium palette.

Writes SVG files to assets/img/src/. Convert to WebP with:
    node tools/svg-to-webp.mjs        (needs `npm i sharp` somewhere on NODE_PATH)
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'assets', 'img', 'src')
os.makedirs(SRC, exist_ok=True)

BG, STONE, BORDER, INK, GOLD, GOLD_D, MUTED = '#FAF8F5', '#E9E4DC', '#E2DCD2', '#1C1A17', '#B8893B', '#94692A', '#6B645B'


def write(name, svg):
    with open(os.path.join(SRC, name + '.svg'), 'w') as f:
        f.write(svg)


def ranges(w, h, base):
    """Two soft layered mountain ranges plus a thin gold ridge line, scaled to w x h."""
    def pts(seq):
        return ' '.join(f'L{x * w / 100:.0f} {y * h / 100:.0f}' for x, y in seq)
    far = [(0, base - 8), (12, base - 24), (22, base - 14), (34, base - 34), (46, base - 16), (58, base - 28), (70, base - 12), (82, base - 30), (92, base - 18), (100, base - 22)]
    near = [(0, base + 6), (14, base - 8), (26, base + 2), (40, base - 14), (54, base + 4), (66, base - 6), (80, base + 6), (92, base - 4), (100, base)]
    farp = f'M0 {h} {pts(far)} L{w} {h}Z'
    nearp = f'M0 {h} {pts(near)} L{w} {h}Z'
    ridge = 'M' + pts(far)[1:]
    # snow caps on the two tallest far peaks
    caps = ''
    for x, y in ((34, base - 34), (82, base - 30)):
        cx, cy = x * w / 100, y * h / 100
        s = h * 0.045
        caps += f'<path d="M{cx - s * 1.6:.0f} {cy + s:.0f} L{cx:.0f} {cy:.0f} L{cx + s * 1.6:.0f} {cy + s:.0f} L{cx + s * .5:.0f} {cy + s * .6:.0f} L{cx:.0f} {cy + s * 1.1:.0f} L{cx - s * .6:.0f} {cy + s * .6:.0f}Z" fill="#FFFFFF" opacity=".85"/>'
    return (f'<path d="{farp}" fill="#DDD5C8"/>{caps}'
            f'<path d="{ridge}" fill="none" stroke="{GOLD}" stroke-width="{max(1.5, w / 600):.1f}" opacity=".55"/>'
            f'<path d="{nearp}" fill="#D2C8B8"/>')


def defs(w, h):
    return (f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{BG}"/><stop offset="1" stop-color="{STONE}"/></linearGradient>'
            f'<radialGradient id="sun"><stop offset="0" stop-color="{GOLD}" stop-opacity=".28"/>'
            f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="resin" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3A2A1A"/>'
            f'<stop offset="1" stop-color="{INK}"/></linearGradient></defs>')


# ---------- hero (wide, soft mountains on warm off-white) ----------
def hero(w, h):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{defs(w, h)}'
            f'<rect width="{w}" height="{h}" fill="url(#sky)"/>'
            f'<circle cx="{w * .78:.0f}" cy="{h * .30:.0f}" r="{h * .32:.0f}" fill="url(#sun)"/>'
            f'<circle cx="{w * .78:.0f}" cy="{h * .30:.0f}" r="{h * .07:.0f}" fill="none" stroke="{GOLD}" stroke-width="2" opacity=".6"/>'
            + ranges(w, h, 78) + '</svg>')


write('hero-mountains', hero(1600, 640))


# ---------- What's inside: resin drop with mineral dots ----------
minerals = ''.join(
    f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'
    for x, y, r, c in [(170, 250, 14, GOLD), (640, 220, 10, GOLD_D), (600, 520, 16, GOLD), (180, 560, 9, GOLD_D),
                       (690, 380, 7, MUTED), (120, 410, 7, MUTED), (250, 150, 6, MUTED), (560, 130, 8, GOLD)])
orbit = f'<ellipse cx="400" cy="420" rx="300" ry="120" fill="none" stroke="{GOLD}" stroke-width="2" stroke-dasharray="4 10" opacity=".7" transform="rotate(-14 400 420)"/>'
write('resin-drop', (
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800" width="800" height="800">{defs(800, 800)}'
    f'<rect width="800" height="800" rx="0" fill="url(#sky)"/>'
    f'<circle cx="400" cy="400" r="300" fill="url(#sun)"/>'
    + ranges(800, 800, 92) + orbit +
    f'<path d="M400 140 C400 140 250 340 250 460 a150 150 0 0 0 300 0 C550 340 400 140 400 140Z" fill="url(#resin)"/>'
    f'<path d="M400 140 C400 140 250 340 250 460 a150 150 0 0 0 300 0 C550 340 400 140 400 140Z" fill="none" stroke="{GOLD}" stroke-width="4"/>'
    f'<path d="M318 430 c0 -40 22 -88 48 -126" fill="none" stroke="#F3E3C0" stroke-width="10" stroke-linecap="round" opacity=".55"/>'
    + minerals + '</svg>'))


# Article card thumbnails are photo-based now: see tools/make-photo-thumbs.py

print('SVG sources written to', SRC)
