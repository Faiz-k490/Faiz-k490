"""Draws the contribution graph: GitHub's layout, painted.

python3 art/graph.py <folder>   ->   graph-dark.svg, graph-light.svg

Counts public commits, pull requests, issues and new repos, the way GitHub does. It goes repo by repo
because the profile is set to private: GitHub's calendar then shows zero, and its search can't find the
user. .github/workflows/graph.yml runs this every day.
"""
import json
import os
import sys
import time
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from statistics import quantiles
from zoneinfo import ZoneInfo

USER = "Faiz-k490"
# Your own public repos are found automatically. Add public repos you share with others here.
SHARED = ["isolume/InView", "camerondickhut/project3-4", "Marti977/cs200-lab2-team37"]
HOME = ZoneInfo("America/Chicago")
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

def api(path):
    headers = {"User-Agent": "profile-graph", "Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    for attempt in range(3):
        try:
            req = urllib.request.Request(f"https://api.github.com/{path}", headers=headers)
            return json.load(urllib.request.urlopen(req, timeout=20))
        except OSError as err:
            print(path, err, file=sys.stderr)
            time.sleep(3 * (attempt + 1))
    sys.exit("GitHub did not answer; keeping the old graph.")

def pages(path):
    items, page = [], 1
    while True:
        batch = api(f"{path}&per_page=100&page={page}")
        items += batch
        if len(batch) < 100:
            return items
        page += 1

def activity(repo, start):
    """The days this user committed to one repo, or opened a pull request or issue in it."""
    since = f"{start - timedelta(days=1)}T00:00:00Z"
    commits = [c["commit"]["author"]["date"] for c in pages(f"repos/{repo}/commits?author={USER}&since={since}")
               if (c["author"] or {}).get("login") == USER]
    opened = [i["created_at"] for i in pages(f"repos/{repo}/issues?state=all&creator={USER}&since={since}")
              if i["user"]["login"] == USER]
    print(f"{len(commits):4} commits {len(opened):3} opened  {repo}")
    # GitHub dates commits in local time and everything else in UTC.
    return [str(datetime.fromisoformat(c.replace("Z", "+00:00")).astimezone(HOME).date()) for c in commits] + [o[:10] for o in opened]

def calendar():
    today = datetime.now(HOME).date()
    start = today - timedelta(days=(today.weekday() + 1) % 7 + 52 * 7)      # a Sunday, 53 columns back
    mine = [r for r in pages(f"users/{USER}/repos?type=owner") if not r["private"]]
    repos = [r["full_name"] for r in mine if not r["fork"]] + SHARED
    with ThreadPoolExecutor(4) as pool:
        dates = [d for found in pool.map(lambda r: activity(r, start), repos) for d in found]
    if not dates:
        sys.exit("Found no activity, which can't be right; keeping the old graph.")
    dates += [r["created_at"][:10] for r in mine]
    counts = Counter(d for d in dates if str(start) <= d <= str(today))

    # Four even shades up to the busiest ordinary day; anything far above that is simply the top shade.
    busy = sorted(counts.values())
    low, _, high = quantiles(busy, n=4) if len(busy) > 1 else (busy[0],) * 3
    top = max(n for n in busy if n <= high + 1.5 * (high - low))
    days = []
    for i in range((today - start).days + 1):
        day = start + timedelta(days=i)
        days.append((day, min(4, -(-4 * counts[str(day)] // top))))
    return f"{sum(counts.values()):,}", days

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
