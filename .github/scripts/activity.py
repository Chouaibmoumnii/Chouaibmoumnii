"""Render the profile activity card (dark and light) from the public contribution calendar.

Runs in GitHub Actions with the built-in GITHUB_TOKEN: only data GitHub shows
on the public profile is read. Standard library only.
"""
import datetime as dt
import json
import os
import urllib.request

LOGIN = os.environ["LOGIN"]
QUERY = """query($login:String!){user(login:$login){contributionsCollection{
  contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

THEMES = {
    "dark": dict(bg="#09090B", fg="#FAFAFA", mute="#A1A1AA", empty="#18181B", line="#27272A", acc="#7DD3FC"),
    "light": dict(bg="#FAFAFA", fg="#09090B", mute="#52525B", empty="#F4F4F5", line="#E4E4E7", acc="#0284C7"),
}


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-activity"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        cal = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    return cal["totalContributions"], cal["weeks"], days


def streaks(days):
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    current = 0
    for d in reversed(days):
        if d["contributionCount"]:
            current += 1
        elif d["date"] != dt.date.today().isoformat():
            break
    return current, longest


def level(n, peak):
    if n == 0:
        return 0
    return min(4, 1 + int(3 * n / max(peak, 1)))


def svg(theme, total, weeks, days):
    t = THEMES[theme]
    active = sum(1 for d in days if d["contributionCount"])
    current, longest = streaks(days)
    peak = max([d["contributionCount"] for d in days] + [1])
    cell, gap, x0, y0 = 13, 3, 32, 150
    rects = []
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            wd = dt.date.fromisoformat(d["date"]).weekday()
            row = (wd + 1) % 7
            lv = level(d["contributionCount"], peak)
            fill = t["empty"] if lv == 0 else t["acc"]
            op = "" if lv == 0 else f' fill-opacity="{[0, .28, .5, .75, 1][lv]}"'
            rects.append(f'<rect x="{x0 + wi * (cell + gap)}" y="{y0 + row * (cell + gap)}" width="{cell}" height="{cell}" rx="3" fill="{fill}"{op}/>')
    stats = [(f"{total:,}", "contributions, last 12 months"), (f"{active}", "active days"), (f"{longest}", "longest streak (days)")]
    stat_svg = "".join(
        f'<text x="{32 + i * 280}" y="92" font-size="34" font-weight="600" letter-spacing="-1" fill="{t["fg"]}">{v}</text>'
        f'<text x="{32 + i * 280}" y="118" font-size="14" fill="{t["mute"]}">{label}</text>'
        for i, (v, label) in enumerate(stats)
    )
    w = x0 * 2 + len(weeks) * (cell + gap) - gap
    h = y0 + 7 * (cell + gap) + 28
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{total} contributions in the last 12 months, {active} active days, longest streak {longest} days">
<style>text{{font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}}.mono{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}</style>
<rect width="{w}" height="{h}" rx="14" fill="{t["bg"]}" stroke="{t["line"]}"/>
<text class="mono" x="32" y="44" font-size="13" letter-spacing="2" fill="{t["mute"]}">ACTIVITY</text>
<text class="mono" x="{w - 32}" y="44" font-size="13" text-anchor="end" fill="{t["mute"]}">updated {dt.date.today().isoformat()}</text>
{stat_svg}
{"".join(rects)}
</svg>'''


SECTION = """## Activity

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/activity-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/activity-light.svg">
  <img alt="Contribution activity over the last 12 months" src="assets/activity-light.svg" width="100%">
</picture>

<sub>Refreshed every Monday by a workflow in this repository. Most of my work happens in private repositories.</sub>
"""
MIN_ACTIVE_DAYS = 30  # below this, the public calendar says more about visibility settings than about work


def update_readme(active):
    text = open("README.md", encoding="utf-8").read()
    start, end = "<!-- activity:start -->", "<!-- activity:end -->"
    body = "\n" + SECTION + "\n" if active >= MIN_ACTIVE_DAYS else "\n"
    head, rest = text.split(start, 1)
    _, tail = rest.split(end, 1)
    open("README.md", "w", encoding="utf-8").write(head + start + body + end + tail)


if __name__ == "__main__":
    total, weeks, days = fetch()
    for theme in THEMES:
        with open(f"assets/activity-{theme}.svg", "w") as f:
            f.write(svg(theme, total, weeks, days))
    active = sum(1 for d in days if d["contributionCount"])
    update_readme(active)
    print(f"{total} contributions, {active} active days; section {'shown' if active >= MIN_ACTIVE_DAYS else 'hidden'}")
