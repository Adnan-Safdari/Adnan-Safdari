"""Draw the last year of GitHub contributions as SVG grids in GitHub's own colours.

Usage: GITHUB_TOKEN=... python contrib_graph.py <login> <out_dir>
Writes <out_dir>/contributions-dark.svg and <out_dir>/contributions-light.svg.
"""
import json
import os
import sys
import urllib.request
from datetime import date

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date weekday contributionLevel contributionCount } }
      }
    }
  }
}
"""

THEMES = {
    "dark": {
        "text": "#8b949e",
        "NONE": "#161b22",
        "FIRST_QUARTILE": "#0e4429",
        "SECOND_QUARTILE": "#006d32",
        "THIRD_QUARTILE": "#26a641",
        "FOURTH_QUARTILE": "#39d353",
    },
    "light": {
        "text": "#57606a",
        "NONE": "#ebedf0",
        "FIRST_QUARTILE": "#9be9a8",
        "SECOND_QUARTILE": "#40c463",
        "THIRD_QUARTILE": "#30a14e",
        "FOURTH_QUARTILE": "#216e39",
    },
}

CELL, GAP = 11, 3
STEP = CELL + GAP
LEFT, TOP = 32, 20
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def fetch_weeks(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if body.get("errors"):
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


def render(weeks, theme):
    c = THEMES[theme]
    width = LEFT + len(weeks) * STEP
    height = TOP + 7 * STEP
    font = 'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="10"'
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
    ]
    last_month, last_label_x = None, -100
    for i, week in enumerate(weeks):
        x = LEFT + i * STEP
        month = date.fromisoformat(week["contributionDays"][0]["date"]).month
        if month != last_month:
            if x - last_label_x >= 3 * STEP and i <= len(weeks) - 3:
                out.append(f'<text x="{x}" y="12" fill="{c["text"]}" {font}>{MONTHS[month - 1]}</text>')
                last_label_x = x
            last_month = month
        for day in week["contributionDays"]:
            y = TOP + day["weekday"] * STEP
            n = day["contributionCount"]
            title = f'{n} contribution{"" if n == 1 else "s"} on {day["date"]}'
            out.append(
                f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" '
                f'fill="{c[day["contributionLevel"]]}"><title>{title}</title></rect>'
            )
    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="0" y="{TOP + row * STEP + 9}" fill="{c["text"]}" {font}>{label}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    login, out_dir = sys.argv[1], sys.argv[2]
    weeks = fetch_weeks(login, os.environ["GITHUB_TOKEN"])
    os.makedirs(out_dir, exist_ok=True)
    for theme in THEMES:
        with open(os.path.join(out_dir, f"contributions-{theme}.svg"), "w") as f:
            f.write(render(weeks, theme))


if __name__ == "__main__":
    main()
