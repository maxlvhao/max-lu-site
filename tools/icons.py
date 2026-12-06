#!/usr/bin/env python3
"""Draw the favicon: "M." in Source Serif 4, with the full stop in the site's crimson.

The M is the real Source Serif 4 outline at a small optical size (sturdier strokes that
survive 16 pixels), converted to a path so the icon needs no font. The full stop is the
crimson dot that marks the current page in the rail, and "M." is how the name starts in
"M. H. Lu", the form his papers are cited under.

Writes assets/favicon.svg (rounded paper tile, for browser tabs) and tools/touch-icon.svg
(square, which iOS rounds itself). Then run `node tools/render.js` for the PNG and ICO files.

Needs fonttools (pip install fonttools) and Adobe's OFL release of the font:
  https://cdn.jsdelivr.net/gh/adobe-fonts/source-serif@4.005R/VAR/SourceSerif4Variable-Roman.ttf
Usage: python3 tools/icons.py SourceSerif4Variable-Roman.ttf
"""
import sys, pathlib
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen

HERE = pathlib.Path(__file__).resolve().parent
PAPER, INK, ACCENT = "#fbfbf9", "#1d1d1b", "#8a2432"


def m_outline(src):
    f = instancer.instantiateVariableFont(TTFont(src), {"wght": 560, "opsz": 12})
    gs = f.getGlyphSet()
    g = gs[f.getBestCmap()[ord("M")]]
    pen, box = SVGPathPen(gs, lambda v: f"{v:.1f}".rstrip("0").rstrip(".")), BoundsPen(gs)
    g.draw(pen)
    g.draw(box)
    return pen.getCommands(), box.bounds


def tile(d, bounds, cap, base, r, gap, rx, size=32):
    x0, _, x1, y1 = bounds
    s = cap / y1
    w = (x1 - x0) * s
    left = (size - (w + gap + 2 * r)) / 2
    tx = left - x0 * s
    cx = left + w + gap + r
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}">'
            f'<rect width="{size}" height="{size}" rx="{rx}" fill="{PAPER}"/>'
            f'<path fill="{INK}" transform="translate({tx:.3f} {base}) scale({s:.5f} {-s:.5f})" d="{d}"/>'
            f'<circle cx="{cx:.3f}" cy="{base - r:.3f}" r="{r}" fill="{ACCENT}"/></svg>\n')


if __name__ == "__main__":
    d, b = m_outline(sys.argv[1])
    # The full stop is a little larger than a typeset one, so it still reads as crimson at 16 px.
    (HERE.parent / "assets" / "favicon.svg").write_text(tile(d, b, cap=17.5, base=24.75, r=2.6, gap=0.7, rx=7))
    # iOS masks the corners itself, so the touch icon is square, with a little more margin.
    (HERE / "touch-icon.svg").write_text(tile(d, b, cap=16, base=24, r=2.2, gap=0.6, rx=0))
    print("wrote assets/favicon.svg and tools/touch-icon.svg")
