"""Build the purple "squares" profile README assets.

Requirements: Python 3.10+ and an authenticated GitHub CLI (`gh`).
Usage: python scripts/generate.py

Runs weekly through .github/workflows/update-profile.yml (needs the STATS_TOKEN secret).
"""

import datetime as dt
import json
import math
import subprocess
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

LOGIN = "jauregao"
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets" / "purple"

BG, PANEL = "#0e0919", "#181028"
MAIN, DEEP, DARK, SOFT = "#812ff1", "#5b1fb0", "#33155f", "#bb8cff"
ACCENT = "#a66bff"  # lighter purple, for readable text on the dark background
TEXT, MUTED = "#f2eefa", "#9e94b3"
FONT = "ui-monospace,'JetBrains Mono','SFMono-Regular',Consolas,'Liberation Mono',monospace"
W = 860

# 5x7 bitmap letters for the name.
GLYPHS = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 11001 10101 10011 10011 10001",
    "D": "11110 10001 10001 10001 10001 10001 11110",
}

STACK = [
    ("product & design", [("Figma", "Fg", "#a259ff"), ("Design Systems", "DS", "#f472b6"),
                          ("Accessibility", "a11y", "#4ade80")]),
    ("front end", [("TypeScript", "TS", "#3178c6"), ("JavaScript", "JS", "#f7df1e"),
                   ("React", "Re", "#61dafb"), ("Next.js", "N", "#f6eded"),
                   ("Angular", "Ng", "#ff5a79"), ("Tailwind", "Tw", "#38bdf8")]),
    ("back end", [("Node.js", "JS", "#5fa04e"), ("NestJS", "Ne", "#e0234e"), ("Express", "ex", "#d0d0d0"),
                  ("Python", "Py", "#ffd43b"), ("C#", "C#", "#b180d7"), (".NET", ".N", "#8b6cf0")]),
    ("data", [("PostgreSQL", "Pg", "#6c9bd2"), ("MySQL", "My", "#5d9bc0"), ("MongoDB", "Mg", "#47a248"),
              ("Redis", "Rd", "#ff6a5c"), ("Prisma", "Pr", "#8fa3bf")]),
    ("cloud & delivery", [("AWS", "aws", "#ff9900"), ("Docker", "Dk", "#2496ed"),
                          ("GitHub Actions", "GA", "#58a6ff"), ("Linux", ">_", "#fcc624"),
                          ("Git", "git", "#f05032")]),
    ("quality & monitoring", [("Jest", "Je", "#c63d5a"), ("CloudWatch", "CW", "#ff4f8b"), ("Sentry", "Se", "#a78bfa"),
                       ("Grafana", "Gf", "#f46800"), ("Prometheus", "Pm", "#e6522c"),
                       ("Datadog", "Dd", "#9d6bd6")]),
    ("ai", [("Coding Agents", "</>", "#d97757"), ("LLM Features", "LLM", "#2dd4bf")]),
]

PROJECTS = [
    ("nankora-web", "jauregao/nankora-web",
     "Angular front end for Nankora: tattoo artist pages, quotes, booking and AI chat.",
     "TypeScript", ["angular", "scss", "vitest"]),
    ("nankora-api", "jauregao/nankora-api",
     "Multi-tenant quoting and booking platform for tattoo artists, with a RAG assistant.",
     "C#", ["dotnet", "postgres", "kafka"]),
    ("finance-control", "jauregao/finance-control",
     "Personal finance app: NestJS/PostgreSQL API with web, mobile and desktop clients.",
     "TypeScript", ["next", "expo", "electron"]),
    ("ticket-sales-system", "jauregao/ticket-sales-system",
     "Ticket sales system.",
     "TypeScript", []),
]

LINKS = [("resume", "Resume"), ("linkedin", "LinkedIn"), ("email", "Email"),
         ("portfolio", "Portfolio"), ("whatsapp", "WhatsApp")]

QUERY = """{user(login:"%s"){location
pullRequests{totalCount} issues{totalCount}
contributionsCollection{totalCommitContributions
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}""" % LOGIN


# Public and private repositories: only aggregated counts end up in the images.
REPOS_QUERY = """query($after:String){user(login:"%s"){
repositories(ownerAffiliations:OWNER,first:100,isFork:false,after:$after){totalCount
pageInfo{hasNextPage endCursor}
nodes{stargazerCount primaryLanguage{name}}}}}""" % LOGIN


def graphql(query, **variables):
    args = ["gh", "api", "graphql", "-f", f"query={query}"]
    for key, value in variables.items():
        args += ["-f", f"{key}={value}"]
    out = subprocess.run(args, check=True, capture_output=True).stdout
    return json.loads(out.decode("utf-8"))["data"]["user"]


def fetch():
    user = graphql(QUERY)
    page = graphql(REPOS_QUERY)["repositories"]
    nodes = page["nodes"]
    while page["pageInfo"]["hasNextPage"]:
        page = graphql(REPOS_QUERY, after=page["pageInfo"]["endCursor"])["repositories"]
        nodes += page["nodes"]
    user["repositories"] = {"totalCount": page["totalCount"], "nodes": nodes}
    return user


def text(x, y, value, size=13, fill=TEXT, weight=400, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}" {extra}>{escape(str(value))}</text>')


def rect(x, y, w, h, fill, rx=1.5, cls="", delay=None, extra=""):
    attrs = f' class="{cls}"' if cls else ""
    if delay is not None:
        attrs += f' style="animation-delay:{delay:.2f}s"'
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
            f'fill="{fill}"{attrs} {extra}/>')


def svg(name, width, height, body, label):
    # Animations only describe the entrance, so the resting state is always visible.
    style = f"""text{{font-family:{FONT}}}
.p{{animation:pop .45s ease-out backwards;transform-box:fill-box;transform-origin:center}}
.g{{animation:grow .7s ease-out backwards;transform-box:fill-box;transform-origin:bottom}}
.f{{animation:fade .6s ease-out backwards}}
.b{{animation:blink 1.6s steps(1) infinite}}
@keyframes pop{{from{{opacity:0;transform:scale(0)}}}}
@keyframes grow{{from{{transform:scaleY(0)}}}}
@keyframes fade{{from{{opacity:0}}}}
@keyframes blink{{50%{{opacity:.25}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""
    (ASSETS / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">'
        f"<title>{escape(label)}</title><style>{style}</style>"
        f'<rect width="{width}" height="{height}" rx="12" fill="{BG}"/>{body}</svg>\n',
        encoding="utf-8", newline="\n")


def heading(title, command, x=24, y=34):
    return (rect(x, y - 10, 10, 10, MAIN, cls="b") + text(x + 18, y, title, 15, weight=700)
            + text(x + 30 + len(title) * 9, y, command, 12, MUTED))


def hero(user):
    body = ""
    name, cell, x = "AMANDA", 13.2, 40
    for index, letter in enumerate(name):
        for row, bits in enumerate(GLYPHS[letter].split()):
            for col, bit in enumerate(bits):
                if bit == "1":
                    body += rect(x + col * cell, 34 + row * cell, cell - 2.2, cell - 2.2,
                                 SOFT if row < 1 else MAIN, cls="p",
                                 delay=0.3 + index * 0.12 + row * 0.04)
        x += 5 * cell + 24.6
    body += text(40, 160, "Software Developer", 19, weight=700)
    body += text(40, 185, "Full cycle: product, design, engineering and operations", 14, MUTED)
    body += text(40, 209, "Technical Mentor @ PUCRS", 14, SOFT)
    body += rect(40, 225, 8, 8, MAIN, cls="b") + text(56, 233, user["location"], 12, MUTED)
    svg("hero", 620, 256, body, "Amanda Oliveira, Software Developer, Technical Mentor at PUCRS")


def about():
    rows = [
        ("HEAD -> main", "I turn product problems into shipped software, end to end", "product"),
        ("", "design, front end, back end, deploy and observability", "full cycle"),
        ("", "architecture, testing, security and CI/CD as part of the product", "craft"),
        ("", "I build with coding agents and ship LLM features in products", "ai"),
        ("", "technical reference on my team, 75+ developers mentored", "team"),
        ("", "AWS Certified Cloud Practitioner", "cloud"),
    ]
    body = heading("about", "git log --graph")
    body += f'<path d="M31 62V{62 + 26 * (len(rows) - 1)}" stroke="{DEEP}" stroke-width="2"/>'
    for i, (ref, message, when) in enumerate(rows):
        y = 62 + i * 26
        head = f'stroke="{MAIN}" stroke-width="2"' if i == 0 else ""
        body += rect(26, y - 5, 10, 10, BG if i == 0 else MAIN, extra=head)
        line = text(50, y + 4, f"{i * 2654435761 % 0xfffffff + 0x1a2b3c4:07x}"[:7], 12, MUTED)
        offset = 112
        if ref:
            line += text(offset, y + 4, f"({ref})", 12, ACCENT, 700)
            offset += 112
        line += text(offset, y + 4, message, 12, weight=600)
        line += text(W - 24, y + 4, when, 11, MUTED, anchor="end")
        body += f'<g class="f" style="animation-delay:{0.2 + i * 0.25:.2f}s">{line}</g>'
    svg("about", W, 216, body, "About: " + "; ".join(r[1] for r in rows))


def stack():
    left, width, height, gap = 176, 108, 58, 8
    items = [item for _, group in STACK for item in group]
    body = heading("stack", f"ls ~/stack | wc -l  {len(items)}")
    index = 0
    for row, (area, group) in enumerate(STACK):
        y = 52 + row * (height + gap)
        body += text(24, y + height / 2 + 4, area, 12, ACCENT, 700)
        for column, (label, mark, color) in enumerate(group):
            x = left + column * (width + 3)
            tile = rect(x, y, width - 3, height, PANEL, rx=6)
            tile += text(x + width / 2 - 1.5, y + 29, mark, 18, color, 800, "middle")
            tile += text(x + width / 2 - 1.5, y + 48, label, 10.5, TEXT, 600, "middle")
            body += f'<g class="f" style="animation-delay:{index * 0.04:.2f}s">{tile}</g>'
            index += 1
    svg("stack", W, 52 + len(STACK) * (height + gap) + 10, body,
        "Stack: " + "; ".join(f"{area}: {', '.join(i[0] for i in group)}" for area, group in STACK))


def stats(user):
    repos = user["repositories"]
    values = [
        ("commits 1y", user["contributionsCollection"]["totalCommitContributions"]),
        ("PRs", user["pullRequests"]["totalCount"]),
        ("issues", user["issues"]["totalCount"]),
        ("stars", sum(r["stargazerCount"] for r in repos["nodes"])),
        ("repos", repos["totalCount"]),
    ]
    body = heading("stats", "log scale")
    top = math.log10(max(v for _, v in values) + 1)
    for i, (label, value) in enumerate(values):
        x = 30 + i * 88
        height = max(8, 104 * math.log10(value + 1) / top)
        bar = "".join(
            rect(x, 178 - k * 8 - 6, 52, min(6, height - k * 8),
                 SOFT if (k + 1) * 8 >= height else (MAIN if k % 2 else DEEP))
            for k in range(math.ceil(height / 8)))
        body += f'<g class="g" style="animation-delay:{i * 0.15:.2f}s">{bar}</g>'
        body += text(x + 26, 170 - height, f"{value:,}", 15, weight=700, anchor="middle")
        body += text(x + 26, 198, label, 11, MUTED, anchor="middle")

    counts = {}
    for repo in repos["nodes"]:
        if repo["primaryLanguage"]:
            key = repo["primaryLanguage"]["name"]
            counts[key] = counts.get(key, 0) + 1
    ranked = sorted(counts.items(), key=lambda item: -item[1])
    shown = ranked[:5] + [("Other", sum(n for _, n in ranked[5:]))]
    total = sum(n for _, n in shown)
    # Largest-remainder rounding, so the 100 squares match the legend.
    percents = [int(n * 100 / total) for _, n in shown]
    by_rest = sorted(range(len(shown)), key=lambda i: -((shown[i][1] * 100 / total) % 1))
    for i in by_rest[:100 - sum(percents)]:
        percents[i] += 1
    colors = [MAIN, "#eadfff", SOFT, DEEP, "#8d74c4", "#453759"]
    body += heading("languages", "by repo", x=488)
    cells = [colors[i] for i, p in enumerate(percents) for _ in range(p)]
    for n, color in enumerate(cells):
        body += rect(488 + (n % 10) * 15, 52 + (n // 10) * 15, 12, 12, color, cls="p", delay=n * 0.012)
    for i, ((label, _), percent) in enumerate(zip(shown, percents)):
        y = 68 + i * 24
        body += rect(660, y - 9, 10, 10, colors[i]) + text(678, y, label, 12, weight=600)
        body += text(W - 24, y, f"{percent}%", 11, MUTED, anchor="end")
    svg("stats", W, 214, body, "Stats: " + ", ".join(f"{v} {k}" for k, v in values)
        + ". Languages: " + ", ".join(f"{n} {p}%" for (n, _), p in zip(shown, percents)))


def streak(user):
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = calendar["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    longest = run = 0
    best_end = 0
    for i, day in enumerate(days):
        run = run + 1 if day["contributionCount"] else 0
        if run > longest:
            longest, best_end = run, i
    current = 0
    # An empty today does not break the streak yet.
    for day in reversed(days if days[-1]["contributionCount"] else days[:-1]):
        if not day["contributionCount"]:
            break
        current += 1

    body = heading("streak", "last 12 months")
    peak = sorted(d["contributionCount"] for d in days if d["contributionCount"])
    quart = [peak[int(len(peak) * q)] for q in (0.25, 0.5, 0.75)] if peak else [1, 2, 3]
    step, x0, y0 = 12.3, 56, 72
    last_month, last_label = None, -10
    for w, week in enumerate(weeks):
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month:
            if w - last_label > 2 and w < len(weeks) - 1:
                body += text(x0 + w * step, 62, first.strftime("%b"), 10, MUTED)
                last_label = w
            last_month = first.month
        for day in week["contributionDays"]:
            count = day["contributionCount"]
            color = "#1d1433" if not count else [DARK, DEEP, MAIN, SOFT][sum(count > q for q in quart)]
            body += rect(x0 + w * step, y0 + day["weekday"] * step, 10, 10, color, rx=2,
                         cls="p", delay=w * 0.03 + day["weekday"] * 0.02)
    for label, row in (("Mon", 1), ("Wed", 3), ("Fri", 5)):
        body += text(24, y0 + row * step + 9, label, 10, MUTED)

    plural = lambda n: f"{n} day" + ("" if n == 1 else "s")
    body += text(722, 52, f"{calendar['totalContributions']:,}", 18, ACCENT, 800)
    body += text(722, 68, "contributions", 10, MUTED)
    body += text(722, 100, plural(current), 16, weight=700) + text(722, 115, "current streak", 10, MUTED)
    body += text(722, 142, plural(longest), 16, weight=700) + text(722, 157, "longest streak", 10, MUTED)
    if longest:
        start = dt.date.fromisoformat(days[best_end - longest + 1]["date"])
        end = dt.date.fromisoformat(days[best_end]["date"])
        body += text(722, 170, f"{start:%b %d} - {end:%b %d}", 10, MUTED)
    svg("streak", W, 184, body, f"{calendar['totalContributions']} contributions in the last year, "
        f"current streak {plural(current)}, longest {plural(longest)}")


def projects():
    svg("projects", W, 54, heading("projects", "gh repo list"), "Projects")
    for index, (name, _, description, language, tags) in enumerate(PROJECTS):
        body = text(20, 34, name, 16, ACCENT, 800) + text(30 + len(name) * 9.8, 34, "Public", 10, MUTED)
        for k, color in enumerate((DARK, DEEP, MAIN, SOFT)):
            body += rect(354 + k * 13, 24, 10, 10, color, cls="b", delay=k * 0.4)
        for n, line in enumerate(textwrap.wrap(description, 52)[:2]):
            body += text(20, 62 + n * 18, line, 12, MUTED)
        body += rect(20, 112, 9, 9, MAIN) + text(35, 121, language, 11, weight=700)
        x = 120
        for tag in tags:
            body += text(x, 121, tag, 11, SOFT)
            x += len(tag) * 6.8 + 16
        svg(f"project-{index + 1}", 424, 140, body, f"{name}: {description}")


def buttons():
    for slug, label in LINKS:
        body = rect(16, 18, 10, 10, MAIN, cls="b") + text(36, 28, label, 13, weight=700)
        for k in range(8):
            body += rect(36 + k * 9, 36, 6, 4, DEEP if k % 3 else MAIN, rx=1, cls="p", delay=k * 0.1)
        svg(f"link-{slug}", 150, 50, body, label)


def push(total):
    body = text(24, 34, "$", 15, ACCENT, 800) + text(44, 34, "git push origin main", 15, weight=700)
    body += text(24, 58, f"Writing objects: 100% ({total}/{total}), done.", 12, MUTED)
    for n in range(48):
        body += rect(24 + n * 13.4, 72, 10, 10, SOFT if n >= 40 else MAIN, cls="p", delay=n * 0.05)
    body += text(W - 24, 81, "Everything up-to-date", 11, ACCENT, anchor="end")
    svg("push", W, 104, body, "git push origin main: everything up-to-date")


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    user = fetch()
    total = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    hero(user)
    about()
    stack()
    stats(user)
    streak(user)
    projects()
    buttons()
    push(total)


if __name__ == "__main__":
    main()
