"""One-off: cut the two paintings down to the band the header uses.

The crops are placed so the moon and the sun each land in a figure's head.
python3 art/crop.py <starry-night.jpg> <impression-sunrise.jpg>
"""
import sys
from pathlib import Path
from PIL import Image

W, H, M = 1182, 236, 18          # header size in SVG units, plus a margin for the drift
OUT = Path(__file__).parent

def crop(src, scale, focus, target, name):
    im = Image.open(src).convert("RGB")
    x0 = focus[0] - (target[0] + M) / scale
    y0 = focus[1] - (target[1] + M) / scale
    box = (x0, y0, x0 + (W + 2 * M) / scale, y0 + (H + 2 * M) / scale)
    assert box[0] >= 0 and box[1] >= 0 and box[2] <= im.width and box[3] <= im.height, box
    w = 1720
    im.resize((w, round(w * (H + 2 * M) / (W + 2 * M))), Image.LANCZOS, box=box).save(
        OUT / name, quality=74, optimize=True, progressive=True)

# scale = SVG units per source pixel; focus = the moon / the sun; target = centre of a head
crop(sys.argv[1], 0.665, (1752, 278), (6 * 172 + 75, 50), "starry-night.jpg")
crop(sys.argv[2], 0.805, (976, 385), (4 * 172 + 75, 50), "sunrise.jpg")
