"""Refresh README.md and draw the profile card. Standard library only."""

import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from email.utils import parsedate_to_datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
ASSETS = ROOT / "assets"
PORTRAIT = json.loads((ROOT / "scripts" / "portrait.json").read_text())
USER = "gagansday"
SITE = "https://gohighkite.com/"
UTM = "utm_source=github&utm_medium=gagan-profile&utm_campaign=readme"
MAX_POSTS = 3

QUERY = """query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}"""


def fetch(url, data=None, headers=None):
    request = urllib.request.Request(
        url, data=data, headers={"User-Agent": "readme-updater", **(headers or {})}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def posts():
    items = []
    for item in ET.fromstring(fetch(SITE + "rss.xml")).iter("item"):
        title = " ".join((item.findtext("title") or "").split())
        link = (item.findtext("link") or "").strip()
        published = item.findtext("pubDate")
        if title and published and re.fullmatch(re.escape(SITE) + r"[\w/.-]+", link):
            items.append((parsedate_to_datetime(published).date(), title, link))
    if not items:
        raise RuntimeError("No posts found in the feed")
    items.sort(reverse=True)
    return "\n".join(
        f"- `{day}` [{re.sub(r'([\\`*_<>\[\]])', r'\\\1', title)}]({link}?{UTM})"
        for day, title, link in items[:MAX_POSTS]
    )


def contributions():
    """Return the yearly total and a list of weeks, each a list of daily counts."""
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    token = os.environ["GITHUB_TOKEN"]
    result = json.loads(
        fetch("https://api.github.com/graphql", body, {"Authorization": f"Bearer {token}"})
    )
    if result.get("errors"):
        raise RuntimeError(result["errors"])
    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in calendar["weeks"]]
    return calendar["totalContributions"], weeks


def longest_streak(weeks):
    longest = run = 0
    for count in (count for week in weeks for count in week):
        run = run + 1 if count else 0
        longest = max(longest, run)
    return longest


THEMES = {
    "dark": {"bg": "#161b22", "ink": "#c9d1d9", "key": "#ffa657", "value": "#a5d6ff",
             "dots": "#616e7f", "accent": "#ff5a6a"},
    "light": {"bg": "#f6f8fa", "ink": "#24292f", "key": "#953800", "value": "#0a3069",
              "dots": "#afb8c1", "accent": "#b3122a"},
}
COLUMNS = 66  # characters per line in the details column
CHAR, LINE = 8, 19


def details(total, weeks):
    """Rows of the card: a string is a heading, a pair is a key and value, None is a gap."""
    return [
        "gagan@boldally",
        ("Role", "Founder, full-stack developer"),
        ("Uptime", f"{date.today().year - 2011} years, since 2011"),
        ("Host", "Boldally"),
        ("Location", "India"),
        None,
        ("Stack.Backend", "Laravel, PHP, Node.js, Bun, Python, Go, Rust"),
        ("Stack.Frontend", "Vue, React, Next.js, TypeScript, Tailwind"),
        ("Stack.Data", "PostgreSQL, MySQL, Elasticsearch"),
        ("Stack.Infra", "Docker, Kubernetes, AWS, CI/CD"),
        ("Stack.AI", "Claude, OpenAI, MCP, RAG, LangChain"),
        None,
        "Now building",
        ("Project", "HighKite"),
        ("Does", "WhatsApp campaigns, team inbox, AI replies"),
        ("Try", "gohighkite.com"),
        None,
        "Contact",
        ("Email", "gagan@boldally.com"),
        ("LinkedIn, X", "gagansday"),
        None,
        "GitHub, last 12 months",
        ("Contributions", f"{total:,}"),
        ("Longest streak", f"{longest_streak(weeks)} days"),
    ]


def line(x, y, width, body):
    # textLength keeps columns aligned whichever monospace font the visitor has.
    return f'<text x="{x}" y="{y:.1f}" textLength="{width}">{body}</text>'


def card(rows, theme):
    t = THEMES[theme]
    height = LINE * len(rows) + 44
    left, cell_width, cell_height = 20, 4, 7.4
    art = PORTRAIT[theme]
    top = (height - cell_height * len(art)) / 2 + cell_height * 0.8
    portrait = []
    for i, (row, mask) in enumerate(zip(art, PORTRAIT["accent"])):
        for flag, name in (("0", "ink"), ("1", "accent")):
            layer = "".join(c if m == flag else " " for c, m in zip(row, mask))
            if layer.strip():
                body = escape(layer).replace(" ", "\u00a0")
                portrait.append(
                    f'<g class="{name}">'
                    + line(left, top + i * cell_height, round(cell_width * len(row), 1), body)
                    + "</g>"
                )
    x = 344
    text = []
    for i, row in enumerate(rows):
        if row is None:
            continue
        if isinstance(row, str):
            rule = "\u2500" * (COLUMNS - len(row) - 1)
            body = f'<tspan class="ink b">{escape(row)}</tspan>\u00a0<tspan class="dots">{rule}</tspan>'
        else:
            key, value = row
            dots = "." * (COLUMNS - len(key) - len(value) - 3)
            if len(dots) < 2:
                raise ValueError(f"Card line too long: {key}")
            body = (
                f'<tspan class="key">{escape(key)}:</tspan>\u00a0<tspan class="dots">{dots}</tspan>'
                f'\u00a0<tspan class="value">{escape(value)}</tspan>'
            )
        text.append(line(x, 34 + i * LINE, COLUMNS * CHAR, body))
    newline = "\n"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {x + COLUMNS * CHAR + 24} {height}" role="img" aria-label="Gagandeep Singh">
<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"DejaVu Sans Mono",monospace;font-size:13.3px;white-space:pre}}
.art text{{font-size:6.65px;font-weight:600}}
.b{{font-weight:700}}
.ink{{fill:{t["ink"]}}}.accent{{fill:{t["accent"]}}}.key{{fill:{t["key"]}}}.value{{fill:{t["value"]}}}.dots{{fill:{t["dots"]}}}
</style>
<rect width="100%" height="100%" rx="12" fill="{t["bg"]}"/>
<g class="art">
{newline.join(portrait)}
</g>
{newline.join(text)}
</svg>
'''


def replace(text, name, content):
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    text, count = re.subn(
        re.escape(start) + r".*?" + re.escape(end),
        lambda _: f"{start}\n{content}\n{end}",
        text,
        flags=re.S,
    )
    if count != 1:
        raise RuntimeError(f"Expected one {name} section, found {count}")
    return text


if __name__ == "__main__":
    total, weeks = contributions()
    readme = README.read_text(encoding="utf-8")
    readme = replace(readme, "posts", posts())
    rows = details(total, weeks)
    ASSETS.mkdir(exist_ok=True)
    for theme in THEMES:
        (ASSETS / f"card-{theme}.svg").write_text(card(rows, theme), encoding="utf-8")
    README.write_text(readme, encoding="utf-8")
