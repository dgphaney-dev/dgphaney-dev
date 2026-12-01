#!/usr/bin/env python3
"""Isolate portrait subject from background and enhance local contrast."""
import io
import sys
import urllib.request

import cv2
import numpy as np
from PIL import Image
from rembg import remove

AVATAR_URL = "https://github.com/dgphaney-dev.png"
OUT = "source-prepped.png"


def main() -> None:
    if len(sys.argv) > 1:
        src_img = Image.open(sys.argv[1]).convert("RGBA")
    else:
        req = urllib.request.Request(AVATAR_URL, headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=20).read()
        src_img = Image.open(io.BytesIO(raw)).convert("RGBA")

    fg = remove(src_img)
    white = Image.new("RGBA", fg.size, (255, 255, 255, 255))
    comp = Image.alpha_composite(white, fg).convert("L")

    arr = np.array(comp)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    arr = clahe.apply(arr)

    alpha = np.array(fg.split()[-1])
    arr[alpha < 128] = 255

    Image.fromarray(arr).save(OUT)
    print(f"[prep] wrote {OUT} ({comp.size[0]}x{comp.size[1]})")


if __name__ == "__main__":
    main()
