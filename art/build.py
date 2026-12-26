"""Builds the header: seven nobodies, six of them windows onto a painting, one blank.

python3 art/build.py   ->   art/nobodies-dark.svg, art/nobodies-light.svg
"""
import base64
from pathlib import Path

HERE = Path(__file__).parent
W, H, M = 1182, 236, 18          # must match crop.py
COUNT, PITCH = 7, 172            # figures, and the distance between them
NOBODY = 2                       # which one is blank (0 is the leftmost)
BLANK = {"dark": "#e6e6e6", "light": "#1f2328"}

# The figure from The Nobody logo.
FIGURE = "M75 0a50 50 0 1 1 0 100a50 50 0 1 1 0-100zM0 236V194a75 75 0 0 1 150 0V236z"

def data(name):
    return "data:image/jpeg;base64," + base64.b64encode((HERE / name).read_bytes()).decode()

def build(theme):
    size = f'x="{-M}" y="{-M}" width="{W + 2 * M}" height="{H + 2 * M}"'
    clips, figures = [], []
    for i in range(COUNT):
        x, far = i * PITCH, abs(i - NOBODY)
        rise = f'class="rise" style="animation-delay:{far * 0.09:.2f}s"'
        if i == NOBODY:
            figures.append(f'<g {rise}><path transform="translate({x})" d="{FIGURE}" fill="{BLANK[theme]}"/></g>')
            continue
        clips.append(f'<clipPath id="c{i}"><path transform="translate({x})" d="{FIGURE}"/></clipPath>')
        figures.append(
            f'<g {rise}><g clip-path="url(#c{i})"><rect x="{x}" width="150" height="{H}" fill="#8a8a8a"/>'
            f'<g class="drift"><use href="#night"/>'
            f'<use href="#sunrise" class="turn" style="animation-delay:{far * 0.35:.2f}s"/></g></g></g>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Seven identical figures in a row. Six are windows onto a painting; one is blank.">
<style>
.rise{{animation:rise 1.1s cubic-bezier(.2,.8,.2,1) both}}
.turn{{opacity:0;animation:turn 26s linear infinite}}
.drift{{animation:drift 26s steps(130) infinite}}
@keyframes rise{{from{{transform:translateY({H}px)}}to{{transform:none}}}}
@keyframes turn{{0%,42%{{opacity:0}}49%,92%{{opacity:1}}99%,100%{{opacity:0}}}}
@keyframes drift{{0%,100%{{transform:translate(-12px,-7px)}}50%{{transform:translate(12px,7px)}}}}
@media (prefers-reduced-motion:reduce){{.rise,.turn,.drift{{animation:none}}}}
</style>
<defs>
<image id="night" {size} preserveAspectRatio="none" href="{data("starry-night.jpg")}"/>
<image id="sunrise" {size} preserveAspectRatio="none" href="{data("sunrise.jpg")}"/>
{"".join(clips)}
</defs>
{"".join(figures)}
</svg>
'''
    out = HERE / f"nobodies-{theme}.svg"
    out.write_text(svg)
    print(out.name, f"{len(svg) / 1024:.0f} KB")

for theme in BLANK:
    build(theme)
