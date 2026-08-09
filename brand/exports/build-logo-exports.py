"""
Build usable 2112 logo assets from the V14 spec.

Geometry is not invented here. It was measured off the live render of
brand/logo-scale-test.html (hero scale) with getBoundingClientRect, so these
files match the shipped implementation exactly. Glyphs are converted to SVG
paths from the JetBrains Mono variable font, so nothing depends on the font
being installed anywhere.

Run:  python build-logo-exports.py
"""

import os
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "JetBrainsMono-var.ttf")
SVG_DIR = os.path.join(HERE, "svg")
os.makedirs(SVG_DIR, exist_ok=True)

# --- brand tokens (master-design-guide.md section 3) ---
SIGNAL = "#e63030"
TEXT_ON_DARK = "#f4f4f0"
TEXT2_ON_DARK = "#908d85"
TEXT_ON_LIGHT = "#0a0a0a"
TEXT2_ON_LIGHT = "#6b6862"

# --- measured hero geometry from logo-scale-test.html ---
NUM_SIZE = 96.0
NUM_TRACK = 1.92          # 0.02em
NUM_X = 24.0              # bar width 6 + gap 18
NUM_BOX_Y = 0.0
NUM_BOX_H = 86.4          # line-height 0.9
SUB_SIZE = 14.0
SUB_TRACK = 5.88          # 0.42em
SUB_BOX_Y = 98.4
SUB_BOX_H = 21.7          # line-height 1.55 inherited
BAR_W = 6.0
BAR_H = 110.0
BAR_Y_PRIMARY = 5.05      # centered in the 120.1 row
ROW_H_PRIMARY = 120.1

_cache = {}


def instanced(weight):
    if weight not in _cache:
        f = TTFont(FONT)
        _cache[weight] = instantiateVariableFont(f, {"wght": weight})
    return _cache[weight]


def metrics(weight):
    f = instanced(weight)
    upem = f["head"].unitsPerEm
    hhea = f["hhea"]
    return upem, hhea.ascent / upem, abs(hhea.descent) / upem


def baseline_in_box(weight, size, box_h):
    """Where CSS puts the baseline inside a line box of box_h."""
    _, asc, desc = metrics(weight)
    content = (asc + desc) * size
    half_leading = (box_h - content) / 2.0
    return half_leading + asc * size


def glyph_paths(text, weight, size, track, x0, baseline):
    """Return (svg path elements, advance width consumed)."""
    f = instanced(weight)
    upem = f["head"].unitsPerEm
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    scale = size / upem
    out, x = [], x0
    for ch in text:
        name = cmap[ord(ch)]
        pen = SVGPathPen(gs)
        gs[name].draw(pen)
        d = pen.getCommands()
        if d:
            out.append(
                '<path d="%s" transform="translate(%.4f %.4f) scale(%.6f %.6f)"/>'
                % (d, x, baseline, scale, -scale)
            )
        x += f["hmtx"][name][0] * scale + track
    return out, x - x0


def svg(width, height, body, title):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.2f %.2f" '
        'width="%.2f" height="%.2f" role="img" aria-label="%s">\n'
        "  <title>%s</title>\n%s\n</svg>\n"
        % (width, height, width, height, title, title, body)
    )


def write(name, content):
    p = os.path.join(SVG_DIR, name)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(content)
    print("  wrote", os.path.relpath(p, HERE), "%d bytes" % len(content))


def build_primary(suffix, text_col, sub_col):
    base_num = baseline_in_box(700, NUM_SIZE, NUM_BOX_H) + NUM_BOX_Y
    base_sub = baseline_in_box(500, SUB_SIZE, SUB_BOX_H) + SUB_BOX_Y
    nums, num_w = glyph_paths("2112", 700, NUM_SIZE, NUM_TRACK, NUM_X, base_num)
    subs, sub_w = glyph_paths(
        "CAPITAL SOLUTIONS", 500, SUB_SIZE, SUB_TRACK, NUM_X, base_sub
    )
    # visible right edges, trailing track excluded
    right_num = NUM_X + num_w - NUM_TRACK
    right_sub = NUM_X + sub_w - SUB_TRACK
    print("  sub-line rule: num right %.2f, sub right %.2f, delta %.2f px"
          % (right_num, right_sub, right_sub - right_num))
    width = max(right_num, right_sub)
    body = (
        '  <rect x="0" y="%.2f" width="%.2f" height="%.2f" fill="%s"/>\n'
        % (BAR_Y_PRIMARY, BAR_W, BAR_H, SIGNAL)
        + '  <g fill="%s">\n    %s\n  </g>\n' % (text_col, "\n    ".join(nums))
        + '  <g fill="%s">\n    %s\n  </g>' % (sub_col, "\n    ".join(subs))
    )
    write("2112-primary-%s.svg" % suffix,
          svg(width, ROW_H_PRIMARY, body, "2112 Capital Solutions"))


def build_wordmark(text, name, suffix, text_col):
    """Bar + numerals, no sub-line. Bar centred on the numeral box."""
    base = baseline_in_box(700, NUM_SIZE, NUM_BOX_H)
    row_h = max(BAR_H, NUM_BOX_H)
    num_y = (row_h - NUM_BOX_H) / 2.0
    glyphs, w = glyph_paths("", 700, NUM_SIZE, NUM_TRACK, 0, 0)  # warm cache
    glyphs, w = glyph_paths(text, 700, NUM_SIZE, NUM_TRACK, NUM_X, base + num_y)
    width = NUM_X + w - NUM_TRACK
    body = (
        '  <rect x="0" y="%.2f" width="%.2f" height="%.2f" fill="%s"/>\n'
        % ((row_h - BAR_H) / 2.0, BAR_W, BAR_H, SIGNAL)
        + '  <g fill="%s">\n    %s\n  </g>' % (text_col, "\n    ".join(glyphs))
    )
    write("2112-%s-%s.svg" % (name, suffix), svg(width, row_h, body, "2112"))


print("Building 2112 V14 logo assets")
print("font:", os.path.relpath(FONT, HERE))
u, a, d = metrics(700)
print("upem %d, ascent %.4f, descent %.4f" % (u, a, d))
print("baseline check: computed %.2f vs measured 77.60"
      % baseline_in_box(700, NUM_SIZE, NUM_BOX_H))

print("\nprimary lockup")
build_primary("light", TEXT_ON_DARK, TEXT2_ON_DARK)
build_primary("dark", TEXT_ON_LIGHT, TEXT2_ON_LIGHT)

print("\ncompact wordmark")
build_wordmark("2112", "compact", "light", TEXT_ON_DARK)
build_wordmark("2112", "compact", "dark", TEXT_ON_LIGHT)

print("\niconic alternate")
build_wordmark("21", "icon21", "light", TEXT_ON_DARK)
build_wordmark("21", "icon21", "dark", TEXT_ON_LIGHT)

print("\ndone")
