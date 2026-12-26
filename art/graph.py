"""Draws the contribution graph: GitHub's layout, painted.

python3 art/graph.py <folder>   ->   graph-dark.svg, graph-light.svg

Reads GitHub's own calendar as its owner sees it, private work included. Only daily totals are read,
never repo names. GRAPH_TOKEN must be the owner's token with the read:user permission and nothing else:
the profile is set to private, so anyone else is told zero. .github/workflows/graph.yml runs this daily.
"""
import json
import os
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

USER = "Faiz-k490"
HERE = Path(__file__).parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")

W, CELL, PITCH = 854, 12, 15
LEFT, TOP = 44, 70                # where the first cell sits
BOX_Y, BOX_H = 32, 170
FIGURE = "M75 0a50 50 0 1 1 0 100a50 50 0 1 1 0-100zM0 236V194a75 75 0 0 1 150 0V236z"

# levels: the four shades of an active day, from few contributions to many
THEMES = {
    "dark": dict(text="#f0f6fc", muted="#9198a1", line="#3d444d", empty="#151b23", blank="#e6e6e6", wash=0.20,
                 night=["#27479b", "#4b7fd0", "#a9c9e6", "#f5d547"],
                 sunrise=["#4a6f86", "#86a9b5", "#eba277", "#ff6a4d"]),
    "light": dict(text="#1f2328", muted="#59636e", line="#d1d9e0", empty="#eff2f5", blank="#1f2328", wash=0.16,
                  night=["#9dbbea", "#5583d3", "#2646a3", "#e8b90c"],
                  sunrise=["#a9c0ca", "#6d93a5", "#e58f60", "#f0502f"]),
}

QUERY = """{viewer {login contributionsCollection {contributionCalendar {
  totalContributions weeks {contributionDays {date contributionLevel}}}}}}"""
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]

def calendar():
    token = os.environ.get("GRAPH_TOKEN") or sys.exit("GRAPH_TOKEN is not set; keeping the old graph.")
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": QUERY}).encode(),
                                 {"User-Agent": "profile-graph", "Authorization": f"Bearer {token}"})
    for attempt in range(3):
        try:
            reply = json.load(urllib.request.urlopen(req, timeout=20))
            break
        except OSError as err:
            print(err, file=sys.stderr)
            time.sleep(3 * (attempt + 1))
    else:
        sys.exit("GitHub did not answer; keeping the old graph.")
    if reply.get("errors"):
        sys.exit(f"GitHub refused: {reply['errors'][0]['message']}; keeping the old graph.")
    viewer = reply["data"]["viewer"]
    if viewer["login"] != USER:
        sys.exit("GRAPH_TOKEN belongs to another account; keeping the old graph.")
    found = viewer["contributionsCollection"]["contributionCalendar"]
    days = [(date.fromisoformat(d["date"]), LEVELS.index(d["contributionLevel"]))
            for week in found["weeks"] for d in week["contributionDays"]]
    if len(days) < 350 or not found["totalContributions"]:
        sys.exit("The calendar came back empty, so GRAPH_TOKEN can't see it; keeping the old graph.")
    return f"{found['totalContributions']:,}", days

def mix(base, paint, amount):
    a, b = (tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in (base.lstrip("#"), paint))
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * amount) for x, y in zip(a, b))

def draw(name, total, days):
    t, pixels = THEMES[name], json.loads((HERE / "pixels.json").read_text())
    start = days[0][0].toordinal()
    weeks = [[] for _ in range((len(days) + 6) // 7)]
    for day, level in days:
        col, row = divmod(day.toordinal() - start, 7)
        weeks[col].append((row, level, day))

    def column(col, painting, shades):
        cells = ""
        for row, level, _ in weeks[col]:
            paint = pixels[painting][row][6 * min(col, 52):][:6]
            fill = shades[level - 1] if level else mix(t["empty"], paint, t["wash"])
            cells += f'<rect x="{LEFT + col * PITCH}" y="{TOP + row * PITCH}" width="{CELL}" height="{CELL}" rx="2" fill="{fill}"/>'
        return cells

    grid, months, last = "", "", -9
    for col, week in enumerate(weeks):
        # The header's blank figure stands 35% across; the change of painting starts there and spreads.
        far = abs((LEFT + col * PITCH) / W - 0.355) * 1182 / 172
        grid += (f'<g class="in" style="animation-delay:{0.3 + far * 0.09:.2f}s">{column(col, "starry-night", t["night"])}'
                 f'<g class="turn" style="animation-delay:{far * 0.35:.2f}s">{column(col, "sunrise", t["sunrise"])}</g></g>')
        first = week[0][2]
        new_month = col == 0 or first.month != weeks[col - 1][0][2].month
        too_close = col == 0 and any(w[0][2].month != first.month for w in weeks[1:3])
        if new_month and not too_close and col - last > 2 and col < len(weeks) - 2:
            months += f'<text x="{LEFT + col * PITCH}" y="{TOP - 10}">{first:%b}</text>'
            last = col

    labels = "".join(f'<text x="14" y="{TOP + row * PITCH + 10}">{d}</text>' for row, d in ((1, "Mon"), (3, "Wed"), (5, "Fri")))
    key_y, key_x = TOP + 7 * PITCH + 8, LEFT + len(weeks) * PITCH - 3 - 33 - 5 * PITCH
    def key(painting, shades):
        row = "".join(pixels[painting])
        average = "".join("%02x" % (sum(int(row[i + c:i + c + 2], 16) for i in range(0, len(row), 6)) * 6 // len(row)) for c in (0, 2, 4))
        empty = mix(t["empty"], average, t["wash"])
        return "".join(f'<rect x="{key_x + i * PITCH}" y="{key_y}" width="{CELL}" height="{CELL}" rx="2" fill="{c}"/>'
                       for i, c in enumerate([empty] + shades))
    today = LEFT + (len(weeks) - 1) * PITCH + CELL / 2 - 8.5      # the nobody stands above this week

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {BOX_Y + BOX_H + 1}" width="{W}" height="{BOX_Y + BOX_H + 1}" role="img" aria-label="{total} contributions in the last year">
<style>
text{{font:12px -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;fill:{t["muted"]}}}
.total{{font-size:16px;fill:{t["text"]}}}
.in{{animation:in .8s ease both}}
.turn{{opacity:0;animation:turn 26s linear infinite}}
.rise{{animation:rise 1.1s cubic-bezier(.2,.8,.2,1) .9s both}}
@keyframes in{{from{{opacity:0}}}}
@keyframes rise{{from{{transform:translateY(28px)}}to{{transform:none}}}}
@keyframes turn{{0%,42%{{opacity:0}}49%,92%{{opacity:1}}99%,100%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.in,.turn,.rise{{animation:none}}}}
</style>
<clipPath id="floor"><rect width="{W}" height="{BOX_Y}"/></clipPath>
<text class="total" x="0" y="17">{total} contributions in the last year</text>
<g clip-path="url(#floor)"><g class="rise"><path transform="translate({today} {BOX_Y - 26.7}) scale(.113)" d="{FIGURE}" fill="{t["blank"]}"/></g></g>
<rect x=".5" y="{BOX_Y + .5}" width="{W - 1}" height="{BOX_H}" rx="6" fill="none" stroke="{t["line"]}"/>
{months}{labels}
{grid}
<text x="{key_x - 6}" y="{key_y + 10}" text-anchor="end">Less</text>{key("starry-night", t["night"])}<g class="turn" style="animation-delay:1.4s">{key("sunrise", t["sunrise"])}</g><text x="{key_x + 5 * PITCH + 3}" y="{key_y + 10}">More</text>
</svg>
'''
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"graph-{name}.svg").write_text(svg)
    print(f"graph-{name}.svg", f"{len(svg) / 1024:.0f} KB", f"{total} contributions")

total, days = calendar()
for theme in THEMES:
    draw(theme, total, days)
