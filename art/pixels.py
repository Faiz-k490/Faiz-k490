"""One-off: shrink the two header paintings to 53 x 7 pixels, one per day of the graph.

python3 art/pixels.py   ->   art/pixels.json
"""
import json
from pathlib import Path
from PIL import Image

HERE = Path(__file__).parent
out = {}
for name in ("starry-night", "sunrise"):
    im = Image.open(HERE / f"{name}.jpg").convert("RGB")
    small = im.resize((53, 7), Image.BOX, box=(0, 0, im.width, im.width * 7 / 53))
    out[name] = ["".join("%02x%02x%02x" % small.getpixel((x, y)) for x in range(53)) for y in range(7)]
(HERE / "pixels.json").write_text(json.dumps(out, indent=1) + "\n")
