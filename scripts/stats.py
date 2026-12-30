"""Render language and activity statistics as SVG. Usage: GH_TOKEN=... python3 scripts/stats.py <login> <output.svg>"""
import colorsys
import json
import os
import sys
import urllib.request
from datetime import date
from html import escape

# shortcut: first 100 repositories only, add pagination when there are more
QUERY = """query($login:String!){user(login:$login){
  repositories(first:100,ownerAffiliations:OWNER,isFork:false){nodes{isPrivate
    languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
  contributionsCollection{contributionCalendar{totalContributions weeks{firstDay contributionDays{contributionCount}}}}}}"""


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": f"bearer {token}"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors'][0].get('message', 'unknown')}")
    return body["data"]["user"]


def language_shares(repos):
    """(name, color, percent) per language. Every repo weighs the same, so one big notebook cannot dominate."""
    totals, colors = {}, {}
    for repo in repos:
        edges = repo["languages"]["edges"]
        size = sum(e["size"] for e in edges)
        for e in edges:
            name = e["node"]["name"]
            colors[name] = e["node"]["color"] or "#8b949e"
            totals[name] = totals.get(name, 0) + e["size"] / size
    whole = sum(totals.values())
    return sorted(((n, colors[n], v / whole * 100) for n, v in totals.items()), key=lambda x: -x[2])


def percent(value):
    return "<1%" if value < 1 else f"{value:.0f}%"


def render(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    repos = user["repositories"]["nodes"]
    shares = language_shares(repos)
    active_days = sum(d["contributionCount"] > 0 for w in cal["weeks"] for d in w["contributionDays"])
    tiles = [
        ("Contributions", cal["totalContributions"], "#58a6ff"),
        ("Active days", active_days, "#3fb950"),
        ("Own repositories", len(repos), "#f778ba"),
        ("Languages", len(shares), "#e3b341"),
    ]
    bottom = 212 + max(len(shares), 6) * 28
    out = []
    for i, (label, value, color) in enumerate(tiles):
        x = 24 + i * 216
        out.append(
            f'<rect x="{x}" y="60" width="204" height="78" rx="8" class="panel"/>'
            f'<rect x="{x}" y="60" width="5" height="78" rx="2.5" fill="{color}"/>'
            f'<text x="{x + 16}" y="84" class="dim">{label}</text><text x="{x + 16}" y="121" class="num">{value:,}</text>'
        )

    out.append('<text x="24" y="176">Languages</text><text x="24" y="194" class="dim">average share per repository</text>')
    for i, (name, color, pct) in enumerate(shares):
        y, w = 212 + i * 28, max(pct / shares[0][2] * 200, 4)
        out.append(
            f'<text x="24" y="{y + 12}">{escape(name[:16])}</text>'
            f'<path class="bar x" style="fill:{escape(color)};animation-delay:{i * 0.12:.2f}s" d="M182 {y}h{w - 4:.1f}q4 0 4 4v6q0 4 -4 4h-{w - 4:.1f}z"/>'
            f'<text x="{182 + w + 8:.1f}" y="{y + 12}" class="dim">{escape(percent(pct))}</text>'
        )
    if not shares:
        out.append('<text x="24" y="224" class="dim">No data yet</text>')

    weeks = [(w["firstDay"], sum(d["contributionCount"] for d in w["contributionDays"])) for w in cal["weeks"]]
    peak = max((n for _, n in weeks), default=0)
    step, base, height = 396 / max(len(weeks), 1), bottom - 24, bottom - 24 - 226
    out.append(f'<text x="480" y="176">Activity</text><text x="480" y="194" class="dim">contributions per week · peak {peak}</text>')
    month = None
    for i, (day, n) in enumerate(weeks):
        x = 480 + i * step
        if n:
            h = max(n / peak * height, 3)
            rgb = "".join(f"{round(v * 255):02x}" for v in colorsys.hls_to_rgb((0.55 + 0.9 * i / len(weeks)) % 1, 0.62, 0.85))
            out.append(f'<rect class="bar y" style="fill:#{rgb};animation-delay:{i * 0.02:.2f}s" x="{x:.1f}" y="{base - h:.1f}" width="{step - 2:.1f}" height="{h:.1f}" rx="1"/>')
        # a label every third month, skipped where it would run off the panel
        m = day[5:7]
        if m != month and int(m) % 3 == 1 and x < 850:
            out.append(f'<text x="{x:.1f}" y="{bottom - 6}" class="dim">{date.fromisoformat(day):%b}</text>')
        month = m
    out.append(f'<path d="M480 {base}.5H876" stroke="#30363d"/>')

    scope = "public + private repositories" if any(r["isPrivate"] for r in repos) else "public repositories"
    alt = (
        ", ".join(f"{v} {n.lower()}" for n, v, _ in tiles)
        + " in the last 12 months. Languages: "
        + ", ".join(f"{n} {percent(p)}" for n, _, p in shares)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {bottom + 30}" role="img" aria-label="{escape(alt)}">
<style>text{{font:15px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;fill:#e6edf3}}.dim{{font-size:13px;fill:#8b949e}}.num{{font-size:28px;font-weight:700}}
.panel{{fill:#161b22}}.bar{{transform-box:fill-box}}.x{{transform-origin:left;animation:gx .9s ease-out backwards}}.y{{transform-origin:bottom;animation:gy .7s ease-out backwards}}
@keyframes gx{{from{{transform:scaleX(0)}}}}@keyframes gy{{from{{transform:scaleY(0)}}}}.lamp{{fill:#3fb950;animation:lamp 1.6s infinite}}@keyframes lamp{{50%{{opacity:.35}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<rect width="900" height="{bottom + 30}" rx="14" fill="#0d1117"/><path d="M0 44V14A14 14 0 0 1 14 0H886A14 14 0 0 1 900 14V44Z" fill="#161b22"/>
<text x="24" y="28">GUTI [HMI] · Last 12 months</text><circle class="lamp" cx="784" cy="23" r="6"/><text x="876" y="28" text-anchor="end" class="dim">{date.today().isoformat()}</text>
{"".join(out)}
<text x="24" y="{bottom + 16}" class="dim">Languages: own {scope}, no forks</text></svg>
"""


if __name__ == "__main__":
    svg = render(fetch(sys.argv[1], os.environ["GH_TOKEN"]))
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        f.write(svg)
