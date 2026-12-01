#!/usr/bin/env python3
"""Convert source-prepped.png into a self-typing monochrome ASCII SVG."""
import html
import os

from PIL import Image, ImageEnhance

SRC = "source-prepped.png"
OUT = "avi-ascii.svg"
STATIC = bool(os.environ.get("STATIC"))

COLS = 100
ROWS = 53
CELL_W = 8
CELL_H = 15
RAMP = " .`:-=+*cs#%@"

CONTRAST = 1.05
BRIGHTNESS = 1.0
GAMMA = 1.18
WHITE_FLOOR = 0.80

PAD = 20
TITLEBAR_H = 46
STATUS_H = 46
CHROME_FS = 22
ART_W = COLS * CELL_W
ART_H = ROWS * CELL_H
CANVAS_W = ART_W + PAD * 2
CANVAS_H = TITLEBAR_H + ART_H + STATUS_H + PAD

BG = "#0d1117"
BG2 = "#111722"
FRAME = "#30363d"
TITLE_TEXT = "#7d8590"
INK = "#c9d1d9"
CURSOR = "#c9d1d9"

ROW_DUR = 0.11
STAGGER = 0.11


def build_rows() -> list[str]:
    im = Image.open(SRC).convert("L")
    im = ImageEnhance.Brightness(im).enhance(BRIGHTNESS)
    im = ImageEnhance.Contrast(im).enhance(CONTRAST)
    im = im.resize((COLS, ROWS), Image.LANCZOS)
    px = im.load()
    rows = []
    for y in range(ROWS):
        chars = []
        for x in range(COLS):
            lum = pow(px[x, y] / 255.0, GAMMA)
            if lum >= WHITE_FLOOR:
                chars.append(" ")
                continue
            idx = int((1.0 - lum) * (len(RAMP) - 1) + 0.5)
            chars.append(RAMP[max(0, min(len(RAMP) - 1, idx))])
        rows.append("".join(chars))
    return rows


def main() -> None:
    rows_txt = build_rows()
    art_top = TITLEBAR_H + PAD * 0.35

    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS_W}" '
        f'height="{CANVAS_H}" viewBox="0 0 {CANVAS_W} {CANVAS_H}" '
        f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">',
        '<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{BG2}"/>'
        f'<stop offset="1" stop-color="{BG}"/></linearGradient></defs>',
        f'<rect width="{CANVAS_W}" height="{CANVAS_H}" rx="12" fill="url(#bg)"/>',
        f'<rect x="0.5" y="0.5" width="{CANVAS_W-1}" height="{CANVAS_H-1}" rx="12" '
        f'fill="none" stroke="{FRAME}"/>',
        f'<line x1="0" y1="{TITLEBAR_H}" x2="{CANVAS_W}" y2="{TITLEBAR_H}" stroke="{FRAME}"/>',
    ]
    for i, dot in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        p.append(f'<circle cx="{PAD + i*20}" cy="{TITLEBAR_H/2}" r="8" fill="{dot}"/>')
    p.append(
        f'<text x="{CANVAS_W/2}" y="{TITLEBAR_H/2 + CHROME_FS*0.35:.1f}" fill="{TITLE_TEXT}" '
        f'font-size="{CHROME_FS}" text-anchor="middle">dgphaney-dev@github: ~$ ./portrait.sh</text>'
    )

    font_size = CELL_H * 0.86
    for ry, line in enumerate(rows_txt):
        y = art_top + ry * CELL_H + CELL_H * 0.74
        row_y = art_top + ry * CELL_H
        delay = ry * STAGGER
        safe = html.escape(line)
        text = (
            f'<text xml:space="preserve" x="{PAD}" y="{y:.1f}" fill="{INK}" '
            f'font-size="{font_size:.1f}" textLength="{ART_W}" '
            f'lengthAdjust="spacing">{safe}</text>'
        )
        if STATIC:
            p.append(text)
            continue
        p.append(
            f'<clipPath id="r{ry}"><rect x="{PAD}" y="{row_y:.1f}" '
            f'height="{CELL_H}" width="0"><animate attributeName="width" '
            f'from="0" to="{ART_W}" begin="{delay:.3f}s" dur="{ROW_DUR:.2f}s" '
            f'fill="freeze"/></rect></clipPath>'
        )
        p.append(f'<g clip-path="url(#r{ry})">{text}</g>')
        p.append(
            f'<rect y="{row_y+1:.1f}" width="{CELL_W}" height="{CELL_H-2}" '
            f'fill="{CURSOR}" opacity="0"><animate attributeName="x" '
            f'from="{PAD}" to="{PAD+ART_W}" begin="{delay:.3f}s" '
            f'dur="{ROW_DUR:.2f}s" fill="freeze"/>'
            f'<set attributeName="opacity" to="0.85" begin="{delay:.3f}s"/>'
            f'<set attributeName="opacity" to="0" begin="{delay+ROW_DUR:.3f}s"/></rect>'
        )

    line_y = TITLEBAR_H + ART_H + PAD * 0.35
    status_y = line_y + STATUS_H * 0.62
    prefix = "dgphaney-dev@github:~$ whoami Douglas Phaney "
    cursor_x = PAD + len(prefix) * CHROME_FS * 0.6
    p.append(f'<line x1="0" y1="{line_y:.1f}" x2="{CANVAS_W}" y2="{line_y:.1f}" stroke="{FRAME}"/>')
    p.append(
        f'<text x="{PAD}" y="{status_y:.1f}" fill="{TITLE_TEXT}" font-size="{CHROME_FS}">'
        f'dgphaney-dev@github:~$ whoami <tspan fill="{INK}">Douglas Phaney</tspan></text>'
    )
    p.append(
        f'<rect x="{cursor_x:.0f}" y="{status_y - CHROME_FS*0.8:.1f}" '
        f'width="{CHROME_FS*0.55:.0f}" height="{CHROME_FS*1.05:.0f}" fill="{INK}">'
        f'<animate attributeName="opacity" values="1;1;0;0" '
        f'keyTimes="0;0.5;0.51;1" dur="1s" repeatCount="indefinite"/></rect>'
    )

    p.append("</svg>")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("".join(p))
    print(f"[ascii] wrote {OUT} ({CANVAS_W}x{CANVAS_H})")


if __name__ == "__main__":
    main()
