"""Builds the USURA brand marks (SVG + PNG) from geometry and OFL fonts.

Usage:
    python brand/build.py --fonts <folder with MetalMania-Regular.ttf and ChakraPetch-SemiBold.ttf>

Needs: fonttools, resvg-py. Output goes to brand/ next to this script.
Text is converted to outlines, so the SVGs do not depend on installed fonts.
"""
import argparse
import pathlib

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

INK = "#101719"
PAPER = "#F4EFE2"
FADED = "#AAB5B1"
EMBER = "#FF7A2E"
BLOOD = "#C2471A"
GOLD = "#E9DFC4"
BRAND = "#E8261C"

OUT = pathlib.Path(__file__).resolve().parent


def text_path(font_file, text, x, baseline, size, spacing=0.0):
    """Returns (svg path data, advance width) for text set on one line."""
    font = TTFont(font_file)
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    scale = size / font["head"].unitsPerEm
    pen = SVGPathPen(gs)
    cursor = x
    for ch in text:
        name = cmap[ord(ch)]
        glyph = gs[name]
        glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, cursor, baseline)))
        cursor += glyph.width * scale + spacing
    return pen.getCommands(), cursor - spacing - x


# --- The mark: a U cut from two cloths and sewn down the middle -------------

def u_path(cx, top, bottom, width, stem, cut):
    """U outline. The left stem has its top-left corner cut, the right stem its
    top-right, like a chalk line before the shears."""
    r_out = width / 2
    r_in = r_out - stem
    left, right = cx - r_out, cx + r_out
    yb = bottom - r_out  # where the bowl starts
    return (
        f"M{left},{top + cut} L{left + cut},{top} L{left + stem},{top} "
        f"L{left + stem},{yb} A{r_in},{r_in} 0 0 0 {right - stem},{yb} "
        f"L{right - stem},{top} L{right - cut},{top} L{right},{top + cut} "
        f"L{right},{yb} A{r_out},{r_out} 0 0 1 {left},{yb} Z"
    )


def stitch_path(cx, top, bottom, width, stem, inset, cut):
    """Topstitch line running inside the U, parallel to its outer edge."""
    r = width / 2 - inset
    left, right = cx - r, cx + r
    yb = bottom - width / 2
    t = top + inset + cut * 0.6
    return f"M{left},{t} L{left},{yb} A{r},{r} 0 0 0 {right},{yb} L{right},{t}"


def mark(size=512, detail=True, bg=True, pad=0.0):
    """Variant A, the chosen one. Returns inner SVG markup in a size x size box."""
    s = size / 512
    cx, top, bottom, width, stem, cut = 256, 92 + pad, 420 - pad, 316 - 2 * pad, 100 - pad * 0.3, 34
    gap = 7
    u = u_path(cx, top, bottom, width, stem, cut)
    parts = []
    if bg:
        parts.append(f'<rect width="512" height="512" fill="{INK}"/>')
    parts.append(
        "<defs>"
        f'<clipPath id="l"><rect x="0" y="0" width="{cx - gap / 2}" height="512"/></clipPath>'
        f'<clipPath id="r"><rect x="{cx + gap / 2}" y="0" width="512" height="512"/></clipPath>'
        "</defs>"
    )
    parts.append(f'<path d="{u}" fill="{PAPER}" clip-path="url(#l)"/>')
    parts.append(f'<path d="{u}" fill="{EMBER}" clip-path="url(#r)"/>')
    if detail:
        st = stitch_path(cx, top, bottom, width, stem, 20, cut)
        dash = 'stroke-dasharray="15 11" stroke-linecap="round"'
        parts.append(f'<path d="{st}" fill="none" stroke="{INK}" stroke-opacity="0.55" stroke-width="5" {dash} clip-path="url(#l)"/>')
        parts.append(f'<path d="{st}" fill="none" stroke="{INK}" stroke-opacity="0.6" stroke-width="5" {dash} clip-path="url(#r)"/>')
        # cross stitches that hold the two cloths together across the seam
        y0 = bottom - (width / 2 - stem) + 0
        y_start, y_end = bottom - stem + 14, bottom - 12
        n = 4
        for i in range(n):
            y = y_start + (y_end - y_start) * (i + 0.5) / n
            parts.append(
                f'<path d="M{cx - 15},{y - 8} L{cx + 15},{y + 8} M{cx - 15},{y + 8} L{cx + 15},{y - 8}" '
                f'stroke="{BRAND}" stroke-width="6" stroke-linecap="round"/>'
            )
    inner = "".join(parts)
    return f'<g transform="scale({s})">{inner}</g>'


def variant_b():
    """A diamond plaque (the menus' rombo) with a U pierced through it and a seam."""
    p = []
    p.append(f'<rect width="512" height="512" fill="{INK}"/>')
    p.append(f'<path d="M256,40 L472,256 L256,472 L40,256 Z" fill="{EMBER}"/>')
    p.append(f'<path d="M256,78 L434,256 L256,434 L78,256 Z" fill="none" stroke="{INK}" stroke-width="5" stroke-dasharray="14 10" stroke-opacity="0.6"/>')
    p.append(f'<path d="{u_path(256, 150, 372, 190, 58, 20)}" fill="{INK}"/>')
    return "".join(p)


def variant_c(fonts):
    """Wordmark plaque: USURA on a cut plaque over a site stripe."""
    d, w = text_path(fonts / "MetalMania-Regular.ttf", "USURA", 0, 0, 150)
    x = (512 - w) / 2
    d, _ = text_path(fonts / "MetalMania-Regular.ttf", "USURA", x, 300, 150)
    p = [f'<rect width="512" height="512" fill="{INK}"/>']
    p.append(f'<path d="M60,140 L90,110 L452,110 L452,372 L422,402 L60,402 Z" fill="none" stroke="{GOLD}" stroke-width="4"/>')
    p.append(f'<path d="{d}" fill="{BRAND}"/>')
    stripe = "".join(f'<path d="M{x0},340 L{x0 + 22},340 L{x0 + 4},368 L{x0 - 18},368 Z" fill="{EMBER}"/>' for x0 in range(96, 440, 40))
    p.append(f'<g clip-path="url(#sc)">{stripe}</g>')
    p.insert(0, '<defs><clipPath id="sc"><rect x="90" y="340" width="332" height="28"/></clipPath></defs>')
    return "".join(p)


def social(fonts):
    """1280 x 640 social preview."""
    mm = fonts / "MetalMania-Regular.ttf"
    cp = fonts / "ChakraPetch-SemiBold.ttf"
    word, ww = text_path(mm, "USURA", 560, 330, 190, 6)
    tag, _ = text_path(cp, "ONLINE 3D ANIME ACTION  ·  GODOT 4", 566, 410, 34, 2.5)
    line, _ = text_path(cp, "Demons don't bite. They lend.", 566, 462, 30, 0.5)
    p = [f'<rect width="1280" height="640" fill="{INK}"/>']
    # cut plaque behind the mark
    p.append(f'<path d="M80,150 L120,110 L480,110 L480,490 L440,530 L80,530 Z" fill="#17211F"/>')
    p.append(f'<g transform="translate(90,120) scale(0.7421875)">{mark(512, True, False)}</g>')
    p.append(f'<path d="{word}" fill="{BRAND}"/>')
    p.append(f'<path d="M566,362 L{566 + ww - 6},362" stroke="{GOLD}" stroke-width="3"/>')
    p.append(f'<path d="{tag}" fill="{PAPER}"/>')
    p.append(f'<path d="{line}" fill="{FADED}"/>')
    # unfinished-works stripe along the bottom
    stripes = "".join(
        f'<path d="M{x},600 L{x + 34},600 L{x + 14},640 L{x - 20},640 Z" fill="{EMBER}"/>' for x in range(-20, 1320, 68)
    )
    p.append(stripes)
    return p


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{body}</svg>\n'


def render(svg_text, out_png, width):
    import resvg_py

    data = resvg_py.svg_to_bytes(svg_string=svg_text, width=width)
    out_png.write_bytes(bytes(data))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", required=True, type=pathlib.Path)
    ap.add_argument("--variants", action="store_true", help="also write the discarded variants B and C")
    a = ap.parse_args()

    logo = svg(512, 512, mark())
    (OUT / "usura-mark.svg").write_text(logo, encoding="utf-8")
    render(logo, OUT / "usura-avatar-500.png", 500)
    fav = svg(512, 512, mark(detail=False))
    (OUT / "usura-favicon.svg").write_text(fav, encoding="utf-8")
    render(fav, OUT / "usura-favicon-64.png", 64)
    soc = svg(1280, 640, "".join(social(a.fonts)))
    (OUT / "usura-social.svg").write_text(soc, encoding="utf-8")
    render(soc, OUT / "usura-social-1280x640.png", 1280)
    if a.variants:
        alt = OUT / "variants"
        alt.mkdir(exist_ok=True)
        for name, body in (("b-diamond", variant_b()), ("c-wordmark", variant_c(a.fonts))):
            t = svg(512, 512, body)
            (alt / f"usura-{name}.svg").write_text(t, encoding="utf-8")
            render(t, alt / f"usura-{name}-500.png", 500)
    print("ok")


if __name__ == "__main__":
    main()
